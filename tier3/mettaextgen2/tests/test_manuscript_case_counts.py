"""entity_extractor v0.3: words mostly lowercase across the manuscript are not names."""

import unittest
from types import SimpleNamespace

from tier3.lexicon.manuscript import lexicon_word
from tier3.mettaextgen2.modules.entity_extractor import EntityExtractor

COUNTS = {"Can": 55, "can": 641, "Defeated": 1, "defeated": 16, "Federation": 90,
          "Geralt": 2160, "Applicator": 276, "applicator": 186, "Feel": 24, "feel": 256}


def tok(surface, reason="sentence_initial"):
    return SimpleNamespace(value={"surface": surface, "capitalization_reason": reason})


class CaseCounts(unittest.TestCase):
    def setUp(self):
        self.x = EntityExtractor(COUNTS, "test")

    def surfaces(self, group):
        return [t.value["surface"] for t in self.x._drop_common_words(group)]

    def test_lexicon_word_follows_tokenizer_splits(self):
        self.assertEqual(lexicon_word("Can't"), "Can")
        self.assertEqual(lexicon_word("Didn't"), "Did")
        self.assertEqual(lexicon_word("Geralt"), "Geralt")

    def test_single_common_word_rejected(self):
        self.assertEqual(self.surfaces([tok("Can't")]), [])
        self.assertEqual(self.surfaces([tok("Feel", "proper_candidate")]), [])

    def test_names_and_dual_use_names_kept(self):
        self.assertEqual(self.surfaces([tok("Geralt")]), ["Geralt"])
        self.assertEqual(self.surfaces([tok("Applicator")]), ["Applicator"])  # 40% lowercase: still a name

    def test_leading_positional_common_word_dropped(self):
        self.assertEqual(self.surfaces([tok("Defeated"), tok("Federation", "proper_candidate")]), ["Federation"])

    def test_without_ledger_nothing_changes(self):
        self.assertIsNone(EntityExtractor().manuscript_counts)


if __name__ == "__main__":
    unittest.main()
