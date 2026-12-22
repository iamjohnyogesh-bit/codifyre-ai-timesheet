# timesheet

**Codifyre AI** · turn a punch log into hours, overtime and project totals.

`timesheet` reads a CSV of clock in and clock out punches, pairs them into
shifts, applies the break and rounding rules you actually use, splits each week
into regular and overtime, and totals the time per project. It also tells you
which punches could not be paired, because that is the part a spreadsheet hides
until payroll is wrong.

Pure Python standard library. No dependencies, no account, no network.

## Quickstart

```bash
git clone https://github.com/iamjohnyogesh-bit/codifyre-ai-timesheet.git
cd codifyre-ai-timesheet

python3 examples/make_example.py
python3 -m timesheet examples/punches.csv --break-minutes 30
```

Real output:

```
timesheet 0.1.0
10 shifts, 2 person-weeks, 72:26 total, 2:46 overtime
breaks: 30 min on shifts longer than 6:00

Ada
  week of 2026-12-14  total 42:46  regular 40:00  overtime 2:46  (7 shifts)

Grace
  week of 2026-12-14  total 29:40  regular 29:40  overtime 0:00  (3 shifts)

projects
  billing-portal       38:26
  denial-report        29:40
  claims-import        4:20
```

Add a dashboard for the review:

```bash
python3 -m timesheet examples/punches.csv --break-minutes 30 --html report.html
```

`report.html` is one file: cards for total, regular, overtime and people, then
the totals by person and week, the project totals and every shift with its
on-the-clock and paid time. Light by default with a dark toggle remembered in
`localStorage` inside a `try/catch`. All CSS and JavaScript is inline; the only
external request is the Geist font from Google Fonts, which falls back to the
system sans stack offline.

## The punch log

```csv
person,project,timestamp,action
Ada,billing-portal,2026-12-15 09:02,in
Ada,billing-portal,2026-12-15 17:31,out
```

- **Timestamp** accepts `YYYY-MM-DD HH:MM`, `YYYY-MM-DDTHH:MM`, both with
  optional seconds, and `MM/DD/YYYY H:MM AM/PM`.
- **Action** accepts `in`, `out`, `start`, `end`, `clock in`, `clock out`, in any
  case.
- **Pairing** is per person, in time order. A shift's project is the project on
  its clock in. An overnight shift is fine: `10:05` out at `00:15` the next day
  is one shift.
- **Problems** are reported, never guessed: clocking in twice, clocking out
  without clocking in, a clock out at or before the clock in, and a punch left
  open at the end of the log.

## Rules

| Rule | Default | How it works |
| --- | --- | --- |
| `--break-minutes N` | `0` | deducted from each shift longer than `--break-after` |
| `--break-after N` | `360` | minutes; shorter shifts get no break deduction |
| `--round N` | `0` | each paid shift rounded to the nearest N minutes, halves up |
| `--overtime-after H` | `40` | weekly hours before overtime starts, per person per week |

Weeks start on Monday. Overtime is applied shift by shift in time order, so the
shift that crosses the limit is split rather than the whole week being retyped.
Hours print as `H:MM`, so `8:30` is eight and a half hours.

## Options

| Option | What it does |
| --- | --- |
| `--format text\|json\|csv` | report on stdout (default `text`) |
| `--html FILE` | also write the single-file HTML dashboard |
| `--fail-on-problems` | exit `1` when the log has unpaired or duplicated punches |
| `--quiet` | print nothing on success |

Exit codes: `0` the log was read, `1` problems found and `--fail-on-problems`,
`2` the file could not be read or an argument was invalid.

## In CI

```bash
python3 -m timesheet payroll/punches.csv --break-minutes 30 --fail-on-problems
```

The job fails while someone's shift is still open, which is exactly when you do
not want payroll to run.

## What is checked

- **Punch reading**: every timestamp format, the action aliases, blank lines, a
  missing column, a missing person or project, a bad timestamp, a bad action, an
  empty file, a missing file.
- **Pairing**: order independence, people paired separately, overnight shifts,
  the project taken from the clock in, and all four problem cases.
- **Rules**: the break only on long shifts, a break that cannot make a shift
  negative, rounding after the break, the overtime split, weeks kept apart,
  people kept apart, and project totals.
- **Output**: text, JSON, CSV and the HTML dashboard, including escaping a
  project name that contains markup.

## Install

```bash
python3 -m pip install -e .
timesheet examples/punches.csv
```

Python 3.9 or newer.

## Tests

```bash
python3 -m unittest discover -s tests -t .
```

57 tests cover the punch reader, the pairing rules, the break and overtime
maths, the four output formats and every CLI exit code.

## A note on what this is

`timesheet` does arithmetic on the punches you give it. It does not know your
employment contract, your local labour rules or your payroll system, so treat
its output as a check on the numbers, not as the payroll record itself.

## License

MIT, Copyright (c) 2026 Yogesh Ramasubbu. See [LICENSE](LICENSE).

Built by [Codifyre AI](https://github.com/iamjohnyogesh-bit).
