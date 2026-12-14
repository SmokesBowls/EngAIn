"""Lex2 over a whole manuscript: vocabulary IDs + per-chapter occurrences.

IDs (owner decision 2026-12-14): one shared w/p counter in first-encounter order over the
manuscript's reading order (the seed). After that the vocabulary is append-only: an existing
ledger is loaded, existing IDs never change and new symbols get the next free number. The
token-stream hash is recorded so a change in the text is visible, never silent.

Chapters are keyed by book title + chapter title with numbers stripped
("book_06_the_ragnarok/030_ummade_army.md" -> "the_ragnarok/ummade_army"), so renumbering a
chapter or book does not change its key. Renaming a title does.

Usage (from repo root):
  PYTHONPATH=. python3 -m tier3.lexicon.manuscript ROOT --out DIR [--exclusions FILE]
Writes only inside DIR.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

from .tokenizer import TOKENIZER_VERSION, LexiconError, Vocab, reconstruct, tokenize

LEDGER_CONTRACT = "engain.lexicon.ledger.v1"
_BOOK = re.compile(r"^book_(\d+)_(.+)$")
_CHAPTER = re.compile(r"^(\d+)_(.+)\.md$")


def chapter_key(rel_path: str) -> str:
    """'book_06_the_ragnarok/030_ummade_army.md' -> 'the_ragnarok/ummade_army'."""
    parts = Path(rel_path).parts
    if len(parts) != 2:
        raise LexiconError(f"chapter must sit directly in a book folder: {rel_path}")
    b, c = _BOOK.match(parts[0]), _CHAPTER.match(parts[1])
    if not b or not c:
        raise LexiconError(f"not a numbered book/chapter path: {rel_path}")
    return f"{b.group(2)}/{c.group(2)}"


def discover_chapters(root: Path, excluded: Iterable[str] = ()) -> List[Tuple[str, str]]:
    """Canonical chapters (book_NN_*/NNN_*.md) in reading order, as (rel_path, chapter_key)."""
    excluded = set(excluded)
    found = []
    for book in root.iterdir():
        b = _BOOK.match(book.name)
        if not b or not book.is_dir():
            continue
        for f in book.iterdir():
            c = _CHAPTER.match(f.name)
            rel = f"{book.name}/{f.name}"
            if c and f.is_file() and rel not in excluded:
                found.append(((int(b.group(1)), int(c.group(1)), f.name), rel))
    found.sort()
    out, seen = [], {}
    for _, rel in found:
        key = chapter_key(rel)
        if key in seen:
            raise LexiconError(f"chapter key {key!r} is shared by {seen[key]} and {rel}")
        seen[key] = rel
        out.append((rel, key))
    return out


def _atomic_write(path: Path, data: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(data, encoding="utf-8")
    os.replace(tmp, path)


def occurrences(tokens: List[dict]) -> List[dict]:
    """Number each ID's appearances within one chapter: w5, w5occ2, ..."""
    seen: Counter = Counter()
    out = []
    for t in tokens:
        seen[t["id"]] += 1
        k = seen[t["id"]]
        out.append({"occ": t["id"] if k == 1 else f"{t['id']}occ{k}", "id": t["id"], "n": k,
                    "line": t["line"], "start": t["start"], "end": t["end"], "text": t["text"]})
    return out


