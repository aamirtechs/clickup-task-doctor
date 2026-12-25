# Good first issues

Seeded issues for new contributors. File each one on GitHub with
the `good first issue` and `help wanted` labels.

## 1. Flag dependencies that match no task

Title: Flag orphaned and self dependencies from a Dependencies column

Description: ClickUp workspaces that use task
dependencies export them as a Dependencies or Waiting
On column holding task ids or names, comma joined
when there are several, and the audit currently
ignores that column like every other extra column.
When such a column is present, flag a dependency
that matches no task in the export as an
`orphaned-dependency` error, the same way an
orphaned subtask is already flagged, and flag a
task that depends on itself as a
`self-dependency` error. A dependency on a task
that is in the export is normal planning and stays
unflagged, open or closed.

Difficulty: Medium

Acceptance criteria: a fixture with a Dependencies
column flags the orphaned and self dependencies as
errors and leaves a valid dependency alone; files
without the column report exactly as before; the
three bundled examples report exactly as before;
tests cover the orphaned, self, valid, comma
joined, and absent-column cases.

## 2. Add a second-file diff mode

Title: Add a diff mode comparing two task exports

Description: Add a `--diff OLD.csv` flag that compares
two exports by task id and reports tasks added, tasks
removed, and tasks whose assignee, status, priority,
due date, or closed state changed since the old
export. A weekly workspace clean then answers "what
got done, what went stale, and what did the cleanup
actually close" without a spreadsheet VLOOKUP
session. The normal audit of the new file still runs.

Difficulty: Medium

Acceptance criteria: diffing the sample against the
clean file lists the added and removed task ids; an
assignee or status change on a shared id is reported
with old and new values; JSON gains a `diff` block;
running without `--diff` is byte-identical to today;
tests cover added, removed, changed and unchanged.

## 3. Report hygiene by list and by space

Title: Break stale, overdue and unassigned counts down by list and space

Description: The summary counts tasks by status, list,
space, and priority, and counts stale, overdue, and
unassigned tasks overall, but not where they live, so
one neglected list or one rotting space hides inside
the total. Report per list and per space: open tasks,
stale, overdue, and unassigned, in the text and JSON
reports. That is the table that decides which list
owner to fix first.

Difficulty: Easy

Acceptance criteria: a fixture with two lists reports
the exact per-list counts; files without the columns
report exactly as before; JSON gains `by_list_hygiene`
and `by_space_hygiene` blocks only when the columns
exist; tests cover the two-list fixture and the
absent columns.

## 4. Check points and custom field columns

Title: Flag open tasks with no points from a Points custom field

Description: Many workspaces carry a Points or story
points custom field, which exports as its own column,
and the audit currently ignores it like every other
custom field. When a Points column is present, warn
on open tasks with a blank or zero points value, so
sprint planning does not silently treat unsized work
as free, and warn on a points value that is not a
number rather than guessing at it, matching how
priority and time values are handled.

Difficulty: Easy

Acceptance criteria: a fixture with a Points column
flags the blank points task as a warning and leaves
the sized task alone; files without the column report
exactly as before; the three bundled examples report
exactly as before; tests cover the blank, zero,
non-numeric, and absent-column cases.
