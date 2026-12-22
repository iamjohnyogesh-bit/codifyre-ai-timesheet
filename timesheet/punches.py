"""Read a punch log and pair the punches into shifts."""

from __future__ import annotations

import csv
import datetime as dt
import re
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

STAMP_FORMATS = (
    "%Y-%m-%d %H:%M",
    "%Y-%m-%dT%H:%M",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S",
    "%m/%d/%Y %H:%M",
    "%m/%d/%Y %I:%M %p",
)

ACTIONS = {"in": "in", "out": "out", "clock in": "in", "clock out": "out", "start": "in", "end": "out"}


class PunchError(ValueError):
    """The punch log cannot be read or cannot be paired."""


@dataclass
class Punch:
    """One line of the log."""

    person: str
    project: str
    when: dt.datetime
    action: str
    row: int


@dataclass
class Shift:
    """A paired in and out."""

    person: str
    project: str
    start: dt.datetime
    end: dt.datetime

    @property
    def minutes(self) -> int:
        return int((self.end - self.start).total_seconds() // 60)

    @property
    def overnight(self) -> bool:
        return self.end.date() != self.start.date()


@dataclass
class PunchLog:
    """Every punch and every shift, plus the problems found."""

    shifts: List[Shift] = field(default_factory=list)
    problems: List[str] = field(default_factory=list)
    punches: int = 0


def parse_stamp(text: str) -> dt.datetime:
    value = (text or "").strip()
    if not value:
        raise ValueError("empty timestamp")
    for pattern in STAMP_FORMATS:
        try:
            return dt.datetime.strptime(value, pattern)
        except ValueError:
            continue
    raise ValueError(f"cannot read the timestamp {value!r}; use YYYY-MM-DD HH:MM")


def normalise_action(text: str) -> str:
    key = re.sub(r"\s+", " ", (text or "").strip().lower())
    if key not in ACTIONS:
        raise ValueError(f"unknown action {text!r}; use in or out")
    return ACTIONS[key]


def read_punches(path: str) -> List[Punch]:
    """Read person, project, timestamp, action rows."""

    try:
        handle = open(path, "r", encoding="utf-8-sig", newline="")
    except FileNotFoundError:
        raise PunchError(f"{path}: file not found") from None
    except IsADirectoryError:
        raise PunchError(f"{path}: is a directory") from None
    with handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise PunchError(f"{path}: file is empty")
        reader.fieldnames = [name.strip().lower() for name in reader.fieldnames]
        missing = [name for name in ("person", "project", "timestamp", "action") if name not in reader.fieldnames]
        if missing:
            raise PunchError(f"{path}: missing column(s) {', '.join(missing)}")
        punches: List[Punch] = []
        for number, row in enumerate(reader, start=2):
            if not any((value or "").strip() for value in row.values() if isinstance(value, str)):
                continue
            person = (row.get("person") or "").strip()
            project = (row.get("project") or "").strip()
            if not person:
                raise PunchError(f"{path}: row {number} has no person")
            if not project:
                raise PunchError(f"{path}: row {number} has no project")
            try:
                when = parse_stamp(row.get("timestamp") or "")
            except ValueError as exc:
                raise PunchError(f"{path}: row {number}: {exc}") from None
            try:
                action = normalise_action(row.get("action") or "")
            except ValueError as exc:
                raise PunchError(f"{path}: row {number}: {exc}") from None
            punches.append(Punch(person=person, project=project, when=when, action=action, row=number))
    if not punches:
        raise PunchError(f"{path}: no punches found")
    return punches


def pair_punches(punches: Iterable[Punch]) -> PunchLog:
    """Pair in and out per person, in time order, and report the problems."""

    ordered = sorted(punches, key=lambda punch: (punch.person.lower(), punch.when, punch.row))
    log = PunchLog(punches=len(ordered))
    open_shifts: Dict[str, Punch] = {}
    for punch in ordered:
        key = punch.person.lower()
        if punch.action == "in":
            if key in open_shifts:
                previous = open_shifts[key]
                log.problems.append(
                    f"{punch.person}: clocked in twice, at {previous.when:%Y-%m-%d %H:%M} and {punch.when:%Y-%m-%d %H:%M}"
                )
                continue
            open_shifts[key] = punch
            continue
        opening = open_shifts.pop(key, None)
        if opening is None:
            log.problems.append(f"{punch.person}: clocked out at {punch.when:%Y-%m-%d %H:%M} without clocking in")
            continue
        if punch.when <= opening.when:
            log.problems.append(
                f"{punch.person}: clocked out at {punch.when:%Y-%m-%d %H:%M} before clocking in at {opening.when:%Y-%m-%d %H:%M}"
            )
            continue
        log.shifts.append(Shift(person=opening.person, project=opening.project, start=opening.when, end=punch.when))
    for key, opening in sorted(open_shifts.items()):
        log.problems.append(f"{opening.person}: never clocked out after {opening.when:%Y-%m-%d %H:%M}")
    log.shifts.sort(key=lambda shift: (shift.start, shift.person.lower()))
    return log
