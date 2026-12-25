# clickup-task-doctor

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/aamirtechs/clickup-task-doctor/blob/main/LICENSE) [![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](https://github.com/aamirtechs/clickup-task-doctor/issues)

A zero-dependency Python CLI that audits a ClickUp
task CSV export offline. ClickUp will happily keep an
open task three months past its due date, a parent task
closed over live subtasks, the same task name filed
twice in one list, urgent work nobody has touched in
two weeks, time spent at two and a half times the
estimate, and the same tag filed as both Bug and bug,
and nobody notices until the weekly report, the
migration, or the re-import stops adding up. ClickUp's
own views chart the data as recorded. This tool audits
the export itself for the contradictions: duplicate
task ids and names, overdue, unassigned, stale, and
very old open work, missing priorities, urgent work
going quiet, time overruns, orphaned subtasks, tag
case variants, and closed tasks still carrying a
future due date.

It runs on your own machine, in CI, or inside a cleanup
script, with no account, no API token and no network. No
workspace data leaves the machine, which matters when
the file is the whole workspace.

## Try it in your browser

No install needed:
[aamirtechs.github.io/clickup-task-doctor](https://aamirtechs.github.io/clickup-task-doctor/)
runs the same audit 100% in your browser, with the
bundled sample loaded. Nothing is uploaded.

## Install

Requires Python 3.9 or newer. No dependencies beyond the
standard library.

```bash
pip install clickup-task-doctor
```

Or run it straight from the source checkout:

```bash
python3 clickup_task_doctor.py examples/sample.csv --as-of 2026-12-25
```

## Input

One task per row, subtasks as their own rows, as ClickUp
exports a list, folder, space, or search view. ClickUp
CSV exports carry only the columns the user picked, so
the only required column is `Task ID` or `Task Name`; a
file with neither is rejected with exit 2 and the
aliases tried are listed. Optional columns the checks
use when present: `Status`, `Assignee`, `Priority`,
`Start Date`, `Due Date`, `Date Created`, `Date
Updated`, `Date Closed`, `List`, `Folder`, `Space`,
`Tags`, `Time Estimate`, `Time Spent`, `Parent ID`, and
`URL`. Extra columns, including custom fields, are
ignored, so a full export works as-is. An optional
column that is absent entirely switches its checks off
instead of flagging every row, and the report notes the
skipped checks by name.

Header matching is case-insensitive, and underscores,
hyphens, slashes, and parentheses fold to spaces, so
`Task ID`, `task_id`, and `TASK-ID` all match. Aliases
cover the export variants: `ID` or `Custom ID` for the
task id, `Title` for the name, `Assigned To`, `Deadline`,
`Created`, `Updated`, `Date Done` for the closed date,
`Parent Task`, and `Task URL`.

A task is closed when its `Status` reads as closed
(Closed, Complete, Done, Cancelled, and similar words),
or, with no Status column, when `Date Closed` is set.
Statuses are classified by the words they carry, because
status names are custom: To Do, In Progress, In Review,
Backlog, and Blocked read as open, and "Not done" reads
as open. A custom status matching neither set is treated
as open, because a custom ClickUp status is an open
status unless it is the closed one. `Tags` and
`Assignee` may be comma joined in one cell. `Parent ID`
holds the parent task id, and a parent task name is also
matched in re-saved variants that carry names instead.

Priorities read as Urgent, High, Normal, and Low, with
Highest, Critical, Medium, P0 to P3, and the numeric 1
to 4 forms mapped onto them. Time estimate and time
spent accept `2h 30m`, `90m`, `1.5h`, `2:30`, `5400s`,
`3600000ms`, a plain number read as hours, and a large
plain integer of 100000 or more read as milliseconds,
which is how the ClickUp API stores time.

Dates accept ISO 8601 with or without a timezone and
the forms workspace date formats produce, such as
`Dec 25, 2026`, `25 Dec 2026`, and `25/12/2026`.

Staleness and overdue are judged as of now by default.
`--as-of YYYY-MM-DD` pins the audit date, which is how
the bundled examples are run below so their numbers
never drift.

## Usage

```bash
# Audit a task export (exit 1 if any error is found)
python3 clickup_task_doctor.py task-export.csv

# CI gate: fail on warnings too
python3 clickup_task_doctor.py export.csv --strict

# A 14 day stale window instead of the default 30
python3 clickup_task_doctor.py export.csv --stale-days 14

# Machine-readable findings for a fixing spreadsheet
python3 clickup_task_doctor.py export.csv --format csv --out findings.csv
python3 clickup_task_doctor.py export.csv --json

# Read from stdin
cat export.csv | python3 clickup_task_doctor.py -
```

| Flag | Default | Meaning |
| --- | --- | --- |
| `csv_file` | required | ClickUp task CSV path, or `-` for stdin |
| `--format text\|json\|csv` | `text` | Report format; csv is one finding per row |
| `--json` | off | Shortcut for `--format json` |
| `--check` | off | CI gate: exit 1 when any error is found |
| `--strict` | off | Exit 1 on warnings as well as errors |
| `--fail-on error\|warning\|never` | `error` | Fail level; `--strict` and `--check` override it |
| `--stale-days DAYS` | `30` | Days with no update before an open task is stale; exactly this many counts |
| `--as-of YYYY-MM-DD` | now | Judge overdue, staleness, and future dates as of this date |
| `--verbose` | off | Show every finding, not just examples |
| `--max-examples N` | `5` | Example findings per check code in text mode |
| `--out FILE` | stdout | Write the report to a file |

Exit codes: 0 clean at the fail level, 1 findings at or
above the fail level, 2 file or usage error (missing
file, or no Task ID or Task Name column, so the file is
not a ClickUp task export).

## Example

Real output from the bundled messy sample
(`examples/sample.csv`, 33 data rows, one of them
malformed, so 32 tasks), first 52 lines:

```text
clickup-task-doctor 1.0.0
Tasks: 32  Open: 27  Closed: 5
Audit date: 2026-12-25 00:00  Stale limit: 30 days
Health score: 9/100
Errors: 24  Warnings: 26
Overdue: 7  Unassigned open: 1  Stale open: 1  Urgent/high open: 2  Time overruns: 2
Median cycle time: 11.5 days
Busiest assignee: Ana Ruiz with 8 open tasks

By status:
  to do: 20
  closed: 5
  in progress: 5
  (no status): 1
  in review: 1

By list:
  Website Relaunch: 31
  (no list): 1

By space:
  Company: 31
  (no space): 1

By priority:
  normal: 28
  (no priority): 1
  high: 1
  urgent: 1
  whenever (unknown): 1
Overdue aging:
  1-7 days: 0
  8-30 days: 5
  31-90 days: 2
  over 90 days: 0

Open tasks per assignee:
assignee              open overdue errors warnings
Ana Ruiz                 8       4      6        7
Sara Kim                 7       2      6        2
Tom Reed                 6       0      4        2
Maya Chen                5       1      5        7
(unassigned)             1       0      0        3

Per-task health table (riskiest first):
task         name                         status       priority  list             assignee         errors warnings score risk
1003         Migrate product data         to do        normal    Website Relaunch Ana Ruiz              2        2    26 HIGH
1011         Prepare board deck           to do        normal    Website Relaunch Maya Chen             2        0    20 HIGH
1004         Redesign footer              to do        normal    Website Relaunch Ana Ruiz              1        2    16 MEDIUM
1025         Reconcile invoices           to do        normal    Website Relaunch Maya Chen             1        2    16 MEDIUM
1002         Fix checkout bug             in progress  urgent    Website Relaunch Ana Ruiz              1        1    13 MEDIUM
1029         Backfill order data          closed       normal    Website Relaunch Tom Reed              1        1    13 MEDIUM
```

Every finding then prints grouped by code, with the
task id and what is wrong. The sample exits 1. Its 24
errors and 26 warnings cover nearly every check in the
tool: seven overdue open tasks with one assignee holding
four of them, a duplicate and an empty task id, an empty
name, invalid and future dates, an updated date before
the created date, a start date after the due date, a
task closed before its start date and another closed
before it was created, an open task carrying a Date
Closed, an orphaned subtask, a parent closed over an
open subtask, a task parenting itself, a severe time
overrun, an unreadable time estimate, and a malformed
row, plus warnings for stale, very old, and long overdue
open work, urgent and high priority tasks going quiet, a
duplicate open name, an unassigned task, missing due
date, priority, status, list, space, and created date,
an unknown priority, a mild time overrun, time spent
with no estimate, a closed task with an estimate but no
time logged, a closed task with a future due date and
one with no closed date, a tag filed under two cases, an
invalid URL, and due dates before the created date.

The other bundled examples:

* `examples/clean.csv`: 10 tasks, 0 errors, 0 warnings,
  health 100/100, exit 0. It covers subtasks with an open
  parent, an urgent task updated yesterday, and closed
  tasks closed on time with time logged against their
  estimates.
* `examples/warnings-only.csv`: 12 tasks, 0 errors,
  15 warnings (a stale and very old task, an unassigned
  task, a missing due date, created date, priority, list,
  and space, a duplicate open name, a tag case variant, a
  mild time overrun, time spent with no estimate, a
  closed task with an estimate but no time logged, a
  closed task with a future due date, and an urgent task
  going quiet), health 75/100, exit 0 by default and
  exit 1 with `--strict`.

All three examples run with `--as-of 2026-12-25`.

## What it checks

Errors:

* `overdue-open`: due date passed and the task is still
  open, with the days overdue. Due exactly on the audit
  date is not overdue.
* `duplicate-task-id`: the same task id exported twice,
  the classic merged export or re-import duplication.
* `empty-task-id`: a row with no task id, reported by
  its row number.
* `empty-name`: an empty name or a bare placeholder
  such as TBD, so the task cannot be searched or
  triaged by name.
* `invalid-date`, `future-date`: a created, updated,
  closed, start, or due date that does not parse, or a
  created, updated, or closed date after the audit
  date. A future start or due date is a plan, never
  flagged.
* `invalid-time`: a time estimate or time spent value
  that is not a readable duration, or is negative.
* `updated-before-created`, `closed-before-created`:
  dates that read backwards.
* `start-after-due`: scheduled to start after it is due.
* `closed-before-start`: closed before its start date.
* `open-with-closed-date`: an open status carrying a
  Date Closed, so open reports and done reports both
  claim it.
* `orphaned-subtask`: the parent matches no task in
  this export, so the subtask rolls up into nothing.
* `parent-closed-subtask-open`: the parent is closed
  but this subtask is still open, so the parent was
  closed over live work.
* `self-parent`: a task naming itself as its parent,
  so it rolls up into itself.
* `time-overrun` at twice the estimate or more: time
  spent has run to at least double the estimate, so
  the estimate or the scope was wrong. A smaller
  overrun warns instead, under the same code.
* `malformed-row`: more or fewer cells than the header,
  the sign of an unquoted comma shifting the columns.
  The row is skipped and reported.

Warnings:

* `stale-open`: open and not updated for at least
  `--stale-days` (default 30, exactly 30 counts). Falls
  back to the created date when there is no updated
  date.
* `very-old-open`: open and created at least 90 days
  before the audit date, even if it was touched
  recently.
* `long-overdue-open`: open and at least 30 days past
  its due date, on top of the overdue error, so it
  gets a decision rather than another week.
* `unassigned-open`: open with no assignee, so nobody
  owns the next step.
* `missing-due-date`: open with no due date, so nothing
  forces a decision on it.
* `missing-priority`: open with no priority, so it
  sorts below work that was triaged.
* `unknown-priority`: a priority value that is not a
  ClickUp priority, so priority reports misfile it.
* `urgent-stale`: an urgent or high priority open task
  not updated for at least 7 days, well before the
  general stale limit.
* `duplicate-name-open`: the same normalized name on
  another open task in the same list, so the list
  carries the same work twice. The first open task is
  the original; later ones are flagged against it.
  Closed duplicates are history, often recurring work,
  and never flagged.
* `time-overrun` below twice the estimate: time spent
  past the estimate, with the ratio.
* `estimate-no-time-closed`: closed with an estimate
  but no time spent, so the time was never logged or
  the work never happened.
* `spent-no-estimate`: time spent with no estimate, so
  the overrun cannot be judged.
* `missing-list`, `missing-space`: open with no list or
  space, so it sits outside every list or space view.
* `tag-case-variant`: a tag also filed under a
  different case in this export, such as Bug next to
  bug, so tag reports split the same tag in two. The
  most common spelling is canonical; tasks carrying a
  different spelling are flagged.
* `closed-future-due`: closed but the due date is
  still in the future, so the plan was never updated
  to match the finish.
* `closed-no-date`: closed with no Date Closed, so
  cycle time cannot be measured.
* `missing-status`: no status, so the task reads as
  open in every board and list view.
* `invalid-url`: a URL that does not start with
  http:// or https://, so it will not open as a link.
* `overdue-concentration`: one assignee holding more
  than half of at least four overdue tasks, at least
  three of them, so one person is the bottleneck for
  late work.
* `missing-created-date`, `due-before-created`: a task
  whose age cannot be judged, or a due date before the
  task was created.

The summary also prints open and closed counts,
overdue, unassigned, stale, urgent and high priority,
and time overrun counts, median cycle time for closed
tasks, the busiest assignee, by-status, by-list,
by-space, and by-priority breakdowns, overdue aging
buckets (1-7, 8-30, 31-90, and over 90 days), an
open-tasks-per-assignee table with overdue counts, a
per-task health table ranked riskiest first (risk score
10 per error and 3 per warning; HIGH at 20 or more,
MEDIUM at 6 or more), findings by code, and a note
naming the checks skipped because their columns are
absent from the export.

## Health score

```text
health = max(0, 100 - (100 * errors + 20 * warnings) // tasks)
```

One error per task scores 0. A clean file scores 100.
The score is a triage number for comparing exports over
time, not a grade.

## Judgment calls

* ClickUp exports carry only the columns the user
  picked, so an absent optional column switches its
  checks off and the report names the skipped checks,
  rather than flagging every row for a column nobody
  exported.
* Statuses are classified by their words, not matched
  against one board layout. A custom status the tool
  cannot read is treated as open, because a custom
  ClickUp status is an open status unless it is the
  closed one. "Not done" reads as open.
* Missing-field warnings judge open tasks only. A
  closed task with no assignee, due date, priority,
  list, or space is history; flagging it would bury
  the open work that still needs decisions.
* Duplicate names are a warning, not an error, and only
  among open tasks in the same list. Recurring work can
  share a name on purpose, so the merge decision is a
  human one.
* A time overrun warns below twice the estimate and
  errors at twice or more, because a small overrun is
  normal estimating error and a doubled one is a scope
  or logging problem.
* A plain time number reads as hours, except a large
  plain integer of 100000 or more, which reads as
  milliseconds the way the ClickUp API stores time. A
  100000 hour estimate is not a real task.
* Thresholds are inclusive: exactly 30 days silent is
  stale, exactly 90 days old is very old, exactly 7
  days silent makes urgent work urgent-stale, and
  exactly 30 days past due is long overdue. The stale
  limit is configurable with `--stale-days`.
* The audit date defaults to now, and `--as-of` pins it,
  so a scheduled export can be re-audited later with the
  same answer.

## Development

```bash
python3 -m unittest discover -s tests
```

150 tests, zero dependencies. Examples live in
`examples/` and are covered by the test suite, so the
numbers in this README cannot drift silently.

## License

MIT. Copyright (c) 2026 Amir Hussain.
