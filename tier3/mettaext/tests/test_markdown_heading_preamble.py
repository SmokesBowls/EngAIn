"""Pass B markdown-heading split must keep prose that precedes the first '##' heading.

Before 2026-12-14 it was dropped: 030_ummade_army lost "The Confidence" (lines 1-74),
102 lost 8,133 words, 058 3,327, 029 1,069.
"""

import unittest

from tier3.mettaext.chapterroom import passB_scene_boundary_provider as passB


class TestMarkdownHeadingPreamble(unittest.TestCase):
    def test_prose_before_first_heading_is_its_own_scene(self):
        lines = ["book 6", "chapter 030-x", "", "~~~CHAPTER X~~~~", "The Confidence", "", "They had won twice.",
                 "", "## The Approach", "Night fell."]
        chunks = passB.split_by_markdown_headings(lines)
        self.assertEqual([(c[0], c[1]) for c in chunks], [(1, 8), (9, 10)])
        self.assertIn("They had won twice.", chunks[0][2])

    def test_title_and_marker_only_preamble_is_not_a_scene(self):
        lines = ["book 1", "chapter 001-x", "=> Briefing:", "# CHAPTER ONE", "", "## Scene", "Text."]
        chunks = passB.split_by_markdown_headings(lines)
        self.assertEqual([(c[0], c[1]) for c in chunks], [(6, 7)])


if __name__ == "__main__":
    unittest.main()
