"""Lexicon rules (owner decisions 2026-11-10 / 11-20 / 12-14) and ledger behaviour."""

import json
import tempfile
import unittest
from pathlib import Path

from tier3.lexicon.manuscript import build, chapter_key, discover_chapters, load_counts, lowercase_share
from tier3.lexicon.tokenizer import LexiconError, Vocab, reconstruct, tokenize


def keys(text):
    v = Vocab()
    toks, unidx, anom = tokenize(text, v)
    assert reconstruct(text, toks, unidx) == text
    by_id = {e["id"]: e["key"] for e in v.entries}
    return [t["id"] for t in toks], [by_id[t["id"]] for t in toks], anom


class TokenizerRules(unittest.TestCase):
    def test_shared_counter_and_suffix_reuse(self):
        ids, _, _ = keys("the thief's own bundle's of knife's")
        self.assertEqual(ids, ["w1", "w2", "p3", "w4", "w5", "p3", "w6", "w7", "p3"])

    def test_contractions(self):
        self.assertEqual(keys("they're didn't Mika's Mika’s")[1], ["they", "'re", "did", "n't", "Mika", "'s", "Mika", "’s"])
        self.assertEqual(keys("can't won't Can't didn't")[1], ["can", "'t", "won", "'t", "Can", "'t", "did", "n't"])

    def test_scene_headers_unindexed(self):
        self.assertEqual(keys("day 2\n\nscene 003.2 — x\n\nscene meta:\nlocation: a / b\nThe day 2 ends.")[1],
                         ["The", "day", "2", "ends", "."])

    def test_in_quote_ids_and_quote_direction(self):
        self.assertEqual(keys('"Which means—" x "ones—" y, "—they\'re"')[1],
                         ['"|open', "Which", "means", "—|in-quote", '"|close', "x", '"|open', "ones", "—|in-quote",
                          '"|close', "y", ",", '"|open', "—|in-quote", "they", "'re", '"|close'])
        self.assertEqual(keys('"Where is Jack?" Where is Jack?? Hi!!!')[1],
                         ['"|open', "Where", "is", "Jack", "?|in-quote", '"|close', "Where", "is", "Jack", "?", "?",
                          "Hi", "!", "!", "!"])

    def test_runs_share_one_id(self):
        ids, k, _ = keys("Wait... what.. happened.......")
        self.assertEqual(k, ["Wait", ".", ".", ".", "what", ".", ".", "happened"] + ["."] * 7)
        self.assertEqual(len({i for i, x in zip(ids, k) if x == "."}), 1)

    def test_case_sensitive_and_markup(self):
        self.assertEqual(keys("The the Mika Mikas Keepers' 'young' **bold**")[1],
                         ["The", "the", "Mika", "Mikas", "Keepers", "'", "'|open", "young", "'|close",
                          "*", "*", "bold", "*", "*"])

    def test_owner_worked_examples(self):
        v = Vocab()
        a, _, _ = tokenize('and "this-is not?" too dificult-to understand. is-it?', v)
        b, _, _ = tokenize('because "understand-and not?" understanding is a dificult-problem. yes?', v)
        self.assertEqual(" ".join(t["id"] for t in a), "w1 p2 w3 p4 w5 w6 p7 p8 w9 w10 p11 w12 w13 p14 w5 p11 w15 p16")
        self.assertEqual(" ".join(t["id"] for t in b), "w17 p2 w13 p4 w1 w6 p7 p8 w18 w5 w19 w10 p11 w20 p14 w21 p16")

    # Whole-manuscript cases found 2026-12-14 (the prototype stopped on 76 of 103 chapters).
    def test_every_other_mark_is_its_own_token(self):
        self.assertEqual(keys("~~~X~~~ 50% a/b … →")[1], ["~", "~", "~", "X", "~", "~", "~", "50", "%", "a", "/", "b", "…", "→"])

    def test_single_quote_closing_after_punctuation(self):
        _, k, anom = keys("I prefer 'symbiote.' And ‘unfinished.’ done")
        self.assertEqual(k, ["I", "prefer", "'|open", "symbiote", ".|in-quote", "'|close", "And", "‘", "unfinished",
                             ".|in-quote", "’|close", "done"])
        self.assertEqual(anom, [])

    def test_single_quote_opened_right_after_double_quote(self):
        _, k, anom = keys('"\'These dead?\'" x')
        self.assertEqual(k, ['"|open', "'|open", "These", "dead", "?|in-quote", "'|close", '"|close', "x"])
        self.assertEqual(anom, [])

    def test_possessive_after_emphasis(self):
        self.assertEqual(keys("The *Void Dancer*'s hull")[1], ["The", "*", "Void", "Dancer", "*", "'s", "hull"])

    def test_unresolved_apostrophe_is_reported_not_guessed(self):
        _, k, anom = keys("x ’em y")
        self.assertIn("’|unresolved", k)
        self.assertEqual([a["type"] for a in anom], ["unresolved_apostrophe"])

    def test_vocab_refuses_other_tokenizer_version(self):
        with self.assertRaises(LexiconError):
            Vocab({"tokenizer_version": "lex1-test-0", "next": 1, "entries": []})


