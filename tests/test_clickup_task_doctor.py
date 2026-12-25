"""Tests for clickup_task_doctor."""

import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import clickup_task_doctor as doctor

AS_OF = datetime(2026, 12, 25, tzinfo=timezone.utc)
EXAMPLES = os.path.join(os.path.dirname(__file__), "..", "examples")

HEADER = ["Task ID", "Task Name", "Status", "Assignee",
          "Priority", "Start Date", "Due Date",
          "Date Created", "Date Updated", "Date Closed",
          "List", "Folder", "Space", "Tags",
          "Time Estimate", "Time Spent", "Parent ID",
          "URL"]
HEADER_LINE = ",".join(HEADER)
KEYS = ["task_id", "name", "status", "assignee",
        "priority", "start", "due", "created",
        "updated", "closed", "list", "folder", "space",
        "tags", "estimate", "spent", "parent", "url"]


def make_row(**overrides):
    """One clean open task row, with field overrides."""
    row = {
        "task_id": "1001", "name": "Fix login redirect",
        "status": "in progress", "assignee": "Sara Kim",
        "priority": "normal", "start": "2026-12-10",
        "due": "2027-01-10", "created": "2026-12-10",
        "updated": "2026-12-22", "closed": "",
        "list": "Website Relaunch", "folder": "Marketing",
        "space": "Company", "tags": "bug",
        "estimate": "4h", "spent": "1h", "parent": "",
        "url": "https://app.clickup.com/t/1001",
    }
    row.update(overrides)
    out = []
    for key in KEYS:
        value = str(row[key])
        if "," in value or '"' in value:
            value = '"%s"' % value.replace('"', '""')
        out.append(value)
    return ",".join(out)


def audit_text(text, **opt_overrides):
    opts = doctor.default_opts()
    opts.update(opt_overrides)
    tasks, findings = doctor.parse_csv_text(text, AS_OF)
    findings.extend(doctor.audit(tasks, AS_OF, opts))
    return tasks, findings


def audit_rows(rows, **opt_overrides):
    return audit_text(HEADER_LINE + "\n"
                      + "\n".join(rows) + "\n",
                      **opt_overrides)


def codes(findings):
    return [item.code for item in findings]