def build(root: Path, out: Path, excluded: Iterable[str] = ()) -> dict:
    """Tokenize every chapter, then write the ledger. Nothing is written if any chapter fails."""
    vocab_path = out / "vocab.json"
    prior = json.loads(vocab_path.read_text(encoding="utf-8")) if vocab_path.is_file() else None
    prior_manifest = (json.loads((out / "manifest.json").read_text(encoding="utf-8"))
                      if (out / "manifest.json").is_file() else None)
    vocab = Vocab(prior)
    before = len(vocab.entries)

    chapters = discover_chapters(root, excluded)
    stream = hashlib.sha256()
    results, failures = [], []
    for rel, key in chapters:
        text = (root / rel).read_text(encoding="utf-8")
        try:
            toks, unidx, anom = tokenize(text, vocab, key)
            if reconstruct(text, toks, unidx) != text:
                raise LexiconError(f"{key}: reconstruction is not byte-exact")
        except LexiconError as exc:
            failures.append(str(exc))
            continue
        stream.update(f"{key}\n".encode())
        stream.update("\n".join(t["id"] for t in toks).encode())
        stream.update(b"\n")
        results.append((rel, key, text, toks, unidx, anom))
    if failures:
        raise LexiconError("no ledger written; chapters failed:\n" + "\n".join(failures))

    totals: Counter = Counter()
    chapter_rows = []
    for rel, key, text, toks, unidx, anom in results:
        occ = occurrences(toks)
        totals.update(t["id"] for t in toks)
        d = out / "chapters" / key
        _atomic_write(d / "occurrences.tsv", "occ\tid\tn\tline\tstart\tend\ttext\n" + "".join(
            f"{o['occ']}\t{o['id']}\t{o['n']}\t{o['line']}\t{o['start']}\t{o['end']}\t{o['text']}\n" for o in occ))
        _atomic_write(d / "unindexed.json", json.dumps(unidx, ensure_ascii=False, indent=1))
        _atomic_write(d / "anomalies.json", json.dumps(anom, ensure_ascii=False, indent=1))
        chapter_rows.append({"chapter_key": key, "path": rel,
                             "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                             "tokens": len(toks), "unindexed": len(unidx), "anomalies": len(anom)})

    _atomic_write(vocab_path, json.dumps(vocab.dump(), ensure_ascii=False, indent=1))
    by_id = {e["id"]: e for e in vocab.entries}
    _atomic_write(out / "counts.tsv", "id\tkind\tkey\tcount\n" + "".join(
        f"{i}\t{by_id[i]['kind']}\t{by_id[i]['key']}\t{c}\n"
        for i, c in sorted(totals.items(), key=lambda kv: int(kv[0][1:]))))
    history = list(prior_manifest.get("history", [])) if prior_manifest else []
    if prior_manifest:
        history.append({k: prior_manifest[k] for k in ("token_stream_sha256", "vocab_entries", "chapters_count")})
    manifest = {
        "contract": LEDGER_CONTRACT, "tokenizer_version": TOKENIZER_VERSION,
        "source_root": str(root), "excluded": sorted(set(excluded)),
        "mode": "append" if prior else "seed",
        "token_stream_sha256": stream.hexdigest(),
        "vocab_entries": len(vocab.entries), "new_vocab_entries": len(vocab.entries) - before,
        "chapters_count": len(chapter_rows), "tokens": sum(r["tokens"] for r in chapter_rows),
        "anomalies": sum(r["anomalies"] for r in chapter_rows),
        "chapters": chapter_rows, "history": history,
    }
    _atomic_write(out / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=1))
    return manifest


def load_counts(ledger: Path) -> Dict[str, int]:
    """Manuscript-wide occurrence count per exact word (w entries only), keyed by the word."""
    with open(ledger / "counts.tsv", encoding="utf-8") as f:
        next(f)
        return {key: int(count) for _id, kind, key, count in (line.rstrip("\n").split("\t") for line in f)
                if kind == "w"}


def lexicon_word(surface: str) -> str:
    """The Lexicon word a surface form counts under: "Can't" -> "Can", "Didn't" -> "Did"."""
    v = Vocab()
    toks, _, _ = tokenize(surface, v)
    keys = {e["id"]: e for e in v.entries}
    return next((keys[t["id"]]["key"] for t in toks if keys[t["id"]]["kind"] == "w"), surface)


def lowercase_share(word: str, counts: Dict[str, int]) -> Optional[float]:
    """Of all uses of this word in either case, the share written in lowercase ("Can" -> 15/19).
    None when the word is not capitalised or never appears."""
    if not word[:1].isupper():
        return None
    lower = word[:1].lower() + word[1:]
    cap, low = counts.get(word, 0), counts.get(lower, 0)
    return low / (cap + low) if cap + low else None


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Build or extend the Lexicon ledger for a manuscript.")
    ap.add_argument("root", type=Path, help="manuscript root holding book_NN_* folders")
    ap.add_argument("--out", type=Path, required=True, help="ledger directory (created; existing vocab is extended)")
    ap.add_argument("--exclusions", type=Path, help="JSON file: {\"exclude\": [\"book_x/NNN_y.md\", ...]}")
    args = ap.parse_args(argv)
    excluded = json.loads(args.exclusions.read_text(encoding="utf-8"))["exclude"] if args.exclusions else []
    try:
        m = build(args.root.expanduser().resolve(), args.out, excluded)
    except LexiconError as exc:
        print(f"lexicon: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({k: m[k] for k in ("mode", "chapters_count", "tokens", "vocab_entries",
                                        "new_vocab_entries", "anomalies", "token_stream_sha256")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