def _write(root, rel, text):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


class Ledger(unittest.TestCase):
    def test_chapter_key_ignores_numbers(self):
        self.assertEqual(chapter_key("book_06_the_ragnarok/030_ummade_army.md"), "the_ragnarok/ummade_army")
        self.assertEqual(chapter_key("book_02_the_ragnarok/079_ummade_army.md"), "the_ragnarok/ummade_army")

    def test_discovery_order_exclusions_and_key_collision(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            _write(root, "book_02_b/010_y.md", "y")
            _write(root, "book_01_a/002_x.md", "x")
            _write(root, "book_01_a/001_w.md", "w")
            _write(root, "book_01_a/notes.md", "n")
            _write(root, "book_01_a/sub/003_z.md", "z")
            self.assertEqual([k for _, k in discover_chapters(root, ["book_01_a/002_x.md"])], ["a/w", "b/y"])
            _write(root, "book_03_a/004_w.md", "dup")
            with self.assertRaises(LexiconError):
                discover_chapters(root)

    def test_append_only_ids_survive_renumbering_and_insertion(self):
        with tempfile.TemporaryDirectory() as d:
            root, out = Path(d) / "ms", Path(d) / "ledger"
            _write(root, "book_01_a/001_first.md", "Geralt can't sleep.")
            _write(root, "book_01_a/002_second.md", "Mika laughs.")
            seed = build(root, out)
            v1 = {e["key"]: e["id"] for e in json.loads((out / "vocab.json").read_text())["entries"]}
            # renumber, and insert a new chapter before both
            (root / "book_01_a/001_first.md").rename(root / "book_01_a/005_first.md")
            (root / "book_01_a/002_second.md").rename(root / "book_01_a/006_second.md")
            _write(root, "book_01_a/001_new.md", "Oreck can't sleep either.")
            again = build(root, out)
            v2 = {e["key"]: e["id"] for e in json.loads((out / "vocab.json").read_text())["entries"]}
            self.assertEqual({k: v2[k] for k in v1}, v1)  # no existing ID moved
            self.assertEqual(again["mode"], "append")
            self.assertEqual(again["new_vocab_entries"], 2)  # Oreck, either
            self.assertNotEqual(again["token_stream_sha256"], seed["token_stream_sha256"])
            self.assertEqual(again["history"][0]["token_stream_sha256"], seed["token_stream_sha256"])
            self.assertTrue((out / "chapters/a/first/occurrences.tsv").is_file())

    def test_failed_chapter_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            root, out = Path(d) / "ms", Path(d) / "ledger"
            _write(root, "book_01_a/001_ok.md", "fine")
            _write(root, "book_01_a/002_bad.md", "café")  # not NFC
            with self.assertRaises(LexiconError):
                build(root, out)
            self.assertFalse(out.exists())

    def test_lowercase_share_from_manuscript_counts(self):
        with tempfile.TemporaryDirectory() as d:
            root, out = Path(d) / "ms", Path(d) / "ledger"
            _write(root, "book_01_a/001_x.md", "Can't. I can't. We can't. Geralt can't. Feel it.")
            build(root, out)
            counts = load_counts(out)
            self.assertEqual(lowercase_share("Can", counts), 0.75)
            self.assertEqual(lowercase_share("Geralt", counts), 0.0)
            self.assertIsNone(lowercase_share("can", counts))


if __name__ == "__main__":
    unittest.main()
