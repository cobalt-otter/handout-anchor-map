"""Adversarial examples for the confidence boundary and output paths."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from handout_anchor_map.core import Row, map_pages
from handout_anchor_map.report import write_report


PART_A = (
    "Identify two differences between a mountain glacier and a valley glacier. "
    "Explain how the elevation influences melting during summer."
)
PART_B = (
    "Find the first lighthouse on the chart. Using the scale bar, measure the "
    "distance from the entrance of the harbour to the middle of the shipping lane."
)


class ReviewTests(unittest.TestCase):
    def test_retitled_fragments_compete_with_a_complete_copy(self):
        full = PART_A + " " + PART_B
        split = [full, "Glacier activity\n" + PART_A, "Chart activity\n" + PART_B]
        for old, new in [([full], split), (split, [full])]:
            row, = map_pages(old, new, [1])
            self.assertEqual(row.reason, "similar_pages")
            self.assertIsNone(row.new_page)
            self.assertEqual(row.candidates[0], 1)
        # Removing a title may veto a match, never establish one.
        row, = map_pages([PART_A], split[1:], [1])
        self.assertIsNone(row.new_page)

    def test_shared_first_line_cannot_supply_the_minimum_text(self):
        title = "Regional fieldwork and observation workbook | Landscape and climate\n"
        short = title + "Ice or rock?"
        edition = [short, title + PART_B]
        for old, new in [([short], edition), (edition, [short])]:
            row, = map_pages(old, new, [1])
            self.assertEqual(row, Row(1, None, "review", "short_text", (1,)))
        self.assertEqual(map_pages(edition, edition, [2])[0].new_page, 2)

    def test_exact_page_also_appears_as_fragments(self):
        full = PART_A + " " + PART_B
        for a, b in [([full], [full, PART_A, PART_B]), ([full, PART_B], [full])]:
            self.assertEqual(map_pages(a, b, [1])[0].reason, "similar_pages")

    def test_spacing_variant_is_a_rival_only(self):
        spaced = " ".join(PART_A)
        row = map_pages([PART_A], [spaced, PART_A], [1])[0]
        self.assertEqual(row.reason, "similar_pages")
        self.assertIsNone(map_pages([PART_A], [spaced], [1])[0].new_page)

    def test_failed_write_cleans_up_own_files(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "results"
            with patch("handout_anchor_map.report._html", side_effect=OSError):
                with self.assertRaises(OSError):
                    write_report(output, [Row(1, 2, "moved", "unique_text")])
            self.assertFalse(output.exists())
