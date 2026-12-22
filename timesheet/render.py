"""Render the report as text, JSON, CSV or a single-file HTML dashboard."""

from __future__ import annotations

import csv
import datetime as dt
import html
import io
import json
from typing import Dict, List, Optional, Sequence

from . import __version__
from .hours import Report, format_hours

_CSS = """
*{box-sizing:border-box}
body{margin:0}
.brand{display:flex;align-items:center;gap:12px}
.logo{display:flex;align-items:center;justify-content:center}
.spacer{flex:1}
.toggle{font-family:inherit}
.scroll{overflow-x:auto}
table{width:100%}
th,td{text-align:left}
.mono{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
.num{font-variant-numeric:tabular-nums}

/* ---- Codifyre AI · craft pass ---------------------------------------------
   Light-first craft layer. Off-white canvas, flat white surfaces with no
   border and no shadow (separation is the surface step alone), one accent,
   Geist type with tracking that tightens as size grows, a 4/8/16/24/32/48
   spacing rhythm, pill controls, tabular numerals, visible focus.
   Codifyre name, logo and data stay as they are; only the craft changes.
   Appended after each dashboard's own CSS so it wins on equal specificity.
   -------------------------------------------------------------------------- */
:root{
  color-scheme:light;
  --canvas:#f6f6f4; --surface:#ffffff; --fill:#f0f0ee;
  --text:#0e0e0e; --secondary:#6b6b6b; --border:#e4e4e2;
  --accent:#fece00; --accent-ink:#0e0e0e; --accent-soft:rgba(254,206,0,.18);
  --ok:#1a7f37; --warn:#9a6700; --bad:#c02b1d;
  /* aliases: the dashboard CSS and markup already speak these names */
  --bg:var(--canvas); --panel:var(--surface); --panel2:var(--fill); --panel-2:var(--fill);
  --border-subtle:var(--border); --muted:var(--secondary);
  --high:#c02b1d; --medium:#9a6700; --low:#6b6b6b;
  --brand:var(--accent); --brand-2:var(--accent);
  --radius-card:24px; --radius-pill:999px; --radius-sm:12px;
  --space-1:4px; --space-2:8px; --space-3:16px; --space-4:24px; --space-5:32px; --space-6:48px;
  --shadow:none;
  --font-sans:"Geist",-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  --font-mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
}
body.dark{
  color-scheme:dark;
  --canvas:#0e0e0e; --surface:#161616; --fill:#1e1e1c;
  --text:#f6f6f4; --secondary:#9b9b96; --border:#2a2a28;
  --accent:#fece00; --accent-ink:#0e0e0e; --accent-soft:rgba(254,206,0,.2);
  --ok:#5fbf7a; --warn:#e0b341; --bad:#f2726a;
  --high:#f2726a; --medium:#e0b341; --low:#9b9b96;
  --shadow:none;
}
html,body{background:var(--canvas);}
body{
  font-family:var(--font-sans); font-size:16px; line-height:24px; letter-spacing:-.16px;
  color:var(--text); -webkit-font-smoothing:antialiased; text-rendering:optimizeLegibility;
  transition:background-color .2s ease,color .2s ease;
}
.wrap{max-width:1200px; margin:0 auto; padding:0 20px 96px;}
/* top bar: one hairline, generous air */
.topbar{display:flex; align-items:center; gap:12px; padding:28px 0 24px; border-bottom:1px solid var(--border); margin-bottom:48px;}
.brand{gap:12px;}
.logo{width:36px; height:36px; border-radius:12px; background:var(--accent); color:var(--accent-ink);
  font-size:16px; font-weight:600; letter-spacing:-.03em; box-shadow:none;}
.brand-name{font-size:16px; line-height:24px; font-weight:500; letter-spacing:-.03em;}
.brand-sub{font-size:13px; line-height:20px; color:var(--secondary); letter-spacing:-.13px;}
/* controls: pill, quiet hover, visible focus */
.toggle,.btn,button.toggle{
  border:1px solid var(--border); background:var(--surface); color:var(--text);
  border-radius:var(--radius-pill); padding:8px 16px; font-size:14px; line-height:20px;
  font-weight:500; letter-spacing:-.14px; font-family:inherit; cursor:pointer;
  transition:background-color .18s ease,border-color .18s ease,color .18s ease;
}
.toggle:hover,.btn:hover{background:var(--fill); border-color:var(--border);}
:focus-visible{outline:2px solid var(--accent); outline-offset:2px; border-radius:12px;}
/* display and section type: weight 500, tracking tightens with size */
h1{font-size:clamp(2rem,4.4vw,3.25rem); line-height:1.05; font-weight:500; letter-spacing:-.04em; margin:0 0 12px;}
.sub{color:var(--secondary); font-size:16px; line-height:24px; letter-spacing:-.16px; margin:0 0 32px; font-variant-numeric:tabular-nums;}
section{margin-bottom:48px;}
section>h2,section h2{font-size:1.5rem; line-height:1.15; font-weight:500; letter-spacing:-.03em;
  text-transform:none; color:var(--text); margin:0 0 20px;}
h3{font-size:17px; line-height:24px; font-weight:500; letter-spacing:-.03em;}
a{color:inherit; text-decoration:underline; text-underline-offset:3px; text-decoration-thickness:1px;
  text-decoration-color:var(--border);}
a:hover{text-decoration-color:var(--text);}
/* stat cards: flat white on off-white, no border, no shadow */
.grid{display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:16px; margin-bottom:48px;}
@media (max-width:900px){.grid{grid-template-columns:repeat(2,minmax(0,1fr));}}
.card,.panel,.group,.issue,.day,.stat{
  background:var(--surface); border:none; border-radius:var(--radius-card); box-shadow:none;
}
.card{padding:24px 24px 22px;}
.card .k{font-size:11px; line-height:16px; font-weight:600; text-transform:uppercase; letter-spacing:.09em; color:var(--secondary);}
.card .v{font-size:2rem; line-height:1.1; font-weight:500; letter-spacing:-.03em; margin:12px 0 4px; font-variant-numeric:tabular-nums;}
.card .n{font-size:13px; line-height:20px; color:var(--secondary); letter-spacing:-.13px; overflow-wrap:anywhere;}
/* panels */
.panel{overflow:hidden; margin-bottom:16px;}
.panel h3{margin:0; padding:20px 24px; background:transparent; border-bottom:1px solid var(--border);
  display:flex; gap:12px; align-items:center; flex-wrap:wrap;}
.panel h3 .muted{color:var(--secondary); font-weight:400; font-size:13px; line-height:20px; letter-spacing:-.13px;}
/* tables: hairline rows, tabular figures, no vertical rules */
table{width:100%; border-collapse:collapse; font-size:14px; line-height:22px;}
th,td{text-align:left; padding:12px 24px; border-bottom:1px solid var(--border); white-space:nowrap;
  font-variant-numeric:tabular-nums;}
th{background:transparent; color:var(--secondary); font-size:11px; line-height:16px; font-weight:600;
  text-transform:uppercase; letter-spacing:.09em; border-bottom:1px solid var(--border);}
tbody tr{transition:background-color .15s ease;}
tbody tr:hover td{background:var(--fill);}
tbody tr:last-child td{border-bottom:none;}
.mono,code,pre{font-family:var(--font-mono);}
td.mono{font-size:13px; letter-spacing:-.1px;}
.note{padding:12px 24px; color:var(--secondary); font-size:13px; line-height:20px; letter-spacing:-.13px;
  border-top:1px solid var(--border);}
.panel>.note:first-child{border-top:none;}
.sample{border-top:1px solid var(--border);}
/* pills */
.tag,.badge,.chip{display:inline-flex; align-items:center; height:22px; padding:0 10px;
  border-radius:var(--radius-pill); border:none; background:var(--fill); color:var(--text);
  font-size:11px; line-height:16px; font-weight:500; letter-spacing:.02em; text-transform:none;}
.tag.pk{background:var(--accent); color:var(--accent-ink); font-weight:600; letter-spacing:.04em;}
.badge.high{background:rgba(192,43,29,.12); color:var(--high);}
.badge.medium{background:rgba(154,103,0,.12); color:var(--medium);}
.badge.low{background:var(--fill); color:var(--secondary);}
.chip{background:var(--fill); color:var(--text);}
.null{color:var(--secondary); font-style:normal;}
.scroll{overflow-x:auto;}
.track,.bar,.meter{border-radius:var(--radius-pill); background:var(--fill); overflow:hidden;}
.track>i,.bar>i,.meter>i{border-radius:var(--radius-pill);}
footer{border-top:1px solid var(--border); color:var(--secondary); font-size:13px; line-height:20px;
  letter-spacing:-.13px; padding-top:24px; margin-top:8px;}
.empty,.empty-state{color:var(--secondary); padding:24px;}
@media (max-width:640px){
  .wrap{padding:0 16px 64px;}
  .topbar{padding:20px 0 16px; margin-bottom:32px;}
  .grid{grid-template-columns:repeat(2,minmax(0,1fr)); gap:12px; margin-bottom:32px;}
  .card{padding:20px; border-radius:20px;}
  .card .v{font-size:1.65rem; margin:8px 0 2px;}
  .panel{border-radius:20px;}
  .panel h3{padding:16px;}
  th,td{padding:10px 16px;}
  .note{padding:10px 16px;}
  section{margin-bottom:32px;}
}
@media (prefers-reduced-motion:reduce){*{transition:none !important; animation:none !important;}}
"""

