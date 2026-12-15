"""Canon locks v1: lock-file validation and the owner command (owner decisions 2026-12-14)."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from tier1.engainos.authority import canon_locks
from tier1.engainos.authority.canon_locks import CanonLockError
from tier1.engainos.tools import canon_lock_cli as cli

CHAPTER = ("book 6\nchapter 030-x\n\nThe Confidence\nThey had won twice.\n\n"
           "## The Approach\nNight fell.\n\n## The Return\nThey came home.\n")


def _entry(**kw):
    e = {"chapter_key": "the_ragnarok/army", "scene_text_sha256": "a" * 64, "scene_ordinal_hint": 1,
         "ap_ruleset": "none", "note": ""}
    e.update(kw)
    return e


class LockFile(unittest.TestCase):
    def test_repo_file_is_valid_and_empty(self):
        self.assertEqual(canon_locks.load(), [])

    def test_invalid_entries_rejected(self):
        bad = [
            "not a list",
            [_entry(extra=1)],
            [_entry(chapter_key="030_army")],
            [_entry(scene_text_sha256="A" * 64)],
            [_entry(scene_ordinal_hint=0)],
            [_entry(scene_ordinal_hint=True)],
            [_entry(ap_ruleset="")],
            [_entry(), _entry()],
        ]
        for value in bad:
            with self.subTest(value=value), self.assertRaises(CanonLockError):
                canon_locks.validate(value)

    def test_missing_unreadable_or_duplicate_field_file_is_not_empty(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "locks.json"
            with self.assertRaises(CanonLockError):
                canon_locks.load(p)
            p.write_text("[", encoding="utf-8")
            with self.assertRaises(CanonLockError):
                canon_locks.load(p)
            p.write_text('[{"chapter_key": "a/b", "chapter_key": "a/b"}]', encoding="utf-8")
            with self.assertRaises(CanonLockError):
                canon_locks.load(p)
            p.write_text("NaN", encoding="utf-8")
            with self.assertRaises(CanonLockError):
                canon_locks.load(p)


class OwnerCommand(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.root = base / "ms"
        self.chapter = self.root / "book_06_the_ragnarok" / "030_army.md"
        self.chapter.parent.mkdir(parents=True)
        self.chapter.write_text(CHAPTER, encoding="utf-8")
        self.locks = base / "CANON_LOCKS_V1.json"
        self.locks.write_text("[]\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def status(self):
        return [r["status"] for r in cli.check(self.root, self.locks)]

    def test_scene_hash_is_exact_bytes_of_its_lines(self):
        scenes = cli.chapter_scenes(self.chapter)
        self.assertEqual([(s["first_line"], s["last_line"]) for s in scenes], [(1, 6), (7, 9), (10, 11)])
        expected = hashlib.sha256("## The Approach\nNight fell.\n\n".encode()).hexdigest()
        self.assertEqual(scenes[1]["sha256"], expected)

    def test_crlf_bytes_are_hashed_as_they_are(self):
        self.chapter.write_bytes(CHAPTER.replace("\n", "\r\n").encode())
        scenes = cli.chapter_scenes(self.chapter)
        self.assertEqual(scenes[1]["sha256"],
                         hashlib.sha256("## The Approach\r\nNight fell.\r\n\r\n".encode()).hexdigest())

    def test_add_then_check_match(self):
        out = cli.add(self.root, self.locks, 2, key="the_ragnarok/army", note="test fixture")
        self.assertEqual(out["result"], "added")
        entry = json.loads(self.locks.read_text())[0]
        self.assertEqual(entry["ap_ruleset"], "none")
        self.assertEqual(self.status(), ["MATCH"])
        self.assertEqual(cli.add(self.root, self.locks, 2, key="the_ragnarok/army")["result"], "already_locked")

    def test_two_scenes_of_one_chapter_can_both_be_locked(self):
        cli.add(self.root, self.locks, 2, key="the_ragnarok/army")
        cli.add(self.root, self.locks, 3, key="the_ragnarok/army")
        self.assertEqual(self.status(), ["MATCH", "MATCH"])

    def test_renumbering_keeps_the_lock(self):
        cli.add(self.root, self.locks, 2, path="book_06_the_ragnarok/030_army.md")
        moved = self.root / "book_09_the_ragnarok" / "077_army.md"
        moved.parent.mkdir()
        self.chapter.rename(moved)
        self.assertEqual(self.status(), ["MATCH"])

    def test_inserted_scene_is_a_move_not_an_edit(self):
        cli.add(self.root, self.locks, 2, key="the_ragnarok/army")
        self.chapter.write_text(CHAPTER.replace("## The Approach", "## Before\nEarlier.\n\n## The Approach"),
                                encoding="utf-8")
        self.assertEqual(self.status(), ["MOVE_DETECTED"])
        self.assertEqual(json.loads(self.locks.read_text())[0]["scene_ordinal_hint"], 2)  # never rewritten

    def test_changed_text_is_reported_and_add_refuses(self):
        cli.add(self.root, self.locks, 2, key="the_ragnarok/army")
        self.chapter.write_text(CHAPTER.replace("Night fell.", "Night fell hard."), encoding="utf-8")
        self.assertEqual(self.status(), ["TEXT_CHANGED"])
        self.assertEqual(cli.main(["--locks", str(self.locks), "check", "--manuscript-root", str(self.root)]), 1)
        with self.assertRaises(CanonLockError):
            cli.add(self.root, self.locks, 2, key="the_ragnarok/army")

    def test_new_scene_at_a_moved_locks_old_ordinal_can_be_locked(self):
        cli.add(self.root, self.locks, 2, key="the_ragnarok/army")  # "The Approach"
        self.chapter.write_text(CHAPTER.replace("## The Approach", "## Before\nEarlier.\n\n## The Approach"),
                                encoding="utf-8")
        self.assertEqual(cli.add(self.root, self.locks, 2, key="the_ragnarok/army")["result"], "added")  # "Before"
        hints = sorted(e["scene_ordinal_hint"] for e in json.loads(self.locks.read_text()))
        self.assertEqual(hints, [2, 2])  # two locks may share a stale hint; identity is the hash
        self.assertEqual(self.status(), ["MATCH", "MOVE_DETECTED"])

    def test_amend_target_already_locked_is_refused(self):
        a = cli.add(self.root, self.locks, 2, key="the_ragnarok/army")["entry"]["scene_text_sha256"]
        cli.add(self.root, self.locks, 3, key="the_ragnarok/army")
        with self.assertRaises(CanonLockError):  # scene 3's text is already its own lock
            cli.amend(self.root, self.locks, 3, a, key="the_ragnarok/army")

    def test_amend_replaces_the_hash(self):
        old = cli.add(self.root, self.locks, 2, key="the_ragnarok/army")["entry"]["scene_text_sha256"]
        self.chapter.write_text(CHAPTER.replace("Night fell.", "Night fell hard."), encoding="utf-8")
        cli.amend(self.root, self.locks, 2, old, key="the_ragnarok/army")
        self.assertEqual(self.status(), ["MATCH"])
        with self.assertRaises(CanonLockError):
            cli.amend(self.root, self.locks, 2, old, key="the_ragnarok/army")

    def test_missing_chapter_or_scene(self):
        cli.add(self.root, self.locks, 3, key="the_ragnarok/army")
        self.chapter.write_text(CHAPTER.split("## The Return")[0], encoding="utf-8")
        self.assertEqual(self.status(), ["MISSING"])
        self.chapter.unlink()
        self.assertEqual(self.status(), ["MISSING"])

    def test_identical_scenes_refused_and_ambiguous(self):
        cli.add(self.root, self.locks, 2, key="the_ragnarok/army")
        self.chapter.write_text(CHAPTER + "## The Approach\nNight fell.\n\n", encoding="utf-8")
        self.assertEqual(self.status(), ["AMBIGUOUS_LOCK_MATCH"])
        cli.unlock(self.locks, "the_ragnarok/army", json.loads(self.locks.read_text())[0]["scene_text_sha256"])
        with self.assertRaises(CanonLockError):
            cli.add(self.root, self.locks, 2, key="the_ragnarok/army")

    def test_unlock_removes_exactly_one(self):
        a = cli.add(self.root, self.locks, 2, key="the_ragnarok/army")["entry"]
        cli.add(self.root, self.locks, 3, key="the_ragnarok/army")
        cli.unlock(self.locks, a["chapter_key"], a["scene_text_sha256"])
        self.assertEqual(len(json.loads(self.locks.read_text())), 1)
        with self.assertRaises(CanonLockError):
            cli.unlock(self.locks, a["chapter_key"], a["scene_text_sha256"])

    def test_path_outside_root_and_bad_ordinal_refused(self):
        with self.assertRaises(CanonLockError):
            cli.add(self.root, self.locks, 1, path="../CANON_LOCKS_V1.json")
        with self.assertRaises(CanonLockError):
            cli.add(self.root, self.locks, 9, key="the_ragnarok/army")
        self.assertEqual(json.loads(self.locks.read_text()), [])

    def test_invalid_lock_file_stops_every_command(self):
        self.locks.write_text("{}", encoding="utf-8")
        self.assertEqual(cli.main(["--locks", str(self.locks), "check", "--manuscript-root", str(self.root)]), 2)
        with self.assertRaises(CanonLockError):
            cli.add(self.root, self.locks, 2, key="the_ragnarok/army")


if __name__ == "__main__":
    unittest.main()
