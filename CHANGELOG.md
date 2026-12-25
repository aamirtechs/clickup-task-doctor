# Changelog

## 1.0.0 - 2026-12-25

Initial release.

* Offline audit of one ClickUp task CSV export, one
  task per row, subtasks as their own rows. ClickUp
  exports carry only the columns the user picked, so
  only the Task ID or Task Name column is required; a
  file with neither is rejected with exit 2 and the
  aliases tried are listed. Header matching is
  case-insensitive and folds underscores, hyphens,
  slashes, and parentheses to spaces, so task_id and
  TASK-ID match. Aliases cover list, folder, space,
  and search view export variants. Absent optional
  columns switch their checks off and the report
  names the skipped checks. Custom field columns are
  ignored.
* A task is closed when its Status reads as closed,
  or, with no Status column, when Date Closed is set.
  Statuses are classified by the words they carry
  (Closed, Complete, Done, Cancelled read as closed;
  To Do, In Progress, In Review, Backlog read as open;
  Not done reads as open), because status names are
  custom. An unrecognised custom status is treated as
  open. Tags and assignees may be comma joined in one
  cell. Parent ID holds the parent task id; a parent
  task name is also matched.
* Priorities read as Urgent, High, Normal, and Low,
  with Highest, Critical, Medium, P0 to P3, and the
  numeric 1 to 4 forms mapped onto them. Time
  estimate and time spent accept 2h 30m, 90m, 1.5h,
  2:30, 5400s, 3600000ms, a plain number read as
  hours, and a large plain integer of 100000 or more
  read as milliseconds.
* Errors: overdue open tasks with days overdue,
  duplicate and empty task ids, empty or placeholder
  names, invalid dates, future created, updated, or
  closed dates (future start and due dates are plans,
  never flagged), invalid time values, updated or
  closed before created, start after due, closed
  before start, an open status carrying a Date
  Closed, orphaned subtasks, parents closed over open
  subtasks, self-parent tasks, time spent at twice
  the estimate or more, malformed rows.
* Warnings: stale open tasks (not updated for at
  least `--stale-days`, default 30, exactly 30
  counts), very old open tasks (created at least 90
  days ago), long overdue open tasks (at least 30
  days past due), unassigned open tasks, open tasks
  with no due date, priority, list, or space, unknown
  priority values, urgent and high priority tasks not
  updated for at least 7 days, duplicate open names
  in the same list, time overruns below twice the
  estimate, closed tasks with an estimate but no time
  spent, time spent with no estimate, tag case
  variants such as Bug next to bug, closed tasks
  with a future due date or no Date Closed, missing
  statuses, invalid URLs, one assignee holding more
  than half of the overdue work, missing created
  dates, due dates before created dates.
* Dates accept ISO 8601 with or without a timezone
  and the forms workspace date formats produce, such
  as Dec 25, 2026 and 25/12/2026.
* Report: tasks, open and closed counts, health score
  (100 minus (100 times errors plus 20 times
  warnings) divided by tasks, floored at 0), audit
  date and stale limit, overdue, unassigned, stale,
  urgent and high priority, and time overrun counts,
  median cycle time, busiest assignee, by-status,
  by-list, by-space, and by-priority breakdowns,
  overdue aging buckets, open tasks per assignee with
  overdue counts, per-task health table ranked
  riskiest first, findings by code, findings grouped
  by code, and a note naming skipped checks.
* Flags: `--format text|json|csv`, `--json`,
  `--check`, `--strict`, `--fail-on error|warning|never`,
  `--stale-days`, `--as-of`, `--verbose`,
  `--max-examples`, `--out`. Exit codes 0 clean at the
  fail level, 1 findings at or above it, 2 file or
  usage error.
* Examples: `examples/clean.csv` (10 tasks, health
  100, exit 0), `examples/warnings-only.csv` (12
  tasks, 0 errors, 15 warnings, health 75, exit 0 by
  default and 1 with `--strict`), `examples/sample.csv`
  (33 data rows, one malformed, 32 tasks, 24 errors,
  26 warnings, health 9, exit 1), all run with
  `--as-of 2026-12-25`.
* Judgment calls: absent columns switch checks off
  and are named in the report; statuses classified by
  their words, unknown custom statuses read as open;
  missing-field warnings judge open tasks only;
  duplicate names warn and only among open tasks in
  the same list; a time overrun warns below twice the
  estimate and errors at twice or more; a large plain
  time integer reads as milliseconds.
* Browser demo: `index.html` runs the same audit 100%
  in the browser with the bundled sample preloaded at
  the pinned audit date 2026-12-25, matching the CLI
  output. Nothing is uploaded.
* Zero dependencies, Python 3.9 or newer. 150 tests.
