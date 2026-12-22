"""Tests for breaks, rounding, overtime and totals."""

import datetime as dt
import unittest

from timesheet.hours import Settings, build_report, format_hours, paid_minutes, round_minutes, week_start
from timesheet.punches import Shift

D = dt.datetime


def shift(person, start, end, project="billing"):
    return Shift(person=person, project=project, start=D.fromisoformat(start), end=D.fromisoformat(end))


class WeekTests(unittest.TestCase):
    def test_week_start_is_monday(self):
        self.assertEqual(week_start(dt.date(2026, 12, 15)), dt.date(2026, 12, 14))
        self.assertEqual(week_start(dt.date(2026, 12, 14)), dt.date(2026, 12, 14))
        self.assertEqual(week_start(dt.date(2026, 12, 20)), dt.date(2026, 12, 14))


class RoundingTests(unittest.TestCase):
    def test_rounding(self):
        self.assertEqual(round_minutes(0, 15), 0)
        self.assertEqual(round_minutes(7, 15), 0)
        self.assertEqual(round_minutes(8, 15), 15)
        self.assertEqual(round_minutes(22, 15), 15)
        self.assertEqual(round_minutes(23, 15), 30)

    def test_no_rounding(self):
        self.assertEqual(round_minutes(23, 0), 23)


class PaidMinutesTests(unittest.TestCase):
    def test_break_only_on_long_shifts(self):
        settings = Settings(break_minutes=30, break_after_minutes=360)
        short = paid_minutes(shift("Ada", "2026-12-15 09:00", "2026-12-15 14:00"), settings)
        long = paid_minutes(shift("Ada", "2026-12-15 09:00", "2026-12-15 17:30"), settings)
        self.assertEqual(short, (300, 0, 300))
        self.assertEqual(long, (510, 30, 480))

    def test_break_cannot_make_a_negative_shift(self):
        settings = Settings(break_minutes=600, break_after_minutes=0)
        self.assertEqual(paid_minutes(shift("Ada", "2026-12-15 09:00", "2026-12-15 10:00"), settings)[2], 0)

    def test_rounding_applies_after_the_break(self):
        settings = Settings(break_minutes=30, break_after_minutes=0, round_minutes=15)
        self.assertEqual(paid_minutes(shift("Ada", "2026-12-15 09:00", "2026-12-15 17:22"), settings)[2], 465)


class ReportTests(unittest.TestCase):
    def test_totals(self):
        shifts = [
            shift("Ada", "2026-12-15 09:00", "2026-12-15 17:00"),
            shift("Ada", "2026-12-16 09:00", "2026-12-16 17:00"),
        ]
        report = build_report(shifts, Settings())
        self.assertEqual(report.total_minutes, 960)
        self.assertEqual(report.total_hours, 16.0)
        self.assertEqual(len(report.weeks), 1)
        self.assertEqual(report.weeks[0].total_minutes, 960)

    def test_overtime_splits_the_last_shift(self):
        shifts = [
            shift("Ada", "2026-12-14 08:00", "2026-12-14 18:00"),  # 10 h
            shift("Ada", "2026-12-15 08:00", "2026-12-15 18:00"),  # 10 h
            shift("Ada", "2026-12-16 08:00", "2026-12-16 18:00"),  # 10 h
            shift("Ada", "2026-12-17 08:00", "2026-12-17 18:00"),  # 10 h
        ]
        report = build_report(shifts, Settings(overtime_after_hours=40))
        week = report.weeks[0]
        self.assertEqual(week.regular_minutes, 40 * 60)
        self.assertEqual(week.overtime_minutes, 0)

    def test_overtime_when_over_the_limit(self):
        shifts = [
            shift("Ada", "2026-12-14 08:00", "2026-12-14 18:00"),
            shift("Ada", "2026-12-15 08:00", "2026-12-15 18:00"),
            shift("Ada", "2026-12-16 08:00", "2026-12-16 18:00"),
            shift("Ada", "2026-12-17 08:00", "2026-12-17 18:00"),
            shift("Ada", "2026-12-18 08:00", "2026-12-18 13:00"),
        ]
        report = build_report(shifts, Settings(overtime_after_hours=40))
        week = report.weeks[0]
        self.assertEqual(week.total_minutes, 45 * 60)
        self.assertEqual(week.regular_minutes, 40 * 60)
        self.assertEqual(week.overtime_minutes, 5 * 60)

    def test_weeks_are_separate(self):
        shifts = [
            shift("Ada", "2026-12-18 09:00", "2026-12-18 17:00"),
            shift("Ada", "2026-12-21 09:00", "2026-12-21 17:00"),
        ]
        report = build_report(shifts, Settings())
        self.assertEqual(len(report.weeks), 2)
        self.assertEqual([week.week_start.isoformat() for week in report.weeks], ["2026-12-14", "2026-12-21"])

    def test_people_are_separate(self):
        shifts = [
            shift("Ada", "2026-12-15 09:00", "2026-12-15 17:00"),
            shift("Grace", "2026-12-15 10:00", "2026-12-15 18:00"),
        ]
        report = build_report(shifts, Settings())
        self.assertEqual(report.people(), ["Ada", "Grace"])
        self.assertEqual(len(report.weeks), 2)

    def test_projects(self):
        shifts = [
            shift("Ada", "2026-12-15 09:00", "2026-12-15 13:00", project="claims"),
            shift("Ada", "2026-12-15 14:00", "2026-12-15 18:00", project="billing"),
            shift("Grace", "2026-12-15 09:00", "2026-12-15 11:00", project="claims"),
        ]
        report = build_report(shifts, Settings())
        self.assertEqual(report.projects(), [("claims", 360), ("billing", 240)])

    def test_problems_are_carried(self):
        report = build_report([], Settings(), ["Ada: never clocked out"])
        self.assertEqual(report.problems, ["Ada: never clocked out"])

    def test_format_hours(self):
        self.assertEqual(format_hours(0), "0:00")
        self.assertEqual(format_hours(59), "0:59")
        self.assertEqual(format_hours(510), "8:30")
        self.assertEqual(format_hours(60 * 40), "40:00")


if __name__ == "__main__":
    unittest.main()
