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