_JS = """
(function(){var KEY='codifyre-timesheet-theme';var btn=document.getElementById('theme-toggle');
try{if(window.localStorage.getItem(KEY)==='dark'){document.body.classList.add('dark');}}catch(e){}
function label(){btn.textContent=document.body.classList.contains('dark')?'Light mode':'Dark mode';}
label();
btn.addEventListener('click',function(){var dark=document.body.classList.toggle('dark');
try{window.localStorage.setItem(KEY,dark?'dark':'light');}catch(e){}label();});})();
"""


def _esc(value: object) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def render_text(report: Report) -> str:
    lines = [f"timesheet {__version__}"]
    lines.append(
        f"{len(report.shifts)} shifts, {len(report.weeks)} person-weeks, "
        f"{format_hours(report.total_minutes)} total, {format_hours(report.overtime_minutes)} overtime"
    )
    if report.settings.break_minutes:
        lines.append(
            f"breaks: {report.settings.break_minutes} min on shifts longer than "
            f"{format_hours(report.settings.break_after_minutes)}"
        )
    if report.settings.round_minutes:
        lines.append(f"rounding: nearest {report.settings.round_minutes} min")

    current = None
    for week in report.weeks:
        if week.person != current:
            current = week.person
            lines.append("")
            lines.append(current)
        lines.append(
            f"  week of {week.week_start:%Y-%m-%d}  total {format_hours(week.total_minutes)}"
            f"  regular {format_hours(week.regular_minutes)}"
            f"  overtime {format_hours(week.overtime_minutes)}  ({len(week.shifts)} shifts)"
        )

    projects = report.projects()
    if projects:
        lines.append("")
        lines.append("projects")
        for name, minutes in projects:
            lines.append(f"  {name:<20} {format_hours(minutes)}")

    if report.problems:
        lines.append("")
        lines.append(f"problems ({len(report.problems)})")
        for problem in report.problems:
            lines.append(f"  {problem}")
    return "\n".join(lines)


