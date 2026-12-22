"""Tests for the text, JSON, CSV and HTML output."""

import datetime as dt
import json
import re
import unittest

from timesheet.hours import Settings, build_report
from timesheet.punches import Shift
from timesheet.render import build_html, render_csv, render_json, render_text

D = dt.datetime


def make_report():
    shifts = [
        Shift(person="Ada", project="billing", start=D(2026, 12, 15, 9, 0), end=D(2026, 12, 15, 17, 30)),
        Shift(person="Ada", project="<script>claims</script>", start=D(2026, 12, 16, 9, 0), end=D(2026, 12, 16, 13, 0)),
        Shift(person="Grace", project="billing", start=D(2026, 12, 16, 10, 0), end=D(2026, 12, 17, 0, 15)),
    ]
    return build_report(shifts, Settings(break_minutes=30, break_after_minutes=360), ["Ada: never clocked out"])


class TextTests(unittest.TestCase):
    def test_text(self):
        text = render_text(make_report())
        self.assertIn("timesheet 0.1.0", text)
        self.assertIn("3 shifts, 2 person-weeks", text)
        self.assertIn("Ada", text)
        self.assertIn("week of 2026-12-14", text)
        self.assertIn("overtime", text)
        self.assertIn("billing", text)

    def test_text_lists_problems(self):
        text = render_text(make_report())
        self.assertIn("problems (1)", text)
        self.assertIn("never clocked out", text)

    def test_text_without_problems(self):
        report = build_report([], Settings())
        self.assertNotIn("problems (", render_text(report))


class JsonTests(unittest.TestCase):
    def test_json_shape(self):
        payload = json.loads(render_json(make_report()))
        self.assertEqual(payload["tool"], "timesheet")
        self.assertEqual(payload["totals"]["shifts"], 3)
        self.assertEqual(payload["weeks"][0]["person"], "Ada")
        self.assertEqual(payload["settings"]["break_minutes"], 30)
        self.assertEqual(len(payload["problems"]), 1)

    def test_json_hours_rounded(self):
        payload = json.loads(render_json(make_report()))
        self.assertIsInstance(payload["totals"]["hours"], float)


class CsvTests(unittest.TestCase):
    def test_csv_rows(self):
        text = render_csv(make_report())
        lines = text.strip().splitlines()
        self.assertEqual(lines[0], "person,week_start,project,start,end,raw_minutes,break_minutes,paid_minutes")
        self.assertEqual(len(lines), 4)
        self.assertIn("Ada,2026-12-14,billing,2026-12-15 09:00,2026-12-15 17:30,510,30,480", text)


class HtmlTests(unittest.TestCase):
    def test_shell(self):
        page = build_html(make_report(), source="punches.csv", generated_at=D(2026, 12, 23, 9, 30))
        self.assertTrue(page.startswith("<!DOCTYPE html>"))
        self.assertIn("Codifyre AI", page)
        self.assertIn("punches.csv", page)
        self.assertIn("2026-12-23 09:30", page)
        self.assertIn("MIT licensed", page)

    def test_theme_toggle(self):
        page = build_html(make_report())
        self.assertIn('id="theme-toggle"', page)
        self.assertIn("localStorage", page)
        self.assertIn("classList.toggle", page)
        self.assertNotIn('<body class="dark"', page)

    def test_escaping(self):
        page = build_html(make_report())
        self.assertNotIn("<script>claims</script>", page)
        self.assertIn("&lt;script&gt;claims&lt;/script&gt;", page)

    def test_external_assets_are_fonts_only(self):
        page = build_html(make_report())
        self.assertNotIn("@import", page)
        self.assertNotIn('src="http', page)
        for href in re.findall(r'<link[^>]+href="([^"]+)"', page):
            host = href.split("//")[-1].split("/")[0]
            self.assertIn(host, ("fonts.googleapis.com", "fonts.gstatic.com"), href)

    def test_problem_section(self):
        page = build_html(make_report())
        self.assertIn("Problems", page)
        self.assertIn("never clocked out", page)


if __name__ == "__main__":
    unittest.main()
