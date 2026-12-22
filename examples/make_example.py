"""Write the sample punch log the README uses. Run it once, then run timesheet."""

from __future__ import annotations

import os

HERE = os.path.dirname(os.path.abspath(__file__))

PUNCHES = """person,project,timestamp,action
Ada,billing-portal,2026-12-15 09:02,in
Ada,billing-portal,2026-12-15 17:31,out
Ada,billing-portal,2026-12-16 08:58,in
Ada,claims-import,2026-12-16 13:10,out
Ada,claims-import,2026-12-16 13:45,in
Ada,claims-import,2026-12-16 18:05,out
Ada,billing-portal,2026-12-17 09:00,in
Ada,billing-portal,2026-12-17 19:20,out
Ada,billing-portal,2026-12-18 09:05,in
Ada,billing-portal,2026-12-18 18:00,out
Ada,billing-portal,2026-12-19 09:30,in
Ada,billing-portal,2026-12-19 14:00,out
Ada,billing-portal,2026-12-19 15:00,in
Ada,billing-portal,2026-12-19 18:30,out
Grace,denial-report,2026-12-15 10:00,in
Grace,denial-report,2026-12-15 18:30,out
Grace,denial-report,2026-12-16 10:05,in
Grace,denial-report,2026-12-17 00:15,out
Grace,denial-report,2026-12-18 09:30,in
Grace,denial-report,2026-12-18 18:00,out
"""


def main() -> int:
    path = os.path.join(HERE, "punches.csv")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(PUNCHES)
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