def run_cli(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = doctor.main(argv)
    return code, out.getvalue(), err.getvalue()


class TestParsingHelpers(unittest.TestCase):
    def test_parse_timestamp_iso_z(self):
        parsed = doctor.parse_timestamp("2026-12-12T09:30:00Z")
        self.assertEqual(parsed.hour, 9)
        self.assertEqual(parsed.tzinfo, timezone.utc)

    def test_parse_timestamp_iso_offset(self):
        parsed = doctor.parse_timestamp(
            "2026-12-12T09:30:00+02:00")
        self.assertEqual(
            parsed.utcoffset().total_seconds(), 7200)

    def test_parse_timestamp_space_form(self):
        parsed = doctor.parse_timestamp("2026-12-12 09:30")
        self.assertEqual((parsed.day, parsed.minute), (12, 30))

    def test_parse_timestamp_date_only(self):
        self.assertEqual(
            doctor.parse_timestamp("2026-12-12").hour, 0)

    def test_parse_timestamp_us_long_form(self):
        parsed = doctor.parse_timestamp("Dec 25, 2026")
        self.assertEqual((parsed.month, parsed.day), (12, 25))

    def test_parse_timestamp_full_month(self):
        parsed = doctor.parse_timestamp("December 25, 2026")
        self.assertEqual((parsed.month, parsed.day), (12, 25))

    def test_parse_timestamp_day_month_year(self):
        parsed = doctor.parse_timestamp("25 Dec 2026")
        self.assertEqual((parsed.month, parsed.day), (12, 25))

    def test_parse_timestamp_slash_day_first(self):
        parsed = doctor.parse_timestamp("25/12/2026")
        self.assertEqual((parsed.month, parsed.day), (12, 25))

    def test_parse_timestamp_slash_month_first(self):
        parsed = doctor.parse_timestamp("12/25/2026")
        self.assertEqual((parsed.month, parsed.day), (12, 25))

    def test_parse_timestamp_invalid(self):
        self.assertIsNone(doctor.parse_timestamp("not-a-date"))
        self.assertIsNone(doctor.parse_timestamp(""))
        self.assertIsNone(doctor.parse_timestamp(None))

    def test_normalize_header(self):
        self.assertEqual(
            doctor.normalize_header("Task ID"), "task id")
        self.assertEqual(
            doctor.normalize_header("TASK-ID"), "task id")
        self.assertEqual(
            doctor.normalize_header("task_id"), "task id")
        self.assertEqual(
            doctor.normalize_header("Parent Task"),
            "parent task")

    def test_normalize_name(self):
        self.assertEqual(
            doctor.normalize_name("Fix LOGIN-redirect!"),
            "fixloginredirect")
        self.assertEqual(doctor.normalize_name(None), "")

    def test_placeholder_names(self):
        for name in ("", "TBD", "untitled", "New Task"):
            self.assertTrue(doctor.is_placeholder_name(name))
        self.assertFalse(
            doctor.is_placeholder_name("Fix login"))

    def test_classify_status_open(self):
        for status in ("to do", "in progress", "in review",
                       "backlog", "blocked"):
            self.assertEqual(
                doctor.classify_status(status), "open")

    def test_classify_status_closed(self):
        for status in ("closed", "complete", "done",
                       "cancelled"):
            self.assertEqual(
                doctor.classify_status(status), "closed")

    def test_classify_status_not_done_is_open(self):
        self.assertEqual(
            doctor.classify_status("Not done"), "open")

    def test_classify_status_unknown_and_missing(self):
        self.assertEqual(
            doctor.classify_status("frobnicate"), "unknown")
        self.assertEqual(doctor.classify_status(""), "missing")
        self.assertEqual(
            doctor.classify_status(None), "missing")

    def test_parse_priority_words(self):
        self.assertEqual(doctor.parse_priority("Urgent"),
                         "urgent")
        self.assertEqual(doctor.parse_priority("high"), "high")
        self.assertEqual(doctor.parse_priority("Normal"),
                         "normal")
        self.assertEqual(doctor.parse_priority("low"), "low")

    def test_parse_priority_aliases(self):
        self.assertEqual(doctor.parse_priority("critical"),
                         "urgent")
        self.assertEqual(doctor.parse_priority("medium"),
                         "normal")
        self.assertEqual(doctor.parse_priority("P1"), "high")

    def test_parse_priority_numeric(self):
        self.assertEqual(doctor.parse_priority("1"), "urgent")
        self.assertEqual(doctor.parse_priority("4"), "low")
        self.assertEqual(doctor.parse_priority("2.0"), "high")

    def test_parse_priority_unknown(self):
        self.assertIsNone(doctor.parse_priority("whenever"))
        self.assertIsNone(doctor.parse_priority(""))
        self.assertIsNone(doctor.parse_priority(None))

    def test_parse_duration_hours_minutes(self):
        self.assertEqual(
            doctor.parse_duration_hours("2h 30m"), 2.5)

    def test_parse_duration_single_units(self):
        self.assertEqual(doctor.parse_duration_hours("2h"), 2)
        self.assertEqual(doctor.parse_duration_hours("90m"), 1.5)
        self.assertEqual(
            doctor.parse_duration_hours("1.5h"), 1.5)

    def test_parse_duration_colon(self):
        self.assertEqual(
            doctor.parse_duration_hours("2:30"), 2.5)

    def test_parse_duration_seconds_and_ms(self):
        self.assertEqual(
            doctor.parse_duration_hours("5400s"), 1.5)
        self.assertEqual(
            doctor.parse_duration_hours("3600000ms"), 1)

    def test_parse_duration_plain_hours(self):
        self.assertEqual(doctor.parse_duration_hours("3"), 3)
        self.assertEqual(doctor.parse_duration_hours("0"), 0)

    def test_parse_duration_plain_milliseconds(self):
        self.assertEqual(
            doctor.parse_duration_hours("7200000"), 2)

    def test_parse_duration_invalid(self):
        self.assertIsNone(doctor.parse_duration_hours("soon"))
        self.assertIsNone(doctor.parse_duration_hours(""))
        self.assertIsNone(doctor.parse_duration_hours(None))
        self.assertIsNone(doctor.parse_duration_hours("2x"))

    def test_parse_duration_negative(self):
        self.assertLess(doctor.parse_duration_hours("-2h"), 0)

    def test_format_hours(self):
        self.assertEqual(doctor.format_hours(4), "4h")
        self.assertEqual(doctor.format_hours(1.5), "1.5h")
        self.assertEqual(doctor.format_hours(None), "none")

    def test_person_is_missing(self):
        self.assertTrue(doctor.person_is_missing(""))
        self.assertTrue(doctor.person_is_missing("Unassigned"))
        self.assertFalse(doctor.person_is_missing("Sara Kim"))
        self.assertFalse(
            doctor.person_is_missing("Sara Kim, Tom Reed"))

    def test_split_list_cell(self):
        self.assertEqual(doctor.split_list_cell("bug, backend"),
                         ["bug", "backend"])
        self.assertEqual(doctor.split_list_cell("a; b"),
                         ["a", "b"])
        self.assertEqual(doctor.split_list_cell(""), [])


class TestParsing(unittest.TestCase):
    def test_clean_row_no_findings(self):
        tasks, findings = audit_rows([make_row()])
        self.assertEqual(len(tasks), 1)
        self.assertEqual(findings, [])

    def test_header_aliases(self):
        text = ("id,title,state,assigned to,deadline,"
                "created,updated\n"
                "1,Fix bug,to do,Sara Kim,2027-01-10,"
                "2026-12-10,2026-12-22\n")
        tasks, findings = audit_text(text)
        self.assertEqual(tasks[0]["name"], "Fix bug")
        self.assertEqual(findings, [])

    def test_underscore_headers(self):
        text = ("task_id,task_name,status,due_date\n"
                "1,Fix bug,to do,2027-01-10\n")
        tasks, findings = audit_text(text)
        self.assertEqual(len(tasks), 1)
        self.assertEqual(findings, [])

    def test_no_id_or_name_column_rejected(self):
        with self.assertRaises(ValueError):
            doctor.parse_csv_text("foo,bar\n1,2\n", AS_OF)

    def test_empty_file_rejected(self):
        with self.assertRaises(ValueError):
            doctor.parse_csv_text("", AS_OF)

    def test_name_only_file_accepted(self):
        tasks, findings = audit_text(
            "Task Name,Status\nFix bug,to do\n")
        self.assertEqual(len(tasks), 1)
        self.assertEqual(findings, [])

    def test_malformed_row_skipped(self):
        tasks, findings = audit_rows(
            [make_row(), "1002,Broken"])
        self.assertEqual(len(tasks), 1)
        self.assertIn("malformed-row", codes(findings))

    def test_blank_rows_ignored(self):
        tasks, findings = audit_text(
            HEADER_LINE + "\n\n" + make_row() + "\n\n")
        self.assertEqual(len(tasks), 1)
        self.assertEqual(findings, [])

    def test_duplicate_task_id(self):
        _, findings = audit_rows(
            [make_row(), make_row(name="Other task")])
        self.assertIn("duplicate-task-id", codes(findings))

    def test_empty_task_id(self):
        _, findings = audit_rows([make_row(task_id="")])
        self.assertIn("empty-task-id", codes(findings))

    def test_empty_name(self):
        _, findings = audit_rows([make_row(name="")])
        self.assertIn("empty-name", codes(findings))

    def test_placeholder_name(self):
        _, findings = audit_rows([make_row(name="TBD")])
        self.assertIn("empty-name", codes(findings))

    def test_invalid_date(self):
        _, findings = audit_rows([make_row(due="not-a-date")])
        self.assertIn("invalid-date", codes(findings))

    def test_future_created_date(self):
        _, findings = audit_rows([make_row(
            created="2027-01-05", updated="2027-01-06")])
        self.assertEqual(codes(findings).count("future-date"),
                         2)

    def test_future_due_date_is_plan(self):
        _, findings = audit_rows([make_row(due="2027-06-01")])
        self.assertNotIn("future-date", codes(findings))

    def test_future_start_date_is_plan(self):
        _, findings = audit_rows([make_row(
            start="2027-01-01", due="2027-02-01")])
        self.assertEqual(findings, [])

    def test_invalid_time(self):
        _, findings = audit_rows([make_row(estimate="soon")])
        self.assertIn("invalid-time", codes(findings))

    def test_negative_time(self):
        _, findings = audit_rows([make_row(spent="-2h")])
        self.assertIn("invalid-time", codes(findings))

    def test_custom_columns_ignored(self):
        text = HEADER_LINE + ",Sprint Points\n" \
            + make_row() + ",5\n"
        tasks, findings = audit_text(text)
        self.assertEqual(findings, [])

    def test_quoted_tags_with_commas(self):
        tasks, findings = audit_rows(
            [make_row(tags="bug, backend")])
        self.assertEqual(tasks[0]["tags"], ["bug", "backend"])
        self.assertEqual(findings, [])

    def test_bom_header(self):
        tasks, _ = audit_text(
            "\ufeff" + HEADER_LINE + "\n" + make_row() + "\n")
        self.assertEqual(len(tasks), 1)


class TestStatusAndDates(unittest.TestCase):
    def test_closed_status(self):
        tasks, _ = audit_rows([make_row(
            status="closed", closed="2026-12-20",
            due="2026-12-22")])
        self.assertTrue(tasks[0]["is_closed"])

    def test_unknown_status_reads_open(self):
        tasks, findings = audit_rows(
            [make_row(status="frobnicate")])
        self.assertFalse(tasks[0]["is_closed"])
        self.assertEqual(findings, [])

    def test_missing_status_warns(self):
        _, findings = audit_rows([make_row(status="")])
        self.assertIn("missing-status", codes(findings))

    def test_no_status_column_uses_closed_date(self):
        text = ("Task ID,Task Name,Date Closed\n"
                "1,Fix bug,2026-12-20\n"
                "2,Other task,\n")
        tasks, _ = audit_text(text)
        self.assertTrue(tasks[0]["is_closed"])
        self.assertFalse(tasks[1]["is_closed"])

    def test_open_with_closed_date(self):
        _, findings = audit_rows(
            [make_row(closed="2026-12-20")])
        self.assertIn("open-with-closed-date",
                      codes(findings))

    def test_closed_no_date(self):
        _, findings = audit_rows([make_row(
            status="closed", due="2026-12-22")])
        self.assertIn("closed-no-date", codes(findings))

    def test_closed_future_due(self):
        _, findings = audit_rows([make_row(
            status="closed", closed="2026-12-20",
            due="2027-02-01", spent="4h")])
        self.assertIn("closed-future-due", codes(findings))

    def test_closed_due_today_not_future(self):
        _, findings = audit_rows([make_row(
            status="closed", closed="2026-12-20",
            due="2026-12-25", spent="4h")])
        self.assertNotIn("closed-future-due",
                         codes(findings))

    def test_updated_before_created(self):
        _, findings = audit_rows([make_row(
            created="2026-12-15", updated="2026-12-10")])
        self.assertIn("updated-before-created",
                      codes(findings))

    def test_closed_before_created(self):
        _, findings = audit_rows([make_row(
            status="closed", created="2026-12-10",
            updated="2026-12-12", closed="2026-12-05",
            due="2026-12-20", spent="4h")])
        self.assertIn("closed-before-created",
                      codes(findings))

    def test_start_after_due(self):
        _, findings = audit_rows([make_row(
            start="2027-01-20", due="2027-01-10")])
        self.assertIn("start-after-due", codes(findings))

    def test_start_equal_due_ok(self):
        _, findings = audit_rows([make_row(
            start="2027-01-10", due="2027-01-10")])
        self.assertEqual(findings, [])

    def test_closed_before_start(self):
        _, findings = audit_rows([make_row(
            status="closed", start="2026-12-20",
            closed="2026-12-18", due="2026-12-22",
            spent="4h")])
        self.assertIn("closed-before-start", codes(findings))

    def test_due_before_created(self):
        _, findings = audit_rows([make_row(
            created="2026-12-10", due="2026-12-01",
            status="closed", closed="2026-12-20",
            spent="4h")])
        self.assertIn("due-before-created", codes(findings))

    def test_missing_created_date(self):
        _, findings = audit_rows([make_row(created="")])
        self.assertIn("missing-created-date",
                      codes(findings))


class TestOpenHygiene(unittest.TestCase):
    def test_overdue_open(self):
        _, findings = audit_rows([make_row(due="2026-12-10")])
        self.assertIn("overdue-open", codes(findings))

    def test_due_on_audit_date_not_overdue(self):
        _, findings = audit_rows([make_row(due="2026-12-25")])
        self.assertNotIn("overdue-open", codes(findings))

    def test_closed_past_due_not_overdue(self):
        _, findings = audit_rows([make_row(
            status="closed", closed="2026-12-20",
            due="2026-12-10", spent="4h")])
        self.assertNotIn("overdue-open", codes(findings))

    def test_long_overdue_at_30_days(self):
        _, findings = audit_rows([make_row(due="2026-11-25")])
        self.assertIn("long-overdue-open", codes(findings))

    def test_long_overdue_not_at_29_days(self):
        _, findings = audit_rows([make_row(due="2026-11-26")])
        self.assertNotIn("long-overdue-open",
                         codes(findings))

    def test_stale_open_at_limit(self):
        _, findings = audit_rows([make_row(
            created="2026-11-01", updated="2026-11-25")])
        self.assertIn("stale-open", codes(findings))

    def test_stale_open_under_limit(self):
        _, findings = audit_rows([make_row(
            created="2026-11-01", updated="2026-11-26")])
        self.assertNotIn("stale-open", codes(findings))

    def test_stale_days_option(self):
        _, findings = audit_rows(
            [make_row(updated="2026-12-10")], stale_days=14)
        self.assertIn("stale-open", codes(findings))

    def test_stale_falls_back_to_created(self):
        _, findings = audit_rows([make_row(
            created="2026-11-01", updated="")])
        self.assertIn("stale-open", codes(findings))

    def test_very_old_open(self):
        _, findings = audit_rows([make_row(
            created="2026-09-01", updated="2026-12-22")])
        self.assertIn("very-old-open", codes(findings))

    def test_very_old_boundary_90(self):
        _, findings = audit_rows([make_row(
            created="2026-09-26", updated="2026-12-22")])
        self.assertIn("very-old-open", codes(findings))

    def test_not_very_old_at_89(self):
        _, findings = audit_rows([make_row(
            created="2026-09-27", updated="2026-12-22")])
        self.assertNotIn("very-old-open", codes(findings))

    def test_unassigned_open(self):
        _, findings = audit_rows([make_row(assignee="")])
        self.assertIn("unassigned-open", codes(findings))

    def test_unassigned_word(self):
        _, findings = audit_rows(
            [make_row(assignee="Unassigned")])
        self.assertIn("unassigned-open", codes(findings))

    def test_closed_unassigned_not_flagged(self):
        _, findings = audit_rows([make_row(
            status="closed", assignee="",
            closed="2026-12-20", due="2026-12-22",
            spent="4h")])
        self.assertNotIn("unassigned-open", codes(findings))

    def test_missing_due_date(self):
        _, findings = audit_rows([make_row(due="")])
        self.assertIn("missing-due-date", codes(findings))

    def test_missing_list(self):
        _, findings = audit_rows([make_row(list="")])
        self.assertIn("missing-list", codes(findings))

    def test_missing_space(self):
        _, findings = audit_rows([make_row(space="")])
        self.assertIn("missing-space", codes(findings))

    def test_closed_missing_list_not_flagged(self):
        _, findings = audit_rows([make_row(
            status="closed", list="", space="",
            closed="2026-12-20", due="2026-12-22",
            spent="4h")])
        self.assertNotIn("missing-list", codes(findings))
        self.assertNotIn("missing-space", codes(findings))

    def test_duplicate_name_open(self):
        _, findings = audit_rows(
            [make_row(), make_row(task_id="1002")])
        self.assertIn("duplicate-name-open", codes(findings))

    def test_duplicate_name_normalized(self):
        _, findings = audit_rows([
            make_row(),
            make_row(task_id="1002",
                     name="FIX LOGIN REDIRECT!")])
        self.assertIn("duplicate-name-open", codes(findings))

    def test_duplicate_name_other_list_ok(self):
        _, findings = audit_rows([
            make_row(),
            make_row(task_id="1002", list="Other List")])
        self.assertNotIn("duplicate-name-open",
                         codes(findings))

    def test_duplicate_name_closed_ok(self):
        _, findings = audit_rows([
            make_row(),
            make_row(task_id="1002", status="closed",
                     closed="2026-12-20", due="2026-12-22",
                     spent="4h")])
        self.assertNotIn("duplicate-name-open",
                         codes(findings))

    def test_overdue_concentration(self):
        rows = [make_row(task_id=str(1000 + i),
                         name="Task %d" % i,
                         due="2026-12-10",
                         assignee="Ana Ruiz")
                for i in range(4)]
        rows.append(make_row(task_id="2000", name="Other",
                             due="2026-12-10",
                             assignee="Sara Kim"))
        _, findings = audit_rows(rows)
        self.assertIn("overdue-concentration",
                      codes(findings))

    def test_no_concentration_when_spread(self):
        rows = [make_row(task_id=str(1000 + i),
                         name="Task %d" % i,
                         due="2026-12-10",
                         assignee="Person %d" % i)
                for i in range(5)]
        _, findings = audit_rows(rows)
        self.assertNotIn("overdue-concentration",
                         codes(findings))


class TestPriorityAndTime(unittest.TestCase):
    def test_missing_priority_open(self):
        _, findings = audit_rows([make_row(priority="")])
        self.assertIn("missing-priority", codes(findings))

    def test_missing_priority_closed_ok(self):
        _, findings = audit_rows([make_row(
            status="closed", priority="",
            closed="2026-12-20", due="2026-12-22",
            spent="4h")])
        self.assertNotIn("missing-priority", codes(findings))

    def test_unknown_priority(self):
        _, findings = audit_rows(
            [make_row(priority="whenever")])
        self.assertIn("unknown-priority", codes(findings))

    def test_urgent_stale(self):
        _, findings = audit_rows([make_row(
            priority="urgent", updated="2026-12-18")])
        self.assertIn("urgent-stale", codes(findings))

    def test_high_stale_boundary(self):
        _, findings = audit_rows([make_row(
            priority="high", updated="2026-12-18")])
        self.assertIn("urgent-stale", codes(findings))

    def test_urgent_fresh_ok(self):
        _, findings = audit_rows([make_row(
            priority="urgent", updated="2026-12-19")])
        self.assertNotIn("urgent-stale", codes(findings))

    def test_normal_stale_not_urgent(self):
        _, findings = audit_rows([make_row(
            priority="normal", updated="2026-12-10")])
        self.assertNotIn("urgent-stale", codes(findings))

    def test_time_overrun_warning(self):
        _, findings = audit_rows([make_row(
            estimate="4h", spent="6h")])
        overruns = [f for f in findings
                    if f.code == "time-overrun"]
        self.assertEqual(len(overruns), 1)
        self.assertEqual(overruns[0].severity, "warning")

    def test_time_overrun_severe_error(self):
        _, findings = audit_rows([make_row(
            estimate="4h", spent="8h")])
        overruns = [f for f in findings
                    if f.code == "time-overrun"]
        self.assertEqual(overruns[0].severity, "error")

    def test_time_equal_estimate_ok(self):
        _, findings = audit_rows([make_row(
            estimate="4h", spent="4h")])
        self.assertEqual(findings, [])

    def test_estimate_no_time_closed(self):
        _, findings = audit_rows([make_row(
            status="closed", closed="2026-12-20",
            due="2026-12-22", estimate="3h", spent="0h")])
        self.assertIn("estimate-no-time-closed",
                      codes(findings))

    def test_estimate_no_time_open_ok(self):
        _, findings = audit_rows([make_row(spent="0h")])
        self.assertNotIn("estimate-no-time-closed",
                         codes(findings))

    def test_spent_no_estimate(self):
        _, findings = audit_rows([make_row(
            estimate="", spent="2h")])
        self.assertIn("spent-no-estimate", codes(findings))

    def test_zero_estimate_with_spent(self):
        _, findings = audit_rows([make_row(
            estimate="0h", spent="2h")])
        self.assertIn("spent-no-estimate", codes(findings))

    def test_millisecond_times_compare(self):
        _, findings = audit_rows([make_row(
            estimate="3600000", spent="7200000")])
        self.assertIn("time-overrun", codes(findings))


class TestTagsParentUrl(unittest.TestCase):
    def test_tag_case_variant(self):
        _, findings = audit_rows([
            make_row(tags="bug"),
            make_row(task_id="1002", name="Other task",
                     tags="bug"),
            make_row(task_id="1003", name="Third task",
                     tags="Bug")])
        variants = [f for f in findings
                    if f.code == "tag-case-variant"]
        self.assertEqual(len(variants), 1)
        self.assertEqual(variants[0].task, "1003")

    def test_same_case_tags_ok(self):
        _, findings = audit_rows([
            make_row(tags="bug"),
            make_row(task_id="1002", name="Other task",
                     tags="bug")])
        self.assertEqual(findings, [])

    def test_orphaned_subtask(self):
        _, findings = audit_rows([make_row(parent="9999")])
        self.assertIn("orphaned-subtask", codes(findings))

    def test_parent_by_id_ok(self):
        _, findings = audit_rows([
            make_row(),
            make_row(task_id="1002", name="Subtask",
                     parent="1001")])
        self.assertEqual(findings, [])

    def test_parent_by_name_ok(self):
        _, findings = audit_rows([
            make_row(),
            make_row(task_id="1002", name="Subtask",
                     parent="Fix login redirect")])
        self.assertEqual(findings, [])

    def test_parent_closed_subtask_open(self):
        _, findings = audit_rows([
            make_row(status="closed", closed="2026-12-20",
                     due="2026-12-22", spent="4h"),
            make_row(task_id="1002", name="Subtask",
                     parent="1001")])
        self.assertIn("parent-closed-subtask-open",
                      codes(findings))

    def test_parent_closed_subtask_closed_ok(self):
        _, findings = audit_rows([
            make_row(status="closed", closed="2026-12-20",
                     due="2026-12-22", spent="4h"),
            make_row(task_id="1002", name="Subtask",
                     parent="1001", status="closed",
                     closed="2026-12-21", due="2026-12-22",
                     spent="4h")])
        self.assertNotIn("parent-closed-subtask-open",
                         codes(findings))

    def test_self_parent_by_id(self):
        _, findings = audit_rows([make_row(parent="1001")])
        self.assertIn("self-parent", codes(findings))

    def test_self_parent_by_name(self):
        _, findings = audit_rows(
            [make_row(parent="Fix login redirect")])
        self.assertIn("self-parent", codes(findings))

    def test_invalid_url(self):
        _, findings = audit_rows(
            [make_row(url="app.clickup.com/t/1001")])
        self.assertIn("invalid-url", codes(findings))

    def test_blank_url_ok(self):
        _, findings = audit_rows([make_row(url="")])
        self.assertEqual(findings, [])


class TestSkippedChecks(unittest.TestCase):
    def test_absent_columns_skip_checks(self):
        text = "Task ID,Task Name\n1,Fix bug\n"
        tasks, findings = audit_text(text)
        self.assertEqual(findings, [])
        skipped = doctor.skipped_checks(tasks)
        self.assertTrue(any("Priority" in note
                            for note in skipped))
        self.assertTrue(any("Assignee" in note
                            for note in skipped))

    def test_full_header_skips_nothing(self):
        tasks, _ = audit_rows([make_row()])
        self.assertEqual(doctor.skipped_checks(tasks), [])

    def test_skipped_in_summary_and_text(self):
        tasks, findings = audit_text(
            "Task ID,Task Name\n1,Fix bug\n")
        summary = doctor.summarize(tasks, findings, AS_OF)
        self.assertTrue(summary["skipped_checks"])
        text = doctor.render_text(
            summary, findings, doctor.default_opts(), AS_OF)
        self.assertIn("Skipped checks:", text)

    def test_no_assignee_column_no_unassigned(self):
        text = ("Task ID,Task Name,Status,Due Date\n"
                "1,Fix bug,to do,2027-01-10\n")
        _, findings = audit_text(text)
        self.assertEqual(findings, [])


class TestSummaryAndRender(unittest.TestCase):
    def test_health_score_formula(self):
        tasks, findings = audit_rows(
            [make_row(due="2026-12-10")])
        summary = doctor.summarize(tasks, findings, AS_OF)
        self.assertEqual(summary["errors"], 1)
        self.assertEqual(summary["health_score"], 0)

    def test_health_clean_100(self):
        tasks, findings = audit_rows([make_row()])
        summary = doctor.summarize(tasks, findings, AS_OF)
        self.assertEqual(summary["health_score"], 100)

    def test_summary_counts(self):
        tasks, findings = audit_rows([
            make_row(due="2026-12-10", priority="urgent",
                     updated="2026-12-24"),
            make_row(task_id="1002", name="Done task",
                     status="closed", closed="2026-12-20",
                     due="2026-12-22", spent="4h")])
        summary = doctor.summarize(tasks, findings, AS_OF)
        self.assertEqual(summary["open_tasks"], 1)
        self.assertEqual(summary["closed_tasks"], 1)
        self.assertEqual(summary["overdue_tasks"], 1)
        self.assertEqual(summary["urgent_high_open"], 1)
        self.assertEqual(summary["median_cycle_days"], 10)

    def test_risk_levels(self):
        self.assertEqual(doctor.risk_level(20), "HIGH")
        self.assertEqual(doctor.risk_level(6), "MEDIUM")
        self.assertEqual(doctor.risk_level(3), "LOW")

    def test_render_text_clean(self):
        tasks, findings = audit_rows([make_row()])
        summary = doctor.summarize(tasks, findings, AS_OF)
        text = doctor.render_text(
            summary, findings, doctor.default_opts(), AS_OF)
        self.assertIn("clickup-task-doctor 1.0.0", text)
        self.assertIn("No findings", text)

    def test_render_json_shape(self):
        tasks, findings = audit_rows(
            [make_row(due="2026-12-10")])
        summary = doctor.summarize(tasks, findings, AS_OF)
        report = json.loads(
            doctor.render_json(summary, findings, AS_OF))
        self.assertEqual(report["tool"], "clickup-task-doctor")
        self.assertEqual(report["summary"]["errors"], 1)
        self.assertEqual(report["findings"][0]["code"],
                         "overdue-open")

    def test_render_csv(self):
        _, findings = audit_rows([make_row(due="2026-12-10")])
        text = doctor.render_csv(findings)
        self.assertTrue(text.startswith(
            "task,code,severity,message\n"))
        self.assertIn("overdue-open", text)

    def test_finding_str_and_dict(self):
        finding = doctor.Finding("1", "overdue-open",
                                 "error", "msg")
        self.assertIn("ERROR", str(finding))
        self.assertEqual(finding.as_dict()["code"],
                         "overdue-open")


class TestCli(unittest.TestCase):
    def write_temp(self, text):
        handle = tempfile.NamedTemporaryFile(
            "w", suffix=".csv", delete=False)
        handle.write(text)
        handle.close()
        self.addCleanup(os.unlink, handle.name)
        return handle.name

    def test_cli_clean_exit_0(self):
        path = self.write_temp(
            HEADER_LINE + "\n" + make_row() + "\n")
        code, out, _ = run_cli([path, "--as-of", "2026-12-25"])
        self.assertEqual(code, 0)
        self.assertIn("Health score: 100/100", out)

    def test_cli_error_exit_1(self):
        path = self.write_temp(HEADER_LINE + "\n"
                               + make_row(due="2026-12-10")
                               + "\n")
        code, _, _ = run_cli([path, "--as-of", "2026-12-25"])
        self.assertEqual(code, 1)

    def test_cli_warning_exit_0_strict_1(self):
        path = self.write_temp(HEADER_LINE + "\n"
                               + make_row(assignee="")
                               + "\n")
        code, _, _ = run_cli([path, "--as-of", "2026-12-25"])
        self.assertEqual(code, 0)
        code, _, _ = run_cli(
            [path, "--as-of", "2026-12-25", "--strict"])
        self.assertEqual(code, 1)

    def test_cli_fail_on_never(self):
        path = self.write_temp(HEADER_LINE + "\n"
                               + make_row(due="2026-12-10")
                               + "\n")
        code, _, _ = run_cli([path, "--as-of", "2026-12-25",
                              "--fail-on", "never"])
        self.assertEqual(code, 0)

    def test_cli_fail_on_warning(self):
        path = self.write_temp(HEADER_LINE + "\n"
                               + make_row(assignee="")
                               + "\n")
        code, _, _ = run_cli([path, "--as-of", "2026-12-25",
                              "--fail-on", "warning"])
        self.assertEqual(code, 1)

    def test_cli_check_flag(self):
        path = self.write_temp(HEADER_LINE + "\n"
                               + make_row(due="2026-12-10")
                               + "\n")
        code, _, _ = run_cli([path, "--as-of", "2026-12-25",
                              "--check"])
        self.assertEqual(code, 1)

    def test_cli_json_flag(self):
        path = self.write_temp(
            HEADER_LINE + "\n" + make_row() + "\n")
        code, out, _ = run_cli([path, "--as-of", "2026-12-25",
                                "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["tool"],
                         "clickup-task-doctor")

    def test_cli_format_csv(self):
        path = self.write_temp(HEADER_LINE + "\n"
                               + make_row(due="2026-12-10")
                               + "\n")
        code, out, _ = run_cli([path, "--as-of", "2026-12-25",
                                "--format", "csv"])
        self.assertEqual(code, 1)
        self.assertIn("overdue-open", out)

    def test_cli_missing_file_exit_2(self):
        code, _, err = run_cli(["/no/such/file.csv"])
        self.assertEqual(code, 2)
        self.assertIn("error:", err)

    def test_cli_bad_as_of_exit_2(self):
        path = self.write_temp(
            HEADER_LINE + "\n" + make_row() + "\n")
        code, _, _ = run_cli([path, "--as-of", "whenever"])
        self.assertEqual(code, 2)

    def test_cli_negative_stale_days_exit_2(self):
        path = self.write_temp(
            HEADER_LINE + "\n" + make_row() + "\n")
        code, _, _ = run_cli([path, "--stale-days", "-1"])
        self.assertEqual(code, 2)

    def test_cli_out_file(self):
        path = self.write_temp(
            HEADER_LINE + "\n" + make_row() + "\n")
        out_path = path + ".out"
        self.addCleanup(
            lambda: os.path.exists(out_path)
            and os.unlink(out_path))
        code, out, _ = run_cli([path, "--as-of", "2026-12-25",
                                "--out", out_path])
        self.assertEqual(code, 0)
        self.assertEqual(out, "")
        with open(out_path) as handle:
            self.assertIn("Health score", handle.read())

    def test_cli_stale_days_flag(self):
        path = self.write_temp(HEADER_LINE + "\n"
                               + make_row(updated="2026-12-10")
                               + "\n")
        code, out, _ = run_cli([path, "--as-of", "2026-12-25",
                                "--stale-days", "14"])
        self.assertEqual(code, 0)
        self.assertIn("stale-open", out)

    def test_parse_as_of_none_is_now(self):
        self.assertIsNotNone(doctor.parse_as_of(None))

    def test_parse_as_of_bad(self):
        self.assertIsNone(doctor.parse_as_of("whenever"))


class TestExamples(unittest.TestCase):
    def run_example(self, name, extra=()):
        return run_cli([os.path.join(EXAMPLES, name),
                        "--as-of", "2026-12-25"] + list(extra))

    def test_clean_example(self):
        code, out, _ = self.run_example("clean.csv")
        self.assertEqual(code, 0)
        self.assertIn("Tasks: 10", out)
        self.assertIn("Errors: 0  Warnings: 0", out)
        self.assertIn("Health score: 100/100", out)

    def test_warnings_only_example(self):
        code, out, _ = self.run_example("warnings-only.csv")
        self.assertEqual(code, 0)
        self.assertIn("Tasks: 12", out)
        self.assertIn("Errors: 0  Warnings: 15", out)
        self.assertIn("Health score: 75/100", out)

    def test_warnings_only_strict(self):
        code, _, _ = self.run_example(
            "warnings-only.csv", ["--strict"])
        self.assertEqual(code, 1)

    def test_sample_example(self):
        code, out, _ = self.run_example("sample.csv")
        self.assertEqual(code, 1)
        self.assertIn("Tasks: 32", out)
        self.assertIn("Errors: 24  Warnings: 26", out)
        self.assertIn("Health score: 9/100", out)


if __name__ == "__main__":
    unittest.main()
