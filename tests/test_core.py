import unittest

from handout_anchor_map.core import InputError, Row, map_pages, parse_pages


A = (
    "At the riverside café, sketch how the shadows move across the wooden deck "
    "between breakfast and noon. Mark north on your map and label each table."
)
B = (
    "Measure the time taken for a pendulum to swing ten times. Repeat with "
    "a shorter string and record observations before calculating the period."
)
C = (
    "请阅读下面的古诗，找出描写季节变化的词语。"
    "结合上节课学习的内容，用自己的话描述诗中描绘的景象，并说明作者的心情。"
)


class PageListTests(unittest.TestCase):
    def test_order_repeats_and_bom(self):
        self.assertEqual(parse_pages("\ufeff3, 1 - 2\r\n\n3\n", 3), [3, 1, 2, 3])

    def test_pasted_punctuation(self):
        self.assertEqual(parse_pages("3，1–2、3", 3), [3, 1, 2, 3])

    def test_bad_fields_and_bounds(self):
        for bad in ("", "\n", "1,,2", "1,", "-1", "0", "2-1", "1-4", "2+1",
                    "１", "1 2", "1-99999999", "9" * 5000, " " * 65536 + "1"):
            with self.subTest(bad=bad[:12]), self.assertRaises(InputError):
                parse_pages(bad, 3)

    def test_expansion_limit_counts_repeats(self):
        spec = ",".join(["1-1000"] * 10)
        self.assertEqual(len(parse_pages(spec, 1000)), 10000)
        with self.assertRaises(InputError):
            parse_pages(spec + ",1", 1000)


class MappingTests(unittest.TestCase):
    def test_positions_ignore_inserts_and_keep_repeats(self):
        rows = map_pages([A, B], [A, C, B], [2, 1, 2])
        self.assertEqual(rows, [
            Row(2, 3, "moved", "unique_text"),
            Row(1, 1, "unchanged", "unique_text"),
            Row(2, 3, "moved", "unique_text"),
        ])

    def test_canonical_equivalence_and_whitespace(self):
        alt = A.replace("é", "e\u0301").replace(" ", " \t\n")
        self.assertEqual(map_pages([alt, C], [C, A], [1, 2])[1].new_page, 1)
        self.assertEqual(map_pages([alt], [A], [1])[0].new_page, 1)

    def test_footers_need_page_position_and_corroboration(self):
        for style in ["Page {}", "Page {} of 2", "第 {} 页"]:
            old = [A + "\n" + style.format(1), B + "\n" + style.format(2)]
            self.assertEqual(map_pages(old, [B, A], [1])[0].new_page, 2)
            self.assertIsNone(map_pages(old[:1], [A], [1])[0].new_page)
            self.assertIsNone(map_pages(old[::-1], [A], [2])[0].new_page)

    def test_important_differences_survive(self):
        for suffix, replacement in [("\n1", "\n2"), (" x²", " x2"), (" X", " x"),
                                    ("!", "."), (" 7+8", " 7-8"), (" 12", " 13")]:
            with self.subTest(suffix=suffix):
                row = map_pages([A + suffix], [A + replacement], [1])[0]
                self.assertEqual(row, Row(1, None, "review", "text_changed", (1,)))

    def test_duplicates_in_both_editions(self):
        self.assertEqual(map_pages([A, B, A], [A], [1])[0].reason, "duplicate_old")
        row = map_pages([A], [B] + [A] * 10, [1])[0]
        self.assertEqual(row, Row(1, None, "review", "duplicate_new", (2, 3, 4, 5, 6)))

    def test_near_rivals_even_outside_selection(self):
        for other in [A.replace("north", "south"), A + " Answer here."]:
            for old, new in [([A, other], [A]), ([A], [A, other])]:
                row = map_pages(old, new, [1])[0]
                self.assertEqual(row.reason, "similar_pages")
                self.assertIsNone(row.new_page)

    def test_number_templates_with_low_character_overlap(self):
        base = " ".join(f"x={i * 1879}" for i in range(30))
        alt = " ".join(f"x={i * 5387}" for i in range(30))
        row = map_pages([base], [alt, base], [1])[0]
        self.assertEqual(row, Row(1, None, "review", "similar_pages", (2, 1)))

    def test_split_and_merge_offer_hints_only(self):
        split = map_pages([A + " " + B], [A, C, B], [1])[0]
        self.assertEqual(set(split.candidates), {1, 3})
        self.assertIsNone(split.new_page)
        merged = map_pages([A, B], [A + " " + B], [1, 2])
        for row in merged:
            self.assertEqual(row.candidates, (1,))
            self.assertIsNone(row.new_page)

    def test_insufficient_evidence(self):
        rows = map_pages([" \n", "Title", "abc" * 100, C], ["Title", B], [1, 2, 3, 4])
        self.assertEqual([r.reason for r in rows], ["no_text", "short_text", "short_text", "no_match"])
        self.assertTrue(all(r.new_page is None for r in rows))


if __name__ == "__main__":
    unittest.main()
