"""Canon locks v1: read and validate CANON_LOCKS_V1.json.

Owner decisions 2026-12-14 (docs: AP_CANON_LOCKS_DESIGN_revised-2026-12-14):
- The file is a plain list of the current locks. Git history is the audit log.
- Only the owner changes it, with tier1/engainos/tools/canon_lock_cli.py and a reviewed
  commit. The runtime only reads it. Agents never edit it (AGENTS.md).
- A lock is identified by (chapter_key, scene_text_sha256). chapter_key is the Lexicon
  key (titles, no numbers), so renumbering never breaks a lock; the ordinal is a hint.
- "[]" means no locks. A missing or invalid file is not an empty list: callers must refuse.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import FrozenSet, List, Tuple

LOCKS_PATH = Path(__file__).resolve().parent / "CANON_LOCKS_V1.json"
ENTRY_FIELDS = ("chapter_key", "scene_text_sha256", "scene_ordinal_hint", "ap_ruleset", "note")
_SHA = re.compile(r"[0-9a-f]{64}")
_CHAPTER_KEY = re.compile(r"[^/\s]+/[^/\s]+")


class CanonLockError(ValueError):
    pass


def _no_duplicate_keys(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise CanonLockError(f"duplicate field {k!r}")
        out[k] = v
    return out


def _reject_constant(token: str):
    raise CanonLockError(f"invalid JSON constant {token}")


def validate(entries: object) -> List[dict]:
    """Return the entries if the whole list is valid, else raise CanonLockError."""
    if not isinstance(entries, list):
        raise CanonLockError("lock file must be a JSON list")
    seen = set()
    for i, e in enumerate(entries):
        where = f"entry {i}"
        if not isinstance(e, dict) or tuple(sorted(e)) != tuple(sorted(ENTRY_FIELDS)):
            raise CanonLockError(f"{where}: fields must be exactly {list(ENTRY_FIELDS)}")
        if not isinstance(e["chapter_key"], str) or not _CHAPTER_KEY.fullmatch(e["chapter_key"]):
            raise CanonLockError(f"{where}: chapter_key must look like 'book_title/chapter_title'")
        if not isinstance(e["scene_text_sha256"], str) or not _SHA.fullmatch(e["scene_text_sha256"]):
            raise CanonLockError(f"{where}: scene_text_sha256 must be 64 lowercase hex characters")
        hint = e["scene_ordinal_hint"]
        if isinstance(hint, bool) or not isinstance(hint, int) or hint < 1:
            raise CanonLockError(f"{where}: scene_ordinal_hint must be a positive integer")
        if not isinstance(e["ap_ruleset"], str) or not e["ap_ruleset"]:
            raise CanonLockError(f"{where}: ap_ruleset must be a non-empty string ('none' when no rules ran)")
        if not isinstance(e["note"], str):
            raise CanonLockError(f"{where}: note must be a string")
        ident = (e["chapter_key"], e["scene_text_sha256"])
        if ident in seen:
            raise CanonLockError(f"{where}: duplicate lock {ident}")
        seen.add(ident)
    return entries


def load(path: Path = LOCKS_PATH) -> List[dict]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_no_duplicate_keys,
                          parse_constant=_reject_constant)
    except FileNotFoundError as exc:
        raise CanonLockError(f"lock file missing: {path}") from exc
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise CanonLockError(f"lock file unreadable: {path}: {exc}") from exc
    return validate(data)


def identities(entries: List[dict]) -> FrozenSet[Tuple[str, str]]:
    return frozenset((e["chapter_key"], e["scene_text_sha256"]) for e in entries)


def dumps(entries: List[dict]) -> str:
    """Stable serialisation: sorted by chapter key then hash, fixed field order."""
    ordered = sorted(validate(entries), key=lambda e: (e["chapter_key"], e["scene_text_sha256"]))
    return json.dumps([{k: e[k] for k in ENTRY_FIELDS} for e in ordered], ensure_ascii=False, indent=2) + "\n"
