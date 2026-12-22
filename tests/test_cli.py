"""Tests for the command line interface."""

import contextlib
import io
import json
import os
import tempfile
import unittest

from timesheet.cli import main

LOG = """person,project,timestamp,action
Ada,billing,2026-12-15 09:00,in
Ada,billing,2026-12-15 17:30,out
Grace,billing,2026-12-16 10:00,in
Grace,billing,2026-12-17 00:15,out
"""

BROKEN = """person,project,timestamp,action
Ada,billing,2026-12-15 09:00,in
"""


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.log = os.path.join(self.tmp.name, "punches.csv")
        with open(self.log, "w", encoding="utf-8") as handle:
            handle.write(LOG)
        self.broken = os.path.join(self.tmp.name, "broken.csv")
        with open(self.broken, "w", encoding="utf-8") as handle:
            handle.write(BROKEN)

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_text(self):
        code, out, err = self.run_cli(self.log)
        self.assertEqual(code, 0)
        self.assertIn("2 shifts", out)
        self.assertIn("Ada", out)
        self.assertEqual(err, "")

    def test_json(self):
        code, out, _ = self.run_cli(self.log, "--format", "json")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["totals"]["shifts"], 2)

    def test_csv(self):
        code, out, _ = self.run_cli(self.log, "--format", "csv")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("person,week_start,project"))

    def test_html(self):
        target = os.path.join(self.tmp.name, "report.html")
        code, _, err = self.run_cli(self.log, "--html", target)
        self.assertEqual(code, 0)
        self.assertIn("wrote", err)
        with open(target, encoding="utf-8") as handle:
            self.assertIn("Hours and overtime", handle.read())

    def test_break_minutes_change_the_total(self):
        _, plain, _ = self.run_cli(self.log)
        _, with_break, _ = self.run_cli(self.log, "--break-minutes", "30")
        self.assertIn("8:30", plain)
        self.assertIn("8:00", with_break)

    def test_overtime_after(self):
        code, out, _ = self.run_cli(self.log, "--overtime-after", "10")
        self.assertEqual(code, 0)
        self.assertIn("4:15 overtime", out)
        self.assertIn("overtime 4:15", out)

    def test_fail_on_problems(self):
        code, out, _ = self.run_cli(self.broken, "--fail-on-problems")
        self.assertEqual(code, 1)
        self.assertIn("never clocked out", out)

    def test_fail_on_problems_when_clean(self):
        code, _, _ = self.run_cli(self.log, "--fail-on-problems")
        self.assertEqual(code, 0)

    def test_quiet(self):
        code, out, _ = self.run_cli(self.log, "--quiet")
        self.assertEqual(code, 0)
        self.assertEqual(out, "")

    def test_negative_values(self):
        for flag in ("--break-minutes", "--break-after", "--round", "--overtime-after"):
            code, _, err = self.run_cli(self.log, flag, "-1")
            self.assertEqual(code, 2, flag)
            self.assertIn("cannot be negative", err)

    def test_missing_file(self):
        code, _, err = self.run_cli(os.path.join(self.tmp.name, "nope.csv"))
        self.assertEqual(code, 2)
        self.assertIn("file not found", err)

    def test_unwritable_html(self):
        code, _, err = self.run_cli(self.log, "--html", "/nope/x/report.html")
        self.assertEqual(code, 2)
        self.assertIn("cannot write", err)


if __name__ == "__main__":
    unittest.main()
