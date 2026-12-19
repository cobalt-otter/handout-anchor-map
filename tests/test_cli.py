"""Exercise installed code with real, entirely synthetic PDFs."""

import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from pypdf import PdfWriter
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfgen.canvas import Canvas

from examples.make_demo import BROOK, NEW, OLD, create, write_pdf


class CommandTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name) / "讲义 private class"
        create(self.base)
        self.old = self.base / "old.pdf"
        self.new = self.base / "new.pdf"
        self.out = self.base / "new list"

    def invoke(self, *options, code):
        args = [sys.executable, "-m", "handout_anchor_map", self.old, self.new,
                *options, "--out", self.out]
        before = [p.read_bytes() for p in (self.old, self.new)]
        run = subprocess.run(args, capture_output=True, timeout=30)
        self.assertEqual(run.returncode, code, run)
        self.assertEqual(before, [p.read_bytes() for p in (self.old, self.new)])
        logs = (run.stdout + run.stderr).decode("utf-8")
        self.assertNotIn("Traceback", logs)
        self.assertNotIn("private class", logs)
        self.assertNotIn("Confidential", logs)
        if code == 2:
            self.assertTrue(run.stderr)
            return []
        names = {"mapping.csv", "report.html"}
        if code == 0:
            names.add("pages.txt")
        self.assertEqual({p.name for p in self.out.iterdir()}, names)
        for path in self.out.iterdir():
            content = path.read_text(encoding="utf-8")
            for marker in ("private class", "Confidential", "Orchard transect",
                           "Synthetic teaching example", "<script", "https://", "http://"):
                self.assertNotIn(marker, content)
        with (self.out / "mapping.csv").open(encoding="utf-8", newline="") as data:
            rows = list(csv.DictReader(data))
        self.assertTrue(rows)
        for row in rows:
            self.assertEqual(row["new_page"] == "", row["status"] == "review")
        return rows

    def test_order_and_multiplicity(self):
        rows = self.invoke("--list", self.base / "assigned.txt", code=0)
        self.assertEqual([r["old_page"] for r in rows], ["3", "1", "2", "3"])
        self.assertEqual([r["new_page"] for r in rows], ["1", "4", "2", "1"])
        self.assertEqual([r["status"] for r in rows], ["moved", "moved", "unchanged", "moved"])
        self.assertEqual((self.out / "pages.txt").read_text().strip(), "1,4,2,1")

    def test_insert_inside_range_and_bom(self):
        write_pdf(self.new, [OLD[0], NEW[2], OLD[1], OLD[2]])
        spec = self.base / "pages.txt"
        spec.write_bytes(b"\xef\xbb\xbf1-3\r\n")
        self.invoke("--list", spec, code=0)
        self.assertEqual((self.out / "pages.txt").read_text().strip(), "1,3,4")

    def test_identical_damaged_text_requires_review(self):
        passages = [
            "Measure the height of the oak tree\x00 and compare it with the nearby fence.",
            "List the ingredients for a vegetable soup and explain each cooking step\ufffd.",
        ]
        pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
        for path, pages in [(self.old, passages), (self.new, passages[::-1])]:
            pdf = Canvas(str(path), invariant=1)
            for text in pages:
                pdf.setFont("STSong-Light", 12)
                pdf.drawString(40, 700, text)
                pdf.showPage()
            pdf.save()
        rows = self.invoke("--pages", "1-2", code=1)
        self.assertEqual([r["reason"] for r in rows], ["unreadable_text"] * 2)
        self.assertEqual([r["candidates"] for r in rows], ["2", "1"])

    def test_chinese_text_and_footers(self):
        passages = [
            "从图书馆向东步行，到路口转向北方。记录经过的树木种类和数量，"
            "观察树冠在正午投下的影子，并比较不同方向的叶片受到的阳光。",
            "观察水杯中的冰块，在纸上写出它开始融化的时间。每隔五分钟"
            "测量一次水温，最后将温度画成折线图，并解释曲线的变化。",
        ]
        pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
        for path, pages in [(self.old, passages), (self.new, passages[::-1])]:
            pdf = Canvas(str(path), invariant=1)
            for i, text in enumerate(pages, 1):
                pdf.setFont("STSong-Light", 12)
                pdf.drawString(40, 700, text[:32])
                pdf.drawString(40, 680, text[32:])
                pdf.drawString(40, 50, f"第 {i} 页")
                pdf.showPage()
            pdf.save()
        rows = self.invoke("--pages", "1,2", code=0)
        self.assertEqual([r["new_page"] for r in rows], ["2", "1"])

    def test_duplicate_split_and_edit_withhold_list(self):
        rows = self.invoke("--pages", "2,4-6", code=1)
        self.assertEqual(rows[0]["new_page"], "2")
        self.assertEqual([r["reason"] for r in rows[1:]],
                         ["duplicate_new", "text_changed", "text_changed"])
        self.assertEqual(rows[1]["candidates"], "5 6")
        self.assertEqual(set(rows[2]["candidates"].split()), {"7", "8"})
        self.assertEqual(rows[3]["candidates"], "9")

    def test_unassigned_old_duplicate(self):
        write_pdf(self.old, [BROOK, OLD[2], BROOK])
        self.assertEqual(self.invoke("--pages", "1", code=1)[0]["reason"], "duplicate_old")

    def test_blank_short_removed_and_merged(self):
        write_pdf(self.old, [(), ("Quiz", ""), OLD[2], OLD[1], OLD[3]])
        write_pdf(self.new, [OLD[1] + OLD[3], ("Quiz", "")])
        rows = self.invoke("--pages", "1-5", code=1)
        self.assertEqual([r["reason"] for r in rows],
                         ["short_text", "short_text", "no_match", "text_changed", "text_changed"])
        self.assertTrue(all(not r["new_page"] for r in rows))

    def test_empty_page(self):
        writer = PdfWriter()
        writer.add_blank_page(width=400, height=500)
        writer.write(self.old)
        self.assertEqual(self.invoke("--pages", "1", code=1)[0]["reason"], "no_text")

    def test_bad_input_leaves_no_output(self):
        spec = self.base / "assigned.txt"
        spec.write_bytes(b"\xff\xfe")
        for options in [("--list", spec), ("--pages", "1,7"), ("--pages", "1,,3"),
                        ("--pages", "3-2"), ("--pages", "1", "--list", spec)]:
            with self.subTest(options=options):
                self.invoke(*options, code=2)
                self.assertFalse(self.out.exists())

    def test_unreadable_pdfs(self):
        self.new.write_bytes(b"Confidential bad data")
        self.invoke("--pages", "1", code=2)
        self.assertFalse(self.out.exists())
        writer = PdfWriter()
        writer.add_blank_page(width=400, height=500)
        writer.encrypt("demo")
        writer.write(self.new)
        self.invoke("--pages", "1", code=2)
        self.assertFalse(self.out.exists())

    def test_existing_output_is_untouched(self):
        self.out.mkdir()
        previous = self.out / "pages.txt"
        previous.write_bytes(b"keep")
        self.invoke("--pages", "1", code=2)
        self.assertEqual(list(self.out.iterdir()), [previous])
        self.assertEqual(previous.read_bytes(), b"keep")
        self.out = self.old
        self.invoke("--pages", "1", code=2)
