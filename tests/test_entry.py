"""First-run guidance, input mistakes and an interrupted local run."""

import io
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from unittest.mock import patch

from examples.make_demo import create
from handout_anchor_map.cli import main


class EntryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name) / "private_class"
        create(self.base)
        self.old = self.base / "old.pdf"
        self.new = self.base / "new.pdf"
        self.out = self.base / "results"

    def invoke(self, *args, code=2):
        run = subprocess.run([sys.executable, "-B", "-m", "handout_anchor_map", *args],
                             capture_output=True, text=True, timeout=30)
        self.assertEqual(run.returncode, code, run)
        for secret in ("private_class", "Traceback", "Orchard transect"):
            self.assertNotIn(secret, run.stdout + run.stderr)
        self.assertFalse(self.out.exists())
        return run.stderr if code == 2 else run.stdout

    def test_first_run_and_version(self):
        example = 'handout-anchor-map old.pdf new.pdf --pages "3,1-2,3" --out week-1'
        self.assertIn(example, self.invoke())
        help_text = self.invoke("--help", code=0)
        for hint in (example, "--list assigned.txt", "pages.txt", "report.html", "review"):
            self.assertIn(hint, help_text)
        try:
            release = version("handout-anchor-map")
        except PackageNotFoundError:
            release = "source build"
        self.assertEqual(self.invoke("--version", code=0).strip(), f"handout-anchor-map {release}")

    def test_missing_conflicting_and_unknown_arguments(self):
        pdfs = (self.old, self.new)
        dest = ("--out", self.out)
        for args, hint in [
            ((self.old, "--pages", "1", *dest), "NEW.pdf"),
            ((*pdfs, *dest), "--pages"),
            ((*pdfs, "--pages", "1"), "--out"),
            ((*pdfs, "--pages", "1", "--list", "private_class", *dest), "--list"),
            ((*pdfs, "--list", *dest), "--list"),
            ((*pdfs, "--private_class", "1", *dest), "--help"),
        ]:
            with self.subTest(hint=hint):
                self.assertIn(hint, self.invoke(*args))

    def test_repeated_options_do_not_silently_replace_values(self):
        source = ("--list", self.base / "assigned.txt")
        other = self.base / "other"
        for args, option in [
            (("--pages", "1", "--pages=3", "--out", self.out), "--pages"),
            ((*source, *source, "--out", self.out), "--list"),
            ((*source, "--out", other, "--out", self.out), "--out"),
        ]:
            with self.subTest(option=option):
                error = self.invoke(self.old, self.new, *args)
                self.assertIn(option, error)
                self.assertIn("once", error)
                self.assertFalse(other.exists())

    def test_input_and_output_errors_identify_the_next_step(self):
        empty = self.base / "empty.pdf"
        empty.touch()
        bad = self.base / "bad.txt"
        bad.write_bytes(b"private_class\xff")
        missing = self.base / "missing"
        dest = ("--out", self.out)
        for args, hints in [
            ((missing, self.new, "--pages", "1", *dest), ("old PDF", "not found")),
            ((self.old, empty, "--pages", "1", *dest), ("new PDF", "empty")),
            ((self.old, bad, "--pages", "1", *dest), ("new PDF", "export")),
            ((self.old, self.new, "--list", missing, *dest), ("--list", "not found")),
            ((self.old, self.new, "--list", bad, *dest), ("--list", "UTF-8")),
            ((self.old, self.new, "--pages", "1", "--out", self.base), ("--out", "exists")),
            ((self.old, self.new, "--pages", "1", "--out", missing / "out"), ("--out", "parent")),
        ]:
            with self.subTest(hints=hints):
                message = self.invoke(*args)
                for hint in hints:
                    self.assertIn(hint, message)
        self.assertFalse(missing.exists())

    def test_interrupt_during_report_returns_130_and_cleans_up(self):
        error = io.StringIO()
        with patch("handout_anchor_map.report._html", side_effect=KeyboardInterrupt), \
                redirect_stderr(error):
            code = main([str(self.old), str(self.new), "--pages", "1", "--out", str(self.out)])
        self.assertEqual(code, 130)
        self.assertIn("Interrupted", error.getvalue())
        self.assertNotIn("private_class", error.getvalue())
        self.assertFalse(self.out.exists())
