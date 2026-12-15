"""Owner command for canon locks (CANON_LOCKS_V1.json). Agents must not run add/amend/unlock.

  scenes  --manuscript-root R (--chapter-key K | --chapter-path P)      list scene ordinals + hashes
  add     --manuscript-root R (--chapter-key K | --chapter-path P) --scene-ordinal N [--note T]
  amend   --manuscript-root R (--chapter-key K | --chapter-path P) --scene-ordinal N --old-hash H [--note T]
  unlock  --chapter-key K --hash H
  check   --manuscript-root R                                           read-only; exit 1 on a problem

Scenes come from chapterroom Pass B (the splitter Gen2 reads). A scene's hash is sha256 of the exact
UTF-8 bytes of its lines boundary_start_line..boundary_end_line, heading and line endings included,
nothing normalised. add/amend/unlock only rewrite the lock file; review it with git diff and commit.

Run from repo root:  PYTHONPATH=. python3 -m tier1.engainos.tools.canon_lock_cli <command> ...
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
from typing import List, Optional, Tuple

from tier1.engainos.authority import canon_locks
from tier1.engainos.authority.canon_locks import CanonLockError
from tier3.lexicon.manuscript import chapter_key as lexicon_chapter_key
from tier3.lexicon.manuscript import discover_chapters
from tier3.lexicon.tokenizer import LexiconError
from tier3.mettaext.chapterroom.passB_scene_boundary_provider import choose_boundaries

AP_RULESET = "none"  # no gameplay AP rules exist yet (owner decision 2026-12-14)
OK_STATUSES = {"MATCH", "MOVE_DETECTED"}


def resolve_chapter(root: Path, key: Optional[str] = None, path: Optional[str] = None) -> Tuple[str, str]:
    """Return (path relative to root, Lexicon chapter key)."""
    if (key is None) == (path is None):
        raise CanonLockError("give exactly one of --chapter-key or --chapter-path")
    try:
        return _resolve(root, key, path)
    except LexiconError as exc:
        raise CanonLockError(str(exc)) from exc


def _resolve(root: Path, key: Optional[str], path: Optional[str]) -> Tuple[str, str]:
    if path is not None:
        full = (root / path).resolve()
        if root.resolve() not in full.parents or not full.is_file():
            raise CanonLockError(f"chapter path is not a file inside the manuscript root: {path}")
        rel = full.relative_to(root.resolve()).as_posix()
        return rel, lexicon_chapter_key(rel)
    matches = [rel for rel, k in discover_chapters(root) if k == key]
    if len(matches) != 1:
        raise CanonLockError(f"chapter key {key!r} matches {len(matches)} chapters")
    return matches[0], key


def chapter_scenes(chapter_file: Path) -> List[dict]:
    """Chapterroom Pass B scenes with their exact-text hashes."""
    text = chapter_file.read_bytes().decode("utf-8")
    # Pass A reads with universal newlines; Pass B numbers lines of that text.
    translated = text.replace("\r\n", "\n").replace("\r", "\n")
    raw_lines = text.splitlines(keepends=True)
    if len(raw_lines) != len(translated.splitlines()):
        raise CanonLockError(f"{chapter_file}: line numbering differs between raw and Pass A text")
    proposal = choose_boundaries({"chapter_id": "chapter.canon_lock", "raw_text": translated}, 900)
    scenes = []
    for s in proposal["scenes"]:
        first, last = s["boundary_start_line"], s["boundary_end_line"]
        body = "".join(raw_lines[first - 1:last])
        heading = next((ln.strip() for ln in raw_lines[first - 1:last] if ln.strip()), "")
        scenes.append({"ordinal": s["scene_index"], "first_line": first, "last_line": last,
                       "boundary_method": s["boundary_method"], "heading": heading[:80],
                       "sha256": hashlib.sha256(body.encode("utf-8")).hexdigest()})
    return scenes


def _scene_at(scenes: List[dict], ordinal: int) -> dict:
    match = [s for s in scenes if s["ordinal"] == ordinal]
    if not match:
        raise CanonLockError(f"no scene {ordinal}; the chapter has {len(scenes)} scenes")
    scene = match[0]
    if sum(s["sha256"] == scene["sha256"] for s in scenes) > 1:
        raise CanonLockError(f"scene {ordinal} has the same text as another scene in this chapter; refusing to guess")
    return scene


def _write(locks_path: Path, entries: List[dict]) -> None:
    data = canon_locks.dumps(entries)
    tmp = locks_path.with_suffix(".json.tmp")
    tmp.write_text(data, encoding="utf-8")
    os.replace(tmp, locks_path)


def add(root: Path, locks_path: Path, ordinal: int, key=None, path=None, note: str = "") -> dict:
    entries = canon_locks.load(locks_path)
    rel, ckey = resolve_chapter(root, key, path)
    scenes = chapter_scenes(root / rel)
    scene = _scene_at(scenes, ordinal)
    if (ckey, scene["sha256"]) in canon_locks.identities(entries):
        return {"result": "already_locked", "chapter_key": ckey, "scene": scene}
    # The ordinal is only a hint: a lock whose text moved elsewhere does not occupy it. Refuse only
    # when the lock recorded at this ordinal has lost its text (the scene was edited): that is amend.
    present = {s["sha256"] for s in scenes}
    clash = [e for e in entries if e["chapter_key"] == ckey and e["scene_ordinal_hint"] == ordinal
             and e["scene_text_sha256"] not in present]
    if clash:
        raise CanonLockError(f"scene {ordinal} of {ckey} is already locked with different text "
                             f"({clash[0]['scene_text_sha256'][:12]}…); use amend")
    entry = {"chapter_key": ckey, "scene_text_sha256": scene["sha256"], "scene_ordinal_hint": ordinal,
             "ap_ruleset": AP_RULESET, "note": note}
    _write(locks_path, entries + [entry])
    return {"result": "added", "entry": entry, "source": rel, "scene": scene}


def amend(root: Path, locks_path: Path, ordinal: int, old_hash: str, key=None, path=None,
          note: Optional[str] = None) -> dict:
    entries = canon_locks.load(locks_path)
    rel, ckey = resolve_chapter(root, key, path)
    old = [e for e in entries if (e["chapter_key"], e["scene_text_sha256"]) == (ckey, old_hash)]
    if len(old) != 1:
        raise CanonLockError(f"no lock {ckey} {old_hash}")
    scene = _scene_at(chapter_scenes(root / rel), ordinal)
    if scene["sha256"] == old_hash:
        raise CanonLockError("scene text is unchanged; nothing to amend")
    if (ckey, scene["sha256"]) in canon_locks.identities(entries):
        raise CanonLockError("the new text is already locked")
    new = dict(old[0], scene_text_sha256=scene["sha256"], scene_ordinal_hint=ordinal,
               ap_ruleset=AP_RULESET, note=old[0]["note"] if note is None else note)
    _write(locks_path, [e for e in entries if e is not old[0]] + [new])
    return {"result": "amended", "old": old[0], "entry": new, "source": rel, "scene": scene}


def unlock(locks_path: Path, key: str, sha: str) -> dict:
    entries = canon_locks.load(locks_path)
    keep = [e for e in entries if (e["chapter_key"], e["scene_text_sha256"]) != (key, sha)]
    if len(keep) == len(entries):
        raise CanonLockError(f"no lock {key} {sha}")
    _write(locks_path, keep)
    return {"result": "unlocked", "chapter_key": key, "scene_text_sha256": sha}


def check(root: Path, locks_path: Path) -> List[dict]:
    """Status of every lock against the manuscript. Never writes."""
    report = []
    for e in canon_locks.load(locks_path):
        row = {"chapter_key": e["chapter_key"], "scene_text_sha256": e["scene_text_sha256"],
               "scene_ordinal_hint": e["scene_ordinal_hint"]}
        try:
            rel, _ = resolve_chapter(root, key=e["chapter_key"])
        except CanonLockError as exc:
            report.append({**row, "status": "MISSING", "detail": str(exc)})
            continue
        scenes = chapter_scenes(root / rel)
        found = [s for s in scenes if s["sha256"] == e["scene_text_sha256"]]
        if len(found) > 1:
            status, detail = "AMBIGUOUS_LOCK_MATCH", f"text found at scenes {[s['ordinal'] for s in found]}"
        elif found:
            s = found[0]
            status = "MATCH" if s["ordinal"] == e["scene_ordinal_hint"] else "MOVE_DETECTED"
            detail = f"{rel} scene {s['ordinal']} lines {s['first_line']}-{s['last_line']}"
        elif e["scene_ordinal_hint"] <= len(scenes):
            status, detail = "TEXT_CHANGED", f"{rel} scene {e['scene_ordinal_hint']} has different text"
        else:
            status, detail = "MISSING", f"{rel} has {len(scenes)} scenes; locked text not found"
        report.append({**row, "status": status, "detail": detail})
    return report


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Owner command for canon locks.")
    ap.add_argument("--locks", type=Path, default=canon_locks.LOCKS_PATH, help=argparse.SUPPRESS)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def chapter_args(p):
        p.add_argument("--manuscript-root", type=Path, required=True)
        g = p.add_mutually_exclusive_group(required=True)
        g.add_argument("--chapter-key")
        g.add_argument("--chapter-path")

    chapter_args(sub.add_parser("scenes"))
    p = sub.add_parser("add")
    chapter_args(p)
    p.add_argument("--scene-ordinal", type=int, required=True)
    p.add_argument("--note", default="")
    p = sub.add_parser("amend")
    chapter_args(p)
    p.add_argument("--scene-ordinal", type=int, required=True)
    p.add_argument("--old-hash", required=True)
    p.add_argument("--note")
    p = sub.add_parser("unlock")
    p.add_argument("--chapter-key", required=True)
    p.add_argument("--hash", required=True)
    p = sub.add_parser("check")
    p.add_argument("--manuscript-root", type=Path, required=True)
    a = ap.parse_args(argv)

    root = a.manuscript_root.expanduser() if getattr(a, "manuscript_root", None) else None
    try:
        if a.cmd == "scenes":
            rel, key = resolve_chapter(root, a.chapter_key, a.chapter_path)
            out = {"chapter_key": key, "source": rel, "scenes": chapter_scenes(root / rel)}
        elif a.cmd == "add":
            out = add(root, a.locks, a.scene_ordinal, a.chapter_key, a.chapter_path, a.note)
        elif a.cmd == "amend":
            out = amend(root, a.locks, a.scene_ordinal, a.old_hash, a.chapter_key, a.chapter_path, a.note)
        elif a.cmd == "unlock":
            out = unlock(a.locks, a.chapter_key, a.hash)
        else:
            report = check(root, a.locks)
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 0 if all(r["status"] in OK_STATUSES for r in report) else 1
    except CanonLockError as exc:
        print(f"canon_lock_cli: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(out, ensure_ascii=False, indent=2))
    if a.cmd in ("add", "amend", "unlock") and out.get("result") != "already_locked":
        print(f"Lock file changed: {a.locks}\nReview with git diff, then commit.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
