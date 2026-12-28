"""Tests for optional mapping.json export and single-handle input reading."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import unittest.mock

from examples.make_demo import create
from handout_anchor_map.core import Row
from handout_anchor_map.report import write_report

ROOT = Path(__file__).resolve().parents[1]


class JsonOutputTests(unittest.TestCase):
    def test_write_report_json_ready_and_review_shapes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ready_dir = root / "ready"
            write_report(ready_dir, [Row(2, 3, "moved", "unique_text", ())], with_json=True)
            data = json.loads((ready_dir / "mapping.json").read_text(encoding="utf-8"))
            self.assertTrue(data["ready"])
            self.assertEqual(data["pages"], [3])
            self.assertEqual(data["page_list"], "3")
            self.assertEqual((ready_dir / "pages.txt").read_text(encoding="utf-8"), "3\n")
            self.assertEqual(data["counts"], {"review": 0, "moved": 1, "unchanged": 0})

            review_dir = root / "review"
            write_report(review_dir, [Row(1, None, "review", "no_match", (2,))], with_json=True)
            review = json.loads((review_dir / "mapping.json").read_text(encoding="utf-8"))
            self.assertFalse(review["ready"])
            self.assertIsNone(review["pages"])
            self.assertIsNone(review["page_list"])
            self.assertEqual(review["rows"][0]["candidates"], [2])
            self.assertFalse((review_dir / "pages.txt").exists())

            default_dir = root / "default"
            write_report(default_dir, [Row(1, 1, "unchanged", "unique_text", ())])
            self.assertFalse((default_dir / "mapping.json").exists())

    def test_cli_json_flag_keeps_stdout_and_exit_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            case = Path(tmp) / "case"
            create(case)
            env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
            plain_out = case / "plain-out"
            json_out = case / "json-out"
            cmd = [sys.executable, "-B", "-m", "handout_anchor_map",
                   str(case / "old.pdf"), str(case / "new.pdf"), "--pages", "1,2"]
            plain = subprocess.run(cmd + ["--out", str(plain_out)], cwd=ROOT,
                                   capture_output=True, env=env, timeout=60)
            marked = subprocess.run(cmd + ["--out", str(json_out), "--json"], cwd=ROOT,
                                    capture_output=True, env=env, timeout=60)
            self.assertEqual(plain.returncode, marked.returncode)
            self.assertEqual(plain.stdout, marked.stdout)
            self.assertEqual(sorted(p.name for p in json_out.iterdir()),
                             ["mapping.csv", "mapping.json", "pages.txt", "report.html"])
            data = json.loads((json_out / "mapping.json").read_text(encoding="utf-8"))
            self.assertEqual(data["page_list"], (json_out / "pages.txt").read_text().strip())

    def test_report_failure_rolls_back_mapping_json_and_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / "out"
            bad = Row(1, 1, "unchanged", "unique_text", ())
            with unittest.mock.patch.object(json, "dumps", side_effect=RuntimeError("boom")):
                with self.assertRaises(RuntimeError):
                    write_report(directory, [bad], with_json=True)
            self.assertFalse(directory.exists())


if __name__ == "__main__":
    unittest.main()