def render_json(report: Report) -> str:
    payload = {
        "tool": "timesheet",
        "version": __version__,
        "settings": {
            "break_minutes": report.settings.break_minutes,
            "break_after_minutes": report.settings.break_after_minutes,
            "round_minutes": report.settings.round_minutes,
            "overtime_after_hours": report.settings.overtime_after_hours,
        },
        "totals": {
            "shifts": len(report.shifts),
            "minutes": report.total_minutes,
            "hours": round(report.total_hours, 2),
            "overtime_minutes": report.overtime_minutes,
        },
        "weeks": [
            {
                "person": week.person,
                "week_start": week.week_start.isoformat(),
                "total_minutes": week.total_minutes,
                "regular_minutes": week.regular_minutes,
                "overtime_minutes": week.overtime_minutes,
                "shifts": [
                    {
                        "project": item.shift.project,
                        "start": item.shift.start.isoformat(sep=" "),
                        "end": item.shift.end.isoformat(sep=" "),
                        "raw_minutes": item.raw_minutes,
                        "break_minutes": item.break_minutes,
                        "paid_minutes": item.paid_minutes,
                    }
                    for item in week.shifts
                ],
            }
            for week in report.weeks
        ],
        "projects": [{"project": name, "minutes": minutes} for name, minutes in report.projects()],
        "problems": list(report.problems),
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def render_csv(report: Report) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["person", "week_start", "project", "start", "end", "raw_minutes", "break_minutes", "paid_minutes"])
    for week in report.weeks:
        for item in week.shifts:
            writer.writerow([
                week.person,
                week.week_start.isoformat(),
                item.shift.project,
                item.shift.start.strftime("%Y-%m-%d %H:%M"),
                item.shift.end.strftime("%Y-%m-%d %H:%M"),
                item.raw_minutes,
                item.break_minutes,
                item.paid_minutes,
            ])
    return buffer.getvalue()


