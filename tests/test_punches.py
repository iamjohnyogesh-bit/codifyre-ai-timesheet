"""Tests for reading the punch log and pairing punches."""

import datetime as dt
import os
import tempfile
import unittest

from timesheet.punches import (
    Punch,
    PunchError,
    normalise_action,
    pair_punches,
    parse_stamp,
    read_punches,
)

D = dt.datetime


class ParseTests(unittest.TestCase):
    def test_stamp_formats(self):
        self.assertEqual(parse_stamp("2026-12-15 09:02"), D(2026, 12, 15, 9, 2))
        self.assertEqual(parse_stamp("2026-12-15T09:02"), D(2026, 12, 15, 9, 2))
        self.assertEqual(parse_stamp("2026-12-15 09:02:30"), D(2026, 12, 15, 9, 2, 30))
        self.assertEqual(parse_stamp("12/15/2026 09:02"), D(2026, 12, 15, 9, 2))
        self.assertEqual(parse_stamp("12/15/2026 9:02 AM"), D(2026, 12, 15, 9, 2))

    def test_bad_stamp(self):
        with self.assertRaises(ValueError):
            parse_stamp("yesterday")
        with self.assertRaises(ValueError):
            parse_stamp("")

    def test_actions(self):
        self.assertEqual(normalise_action("IN"), "in")
        self.assertEqual(normalise_action(" Clock Out "), "out")
        self.assertEqual(normalise_action("start"), "in")
        with self.assertRaises(ValueError):
            normalise_action("lunch")


class ReadTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def write(self, text, name="punches.csv"):
        path = os.path.join(self.tmp.name, name)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path

    def test_reads_rows(self):
        path = self.write("person,project,timestamp,action\nAda,billing,2026-12-15 09:00,in\n")
        punches = read_punches(path)
        self.assertEqual(len(punches), 1)
        self.assertEqual(punches[0].person, "Ada")
        self.assertEqual(punches[0].action, "in")
        self.assertEqual(punches[0].when, D(2026, 12, 15, 9, 0))

    def test_blank_lines_skipped(self):
        path = self.write("person,project,timestamp,action\n\nAda,billing,2026-12-15 09:00,in\n\n")
        self.assertEqual(len(read_punches(path)), 1)

    def test_missing_columns(self):
        path = self.write("person,project,when,action\nAda,b,2026-12-15 09:00,in\n")
        with self.assertRaises(PunchError) as caught:
            read_punches(path)
        self.assertIn("timestamp", str(caught.exception))

    def test_missing_person(self):
        path = self.write("person,project,timestamp,action\n,billing,2026-12-15 09:00,in\n")
        with self.assertRaises(PunchError) as caught:
            read_punches(path)
        self.assertIn("row 2 has no person", str(caught.exception))

    def test_bad_timestamp_row(self):
        path = self.write("person,project,timestamp,action\nAda,billing,soon,in\n")
        with self.assertRaises(PunchError) as caught:
            read_punches(path)
        self.assertIn("row 2", str(caught.exception))

    def test_bad_action_row(self):
        path = self.write("person,project,timestamp,action\nAda,billing,2026-12-15 09:00,lunch\n")
        with self.assertRaises(PunchError):
            read_punches(path)

    def test_empty_file(self):
        path = self.write("")
        with self.assertRaises(PunchError) as caught:
            read_punches(path)
        self.assertIn("file is empty", str(caught.exception))

    def test_missing_file(self):
        with self.assertRaises(PunchError) as caught:
            read_punches(os.path.join(self.tmp.name, "nope.csv"))
        self.assertIn("file not found", str(caught.exception))


class PairTests(unittest.TestCase):
    def punch(self, person, when, action, project="billing"):
        return Punch(person=person, project=project, when=D.fromisoformat(when), action=action, row=0)

    def test_pairs_in_order(self):
        log = pair_punches([
            self.punch("Ada", "2026-12-15 17:30", "out"),
            self.punch("Ada", "2026-12-15 09:00", "in"),
        ])
        self.assertEqual(len(log.shifts), 1)
        self.assertEqual(log.shifts[0].minutes, 510)
        self.assertEqual(log.problems, [])

    def test_people_are_paired_separately(self):
        log = pair_punches([
            self.punch("Ada", "2026-12-15 09:00", "in"),
            self.punch("Grace", "2026-12-15 10:00", "in"),
            self.punch("Ada", "2026-12-15 17:00", "out"),
            self.punch("Grace", "2026-12-15 18:00", "out"),
        ])
        self.assertEqual(len(log.shifts), 2)
        self.assertEqual([shift.person for shift in log.shifts], ["Ada", "Grace"])

    def test_overnight_shift(self):
        log = pair_punches([
            self.punch("Grace", "2026-12-16 10:05", "in"),
            self.punch("Grace", "2026-12-17 00:15", "out"),
        ])
        self.assertTrue(log.shifts[0].overnight)
        self.assertEqual(log.shifts[0].minutes, 850)

    def test_project_comes_from_the_clock_in(self):
        log = pair_punches([
            self.punch("Ada", "2026-12-15 09:00", "in", project="claims"),
            self.punch("Ada", "2026-12-15 17:00", "out", project="other"),
        ])
        self.assertEqual(log.shifts[0].project, "claims")

    def test_out_without_in(self):
        log = pair_punches([self.punch("Ada", "2026-12-15 17:00", "out")])
        self.assertEqual(log.shifts, [])
        self.assertIn("without clocking in", log.problems[0])

    def test_double_in(self):
        log = pair_punches([
            self.punch("Ada", "2026-12-15 09:00", "in"),
            self.punch("Ada", "2026-12-15 09:30", "in"),
        ])
        self.assertIn("clocked in twice", log.problems[0])

    def test_never_clocked_out(self):
        log = pair_punches([self.punch("Ada", "2026-12-15 09:00", "in")])
        self.assertIn("never clocked out", log.problems[0])

    def test_out_before_in_is_a_problem(self):
        log = pair_punches([
            self.punch("Ada", "2026-12-15 09:00", "in"),
            self.punch("Ada", "2026-12-15 09:00", "out"),
        ])
        self.assertEqual(log.shifts, [])
        self.assertIn("before clocking in", log.problems[0])

    def test_punch_count(self):
        log = pair_punches([
            self.punch("Ada", "2026-12-15 09:00", "in"),
            self.punch("Ada", "2026-12-15 17:00", "out"),
        ])
        self.assertEqual(log.punches, 2)


if __name__ == "__main__":
    unittest.main()
