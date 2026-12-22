"""Command line entry point for timesheet."""

from __future__ import annotations

import argparse
import sys
from typing import Optional, Sequence

from . import __version__
from .hours import Settings, build_report
from .punches import PunchError, pair_punches, read_punches
from .render import build_html, render_csv, render_json, render_text

PROG = "timesheet"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=PROG,
        description="Pair clock in and out punches into shifts, then total hours, overtime and projects.",
        epilog="Example: timesheet examples/punches.csv --break-minutes 30 --html report.html",
    )
    parser.add_argument("--version", action="version", version=f"{PROG} {__version__}")
    parser.add_argument("punches", help="CSV with person, project, timestamp, action (in or out)")
    parser.add_argument("--break-minutes", type=int, default=0, metavar="N",
                        help="unpaid break deducted from long shifts (default 0)")
    parser.add_argument("--break-after", type=int, default=360, metavar="N",
                        help="only deduct the break from shifts longer than this many minutes (default 360)")
    parser.add_argument("--round", dest="round_minutes", type=int, default=0, metavar="N",
                        help="round each shift to the nearest N minutes (default 0 = no rounding)")
    parser.add_argument("--overtime-after", type=float, default=40.0, metavar="H",
                        help="weekly hours before overtime starts (default 40)")
    parser.add_argument("--format", choices=("text", "json", "csv"), default="text",
                        help="report format on stdout (default text)")
    parser.add_argument("--html", dest="html_path", default=None, metavar="FILE",
                        help="also write a single-file HTML dashboard")
    parser.add_argument("--fail-on-problems", action="store_true",
                        help="exit 1 when the log has unpaired or duplicated punches")
    parser.add_argument("--quiet", action="store_true", help="print nothing on success")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(sys.argv[1:] if argv is None else argv))

    for name, value in (("--break-minutes", args.break_minutes), ("--break-after", args.break_after), ("--round", args.round_minutes)):
        if value < 0:
            print(f"error: {name} cannot be negative", file=sys.stderr)
            return 2
    if args.overtime_after < 0:
        print("error: --overtime-after cannot be negative", file=sys.stderr)
        return 2

    try:
        punches = read_punches(args.punches)
        log = pair_punches(punches)
    except PunchError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    settings = Settings(
        break_minutes=args.break_minutes,
        break_after_minutes=args.break_after,
        round_minutes=args.round_minutes,
        overtime_after_hours=args.overtime_after,
    )
    report = build_report(log.shifts, settings, log.problems)

    if not args.quiet:
        if args.format == "json":
            print(render_json(report))
        elif args.format == "csv":
            sys.stdout.write(render_csv(report))
        else:
            print(render_text(report))

    if args.html_path:
        try:
            with open(args.html_path, "w", encoding="utf-8") as handle:
                handle.write(build_html(report, source=args.punches))
        except OSError as exc:
            print(f"error: cannot write {args.html_path}: {exc}", file=sys.stderr)
            return 2
        print(f"wrote {args.html_path}", file=sys.stderr)

    if args.fail_on_problems and report.problems:
        return 1
    return 0