def _table(headers: Sequence[str], rows: Sequence[Sequence[str]], empty: str) -> str:
    if not rows:
        return f'<div class="note">{_esc(empty)}</div>'
    head = "".join(f"<th>{_esc(name)}</th>" for name in headers)
    body = "".join("<tr>" + "".join(f"<td>{_esc(value)}</td>" for value in row) + "</tr>" for row in rows)
    return (
        '<div class="scroll sample"><table><thead><tr>' + head
        + "</tr></thead><tbody>" + body + "</tbody></table></div>"
    )


def build_html(report: Report, source: str = "", generated_at: Optional[dt.datetime] = None) -> str:
    """Self-contained HTML dashboard: light by default, dark with a toggle."""

    stamp = generated_at or dt.datetime.now()
    cards = [
        ("Total", format_hours(report.total_minutes), f"{len(report.shifts)} shifts"),
        ("Regular", format_hours(report.total_minutes - report.overtime_minutes), "inside the overtime limit"),
        ("Overtime", format_hours(report.overtime_minutes), f"after {report.settings.overtime_after_hours:g} h a week"),
        ("People", str(len(report.people())), f"{len(report.weeks)} person-weeks"),
    ]
    card_html = "".join(
        '<div class="card"><div class="k">' + _esc(k) + '</div><div class="v">' + _esc(v)
        + '</div><div class="n">' + _esc(n) + "</div></div>"
        for k, v, n in cards
    )

    week_rows = [
        [week.person, f"{week.week_start:%Y-%m-%d}", format_hours(week.total_minutes),
         format_hours(week.regular_minutes), format_hours(week.overtime_minutes), str(len(week.shifts))]
        for week in report.weeks
    ]
    week_panel = (
        '<div class="panel"><h3>By person and week<span class="tag">' + _esc(str(len(week_rows))) + "</span></h3>"
        + _table(["person", "week of", "total", "regular", "overtime", "shifts"], week_rows, "No complete shifts.")
        + "</div>"
    )

    shift_rows = [
        [item.shift.person, item.shift.project, item.shift.start.strftime("%Y-%m-%d %H:%M"),
         item.shift.end.strftime("%Y-%m-%d %H:%M"), format_hours(item.raw_minutes),
         format_hours(item.paid_minutes)]
        for week in report.weeks for item in week.shifts
    ]
    shift_panel = (
        '<div class="panel"><h3>Shifts<span class="tag">' + _esc(str(len(shift_rows))) + "</span></h3>"
        + _table(["person", "project", "in", "out", "on the clock", "paid"], shift_rows, "No complete shifts.")
        + "</div>"
    )

    project_rows = [[name, format_hours(minutes)] for name, minutes in report.projects()]
    project_panel = (
        '<div class="panel"><h3>Projects<span class="tag">' + _esc(str(len(project_rows))) + "</span></h3>"
        + _table(["project", "paid"], project_rows, "No projects.")
        + "</div>"
    )

    problem_panel = ""
    if report.problems:
        items = "".join('<div class="note">' + _esc(problem) + "</div>" for problem in report.problems)
        problem_panel = (
            '<section><h2>Problems<span class="tag">' + _esc(str(len(report.problems)))
            + "</span></h2><div class=\"panel\">" + items + "</div></section>"
        )

    head = (
        "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<meta name="color-scheme" content="light dark">\n'
        "<title>timesheet - hours and overtime</title>\n"
        '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
        '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
        '<link href="https://fonts.googleapis.com/css2?family=Geist:wght@400..800&display=swap" rel="stylesheet">\n'
        "<style>" + _CSS + "</style>\n</head>\n<body>\n"
    )
    body = (
        '<div class="wrap">'
        '<div class="topbar"><div class="brand"><div class="logo">C</div>'
        '<div><div class="brand-name">Codifyre AI</div>'
        '<div class="brand-sub">timesheet ' + _esc(__version__) + "</div></div></div>"
        '<div class="spacer"></div>'
        '<button class="toggle" id="theme-toggle" type="button">Dark mode</button></div>'
        "<h1>Hours and overtime</h1>"
        '<p class="sub">' + (_esc(source) + " &middot; " if source else "") + "generated "
        + _esc(stamp.strftime("%Y-%m-%d %H:%M")) + "</p>"
        '<div class="grid">' + card_html + "</div>"
        "<section><h2>Totals</h2>" + week_panel + project_panel + "</section>"
        "<section><h2>Shifts</h2>" + shift_panel + "</section>"
        + problem_panel
        + "<footer>Built by Codifyre AI &middot; timesheet " + _esc(__version__)
        + " &middot; MIT licensed &middot; read-only: the punch log is never modified.</footer>"
        "</div>"
    )
    return head + body + "\n<script>" + _JS + "</script>\n</body>\n</html>\n"
