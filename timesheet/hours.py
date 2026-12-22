"""Turn paired shifts into billable hours, overtime and project totals."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .punches import Shift

MINUTES_PER_HOUR = 60


@dataclass
class Settings:
    """The rules applied to every shift."""

    break_minutes: int = 0
    break_after_minutes: int = 360
    round_minutes: int = 0
    overtime_after_hours: float = 40.0


@dataclass
class ShiftResult:
    """One shift after breaks and rounding."""

    shift: Shift
    raw_minutes: int
    break_minutes: int
    paid_minutes: int
    week_start: dt.date

    @property
    def paid_hours(self) -> float:
        return self.paid_minutes / MINUTES_PER_HOUR


@dataclass
class PersonWeek:
    """One person, one week."""

    person: str
    week_start: dt.date
    regular_minutes: int = 0
    overtime_minutes: int = 0
    shifts: List[ShiftResult] = field(default_factory=list)

    @property
    def total_minutes(self) -> int:
        return self.regular_minutes + self.overtime_minutes

    @property
    def total_hours(self) -> float:
        return self.total_minutes / MINUTES_PER_HOUR

    @property
    def overtime_hours(self) -> float:
        return self.overtime_minutes / MINUTES_PER_HOUR


@dataclass
class Report:
    """The whole picture."""

    settings: Settings
    shifts: List[ShiftResult] = field(default_factory=list)
    weeks: List[PersonWeek] = field(default_factory=list)
    problems: List[str] = field(default_factory=list)

    @property
    def total_minutes(self) -> int:
        return sum(item.paid_minutes for item in self.shifts)

    @property
    def total_hours(self) -> float:
        return self.total_minutes / MINUTES_PER_HOUR

    @property
    def overtime_minutes(self) -> int:
        return sum(week.overtime_minutes for week in self.weeks)

    def projects(self) -> List[Tuple[str, int]]:
        tally: Dict[str, int] = {}
        for item in self.shifts:
            tally[item.shift.project] = tally.get(item.shift.project, 0) + item.paid_minutes
        return sorted(tally.items(), key=lambda pair: (-pair[1], pair[0]))

    def people(self) -> List[str]:
        return sorted({item.shift.person for item in self.shifts}, key=str.lower)


def week_start(day: dt.date) -> dt.date:
    """The Monday of the week containing this day."""

    return day - dt.timedelta(days=day.weekday())


def round_minutes(minutes: int, step: int) -> int:
    """Round to the nearest step, halves up."""

    if step <= 0:
        return minutes
    return int((minutes + step / 2) // step) * step


def paid_minutes(shift: Shift, settings: Settings) -> Tuple[int, int, int]:
    """(raw, break, paid) minutes for one shift."""

    raw = shift.minutes
    deduction = settings.break_minutes if raw > settings.break_after_minutes else 0
    paid = max(0, raw - deduction)
    return raw, deduction, round_minutes(paid, settings.round_minutes)


def build_report(shifts: Sequence[Shift], settings: Settings, problems: Sequence[str] = ()) -> Report:
    """Apply the rules and roll everything up by person and week."""

    report = Report(settings=settings, problems=list(problems))
    for shift in shifts:
        raw, deduction, paid = paid_minutes(shift, settings)
        report.shifts.append(
            ShiftResult(shift=shift, raw_minutes=raw, break_minutes=deduction, paid_minutes=paid,
                        week_start=week_start(shift.start.date()))
        )

    buckets: Dict[Tuple[str, dt.date], PersonWeek] = {}
    for item in sorted(report.shifts, key=lambda entry: (entry.shift.person.lower(), entry.week_start, entry.shift.start)):
        key = (item.shift.person.lower(), item.week_start)
        week = buckets.get(key)
        if week is None:
            week = PersonWeek(person=item.shift.person, week_start=item.week_start)
            buckets[key] = week
        week.shifts.append(item)

    for week in buckets.values():
        limit = int(settings.overtime_after_hours * MINUTES_PER_HOUR)
        running = 0
        for item in week.shifts:
            room = max(0, limit - running)
            regular = min(item.paid_minutes, room)
            week.regular_minutes += regular
            week.overtime_minutes += item.paid_minutes - regular
            running += item.paid_minutes

    report.weeks = sorted(buckets.values(), key=lambda week: (week.week_start, week.person.lower()))
    return report


def format_hours(minutes: int) -> str:
    """'7:35' style, so a timesheet reads like one."""

    sign = "-" if minutes < 0 else ""
    minutes = abs(minutes)
    return f"{sign}{minutes // MINUTES_PER_HOUR}:{minutes % MINUTES_PER_HOUR:02d}"
