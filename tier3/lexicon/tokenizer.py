"""Lex1 — the single tokenizer: vocabulary IDs over exact source text.

Owner rules (2026-11-10, 2026-11-20, 2026-12-14), all enforced by tests:
- One shared counter across words (w) and punctuation (p), in first-encounter order.
  Matching is exact and case-sensitive ("The" != "the", "Mikas" is its own word).
- Apostrophe suffixes are their own p token: Mika + 's, they + 're; can + 't / won + 't,
  but did + n't (the stem must be a real word).
- Every other non-word, non-space character is its own p token; a run repeats one ID
  ("......." = 7 x p(.)). Punctuation inside quotes has its own ID, separate from the
  same mark outside quotes. Opening and closing quotes have separate IDs.
- Authored scene-header lines are kept in the source but not indexed.
- Nothing is repaired: unmatched quotes and apostrophes that fit no rule are reported
  as anomalies (the apostrophe still gets a token, so every character is accounted for).
IDs are references, not definitions: the parser interprets, the Lexicon never does.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Dict, List, Optional, Tuple

TOKENIZER_VERSION = "lexicon-1"

WORD = re.compile(r"[^\W_]+")  # letters/digits, any script
APOS = "'’"
QUOTE_CHARS = "\"'“”‘’"
# Characters after which a straight ' opens a quote rather than closing one.
OPENERS_BEFORE_QUOTE = set(" \t\n([{—–-\"“")
T_SPLIT_STEMS = {"can", "won"}
SCENE_HEADER = re.compile(r"(day \d+|scene \d+(\.\d+)? — .*|scene meta:|"
                          r"(location|time|participants|focus|continuity): .*)$")
_CLOSE_EXPECTS = {"\"|close": "\"|open", "”": "“", "'|close": "'|open", "’|close": "‘"}


class LexiconError(ValueError):
    pass


class Vocab:
    """Shared w/p counter. Existing entries never change; new symbols get the next number."""

    def __init__(self, data: Optional[dict] = None):
        data = data or {"tokenizer_version": TOKENIZER_VERSION, "next": 1, "entries": []}
        if data.get("tokenizer_version") != TOKENIZER_VERSION:
            raise LexiconError(f"vocab was built by {data.get('tokenizer_version')!r}, "
                               f"this is {TOKENIZER_VERSION!r}; IDs are not comparable")
        self.next: int = data["next"]
        self.entries: List[dict] = data["entries"]
        self.by_key: Dict[Tuple[str, str], dict] = {(e["kind"], e["key"]): e for e in self.entries}
        if len(self.by_key) != len(self.entries):
            raise LexiconError("vocab has duplicate (kind, key) entries")

    def id_for(self, kind: str, key: str, where: dict) -> str:
        entry = self.by_key.get((kind, key))
        if entry is None:
            entry = {"id": f"{kind}{self.next}", "kind": kind, "key": key, "first_seen": where}
            self.next += 1
            self.entries.append(entry)
            self.by_key[(kind, key)] = entry
        return entry["id"]

    def dump(self) -> dict:
        return {"tokenizer_version": TOKENIZER_VERSION, "next": self.next, "entries": self.entries}


def tokenize(text: str, vocab: Vocab, source: str = "<text>") -> Tuple[List[dict], List[dict], List[dict]]:
    """Return (tokens, unindexed, anomalies). Every character lands in exactly one of
    tokens / unindexed / whitespace, so the source is reconstructable byte for byte."""
    if unicodedata.normalize("NFC", text) != text:
        raise LexiconError(f"{source}: source is not NFC; refusing to guess a normalization")
    tokens: List[dict] = []
    unindexed: List[dict] = []
    anomalies: List[dict] = []
    quote_stack: List[str] = []
    line, line_start = 1, 0
    i, n = 0, len(text)

    def where(pos: int) -> dict:
        return {"source": source, "line": line, "col": pos - line_start + 1}

    def emit(kind: str, key: str, start: int, end: int, role: Optional[str] = None) -> None:
        if kind == "p" and quote_stack and role is None and key[0] not in QUOTE_CHARS:
            key += "|in-quote"
        tid = vocab.id_for(kind, key, where(start))
        tokens.append({"id": tid, "start": start, "end": end, "line": line, "text": text[start:end],
                       "in_quote": bool(quote_stack), **({"role": role} if role else {})})

    def close_quote(key: str, start: int) -> None:
        if quote_stack and quote_stack[-1] == _CLOSE_EXPECTS[key]:
            quote_stack.pop()
        else:
            anomalies.append({"type": "unmatched_close", "text": key.split("|")[0], **where(start)})
        emit("p", key, start, start + 1)

    def single_open(c: str) -> bool:
        return bool(quote_stack) and quote_stack[-1] == ("'|open" if c == "'" else "‘")

    def close_key(c: str) -> str:
        return "'|close" if c == "'" else "’|close"

    while i < n:
        c = text[i]
        if c == "\n":
            if i + 1 == n or text[i + 1] == "\n":  # paragraph end: report, never repair, open quotes
                for q in quote_stack:
                    anomalies.append({"type": "unclosed_at_paragraph_end", "text": q, **where(i)})
                quote_stack.clear()
            line += 1
            line_start = i + 1
            i += 1
            continue
        if c.isspace():
            i += 1
            continue
        if i == line_start:
            eol = text.find("\n", i)
            h = SCENE_HEADER.match(text, i, n if eol < 0 else eol)
            if h:
                unindexed.append({"text": h.group(), "start": i, "end": h.end(), "line": line,
                                  "reason": "scene_header"})
                i = h.end()
                continue

        m = WORD.match(text, i)
        if m:
            w_end = m.end()
            if w_end < n and text[w_end] in APOS:
                s = WORD.match(text, w_end + 1)
                if s:  # word + apostrophe + letters: Mika's, they're, didn't
                    cut = w_end
                    if (text[w_end + 1:s.end()] == "t" and text[w_end - 1] == "n" and w_end - 1 > i
                            and text[i:w_end].lower() not in T_SPLIT_STEMS):
                        cut = w_end - 1  # did + n't, not didn + 't
                    emit("w", text[i:cut], i, cut)
                    emit("p", text[cut:s.end()], cut, s.end(), "apostrophe_suffix")
                    i = s.end()
                    continue
            emit("w", text[i:w_end], i, w_end)
            i = w_end
            continue

        if c in APOS:
            prev = text[i - 1] if i else "\n"
            suffix = WORD.match(text, i + 1)
            if WORD.match(prev):
                # word + bare apostrophe: closes an open single quote, else possessive (Keepers')
                if single_open(c):
                    close_quote(close_key(c), i)
                else:
                    emit("p", c, i, i + 1, "apostrophe_suffix")
                i += 1
            elif prev in "*_" and suffix:
                # possessive after emphasis markup: *Void Dancer*'s
                emit("p", text[i:suffix.end()], i, suffix.end(), "apostrophe_suffix")
                i = suffix.end()
            elif single_open(c) and prev not in OPENERS_BEFORE_QUOTE:
                close_quote(close_key(c), i)  # closes after punctuation: 'symbiote.'
                i += 1
            elif c == "'" and prev in OPENERS_BEFORE_QUOTE:
                quote_stack.append("'|open")
                emit("p", "'|open", i, i + 1)
                i += 1
            else:
                anomalies.append({"type": "unresolved_apostrophe", "text": c, **where(i)})
                emit("p", c + "|unresolved", i, i + 1, "unresolved")
                i += 1
            continue

        if c == '"':
            if single_open_double(quote_stack):
                close_quote("\"|close", i)
            else:  # pairing decides direction: a dash can precede either side
                quote_stack.append("\"|open")
                emit("p", "\"|open", i, i + 1)
            i += 1
            continue
        if c in "“‘":
            quote_stack.append(c)
            emit("p", c, i, i + 1)
            i += 1
            continue
        if c == "”":
            close_quote("”", i)
            i += 1
            continue

        emit("p", c, i, i + 1)  # every other mark is its own token
        i += 1

    for q in quote_stack:
        anomalies.append({"type": "unclosed_at_end", "text": q, "source": source, "line": line})
    return tokens, unindexed, anomalies


def single_open_double(stack: List[str]) -> bool:
    return bool(stack) and stack[-1] == "\"|open"


def reconstruct(text: str, tokens: List[dict], unindexed: List[dict]) -> str:
    """Rebuild the source from token spans, unindexed spans and the whitespace between them."""
    spans = sorted([(t["start"], t["end"]) for t in tokens] + [(u["start"], u["end"]) for u in unindexed])
    out, pos = [], 0
    for s, e in spans:
        gap = text[pos:s]
        if gap.strip():
            raise LexiconError(f"unaccounted text at {pos}: {gap!r}")
        out += [gap, text[s:e]]
        pos = e
    if text[pos:].strip():
        raise LexiconError(f"unaccounted text at {pos}: {text[pos:]!r}")
    out.append(text[pos:])
    return "".join(out)
