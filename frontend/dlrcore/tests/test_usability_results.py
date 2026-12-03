"""Tests for the criterion 3 gate: bars, sheet, scoring, review, findings, date order (UI-03, UI-17, UI-19)."""

import csv
import re
import shutil
import subprocess
import tempfile
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from fractions import Fraction
from io import StringIO
from pathlib import Path
from unittest import mock

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase

from . import usability_results as ur
from .usability_fixtures import answer_key
from .valuematch import CITIES

NOW = datetime(2026, 12, 1, 15, 0, tzinfo=timezone.utc)
KEY_A = answer_key("a", NOW)
KEY_B = answer_key("b", NOW)
BARS = ur.parse_bars(ur.RESULTS_PATH.read_text(encoding="utf-8"))
CITY_NAMES = [name for _key, name in CITIES]


class BarsTests(SimpleTestCase):
    def test_the_bars_parse_with_the_d_08_values(self):
        bars = ur.parse_bars(ur.RESULTS_PATH.read_text(encoding="utf-8"))
        self.assertEqual(bars["BAR-UI03-MIN-CORRECT"][0], "4")
        self.assertEqual(bars["BAR-RT-MEDIAN-S"][0], "10")
        self.assertEqual(bars["BAR-SAT-MEAN"][0], "4.0")
        self.assertEqual(bars["BAR-TASK-CAP-S"][0], "60")
        self.assertIn("BAR-LAG-S", bars)
        self.assertEqual(bars["BAR-LAG-S"][0], "300")  # the owner's choice on 2026-11-29 (option 1)
        self.assertIn("300", bars["BAR-LAG-S"][1])

    def test_all_eleven_bar_lines_are_present(self):
        bars = ur.parse_bars(ur.RESULTS_PATH.read_text(encoding="utf-8"))
        self.assertEqual(len(bars), 11)
        self.assertTrue({"BAR-STATUS", "BAR-RULE-UI03", "BAR-RULE-TASKS", "BAR-RULE-TIMING"} <= set(bars))
        self.assertTrue({"BAR-RULE-REPEAT", "BAR-RULE-FIXTURES"} <= set(bars))

    def test_bar_lines_appear_only_in_the_bars_section(self):
        text = ur.RESULTS_PATH.read_text(encoding="utf-8")
        inside, outside = ur._bars_section(text)
        self.assertEqual([line for line in outside if ur.BAR_PREFIX in line], [])
        for line in inside:
            if ur.BAR_PREFIX in line:
                self.assertTrue(line.startswith("- BAR-"), line)

    def test_a_bar_prefix_outside_the_section_is_refused(self):
        text = "## Pre-registered bars\n- BAR-STATUS: proposed | x\n\n## Other\nsee BAR-STATUS here\n"
        with self.assertRaises(ValueError):
            ur.parse_bars(text)

    def test_a_document_without_the_section_is_refused(self):
        with self.assertRaises(ValueError):
            ur.parse_bars("# Title\n\nno bars\n")

    def test_no_em_or_en_dash_in_the_results_document(self):
        text = ur.RESULTS_PATH.read_text(encoding="utf-8")
        self.assertNotIn("—", text)
        self.assertNotIn("–", text)

    def test_the_bars_have_a_commit_time(self):
        gap = ur.bar_history_gap(ur.RESULTS_PATH)
        if gap:
            self.skipTest(f"the bar commit history cannot be read here: {gap}")
        stamp = ur.bars_commit_time(ur.RESULTS_PATH)
        self.assertIsNotNone(stamp)
        self.assertIsNotNone(stamp.tzinfo)


class ResultsGateTests(SimpleTestCase):
    def test_the_real_gate_has_nothing_open_and_its_exit_status_matches_its_evaluation(self):
        """State-agnostic: it holds with waivers (exit 4) and once real sessions are recorded (0 or 3)."""
        evaluation = ur.evaluate(ur.default_paths())
        out = StringIO()
        try:
            call_command("check_results", stdout=out)
            code = 0
        except CommandError as error:
            code = error.returncode
        self.assertEqual(code, evaluation.exit_code)
        self.assertIn(code, (0, 3, 4))  # never 1: nothing is open or invalid
        shown = out.getvalue()
        for tag in ("[human]", "[invalid]", "[results]"):
            self.assertNotIn(tag, shown)
        self.assertNotIn("bars not confirmed", shown)  # the owner confirmed them on 2026-11-29


# ---------------------------------------------------------------------------------------------
# Task 2: the recording sheet and the scoring of UI-03 and UI-17
# ---------------------------------------------------------------------------------------------


def names(cities):
    return "; ".join(sorted(cities)) or "none"


def wrong_city(cities):
    """One display name that is not in ``cities``."""
    return next(name for name in CITY_NAMES if name not in cities)


def make_row(tester="T1", **changes):
    """One fully recorded, valid, correct tester row."""
    row = {
        "tester": tester,
        "status": "valid",
        "session_start": "2026-12-02T10:00:00-06:00",
        "viewport": "1920x1080",
        "browser": "chrome",
        "exposure_s": "5.1",
        "q_normal": names(KEY_A["normal"]),
        "q_late": names(KEY_A["late"]),
        "q_above": names(KEY_A["above"]),
        "t1_answer": names(KEY_B["not_trust"]),
        "t1_s": "6",
        "t2_answer": names(KEY_B["most_capacity"]),
        "t2_s": "8",
        "t3_done": "yes",
        "t3_s": "7",
        "satisfaction": "4",
    }
    row.update(changes)
    return row


def sheet_text(*rows, header=None):
    out = StringIO()
    writer = csv.DictWriter(out, fieldnames=header or ur.SHEET_HEADER, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({name: row.get(name, "") for name in writer.fieldnames})
    return out.getvalue()


def five_testers(**changes):
    return [make_row(f"T{number}", **changes) for number in range(1, 6)]


def marked_sheet(status):
    """T1 to T5 and R1, every row carrying only the given status and no data."""
    return sheet_text(*({"tester": tester, "status": status} for tester in ("T1", "T2", "T3", "T4", "T5", "R1")))


def blank_sheet():
    """The sheet as the facilitator received it, before any session or waiver."""
    return marked_sheet("PENDING-HUMAN")


def waived_sheet():
    return marked_sheet(ur.WAIVER_MARK)


def load(*rows):
    return ur.load_sheet(sheet_text(*rows))


def texts(problems):
    return [f"[{tag}] {text}" for tag, text in problems]


class SheetTests(SimpleTestCase):
    def test_the_header_has_no_name_or_contact_column(self):
        self.assertEqual(
            ",".join(ur.SHEET_HEADER),
            "tester,status,session_start,viewport,browser,exposure_s,q_normal,q_late,q_above,"
            "t1_answer,t1_s,t2_answer,t2_s,t3_done,t3_s,satisfaction",
        )
        for banned in ("name", "email", "phone", "contact", "note"):
            self.assertFalse([c for c in ur.SHEET_HEADER if banned in c], banned)

    def test_the_blank_sheet_loads_with_six_pending_rows_and_no_problems(self):
        rows, problems = ur.load_sheet(blank_sheet())
        self.assertEqual(problems, [])
        self.assertEqual([r["tester"] for r in rows], ["T1", "T2", "T3", "T4", "T5", "R1"])
        self.assertEqual({r["status"] for r in rows}, {"PENDING-HUMAN"})

    def test_the_real_sheet_loads_cleanly_with_the_six_documented_rows(self):
        """State-agnostic: waived, blank or recorded rows all load without a problem."""
        rows, problems = ur.load_sheet(ur.SHEET_PATH)
        self.assertEqual(problems, [])
        self.assertEqual([r["tester"] for r in rows], ["T1", "T2", "T3", "T4", "T5", "R1"])
        self.assertLessEqual({r["status"] for r in rows}, set(ur.STATUSES))

    def test_the_blank_sheet_header_matches_the_module(self):
        first = ur.SHEET_PATH.read_text(encoding="utf-8").splitlines()[0]
        self.assertEqual(first, ",".join(ur.SHEET_HEADER))

    def test_a_wrong_header_is_one_invalid_problem_and_no_rows(self):
        rows, problems = ur.load_sheet(sheet_text(make_row(), header=["tester", "name", "status"]))
        self.assertEqual(rows, [])
        self.assertEqual(len(problems), 1)
        self.assertEqual(problems[0][0], "invalid")

    def test_an_empty_file_is_an_invalid_item_not_a_crash(self):
        rows, problems = ur.load_sheet("")
        self.assertEqual(rows, [])
        self.assertEqual(problems[0][0], "invalid")

    def test_a_complete_valid_row_has_no_problem(self):
        rows, problems = load(make_row())
        self.assertEqual(problems, [])
        self.assertEqual(rows[0]["status"], "valid")

    def test_tester_must_be_t1_to_t9_or_r1(self):
        for bad in ("T0", "T10", "X1", "R2", "t1", ""):
            _rows, problems = load(make_row(bad))
            self.assertTrue(problems, bad)
            self.assertEqual(problems[0][0], "invalid", bad)
        for good in ("T1", "T9", "R1"):
            _rows, problems = load(make_row(good))
            self.assertEqual(problems, [], good)

    def test_a_duplicate_tester_is_invalid_and_names_the_tester(self):
        _rows, problems = load(make_row("T2"), make_row("T2"))
        self.assertTrue(any("T2" in t and "twice" in t for t in texts(problems)))
        self.assertEqual(problems[0][0], "invalid")

    def test_an_unknown_status_is_invalid(self):
        _rows, problems = load(make_row(status="done"))
        self.assertIn("[invalid] T1: status", texts(problems)[0])

    def test_a_missing_cell_is_human_and_names_the_tester_and_column(self):
        for column in ("satisfaction", "t2_s", "t1_s", "t3_s", "t3_done", "session_start", "q_late"):
            _rows, problems = load(make_row("T3", **{column: ""}))
            self.assertEqual(len(problems), 1, column)
            self.assertEqual(problems[0][0], "human", column)
            self.assertIn("T3", problems[0][1])
            self.assertIn(column, problems[0][1])

    def test_a_malformed_cell_is_invalid_and_names_the_column(self):
        cases = {
            "session_start": ["2026-12-02T10:00:00", "yesterday"],
            "viewport": ["800x600", "1920 x 1080"],
            "browser": ["firefox", "Safari"],
            "exposure_s": ["4.8", "5.7", "five"],
            "t1_s": ["fast", "-1"],
            "t2_s": ["12 s"],
            "t3_s": ["x"],
            "t3_done": ["maybe", "n/a"],
            "satisfaction": ["0", "6", "4.5", "high"],
        }
        for column, values in cases.items():
            for value in values:
                _rows, problems = load(make_row("T4", **{column: value}))
                self.assertEqual(len(problems), 1, (column, value))
                self.assertEqual(problems[0][0], "invalid", (column, value))
                self.assertIn("T4", problems[0][1])
                self.assertIn(column, problems[0][1])

    def test_the_exposure_and_time_boundaries_are_accepted(self):
        for column, value in (
            ("exposure_s", "4.9"),
            ("exposure_s", "5.6"),
            ("t1_s", "cap"),
            ("t2_s", "0"),
            ("t3_s", "cap"),
            ("satisfaction", "1"),
            ("satisfaction", "5"),
        ):
            _rows, problems = load(make_row(**{column: value}))
            self.assertEqual(problems, [], (column, value))

    def test_an_answer_with_an_unknown_city_is_invalid(self):
        _rows, problems = load(make_row(q_normal="Houston"))
        self.assertEqual(problems[0][0], "invalid")
        self.assertIn("q_normal", problems[0][1])

    def test_none_and_cap_are_accepted_answers_but_none_mixed_with_a_city_is_not(self):
        _rows, problems = load(make_row(q_above="none", t1_answer="cap"))
        self.assertEqual(problems, [])
        _rows, problems = load(make_row(q_above="none; Austin"))
        self.assertEqual(problems[0][0], "invalid")

    def test_answers_are_trimmed_and_case_folded_and_order_free(self):
        self.assertEqual(ur.answer_set(" El Paso ;  austin "), frozenset({"el paso", "austin"}))
        self.assertEqual(ur.answer_set("austin; EL PASO"), ur.answer_set("El Paso; Austin"))
        self.assertEqual(ur.answer_set("none"), frozenset())

    def test_r1_may_be_timed_only_but_a_t_row_may_not(self):
        timed_only = {"exposure_s": "n/a", "q_normal": "n/a", "q_late": "n/a", "q_above": "n/a"}
        _rows, problems = load(make_row("R1", viewport="1366x768", **timed_only))
        self.assertEqual(problems, [])
        _rows, problems = load(make_row("T1", **timed_only))
        self.assertEqual(len(problems), 4)
        self.assertEqual({p[0] for p in problems}, {"invalid"})

    def test_a_discarded_row_is_not_checked_cell_by_cell(self):
        rows, problems = load({"tester": "T3", "status": "discarded"})
        self.assertEqual(problems, [])
        self.assertEqual(rows[0]["status"], "discarded")


class ScoringTests(SimpleTestCase):
    def five_second(self, rows):
        loaded, _problems = load(*rows)
        return ur.score_five_second(loaded, KEY_A, BARS)

    def tasks(self, rows):
        loaded, _problems = load(*rows)
        return ur.score_tasks(loaded, KEY_B, BARS)

    def satisfaction(self, rows):
        loaded, _problems = load(*rows)
        return ur.satisfaction_mean(loaded, BARS)

    # UI-03 ---------------------------------------------------------------------------------
    def test_four_of_five_correct_passes_ui_03(self):
        rows = five_testers()
        rows[4]["q_late"] = wrong_city(KEY_A["late"])
        result = self.five_second(rows)
        self.assertEqual((result["correct"], result["n"], result["verdict"]), (4, 5, "pass"))

    def test_three_of_five_correct_fails_ui_03(self):
        rows = five_testers()
        rows[3]["q_late"] = wrong_city(KEY_A["late"])
        rows[4]["q_normal"] = wrong_city(KEY_A["normal"])
        result = self.five_second(rows)
        self.assertEqual((result["correct"], result["verdict"]), (3, "fail"))

    def test_a_tester_is_correct_only_with_all_three_answers_right(self):
        rows = five_testers()
        for row in rows[:2]:
            row["q_above"] = "none"
        result = self.five_second(rows)
        self.assertEqual(result["correct"], 3)
        self.assertEqual(result["questions"], {"normal": 5, "late": 5, "above": 3})

    def test_answer_order_case_and_spacing_do_not_matter(self):
        key = {"normal": {"Austin", "El Paso"}, "late": {"Midland"}, "above": {"Corpus Christi"}}
        rows = five_testers(q_normal=" el paso ;AUSTIN", q_late="midland", q_above="Corpus Christi")
        loaded, _ = load(*rows)
        self.assertEqual(ur.score_five_second(loaded, key, BARS)["correct"], 5)

    def test_an_extra_or_missing_city_is_wrong(self):
        key = {"normal": {"Austin", "El Paso"}, "late": {"Midland"}, "above": {"Corpus Christi"}}
        rows = five_testers(q_normal="Austin; El Paso", q_late="Midland", q_above="Corpus Christi")
        rows[0]["q_normal"] = "Austin; El Paso; Midland"  # an extra city
        rows[1]["q_normal"] = "Austin"  # a missing city
        loaded, _ = load(*rows)
        result = ur.score_five_second(loaded, key, BARS)
        self.assertEqual((result["correct"], result["questions"]["normal"]), (3, 3))

    def test_fewer_than_five_valid_testers_is_not_run_never_pass_or_fail(self):
        self.assertEqual(self.five_second(five_testers()[:4])["verdict"], "not run")
        self.assertEqual(self.five_second([])["verdict"], "not run")

    def test_a_discarded_or_pending_row_does_not_count_toward_the_five(self):
        rows = five_testers()[:4] + [{"tester": "T5", "status": "discarded"}]
        self.assertEqual(self.five_second(rows)["verdict"], "not run")
        rows = five_testers()[:4] + [{"tester": "T5", "status": "PENDING-HUMAN"}]
        self.assertEqual(self.five_second(rows)["verdict"], "not run")

    def test_r1_never_enters_the_t_figures(self):
        rows = five_testers()
        rows.append(make_row("R1", q_normal="none", q_late="none", q_above="none"))
        result = self.five_second(rows)
        self.assertEqual((result["n"], result["correct"], result["verdict"]), (5, 5, "pass"))

    def test_an_incomplete_tester_makes_the_figure_not_run(self):
        rows = five_testers()
        rows[2]["q_late"] = ""
        self.assertEqual(self.five_second(rows)["verdict"], "not run")

    def test_more_than_five_valid_testers_is_not_scored(self):
        rows = five_testers() + [make_row("T6")]
        self.assertEqual(self.five_second(rows)["verdict"], "not run")

    # UI-17 timed tasks ---------------------------------------------------------------------
    def test_a_median_of_exactly_the_bar_passes_and_one_tenth_over_fails(self):
        values = ["10", "10.0", "9", "10", "11"]
        rows = [make_row(f"T{n}", t1_s=value) for n, value in enumerate(values, 1)]
        task_1 = self.tasks(rows)["tasks"][0]
        self.assertEqual((task_1["median_s"], task_1["verdict"]), (Decimal("10.0"), "pass"))
        values = ["10.1", "10.1", "9", "10.1", "11"]
        rows = [make_row(f"T{n}", t1_s=value) for n, value in enumerate(values, 1)]
        task_1 = self.tasks(rows)["tasks"][0]
        self.assertEqual((task_1["median_s"], task_1["verdict"]), (Decimal("10.1"), "fail"))

    def test_a_wrong_answer_is_a_failure_left_out_of_the_median_and_counted(self):
        rows = five_testers(t1_s="4")
        rows[0].update(t1_answer=wrong_city(KEY_B["not_trust"]), t1_s="1")
        task_1 = self.tasks(rows)["tasks"][0]
        self.assertEqual((task_1["attempts"], task_1["successes"], task_1["failures"]), (5, 4, 1))
        self.assertEqual(task_1["median_s"], Decimal("4"))

    def test_cap_and_over_the_cap_are_failures_and_exactly_the_cap_is_not(self):
        rows = five_testers(t2_s="5")
        rows[0]["t2_s"] = "cap"
        rows[1]["t2_s"] = "60.1"
        rows[2]["t2_s"] = "60"
        task_2 = self.tasks(rows)["tasks"][1]
        self.assertEqual((task_2["successes"], task_2["failures"]), (3, 2))
        self.assertEqual(task_2["median_s"], Decimal("5"))

    def test_a_task_with_no_success_fails(self):
        rows = five_testers(t3_done="no", t3_s="cap")
        task_3 = self.tasks(rows)["tasks"][2]
        self.assertEqual((task_3["successes"], task_3["median_s"], task_3["verdict"]), (0, None, "fail"))

    def test_task_three_is_correct_when_the_overview_came_back(self):
        task_3 = self.tasks(five_testers())["tasks"][2]
        self.assertEqual((task_3["successes"], task_3["verdict"]), (5, "pass"))

    def test_the_minimum_successes_come_from_the_existing_ui_03_bar_scaled_to_the_testers(self):
        self.assertEqual(ur.min_successes(BARS), 4)  # 4 of 5, no new bar
        self.assertEqual(ur.min_successes(BARS, required=1), 1)  # the R1 repeat needs its one success
        bars = {"BAR-UI03-MIN-CORRECT": ("3", "")}
        self.assertEqual((ur.min_successes(bars), ur.min_successes(bars, 1)), (3, 1))
        bars = {"BAR-UI03-MIN-CORRECT": ("5", "")}
        self.assertEqual((ur.min_successes(bars), ur.min_successes(bars, 1)), (5, 1))
        self.assertEqual(self.tasks(five_testers())["min_successes"], 4)

    def test_a_task_most_testers_fail_does_not_pass_on_the_median_of_one_success(self):
        rows = five_testers()
        for row in rows[1:]:
            row.update(t1_answer=wrong_city(KEY_B["not_trust"]))  # four wrong answers on task 1
        rows[0]["t1_s"] = "6"
        result = self.tasks(rows)
        task_1 = result["tasks"][0]
        self.assertEqual((task_1["successes"], task_1["failures"], task_1["median_s"]), (1, 4, Decimal("6")))
        self.assertEqual(task_1["verdict"], "fail")  # the median alone was 6 s, within the 10 s bar
        self.assertEqual(result["verdict"], "fail")

    def test_four_successes_meet_the_minimum_and_three_do_not(self):
        rows = five_testers()
        rows[4].update(t2_s="cap")
        self.assertEqual(self.tasks(rows)["tasks"][1]["verdict"], "pass")  # 4 of 5
        rows[3].update(t2_s="cap")
        task_2 = self.tasks(rows)["tasks"][1]
        self.assertEqual((task_2["successes"], task_2["verdict"]), (3, "fail"))  # 3 of 5, median 8 s

    def test_r1_needs_its_one_success_and_stays_out_of_the_t_verdict(self):
        rows = [*five_testers(), make_row("R1", viewport="1366x768", t1_answer=wrong_city(KEY_B["not_trust"]))]
        loaded, _ = load(*rows)
        r1 = ur.score_tasks(loaded, KEY_B, BARS, required=1, group="R")
        self.assertEqual((r1["min_successes"], r1["tasks"][0]["verdict"], r1["verdict"]), (1, "fail", "fail"))
        self.assertEqual(ur.score_tasks(loaded, KEY_B, BARS)["verdict"], "pass")

    def test_the_task_verdict_fails_when_any_task_fails_and_passes_when_all_pass(self):
        self.assertEqual(self.tasks(five_testers())["verdict"], "pass")
        self.assertEqual(self.tasks(five_testers(t2_s="30"))["verdict"], "fail")

    def test_fewer_than_five_valid_testers_leaves_the_tasks_not_run(self):
        self.assertEqual(self.tasks(five_testers()[:3])["verdict"], "not run")

    def test_r1_is_scored_separately_with_one_sample(self):
        rows = five_testers() + [make_row("R1", viewport="1366x768", t1_s="9")]
        loaded, _ = load(*rows)
        r1 = ur.score_tasks(loaded, KEY_B, BARS, required=1, group="R")
        self.assertEqual(r1["tasks"][0]["median_s"], Decimal("9"))
        self.assertEqual(ur.score_tasks(loaded, KEY_B, BARS)["tasks"][0]["attempts"], 5)

    # UI-17 satisfaction --------------------------------------------------------------------
    def test_a_mean_of_exactly_four_passes_and_below_fails(self):
        result = self.satisfaction(five_testers(satisfaction="4"))
        self.assertEqual((result["mean"], result["verdict"]), (Decimal("4"), "pass"))
        rows = five_testers(satisfaction="4")
        rows[0]["satisfaction"] = "3"
        result = self.satisfaction(rows)
        self.assertEqual((result["mean"], result["verdict"]), (Decimal("3.8"), "fail"))

    def test_the_comparison_is_exact_at_the_bar(self):
        self.assertTrue(ur.at_least(Fraction(4), "4.0"))
        self.assertFalse(ur.at_least(Fraction(399, 100), "4.0"))
        self.assertTrue(ur.at_most(Decimal("10.0"), "10"))
        self.assertFalse(ur.at_most(Decimal("10.1"), "10"))

    def test_a_missing_satisfaction_leaves_the_mean_not_run(self):
        rows = five_testers()
        rows[1]["satisfaction"] = ""
        self.assertEqual(self.satisfaction(rows)["verdict"], "not run")

    def test_satisfaction_has_one_entry_per_tester(self):
        result = self.satisfaction(five_testers(satisfaction="5"))
        self.assertEqual([t["tester"] for t in result["testers"]], ["T1", "T2", "T3", "T4", "T5"])


class SheetEvaluationTests(SimpleTestCase):
    """The sheet's items and scores as evaluate reports them."""

    def run_gate(self, sheet):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            results = root / "TEST-RESULTS.md"
            results.write_text(complete_results(), encoding="utf-8")
            (root / "sheet.csv").write_text(sheet, encoding="utf-8")
            paths = ur.Paths(
                results=results,
                sheet=root / "sheet.csv",
                review=root / "DOMAIN-REVIEW.md",
                requirements=ur.REQUIREMENTS_PATH,
                phase_dir=root,
            )
            return ur.evaluate(paths, bars_committed_at=NOW - timedelta(days=3))

    def test_the_blank_sheet_yields_human_items_never_format_problems(self):
        evaluation = self.run_gate(blank_sheet())
        pending = [i for i in evaluation.items if "session not recorded" in i[1]]
        self.assertEqual(len(pending), 6)
        self.assertEqual({tag for tag, _ in pending}, {"human"})
        self.assertFalse([i for i in evaluation.items if i[0] == "invalid"])

    def test_the_blank_sheet_reports_ui_03_and_ui_17_as_not_run(self):
        evaluation = self.run_gate(blank_sheet())
        shown = texts(evaluation.items)
        self.assertTrue(any("UI-03" in t and "not run" in t for t in shown), shown)
        self.assertTrue(any("UI-17" in t and "not run" in t for t in shown), shown)
        self.assertEqual(evaluation.scores["five_second"]["verdict"], "not run")
        self.assertEqual(evaluation.scores["tasks"]["verdict"], "not run")
        self.assertEqual(evaluation.scores["satisfaction"]["verdict"], "not run")

    def test_a_filled_sheet_stores_the_scores_and_adds_no_sheet_item(self):
        evaluation = self.run_gate(sheet_text(*five_testers()))
        self.assertEqual(evaluation.scores["five_second"]["verdict"], "pass")
        self.assertEqual(evaluation.scores["tasks"]["verdict"], "pass")
        self.assertEqual(evaluation.scores["satisfaction"]["verdict"], "pass")
        testers = ("T1:", "T2:", "T3:", "T4:", "T5:", "R1:")
        about_the_sheet = [
            text
            for _tag, text in evaluation.items
            if " not run" in text or text.startswith(testers)
        ]
        self.assertEqual(about_the_sheet, [])

    def test_a_valid_row_missing_its_satisfaction_names_the_tester_and_column(self):
        rows = five_testers()
        rows[2]["satisfaction"] = ""
        shown = texts(self.run_gate(sheet_text(*rows)).items)
        self.assertTrue(
            any(t.startswith("[human]") and "T3" in t and "satisfaction" in t for t in shown), shown
        )

    def test_more_than_five_valid_testers_is_invalid(self):
        rows = five_testers() + [make_row("T6")]
        shown = texts(self.run_gate(sheet_text(*rows)).items)
        self.assertTrue(any(t.startswith("[invalid]") and "6 valid" in t for t in shown), shown)

    def test_a_missing_sheet_is_a_human_item(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "TEST-RESULTS.md").write_text(complete_results(), encoding="utf-8")
            paths = ur.Paths(
                results=root / "TEST-RESULTS.md",
                sheet=root / "missing.csv",
                review=root / "x",
                requirements=ur.REQUIREMENTS_PATH,
                phase_dir=root,
            )
            evaluation = ur.evaluate(paths, bars_committed_at=NOW)
        self.assertIn("[human] USABILITY-RECORDING-SHEET.csv not written", texts(evaluation.items))


# ---------------------------------------------------------------------------------------------
# Task 3: the review, the findings, date order, the phase files and the full gate
# ---------------------------------------------------------------------------------------------

BARS_AT = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)
FIRST_SESSION = datetime(2026, 12, 2, 16, 0, tzinfo=timezone.utc)  # 10:00 at UTC minus six
REVIEW_START = "2026-12-01T09:00:00-06:00"
OPERATOR_ROLE = "Power Systems team member acting as an operator"
REQUIREMENTS_TEXT = "- [ ] **UI-03**: a\n- [ ] **UI-04**: b\n- [x] **DATA-01**: c\n- [ ] **OVR-02**: d\n"
LIVE_OK = (
    "# Value match report\n\nSource: live\nMismatches: 0\nUnclaimed: 0\nIndeterminate: 0\nFields checked: 175\n"
)
LIVE_MISSED = LIVE_OK.replace("Mismatches: 0", "Mismatches: 2")
LAG = BARS["BAR-LAG-S"][0]  # the confirmed lag bar; an observation must quote it exactly
OBSERVATION_HEADER = (
    "| city | new valid time | written (computed_at) | server read it | page showed it "
    "| write to server (s) | server to page (s) | write to page (s) | verdict |\n"
    "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
)


def observation_text(*, bar=None, observed="4 of 4", result="pass", verdicts=("within bar",) * 4, cities=None):
    """An observation report as observe_refresh writes it: the summary lines and one row per city."""
    names = cities or [name for _key, name in CITIES]
    rows = "".join(
        f"| {name} | 2026-11-30T06:00:00+00:00 | 06:06:00 | 06:07:33 | 06:07:36 | 94 | 3 | 97 | {verdict} |\n"
        for name, verdict in zip(names, verdicts)
    )
    return (
        f"# Observation\n\nBar: {LAG if bar is None else bar} s\nObserved: {observed}\nResult: {result}\n\n"
        + OBSERVATION_HEADER
        + rows
    )


OBSERVATION_OK = observation_text()
REVIEW_HEADER = "| # | Requirement ID | Finding | Severity |\n| --- | --- | --- | --- |\n"
RESULTS_HEADER = "| # | Source | Requirement ID | Finding | Disposition |\n| --- | --- | --- | --- | --- |\n"


def review_text(reviewer="Reviewer A", role="grid operator", start=REVIEW_START, findings="No findings."):
    return (
        "# Domain review\n\n"
        f"- Reviewer: {reviewer}\n- Reviewer role: {role}\n- Review start: {start}\n\n"
        f"## Findings\n\n{findings}\n"
    )


def review_table(*rows):
    return REVIEW_HEADER + "".join(f"| {i} | {rid} | text | low |\n" for i, rid in enumerate(rows, 1))


def results_table(*rows):
    """Rows are (source, requirement id) pairs."""
    body = "".join(f"| {i} | {src} | {rid} | text | open |\n" for i, (src, rid) in enumerate(rows, 1))
    return RESULTS_HEADER + body


def complete_results(status="confirmed", findings="No findings.", extra="", waivers=""):
    inside, _outside = ur._bars_section(ur.RESULTS_PATH.read_text(encoding="utf-8"))
    bars = re.sub(r"BAR-STATUS: \w+", f"BAR-STATUS: {status}", "\n".join(inside), count=1)
    tail = f"\n## {ur.WAIVERS_HEADING}\n\n{waivers}\n" if waivers else ""
    return (
        "# Dashboard test results (Phase 3)\n\n## How to use this document\n\n"
        "The markers are PENDING-HUMAN, PENDING-RESULTS and PENDING-DETAIL.\n\n"
        f"{bars}\n\n## Criterion 1: values\n\nDone.\n{extra}\n"
        f"## Findings by requirement ID\n\n{findings}\n{tail}"
    )


def run_git(root, *args, when):
    """Run git in a scratch repository with a fixed identity, no user config and a fixed date."""
    env = {
        "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when,
        "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null",
        "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin",
    }  # fmt: skip
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
         "-c", "commit.gpgsign=false", *args],
        cwd=root, env=env, check=True, capture_output=True,
    )  # fmt: skip


class GateCase(SimpleTestCase):
    """A complete, passing evidence set in a temporary folder; each test breaks one part of it."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def build(self, **overrides):
        parts = {
            "results": complete_results(),
            "sheet": sheet_text(*five_testers()),
            "review": review_text(),
            "live": LIVE_OK,
            "observation": OBSERVATION_OK,
            "skeleton": "# T&E skeleton\n",
            "requirements": REQUIREMENTS_TEXT,
        }
        parts.update(overrides)
        names = {
            "results": "TEST-RESULTS.md",
            "sheet": "sheet.csv",
            "review": "DOMAIN-REVIEW.md",
            "live": "03-VALUE-MATCH-LIVE.md",
            "observation": "03-OBSERVATION.md",
            "skeleton": "03-TE-SKELETON.md",
            "requirements": "REQUIREMENTS.md",
        }
        for key, name in names.items():
            path = self.root / name
            if parts[key] is None:
                path.unlink(missing_ok=True)
            else:
                path.write_text(parts[key], encoding="utf-8")
        return ur.Paths(
            results=self.root / names["results"],
            sheet=self.root / names["sheet"],
            review=self.root / names["review"],
            requirements=self.root / names["requirements"],
            phase_dir=self.root,
        )

    def run_gate(self, bars_at=BARS_AT, **overrides):
        return ur.evaluate(self.build(**overrides), bars_committed_at=bars_at)

    def open_texts(self, evaluation):
        return texts([i for i in evaluation.items if i[0] in ur.OPEN_TAGS])


class DomainReviewTests(GateCase):
    def test_a_missing_review_is_a_human_item(self):
        shown = texts(self.run_gate(review=None).items)
        self.assertIn("[human] DOMAIN-REVIEW.md not written", shown)

    def test_a_complete_review_with_no_findings_is_clean(self):
        review = ur.parse_domain_review(review_text())
        self.assertEqual(review.items, [])
        self.assertEqual((review.reviewer, review.role), ("Reviewer A", "grid operator"))
        self.assertTrue(review.no_findings)
        self.assertEqual(review.start, datetime(2026, 12, 1, 15, 0, tzinfo=timezone.utc))

    def test_both_d_04_roles_are_accepted_and_nothing_else(self):
        self.assertEqual(ur.parse_domain_review(review_text(role=OPERATOR_ROLE)).items, [])
        bad = ur.parse_domain_review(review_text(role="engineer"))
        self.assertEqual([tag for tag, _ in bad.items], ["invalid"])
        self.assertIn("Reviewer role", bad.items[0][1])

    def test_pending_human_fields_are_human_items_naming_the_field(self):
        text = review_text("PENDING-HUMAN", "PENDING-HUMAN", "PENDING-HUMAN", "PENDING-HUMAN")
        review = ur.parse_domain_review(text)
        self.assertEqual({tag for tag, _ in review.items}, {"human"})
        shown = " ".join(text for _tag, text in review.items)
        for field_name in ("Reviewer:", "Reviewer role", "Review start", "Findings"):
            self.assertIn(field_name.rstrip(":"), shown)

    def test_a_start_without_an_offset_or_unreadable_is_invalid(self):
        for start in ("2026-12-01T09:00:00", "tomorrow"):
            review = ur.parse_domain_review(review_text(start=start))
            self.assertEqual([tag for tag, _ in review.items], ["invalid"], start)
            self.assertIn("Review start", review.items[0][1])

    def test_a_review_with_no_finding_rows_must_say_no_findings(self):
        for body in ("", "Nothing to report.", REVIEW_HEADER):
            review = ur.parse_domain_review(review_text(findings=body))
            self.assertEqual([tag for tag, _ in review.items], ["human"], body)
            self.assertIn("No findings.", review.items[0][1])

    def test_no_findings_with_a_table_is_a_contradiction(self):
        review = ur.parse_domain_review(review_text(findings="No findings.\n\n" + review_table("UI-03")))
        self.assertEqual([tag for tag, _ in review.items], ["invalid"])

    def test_findings_are_read_in_any_order(self):
        review = ur.parse_domain_review(review_text(findings=review_table("UI-04", "UI-03", "DATA-01")))
        self.assertEqual([f["Requirement ID"] for f in review.findings], ["UI-04", "UI-03", "DATA-01"])
        self.assertFalse(review.no_findings)
        self.assertEqual(review.items, [])

    def test_a_review_that_starts_with_the_first_session_is_invalid_and_one_second_earlier_is_valid(self):
        equal = self.run_gate(review=review_text(start="2026-12-02T10:00:00-06:00"))
        self.assertTrue(any("UI-19" in t and t.startswith("[invalid]") for t in texts(equal.items)))
        earlier = self.run_gate(review=review_text(start="2026-12-02T09:59:59-06:00"))
        self.assertFalse([t for t in texts(earlier.items) if "UI-19" in t])

    def test_a_review_after_the_first_session_is_invalid(self):
        late = self.run_gate(review=review_text(start="2026-12-03T09:00:00-06:00"))
        self.assertTrue(any("UI-19" in t and t.startswith("[invalid]") for t in texts(late.items)))

    def test_the_review_date_is_compared_across_offsets(self):
        # 10:00 at UTC minus six is 16:00 UTC; this review starts at 16:00 UTC, the same instant.
        same_instant = self.run_gate(review=review_text(start="2026-12-02T16:00:00+00:00"))
        self.assertTrue(any("UI-19" in t and t.startswith("[invalid]") for t in texts(same_instant.items)))


class FindingsTests(GateCase):
    def test_known_requirement_ids_read_the_bold_ids(self):
        known = ur.known_requirement_ids(ur.REQUIREMENTS_PATH.read_text(encoding="utf-8"))
        self.assertTrue({"UI-03", "UI-17", "UI-19", "DATA-01", "DEF-01", "OVR-02"} <= known)
        self.assertNotIn("ui-03", known)

    def test_known_requirement_ids_in_the_synthetic_text(self):
        self.assertEqual(
            ur.known_requirement_ids(REQUIREMENTS_TEXT), {"UI-03", "UI-04", "DATA-01", "OVR-02"}
        )

    def test_ids_match_exactly_so_case_and_dash_variants_are_unknown(self):
        known = ur.known_requirement_ids(REQUIREMENTS_TEXT)
        for bad in ("ui-03", "UI–03", "UI—03", "UI-3", "UI-99", " ", "UI-03, UI-04"):
            rows = [{"#": "1", "Requirement ID": bad.strip(), "Finding": "x", "Severity": "low"}]
            items = ur.check_findings(rows, known, "DOMAIN-REVIEW.md")
            self.assertEqual([tag for tag, _ in items], ["invalid"], repr(bad))

    def test_a_known_id_is_accepted(self):
        rows = [{"#": "1", "Requirement ID": "UI-04", "Finding": "x", "Severity": "low"}]
        self.assertEqual(ur.check_findings(rows, ur.known_requirement_ids(REQUIREMENTS_TEXT), "x"), [])

    def test_an_empty_id_is_invalid_and_says_so(self):
        rows = [{"#": "2", "Requirement ID": "", "Finding": "x", "Severity": "low"}]
        items = ur.check_findings(rows, {"UI-04"}, "DOMAIN-REVIEW.md")
        self.assertIn("finding 2 has no requirement ID", items[0][1])

    def test_every_invalid_finding_is_reported_in_any_order(self):
        table = review_table("UI-04", "ui-03", "UI-99", "DATA-01", "")
        evaluation = self.run_gate(review=review_text(findings=table))
        invalid = [t for t in texts(evaluation.items) if t.startswith("[invalid]") and "finding" in t]
        self.assertEqual(len(invalid), 3)
        self.assertTrue(any("finding 2" in t for t in invalid))
        self.assertTrue(any("finding 3" in t for t in invalid))
        self.assertTrue(any("finding 5" in t for t in invalid))

    def test_results_findings_need_a_known_source_and_id(self):
        good = results_table(("T1", "UI-04"), ("R1", "UI-03"), ("Review", "DATA-01"), ("Results", "OVR-02"))
        self.assertEqual(self.open_texts(self.run_gate(results=complete_results(findings=good))), [])
        bad = results_table(("Bob", "UI-04"), ("T2", "UI-99"), ("T10", "UI-03"))
        shown = self.open_texts(self.run_gate(results=complete_results(findings=bad)))
        self.assertEqual(len([t for t in shown if t.startswith("[invalid]")]), 3)

    def test_parse_findings_reads_the_table_the_placeholder_and_no_findings(self):
        text = complete_results(findings=results_table(("T1", "UI-04"), ("Review", "UI-03")))
        parsed = ur.parse_findings(text)
        self.assertEqual([r["Source"] for r in parsed.rows], ["T1", "Review"])
        self.assertFalse(parsed.pending)
        pending_row = RESULTS_HEADER + "| " + " | ".join(["PENDING-HUMAN"] * 5) + " |\n"
        placeholder = ur.parse_findings(complete_results(findings=pending_row))
        self.assertTrue(placeholder.pending)
        self.assertTrue(ur.parse_findings(complete_results()).no_findings)

    def test_a_findings_section_with_neither_rows_nor_no_findings_is_human(self):
        for body in ("", RESULTS_HEADER):
            shown = self.open_texts(self.run_gate(results=complete_results(findings=body)))
            self.assertTrue(any(t.startswith("[human]") and "No findings." in t for t in shown), (body, shown))

    def test_the_placeholder_row_is_one_human_item_never_invalid(self):
        placeholder = RESULTS_HEADER + "| PENDING-HUMAN | PENDING-HUMAN | PENDING-HUMAN | PENDING-HUMAN | PENDING-HUMAN |\n"
        shown = self.open_texts(self.run_gate(results=complete_results(findings=placeholder)))
        self.assertEqual([t for t in shown if t.startswith("[invalid]")], [])
        self.assertTrue(any("Findings by requirement ID" in t and "PENDING-HUMAN" in t for t in shown))


def results_with_bar(key, line=None):
    """The complete results document with one bar line replaced by ``line``, or removed when None."""
    text = complete_results()
    pattern = re.compile(rf"^- {key}\b.*\n?", re.MULTILINE)
    assert pattern.search(text), key
    return pattern.sub("" if line is None else f"{line}\n", text, count=1)


class BarValidationTests(GateCase):
    """WR-03: a bar that is missing, unreadable or meaningless is an [invalid] item, never a crash."""

    def test_the_real_bars_are_valid(self):
        self.assertEqual(ur.validate_bars(BARS), [])

    def assert_invalid_bar(self, key, results, label):
        evaluation = self.run_gate(results=results)  # must not raise
        self.assertEqual(evaluation.exit_code, 1, label)
        self.assertFalse(evaluation.verdicts, label)
        shown = self.open_texts(evaluation)
        self.assertTrue(any(t.startswith("[invalid]") and key in t for t in shown), (label, shown))
        self.assertTrue(ur.report_markdown(evaluation), label)  # the report survives too
        self.assertEqual(ur.summary_lines(evaluation), [], label)

    def test_every_required_bar_missing_is_invalid_not_a_key_error(self):
        for key in ur.REQUIRED_BARS:
            self.assert_invalid_bar(key, results_with_bar(key), f"{key} removed")

    def test_a_bar_in_the_words_form_is_invalid(self):
        for key in ur.REQUIRED_BARS:
            if key == "BAR-STATUS":
                continue  # a status with no value reads as "not confirmed", an open item, never met
            self.assert_invalid_bar(key, results_with_bar(key, f"- {key} (words only)"), f"{key} (words)")

    def test_a_status_without_a_value_is_not_confirmed(self):
        evaluation = self.run_gate(results=results_with_bar("BAR-STATUS", "- BAR-STATUS (words only)"))
        self.assertEqual(evaluation.exit_code, 1)
        self.assertTrue(any("bars not confirmed" in t for t in self.open_texts(evaluation)))

    def test_a_bar_that_is_not_a_number_is_invalid(self):
        numeric = [k for k in ur.REQUIRED_BARS if k != "BAR-STATUS"]
        for key in numeric:
            for value in ("4 of 5", "4 stars", "", "NaN", "ten", "1e999999"):
                results = results_with_bar(key, f"- {key}: {value} | words")
                self.assert_invalid_bar(key, results, f"{key}: {value!r}")

    def test_a_bar_that_any_result_would_meet_is_invalid(self):
        cases = {
            "BAR-UI03-MIN-CORRECT": ("0", "6", "-1", "4.5"),
            "BAR-RT-MEDIAN-S": ("0", "-5", "60", "75", "1e999999"),  # at or above the 60 s cap, or absurd
            "BAR-TASK-CAP-S": ("0", "-1", "3601", "1e999999"),
            "BAR-SAT-MEAN": ("1", "0", "5.1", "-3"),
            "BAR-LAG-S": ("0", "-1", "1.5", "5 s", "3601", "99999999999"),
        }
        for key, values in cases.items():
            for value in values:
                results = results_with_bar(key, f"- {key}: {value} | words")
                self.assert_invalid_bar(key, results, f"{key}: {value}")

    def test_a_cap_at_or_below_the_median_bar_makes_the_median_bar_meaningless(self):
        for cap in ("10", "5"):
            results = results_with_bar("BAR-TASK-CAP-S", f"- BAR-TASK-CAP-S: {cap} | words")
            self.assert_invalid_bar("BAR-RT-MEDIAN-S", results, f"cap {cap}")

    def test_the_edge_values_that_are_sane_are_accepted(self):
        accepted = {
            "BAR-UI03-MIN-CORRECT": ("1", "5"),
            "BAR-SAT-MEAN": ("1.1", "5", "5.0"),
            "BAR-LAG-S": ("1", "120"),
            "BAR-RT-MEDIAN-S": ("0.5", "59.9"),
        }
        for key, values in accepted.items():
            for value in values:
                bars = dict(BARS)
                bars[key] = (value, "")
                self.assertEqual(ur.validate_bars(bars), [], f"{key}: {value}")

    def test_the_command_still_prints_the_reasons_for_an_invalid_bar(self):
        paths = self.build(results=results_with_bar("BAR-SAT-MEAN", "- BAR-SAT-MEAN: 4 stars | words"))
        for args in ((), ("--report",)):
            out = StringIO()
            with (
                mock.patch("dlrcore.management.commands.check_results.default_paths", return_value=paths),
                mock.patch.object(ur, "bars_commit_time", return_value=BARS_AT),
                self.assertRaises(CommandError) as caught,
            ):
                call_command("check_results", *args, stdout=out)
            self.assertEqual(caught.exception.returncode, 1)
            self.assertTrue(out.getvalue())
        self.assertIn("[invalid] TEST-RESULTS.md: BAR-SAT-MEAN is '4 stars', not a number", self.call_plain(paths))

    def call_plain(self, paths):
        out = StringIO()
        with (
            mock.patch("dlrcore.management.commands.check_results.default_paths", return_value=paths),
            mock.patch.object(ur, "bars_commit_time", return_value=BARS_AT),
            self.assertRaises(CommandError),
        ):
            call_command("check_results", stdout=out)
        return out.getvalue()


class DateOrderTests(GateCase):
    def test_a_bars_commit_one_second_before_the_first_session_is_valid(self):
        evaluation = self.run_gate(bars_at=FIRST_SESSION - timedelta(seconds=1))
        self.assertEqual(self.open_texts(evaluation), [])

    def test_a_bars_commit_at_the_same_instant_as_the_first_session_is_invalid(self):
        shown = self.open_texts(self.run_gate(bars_at=FIRST_SESSION))
        self.assertTrue(any(t.startswith("[invalid]") and "UI-17" in t for t in shown), shown)

    def test_a_bars_commit_after_the_first_session_is_invalid(self):
        shown = self.open_texts(self.run_gate(bars_at=FIRST_SESSION + timedelta(hours=1)))
        self.assertTrue(any(t.startswith("[invalid]") and "UI-17" in t for t in shown), shown)

    def test_the_first_session_is_the_earliest_of_all_valid_rows_including_r1(self):
        early = make_row("R1", session_start="2026-12-01T20:00:00-06:00", viewport="1366x768")  # 02:00 UTC
        sheet = sheet_text(*five_testers(), early)
        shown = self.open_texts(self.run_gate(sheet=sheet, bars_at=datetime(2026, 12, 2, 5, 0, tzinfo=timezone.utc)))
        self.assertTrue(any(t.startswith("[invalid]") and "UI-17" in t for t in shown), shown)

    def test_a_discarded_row_does_not_set_the_first_session(self):
        early = make_row("T6", status="discarded", session_start="2026-11-01T10:00:00-06:00")
        sheet = sheet_text(*five_testers(), early)
        self.assertEqual(self.open_texts(self.run_gate(sheet=sheet)), [])

    def test_the_commit_that_last_changed_a_bar_line_must_precede_the_first_session(self):
        """The 03-07 prohibition: a bar edited after the first session can never read as met."""
        evaluation = self.run_gate(bars_at=FIRST_SESSION + timedelta(minutes=5))
        self.assertEqual(evaluation.exit_code, 1)
        self.assertFalse(evaluation.complete)
        for name in ("UI-03", "Response time (UI-17)", "Satisfaction (UI-17)"):
            self.assertNotEqual(evaluation.verdicts[name], ur.PASS, name)

    def test_unconfirmed_bars_are_a_human_item_and_never_met(self):
        evaluation = self.run_gate(results=complete_results(status="proposed"))
        self.assertTrue(any("bars not confirmed" in t for t in self.open_texts(evaluation)))
        self.assertEqual(evaluation.exit_code, 1)
        self.assertNotEqual(evaluation.verdicts["UI-03"], ur.PASS)

    def test_an_unknown_bars_commit_time_with_sessions_is_a_human_item(self):
        paths = self.build()
        evaluation = ur.evaluate(paths, bars_committed_at=None)
        self.assertTrue(any("bars commit time" in t for t in self.open_texts(evaluation)))
        self.assertEqual(evaluation.exit_code, 1)

    def test_bars_commit_time_follows_bar_lines_and_not_prose(self):
        if shutil.which("git") is None:
            self.skipTest("git is not available on this machine")

        def git(*args, when):
            run_git(self.root, *args, when=when)

        document = self.root / "TEST-RESULTS.md"
        git("init", "-q", when="2026-12-01T10:00:00+00:00")
        document.write_text("## Pre-registered bars\n\nprose one\n\n- BAR-STATUS: proposed | x\n", encoding="utf-8")
        git("add", "TEST-RESULTS.md", when="2026-12-01T10:00:00+00:00")
        git("commit", "-q", "-m", "bars", when="2026-12-01T10:00:00+00:00")
        document.write_text(document.read_text().replace("prose one", "prose two"), encoding="utf-8")
        git("commit", "-q", "-am", "prose", when="2026-12-02T10:00:00+00:00")
        self.assertEqual(ur.bars_commit_time(document), datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc))
        document.write_text(document.read_text().replace("proposed", "confirmed"), encoding="utf-8")
        git("commit", "-q", "-am", "confirm", when="2026-12-03T10:00:00+00:00")
        self.assertEqual(ur.bars_commit_time(document), datetime(2026, 12, 3, 10, 0, tzinfo=timezone.utc))


class UncommittedBarTests(GateCase):
    """CR-01: a bar edited in the working tree and not committed is a bar changed now."""

    COMMITTED = "2026-12-01T12:00:00+00:00"  # before the first session (2026-12-02 16:00 UTC)

    def setUp(self):
        super().setUp()
        if shutil.which("git") is None:
            self.skipTest("git is not available on this machine")

    def commit(self, **overrides):
        """Build the evidence set in the scratch folder and commit all of it, dated before the sessions."""
        paths = self.build(**overrides)
        run_git(self.root, "init", "-q", when=self.COMMITTED)
        run_git(self.root, "add", "-A", when=self.COMMITTED)
        run_git(self.root, "commit", "-q", "-m", "evidence", when=self.COMMITTED)
        return paths

    def loosen(self, paths):
        document = paths.results
        text = document.read_text(encoding="utf-8")
        loosened = text.replace("- BAR-RT-MEDIAN-S: 10 |", "- BAR-RT-MEDIAN-S: 30 |")
        self.assertNotEqual(text, loosened)
        document.write_text(loosened, encoding="utf-8")

    def slow_sheet(self):
        return sheet_text(*five_testers(t2_s="25"))  # a 25 s median misses the committed 10 s bar

    def test_a_clean_committed_evidence_set_reads_as_before(self):
        paths = self.commit()
        self.assertIs(ur.bars_uncommitted(paths.results), False)
        evaluation = ur.evaluate(paths)
        self.assertFalse(evaluation.bars_dirty)
        self.assertEqual(self.open_texts(evaluation), [])
        self.assertEqual(evaluation.exit_code, 0)

    def test_a_loosened_bar_that_is_not_committed_no_longer_reads_as_a_pass(self):
        paths = self.commit(sheet=self.slow_sheet())
        before = ur.evaluate(paths)
        self.assertEqual((before.verdicts["Response time (UI-17)"], before.exit_code), (ur.FAIL, 3))
        self.loosen(paths)
        # the old behaviour: the last commit that touched a bar line is still the pre-session one
        stamp = subprocess.run(
            ["git", "log", "-1", "--format=%cI", "-G", ur.BAR_PREFIX, "--", str(paths.results)],
            cwd=self.root, capture_output=True, text=True, check=True,
        ).stdout.strip()  # fmt: skip
        self.assertEqual(datetime.fromisoformat(stamp), datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc))
        after = ur.evaluate(paths)
        self.assertTrue(after.bars_dirty)
        self.assertEqual(after.exit_code, 1)
        self.assertNotEqual(after.exit_code, 0)
        for name in ur.USABILITY_VERDICTS:
            self.assertEqual(after.verdicts[name], ur.INVALID, name)
        shown = texts([i for i in after.items if i[0] == "invalid"])
        self.assertTrue(any("UI-17" in t and "differs from the last commit" in t for t in shown), shown)

    def test_a_staged_but_uncommitted_bar_edit_counts_too(self):
        paths = self.commit(sheet=self.slow_sheet())
        self.loosen(paths)
        run_git(self.root, "add", "TEST-RESULTS.md", when=self.COMMITTED)
        self.assertIs(ur.bars_uncommitted(paths.results), True)
        self.assertEqual(ur.evaluate(paths).exit_code, 1)

    def test_committing_the_edit_makes_the_commit_time_the_change_time(self):
        paths = self.commit(sheet=self.slow_sheet())
        self.loosen(paths)
        run_git(self.root, "commit", "-q", "-am", "loosen", when="2026-12-03T10:00:00+00:00")
        evaluation = ur.evaluate(paths)
        self.assertFalse(evaluation.bars_dirty)
        self.assertEqual(evaluation.bars_committed_at, datetime(2026, 12, 3, 10, 0, tzinfo=timezone.utc))
        self.assertEqual(evaluation.exit_code, 1)  # committed after the first session: invalid, as before

    def test_an_uncommitted_prose_edit_is_not_a_bar_change(self):
        paths = self.commit()
        document = paths.results
        document.write_text(document.read_text(encoding="utf-8").replace("Done.", "Done, again."), encoding="utf-8")
        self.assertIs(ur.bars_uncommitted(paths.results), False)
        self.assertEqual(ur.evaluate(paths).exit_code, 0)

    def test_the_commit_time_of_a_dirty_bar_is_now(self):
        paths = self.commit()
        self.loosen(paths)
        before = datetime.now(timezone.utc)
        stamp = ur.bars_commit_time(paths.results)
        self.assertGreaterEqual(stamp, before)

    def test_the_history_gap_names_why_the_history_cannot_be_read(self):
        paths = self.commit()
        self.assertIsNone(ur.bar_history_gap(paths.results))
        shallow_root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, shallow_root, True)
        # a depth-one clone is not shallow-detected by every git when the repository has one commit, so
        # add a second commit first
        paths.results.write_text(paths.results.read_text(encoding="utf-8") + "\nmore prose\n", encoding="utf-8")
        run_git(self.root, "commit", "-q", "-am", "prose", when="2026-12-01T13:00:00+00:00")
        run_git(self.root, "clone", "-q", "--depth", "1", f"file://{self.root}", str(shallow_root / "c"), when=self.COMMITTED)
        self.assertEqual(ur.bar_history_gap(shallow_root / "c" / "TEST-RESULTS.md"), "this is a shallow clone, so the history is incomplete")
        plain = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, plain, True)
        (plain / "TEST-RESULTS.md").write_text("## Pre-registered bars\n\n- BAR-STATUS: proposed | x\n", encoding="utf-8")
        with mock.patch.dict("os.environ", {"GIT_CEILING_DIRECTORIES": str(plain.parent)}):
            self.assertEqual(ur.bar_history_gap(plain / "TEST-RESULTS.md"), "this is not a git checkout")

    def test_outside_a_repository_the_answer_is_unknown_never_clean(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        document = Path(folder.name) / "TEST-RESULTS.md"
        document.write_text("## Pre-registered bars\n\n- BAR-STATUS: proposed | x\n", encoding="utf-8")
        with mock.patch.dict("os.environ", {"GIT_CEILING_DIRECTORIES": str(Path(folder.name).parent)}):
            self.assertIsNone(ur.bars_uncommitted(document))
            self.assertIsNone(ur.bars_commit_time(document))


class PhaseFileTests(GateCase):
    def test_a_missing_live_report_is_human(self):
        self.assertTrue(any("03-VALUE-MATCH-LIVE.md not written" in t for t in self.open_texts(self.run_gate(live=None))))

    def test_a_pending_live_report_is_human_and_never_a_pass(self):
        text = "Source: live\nResult: no observation\nReason: settings\nPENDING-HUMAN: rerun value_match\n"
        evaluation = self.run_gate(live=text)
        self.assertTrue(any(t.startswith("[human]") and "03-VALUE-MATCH-LIVE.md" in t for t in self.open_texts(evaluation)))
        self.assertEqual(evaluation.verdicts["Live value match"], ur.NOT_RUN)

    def test_no_observation_without_a_marker_is_still_human(self):
        evaluation = self.run_gate(live="Source: live\nResult: no observation\n")
        self.assertEqual(evaluation.verdicts["Live value match"], ur.NOT_RUN)
        self.assertTrue(any("03-VALUE-MATCH-LIVE.md" in t for t in self.open_texts(evaluation)))

    def test_a_report_that_is_not_live_is_human(self):
        evaluation = self.run_gate(live="Source: fixture\nMismatches: 0\n")
        self.assertTrue(any("not a live run" in t for t in self.open_texts(evaluation)))

    def test_zero_mismatches_pass_and_any_mismatch_misses_the_bar(self):
        self.assertEqual(self.run_gate().verdicts["Live value match"], ur.PASS)
        missed = self.run_gate(live=LIVE_MISSED)
        self.assertEqual(missed.verdicts["Live value match"], ur.FAIL)
        self.assertEqual(missed.exit_code, 3)

    def test_unclaimed_or_indeterminate_fields_need_a_person(self):
        evaluation = self.run_gate(live=LIVE_OK.replace("Unclaimed: 0", "Unclaimed: 1"))
        self.assertTrue(any("unclaimed or indeterminate" in t for t in self.open_texts(evaluation)))

    def test_a_live_report_missing_an_integrity_line_is_invalid_never_zero(self):
        for label in ur.LIVE_COUNTS:
            text = "".join(line + "\n" for line in LIVE_OK.splitlines() if not line.startswith(f"{label}:"))
            evaluation = self.run_gate(live=text)
            self.assertNotEqual(evaluation.verdicts["Live value match"], ur.PASS, label)
            self.assertEqual(evaluation.verdicts["Live value match"], ur.INVALID, label)
            self.assertEqual(evaluation.exit_code, 1, label)
            shown = self.open_texts(evaluation)
            self.assertTrue(any(t.startswith("[invalid]") and label in t for t in shown), (label, shown))

    def test_the_minimal_report_with_only_a_source_and_mismatches_is_not_a_pass(self):
        evaluation = self.run_gate(live="Source: live\nMismatches: 0\n")
        self.assertEqual(evaluation.verdicts["Live value match"], ur.INVALID)
        self.assertEqual(evaluation.exit_code, 1)

    def test_a_non_numeric_integrity_line_is_invalid_never_zero(self):
        for label, value in (
            ("Unclaimed", "none"), ("Indeterminate", "n/a"), ("Mismatches", "zero"),
            ("Fields checked", "many"), ("Unclaimed", "²"), ("Unclaimed", "-1"), ("Unclaimed", ""),
        ):  # fmt: skip
            text = re.sub(rf"^{label}: .*$", f"{label}: {value}", LIVE_OK, flags=re.MULTILINE)
            evaluation = self.run_gate(live=text)
            self.assertEqual(evaluation.verdicts["Live value match"], ur.INVALID, (label, value))
            self.assertEqual(evaluation.exit_code, 1, (label, value))

    def test_a_live_report_that_checked_zero_fields_is_invalid(self):
        evaluation = self.run_gate(live=LIVE_OK.replace("Fields checked: 175", "Fields checked: 0"))
        self.assertEqual(evaluation.verdicts["Live value match"], ur.INVALID)
        self.assertEqual(evaluation.exit_code, 1)
        self.assertTrue(any("zero fields" in t for t in self.open_texts(evaluation)))
        self.assertEqual(self.run_gate(live=LIVE_OK.replace("Fields checked: 175", "Fields checked: 1")).exit_code, 0)

    def test_a_missing_observation_is_human(self):
        shown = self.open_texts(self.run_gate(observation=None))
        self.assertTrue(any("03-OBSERVATION.md not written" in t for t in shown))

    def test_not_observed_is_human_never_a_pass(self):
        evaluation = self.run_gate(observation=f"Bar: {LAG} s\nObserved: 0 of 4\nResult: not observed\n")
        self.assertEqual(evaluation.verdicts["SW-F12 lag"], ur.NOT_RUN)
        self.assertTrue(any("03-OBSERVATION.md" in t for t in self.open_texts(evaluation)))

    def test_the_observation_bar_must_equal_the_lag_bar(self):
        other = int(LAG) + 60
        evaluation = self.run_gate(observation=observation_text(bar=other))
        shown = self.open_texts(evaluation)
        self.assertTrue(any(t.startswith("[invalid]") and "03-OBSERVATION.md" in t for t in shown), shown)
        self.assertNotEqual(evaluation.verdicts["SW-F12 lag"], ur.PASS)

    def test_over_bar_misses_the_lag_bar_and_pass_meets_it(self):
        self.assertEqual(self.run_gate().verdicts["SW-F12 lag"], ur.PASS)
        over = self.run_gate(
            observation=observation_text(result="over bar", verdicts=("within bar", "within bar", "within bar", "over bar"))
        )
        self.assertEqual(over.verdicts["SW-F12 lag"], ur.FAIL)
        self.assertEqual(over.exit_code, 3)

    def test_a_pass_that_observed_fewer_than_four_cities_is_invalid(self):
        evaluation = self.run_gate(observation=observation_text(observed="3 of 4"))
        self.assertTrue(any(t.startswith("[invalid]") and "03-OBSERVATION.md" in t for t in self.open_texts(evaluation)))

    def assert_observation_invalid(self, text, label):
        evaluation = self.run_gate(observation=text)
        self.assertEqual(evaluation.verdicts["SW-F12 lag"], ur.INVALID, label)
        self.assertEqual(evaluation.exit_code, 1, label)
        shown = self.open_texts(evaluation)
        self.assertTrue(any(t.startswith("[invalid]") and "03-OBSERVATION.md" in t for t in shown), (label, shown))

    def test_a_pass_whose_denominator_is_not_the_four_cities_is_invalid(self):
        for observed in ("4 of 9", "9 of 9", "4 of 3", "1 of 1", "0 of 0"):
            self.assert_observation_invalid(observation_text(observed=observed), observed)

    def test_a_pass_without_an_observed_line_is_invalid(self):
        text = "".join(line + "\n" for line in OBSERVATION_OK.splitlines() if not line.startswith("Observed:"))
        self.assert_observation_invalid(text, "no Observed line")

    def test_a_pass_whose_table_disagrees_with_the_observed_count_is_invalid(self):
        within = ("within bar",) * 4
        cases = {
            "a city not observed": observation_text(verdicts=("within bar", "within bar", "within bar", "not observed")),
            "a city over the bar": observation_text(verdicts=("within bar", "within bar", "within bar", "over bar")),
            "no table at all": "# Observation\n\n" f"Bar: {LAG} s\nObserved: 4 of 4\nResult: pass\n",
            "three rows only": observation_text(cities=["Austin", "Midland", "El Paso"], verdicts=within[:3]),
            "a city twice": observation_text(cities=["Austin", "Austin", "Midland", "El Paso"]),
            "an unknown city": observation_text(cities=["Austin", "Houston", "Midland", "El Paso"]),
        }
        for label, text in cases.items():
            self.assert_observation_invalid(text, label)

    def test_over_bar_needs_all_four_cities_observed(self):
        for observed in ("3 of 4", "4 of 9"):
            self.assert_observation_invalid(observation_text(observed=observed, result="over bar"), observed)

    def test_the_table_is_read_in_any_city_order(self):
        reordered = observation_text(cities=["El Paso", "Midland", "Austin", "Corpus Christi"])
        self.assertEqual(self.run_gate(observation=reordered).verdicts["SW-F12 lag"], ur.PASS)

    def test_a_missing_or_empty_skeleton_is_human(self):
        for skeleton in (None, "  \n"):
            shown = self.open_texts(self.run_gate(skeleton=skeleton))
            self.assertTrue(any("03-TE-SKELETON.md" in t for t in shown), skeleton)


class MarkerTests(GateCase):
    def test_the_legend_in_how_to_use_is_not_a_marker(self):
        self.assertEqual(self.open_texts(self.run_gate()), [])

    def test_pending_results_in_a_section_is_a_results_item_naming_the_section(self):
        evaluation = self.run_gate(results=complete_results(extra="\nPENDING-RESULTS: plan 03-08\n"))
        shown = texts([i for i in evaluation.items if i[0] == "results"])
        self.assertEqual(len(shown), 1)
        self.assertIn("Criterion 1: values", shown[0])
        self.assertEqual(evaluation.exit_code, 1)

    def test_pending_human_in_a_section_is_a_human_item(self):
        evaluation = self.run_gate(results=complete_results(extra="\nPENDING-HUMAN: confirm\n"))
        self.assertTrue(any(t.startswith("[human]") and "Criterion 1: values" in t for t in self.open_texts(evaluation)))
        self.assertEqual(evaluation.exit_code, 1)

    def test_pending_detail_is_reported_and_never_blocks(self):
        evaluation = self.run_gate(results=complete_results(extra="\nPENDING-DETAIL: later\n"))
        self.assertEqual(self.open_texts(evaluation), [])
        self.assertEqual([tag for tag, _ in evaluation.items], ["detail"])
        self.assertEqual(evaluation.exit_code, 0)
        self.assertEqual(evaluation.scores["pending_detail"], 1)


class FullGateTests(GateCase):
    def test_everything_recorded_and_every_bar_met_exits_zero(self):
        evaluation = self.run_gate(sheet=sheet_text(*five_testers(), make_row("R1", viewport="1366x768")))
        self.assertEqual(self.open_texts(evaluation), [])
        self.assertEqual(evaluation.exit_code, 0)
        self.assertTrue(evaluation.complete)
        self.assertEqual(set(evaluation.verdicts.values()), {ur.PASS})

    def test_a_task_failed_by_most_testers_exits_three_never_zero(self):
        rows = five_testers()
        for row in rows[1:]:
            row.update(t3_done="no", t3_s="cap")
        evaluation = self.run_gate(sheet=sheet_text(*rows))
        self.assertEqual(self.open_texts(evaluation), [])
        self.assertEqual(evaluation.verdicts["Response time (UI-17)"], ur.FAIL)
        self.assertEqual(evaluation.exit_code, 3)

    def test_the_report_and_summary_state_the_minimum_successes(self):
        evaluation = self.run_gate()
        self.assertIn("at least 4 correct", "\n".join(ur.summary_lines(evaluation)))
        self.assertIn("A task is met only with at least 4 correct", ur.report_markdown(evaluation))

    def test_an_open_item_exits_one(self):
        evaluation = self.run_gate(skeleton=None)
        self.assertEqual(evaluation.exit_code, 1)
        self.assertFalse(evaluation.complete)

    def test_a_recorded_failure_exits_three_never_zero(self):
        rows = five_testers()
        rows[3]["q_late"] = wrong_city(KEY_A["late"])
        rows[4]["q_normal"] = wrong_city(KEY_A["normal"])
        evaluation = self.run_gate(sheet=sheet_text(*rows))
        self.assertEqual(self.open_texts(evaluation), [])
        self.assertEqual(evaluation.verdicts["UI-03"], ur.FAIL)
        self.assertEqual((evaluation.exit_code, evaluation.complete), (3, False))

    def test_slow_tasks_and_low_satisfaction_exit_three(self):
        slow = self.run_gate(sheet=sheet_text(*five_testers(t2_s="30")))
        self.assertEqual((slow.verdicts["Response time (UI-17)"], slow.exit_code), (ur.FAIL, 3))
        unhappy = self.run_gate(sheet=sheet_text(*five_testers(satisfaction="3")))
        self.assertEqual((unhappy.verdicts["Satisfaction (UI-17)"], unhappy.exit_code), (ur.FAIL, 3))

    def test_an_open_item_wins_over_a_missed_bar(self):
        rows = five_testers(satisfaction="3")
        evaluation = self.run_gate(sheet=sheet_text(*rows), skeleton=None)
        self.assertEqual(evaluation.exit_code, 1)

    def test_an_empty_results_folder_never_passes(self):
        paths = ur.Paths(
            results=self.root / "a", sheet=self.root / "b", review=self.root / "c",
            requirements=self.root / "d", phase_dir=self.root,
        )  # fmt: skip
        evaluation = ur.evaluate(paths, bars_committed_at=BARS_AT)
        self.assertEqual(evaluation.exit_code, 1)
        self.assertIn("[human] TEST-RESULTS.md not written", texts(evaluation.items))


# ---------------------------------------------------------------------------------------------
# Owner waivers (D-13): a distinct disposition, exit 4, never a pass and never 0
# ---------------------------------------------------------------------------------------------

WAIVE_ALL = "- OWNER-WAIVER: 2026-11-29 | UI-03, UI-17, UI-19 | The owner waived the sessions and the review.\n"
WAIVE_SESSIONS = "- OWNER-WAIVER: 2026-11-29 | UI-03, UI-17 | The owner waived the sessions.\n"
WAIVE_REVIEW = "- OWNER-WAIVER: 2026-11-29 | UI-19 | The owner waived the review.\n"
FINDINGS_WAIVED = "WAIVED-BY-OWNER: no findings were collected because the owner waived the human checks.\n"


def waived_results(record=WAIVE_ALL, findings=FINDINGS_WAIVED):
    return complete_results(findings=findings, waivers=record)


def waived_review(start="not run (waived by owner)"):
    return (
        "# Domain review\n\n- Waiver: WAIVED-BY-OWNER 2026-11-29\n"
        f"- Reviewer: not run (waived by owner)\n- Reviewer role: not run (waived by owner)\n"
        f"- Review start: {start}\n\n## Findings\n\nNot run (waived by owner). Nothing is recorded.\n"
    )


class WaiverTests(GateCase):
    """The owner's waiver is recognised only from explicit markers, and it is never met or passed."""

    def run_waived(self, **overrides):
        parts = {"results": waived_results(), "sheet": waived_sheet(), "review": waived_review()}
        parts.update(overrides)
        return self.run_gate(**parts)

    def invalid_texts(self, evaluation):
        return [t for t in texts(evaluation.items) if t.startswith("[invalid]")]

    # the disposition ---------------------------------------------------------------------
    def test_a_recorded_waiver_with_everything_else_complete_exits_four(self):
        evaluation = self.run_waived()
        self.assertEqual(self.open_texts(evaluation), [])
        self.assertEqual(evaluation.exit_code, ur.EXIT_WAIVED)
        self.assertEqual(evaluation.exit_code, 4)
        self.assertTrue(evaluation.complete_with_waivers)
        self.assertFalse(evaluation.complete)

    def test_waived_checks_read_waived_and_never_pass(self):
        evaluation = self.run_waived()
        for name in ("UI-03", "Response time (UI-17)", "Satisfaction (UI-17)"):
            self.assertEqual(evaluation.verdicts[name], "waived", name)
        self.assertEqual(
            evaluation.waivers, {"UI-03": "2026-11-29", "UI-17": "2026-11-29", "UI-19": "2026-11-29"}
        )
        self.assertNotIn(ur.PASS, [evaluation.verdicts[n] for n in ("UI-03", "Response time (UI-17)")])
        self.assertTrue(any(t.startswith("[waived]") and "UI-19" in t for t in texts(evaluation.items)))

    def test_a_waiver_never_yields_exit_zero_in_any_combination(self):
        every_row_real = sheet_text(*five_testers(), make_row("R1", viewport="1366x768"))
        cases = {
            "all waived": self.run_waived(),
            "sessions waived, review real": self.run_gate(
                results=waived_results(WAIVE_SESSIONS), sheet=waived_sheet(), review=review_text()
            ),
            "review waived, sessions real": self.run_gate(
                results=waived_results(WAIVE_REVIEW, findings="No findings."),
                sheet=every_row_real,
                review=waived_review(),
            ),
        }
        for label, evaluation in cases.items():
            self.assertNotEqual(evaluation.exit_code, 0, label)
            self.assertFalse(evaluation.complete, label)
            self.assertEqual(evaluation.exit_code, 4, label)
        self.assertEqual(self.run_gate(sheet=every_row_real).exit_code, 0)  # the same files without a waiver

    def test_a_waived_verdict_alone_can_never_close_the_gate_as_met(self):
        evaluation = ur.Evaluation(verdicts={"UI-03": ur.WAIVED, "Live value match": ur.PASS})
        self.assertEqual(evaluation.exit_code, 4)
        evaluation = ur.Evaluation(verdicts={"Live value match": ur.PASS}, waivers={"UI-19": "2026-11-29"})
        self.assertEqual(evaluation.exit_code, 4)
        self.assertEqual(ur.Evaluation(verdicts={"Live value match": ur.PASS}).exit_code, 0)

    def test_an_open_item_or_a_recorded_failure_outranks_a_waiver(self):
        self.assertEqual(self.run_waived(skeleton=None).exit_code, 1)
        self.assertEqual(self.run_waived(observation=None).exit_code, 1)
        failed = self.run_waived(live=LIVE_MISSED)
        self.assertEqual(failed.exit_code, 3)
        rows = five_testers(t2_s="30")
        slow = self.run_gate(
            results=waived_results(WAIVE_REVIEW, findings="No findings."),
            sheet=sheet_text(*rows),
            review=waived_review(),
        )
        self.assertEqual(slow.exit_code, 3)

    # a waiver is recognised only from an explicit marker ----------------------------------
    def test_a_blank_row_without_a_waiver_marker_is_still_open(self):
        evaluation = self.run_gate(sheet=blank_sheet())
        self.assertEqual(evaluation.exit_code, 1)
        self.assertEqual(evaluation.waivers, {})
        pending = [i for i in evaluation.items if "session not recorded" in i[1]]
        self.assertEqual(len(pending), 6)

    def test_empty_cells_never_read_as_a_waiver(self):
        for status in ("", "waived", "WAIVED", "Waived-By-Owner"):
            evaluation = self.run_gate(sheet=marked_sheet(status))
            self.assertEqual(evaluation.exit_code, 1, status)
            self.assertEqual(evaluation.waivers, {}, status)
            self.assertNotIn(ur.WAIVED, evaluation.verdicts.values(), status)

    def test_a_record_with_a_blank_sheet_is_invalid_and_waives_nothing(self):
        evaluation = self.run_waived(sheet=blank_sheet())
        self.assertEqual(evaluation.exit_code, 1)
        self.assertNotIn("UI-03", evaluation.waivers)
        self.assertTrue(any("not marked waived" in t for t in self.invalid_texts(evaluation)))

    def test_a_record_with_a_missing_sheet_or_review_waives_nothing(self):
        for part in ("sheet", "review"):
            evaluation = self.run_waived(**{part: None})
            self.assertEqual(evaluation.exit_code, 1, part)
            self.assertTrue(any("not marked waived" in t for t in self.invalid_texts(evaluation)), part)
        self.assertNotIn("UI-19", self.run_waived(review=None).waivers)

    def test_a_marked_sheet_without_the_owner_record_waives_nothing(self):
        evaluation = self.run_gate(sheet=waived_sheet(), review=waived_review())
        self.assertEqual(evaluation.exit_code, 1)
        self.assertEqual(evaluation.waivers, {})
        invalid = " ".join(self.invalid_texts(evaluation))
        self.assertIn("recording sheet is marked waived", invalid)
        self.assertIn("DOMAIN-REVIEW.md is marked waived", invalid)
        self.assertNotIn(ur.WAIVED, evaluation.verdicts.values())

    def test_a_record_for_one_check_does_not_waive_the_other(self):
        evaluation = self.run_waived(results=waived_results(WAIVE_REVIEW))
        self.assertEqual(evaluation.exit_code, 1)
        self.assertEqual(set(evaluation.waivers), {"UI-19"})
        self.assertTrue(any("UI-03, UI-17" in t for t in self.invalid_texts(evaluation)))

    def test_a_record_over_real_sessions_is_a_contradiction_not_a_waiver(self):
        evaluation = self.run_waived(sheet=sheet_text(*five_testers()))
        self.assertEqual(evaluation.exit_code, 1)
        self.assertTrue(any("not marked waived" in t for t in self.invalid_texts(evaluation)))

    def test_a_partly_waived_sheet_is_invalid(self):
        rows = [make_row("T1"), *({"tester": f"T{n}", "status": ur.WAIVER_MARK} for n in range(2, 6))]
        evaluation = self.run_waived(sheet=sheet_text(*rows))
        self.assertEqual(evaluation.exit_code, 1)
        self.assertTrue(any("all of T1 to T5" in t for t in self.invalid_texts(evaluation)))

    def test_a_waived_row_that_holds_data_is_invalid_nothing_is_invented(self):
        rows = [{"tester": "T3", "status": ur.WAIVER_MARK, "satisfaction": "5"}]
        _rows, problems = load(*rows)
        self.assertEqual(problems[0][0], "invalid")
        self.assertIn("T3", problems[0][1])
        self.assertIn("satisfaction", problems[0][1])
        sheet = marked_sheet(ur.WAIVER_MARK).replace("T3,WAIVED-BY-OWNER,", "T3,WAIVED-BY-OWNER,2026-12-02T10:00:00-06:00,")
        self.assertEqual(self.run_waived(sheet=sheet).exit_code, 1)

    def test_a_waived_review_that_holds_a_review_start_is_invalid(self):
        evaluation = self.run_waived(review=waived_review(start=REVIEW_START))
        self.assertEqual(evaluation.exit_code, 1)
        self.assertTrue(any("holds a Review start" in t for t in self.invalid_texts(evaluation)))
        self.assertNotIn("UI-19", evaluation.waivers)

    def test_findings_marked_waived_need_the_owner_record(self):
        evaluation = self.run_gate(results=complete_results(findings=FINDINGS_WAIVED))
        self.assertEqual(evaluation.exit_code, 1)
        self.assertTrue(any("no owner waiver record" in t for t in self.invalid_texts(evaluation)))

    def test_a_review_only_waiver_does_not_explain_a_waived_findings_line_over_real_sessions(self):
        real_sessions = sheet_text(*five_testers(), make_row("R1", viewport="1366x768"))
        evaluation = self.run_gate(
            results=waived_results(WAIVE_REVIEW), sheet=real_sessions, review=waived_review()
        )
        self.assertEqual(evaluation.exit_code, 1)  # was 4: the findings line was accepted on any waiver
        self.assertTrue(any("for the sessions (UI-03, UI-17)" in t for t in self.invalid_texts(evaluation)))
        # the same sessions with the findings actually written stay exit 4
        written = self.run_gate(
            results=waived_results(WAIVE_REVIEW, findings=results_table(("T1", "UI-03"))),
            sheet=real_sessions,
            review=waived_review(),
        )
        self.assertEqual(written.exit_code, 4)

    def test_a_waiver_for_only_one_of_the_two_session_checks_does_not_explain_it_either(self):
        for record in (
            "- OWNER-WAIVER: 2026-11-29 | UI-03, UI-19 | words\n",
            "- OWNER-WAIVER: 2026-11-29 | UI-17, UI-19 | words\n",
        ):
            evaluation = self.run_waived(results=waived_results(record))
            self.assertEqual(evaluation.exit_code, 1, record)
            self.assertTrue(any("for the sessions" in t for t in self.invalid_texts(evaluation)), record)

    def test_the_sessions_waiver_explains_a_waived_findings_line(self):
        evaluation = self.run_gate(
            results=waived_results(WAIVE_SESSIONS), sheet=waived_sheet(), review=review_text()
        )
        self.assertFalse([t for t in self.invalid_texts(evaluation) if "for the sessions" in t])
        self.assertEqual(evaluation.exit_code, 4)

    def test_the_waiver_line_in_the_findings_is_not_no_findings(self):
        parsed = ur.parse_findings(waived_results())
        self.assertTrue(parsed.waived)
        self.assertFalse(parsed.no_findings)
        self.assertEqual(parsed.items, [])
        both = ur.parse_findings(waived_results(findings=FINDINGS_WAIVED + "\nNo findings.\n"))
        self.assertEqual([tag for tag, _ in both.items], ["invalid"])

    # the record itself --------------------------------------------------------------------
    def test_the_record_parses_ids_and_date(self):
        waivers, problems = ur.parse_waivers(waived_results(WAIVE_ALL))
        self.assertEqual(problems, [])
        self.assertEqual(waivers, dict.fromkeys(("UI-03", "UI-17", "UI-19"), "2026-11-29"))

    def test_a_record_outside_the_waivers_section_is_not_a_record(self):
        text = complete_results(extra="\n" + WAIVE_ALL)
        self.assertEqual(ur.parse_waivers(text), ({}, []))

    def test_bad_records_are_invalid_and_waive_nothing(self):
        cases = {
            "unknown ID": "- OWNER-WAIVER: 2026-11-29 | UI-04 | words\n",
            "bad date": "- OWNER-WAIVER: 2026-13-40 | UI-03 | words\n",
            "no words": "- OWNER-WAIVER: 2026-11-29 | UI-03\n",
            "no date": "- OWNER-WAIVER: UI-03 | words\n",
            "twice": WAIVE_REVIEW + WAIVE_REVIEW,
        }
        for label, record in cases.items():
            waivers, problems = ur.parse_waivers(complete_results(waivers=record))
            self.assertTrue(problems, label)
            self.assertEqual({tag for tag, _ in problems}, {"invalid"}, label)
            if label != "twice":
                self.assertEqual(waivers, {}, label)

    def test_a_bad_record_keeps_the_gate_open(self):
        evaluation = self.run_waived(results=waived_results("- OWNER-WAIVER: soon | UI-03 | words\n"))
        self.assertEqual(evaluation.exit_code, 1)

    # what the people see ------------------------------------------------------------------
    def test_the_report_says_waived_by_owner_with_the_date_and_never_pass(self):
        report = ur.report_markdown(self.run_waived())
        self.assertIn("| UI-03 | waived by owner (2026-11-29) |", report)
        self.assertIn("| Response time (UI-17) | waived by owner (2026-11-29) |", report)
        self.assertIn("| Satisfaction (UI-17) | waived by owner (2026-11-29) |", report)
        self.assertIn("| Domain review (UI-19) | waived by owner (2026-11-29) |", report)
        self.assertIn("R1 not run: waived by owner (2026-11-29)", report)
        for forbidden in ("BAR-", "PENDING-", "WAIVED-BY-OWNER", "—", "–"):
            self.assertNotIn(forbidden, report)
        self.assertNotRegex(report, r"\| (UI-03|Response time \(UI-17\)|Satisfaction \(UI-17\)) \| (pass|met)")

    def test_the_summary_lists_the_waivers_as_not_met(self):
        shown = "\n".join(ur.summary_lines(self.run_waived()))
        self.assertIn("UI-03: not run, waived by owner (2026-11-29)", shown)
        self.assertIn("  UI-03: waived", shown)
        self.assertIn("Waived by the owner, not met: UI-03 (2026-11-29); UI-17 (2026-11-29); UI-19 (2026-11-29)", shown)
        self.assertNotIn("UI-03: pass", shown)


# ---------------------------------------------------------------------------------------------
# The owner's "go without" the T&E skeleton (D-11): an explicit dated record, never inferred
# ---------------------------------------------------------------------------------------------

NO_SKELETON = "- OWNER-NO-SKELETON: 2026-11-30 | The owner chose to go without the skeleton.\n"


class NoSkeletonTests(GateCase):
    """A missing skeleton closes only through the owner's dated record, and never to exit 0."""

    def run_without(self, record=NO_SKELETON, **overrides):
        parts = {"results": complete_results(waivers=record), "skeleton": None}
        parts.update(overrides)
        return self.run_gate(**parts)

    def invalid_texts(self, evaluation):
        return [t for t in texts(evaluation.items) if t.startswith("[invalid]")]

    def test_a_record_with_no_skeleton_file_is_waived_and_exits_four_never_zero(self):
        evaluation = self.run_without()
        self.assertEqual(self.open_texts(evaluation), [])
        self.assertEqual(evaluation.no_skeleton, "2026-11-30")
        self.assertEqual(evaluation.exit_code, ur.EXIT_WAIVED)
        self.assertFalse(evaluation.complete)
        self.assertTrue(evaluation.complete_with_waivers)
        self.assertTrue(any(t.startswith("[waived]") and "03-TE-SKELETON.md" in t for t in texts(evaluation.items)))

    def test_a_blank_skeleton_file_with_the_record_is_waived_too(self):
        evaluation = self.run_without(skeleton="  \n")
        self.assertEqual(self.open_texts(evaluation), [])
        self.assertEqual(evaluation.exit_code, 4)

    def test_a_missing_skeleton_without_the_record_is_never_inferred_and_stays_open(self):
        for skeleton in (None, "  \n"):
            evaluation = self.run_gate(skeleton=skeleton)
            self.assertEqual(evaluation.exit_code, 1, skeleton)
            self.assertIsNone(evaluation.no_skeleton)
            self.assertTrue(any("03-TE-SKELETON.md" in t for t in self.open_texts(evaluation)), skeleton)

    def test_the_record_over_a_real_skeleton_is_a_contradiction_not_a_waiver(self):
        evaluation = self.run_without(skeleton="# T&E skeleton\n")
        self.assertEqual(evaluation.exit_code, 1)
        self.assertIsNone(evaluation.no_skeleton)
        self.assertTrue(any("exists" in t for t in self.invalid_texts(evaluation)))

    def test_a_real_skeleton_without_the_record_changes_nothing(self):
        evaluation = self.run_gate()
        self.assertEqual(evaluation.exit_code, 0)
        self.assertIsNone(evaluation.no_skeleton)

    def test_the_record_never_yields_exit_zero_even_with_every_check_met(self):
        sheet = sheet_text(*five_testers(), make_row("R1", viewport="1366x768"))
        evaluation = self.run_without(sheet=sheet)
        self.assertEqual(set(evaluation.verdicts.values()), {ur.PASS})
        self.assertEqual(self.open_texts(evaluation), [])
        self.assertEqual(evaluation.exit_code, 4)
        self.assertEqual(ur.Evaluation(verdicts={"Live value match": ur.PASS}, no_skeleton="2026-11-30").exit_code, 4)

    def test_an_open_item_or_a_recorded_failure_outranks_the_record(self):
        self.assertEqual(self.run_without(observation=None).exit_code, 1)
        self.assertEqual(self.run_without(live=LIVE_MISSED).exit_code, 3)

    def test_the_record_and_the_usability_waivers_stand_together(self):
        parts = {
            "results": waived_results(WAIVE_ALL + NO_SKELETON),
            "sheet": waived_sheet(),
            "review": waived_review(),
            "skeleton": None,
        }
        evaluation = self.run_gate(**parts)
        self.assertEqual(self.open_texts(evaluation), [])
        self.assertEqual(evaluation.exit_code, 4)
        self.assertEqual(evaluation.no_skeleton, "2026-11-30")
        self.assertEqual(set(evaluation.waivers), {"UI-03", "UI-17", "UI-19"})

    def test_the_record_does_not_waive_a_usability_check(self):
        evaluation = self.run_without(sheet=blank_sheet())
        self.assertEqual(evaluation.exit_code, 1)
        self.assertEqual(evaluation.waivers, {})

    def test_the_record_parses_the_date_and_ignores_other_sections(self):
        self.assertEqual(ur.parse_no_skeleton(complete_results(waivers=NO_SKELETON)), ("2026-11-30", []))
        outside = complete_results(extra="\n" + NO_SKELETON)
        self.assertEqual(ur.parse_no_skeleton(outside), (None, []))

    def test_bad_records_are_invalid_and_waive_nothing(self):
        cases = {
            "bad date": "- OWNER-NO-SKELETON: 2026-13-40 | words\n",
            "no date": "- OWNER-NO-SKELETON: words only\n",
            "no words": "- OWNER-NO-SKELETON: 2026-11-30\n",
            "twice": NO_SKELETON + NO_SKELETON,
        }
        for label, record in cases.items():
            found, problems = ur.parse_no_skeleton(complete_results(waivers=record))
            self.assertIsNone(found, label)
            self.assertEqual({tag for tag, _ in problems}, {"invalid"}, label)
            evaluation = self.run_without(record=record)
            self.assertEqual(evaluation.exit_code, 1, label)
            self.assertIsNone(evaluation.no_skeleton, label)

    def test_the_record_is_not_an_owner_waiver_of_a_usability_check(self):
        waivers, problems = ur.parse_waivers(complete_results(waivers=NO_SKELETON))
        self.assertEqual((waivers, problems), ({}, []))

    def test_the_output_names_the_record_and_the_report_never_calls_it_met(self):
        shown = "\n".join(ur.summary_lines(self.run_without()))
        self.assertIn("T&E skeleton (D-11): not provided, owner record 2026-11-30, not met", shown)
        report = ur.report_markdown(self.run_without())
        self.assertIn("| T&E skeleton (D-11) | not provided, owner record (2026-11-30) |", report)
        for forbidden in ("BAR-", "PENDING-", "—", "–"):
            self.assertNotIn(forbidden, report)


class CommandTests(GateCase):
    def call(self, *args, **overrides):
        out = StringIO()
        paths = self.build(**overrides)
        with (
            mock.patch("dlrcore.management.commands.check_results.default_paths", return_value=paths),
            mock.patch.object(ur, "bars_commit_time", return_value=BARS_AT),
        ):
            try:
                call_command("check_results", *args, stdout=out)
            except CommandError as error:
                return error.returncode, out.getvalue()
        return 0, out.getvalue()

    def test_exit_zero_returns_normally(self):
        code, output = self.call()
        self.assertEqual(code, 0)
        self.assertIn("Bars last changed", output)

    def test_exit_one_while_anything_is_open(self):
        code, output = self.call(skeleton=None)
        self.assertEqual(code, 1)
        self.assertIn("[human] 03-TE-SKELETON.md", output)

    def test_exit_three_for_a_recorded_failure_names_the_missed_bar(self):
        code, output = self.call(sheet=sheet_text(*five_testers(t2_s="30")))
        self.assertEqual(code, 3)
        self.assertIn("Response time (UI-17): fail", output)

    def test_exit_four_is_complete_with_waivers_and_names_them(self):
        code, output = self.call(results=waived_results(), sheet=waived_sheet(), review=waived_review())
        self.assertEqual(code, 4)
        self.assertIn("[waived] UI-19 domain review waived by the owner (2026-11-29)", output)
        self.assertIn("UI-03: waived", output)
        self.assertNotIn("UI-03: pass", output)

    def test_the_error_for_exit_four_says_waivers_not_met(self):
        paths = self.build(results=waived_results(), sheet=waived_sheet(), review=waived_review())
        with (
            mock.patch("dlrcore.management.commands.check_results.default_paths", return_value=paths),
            mock.patch.object(ur, "bars_commit_time", return_value=BARS_AT),
            self.assertRaises(CommandError) as caught,
        ):
            call_command("check_results", stdout=StringIO())
        self.assertEqual(caught.exception.returncode, 4)
        self.assertIn("complete with waivers", str(caught.exception))
        self.assertIn("not met", str(caught.exception))

    def test_exit_four_for_the_skeleton_record_alone_names_it(self):
        paths = self.build(results=complete_results(waivers=NO_SKELETON), skeleton=None)
        with (
            mock.patch("dlrcore.management.commands.check_results.default_paths", return_value=paths),
            mock.patch.object(ur, "bars_commit_time", return_value=BARS_AT),
            self.assertRaises(CommandError) as caught,
        ):
            call_command("check_results", stdout=StringIO())
        self.assertEqual(caught.exception.returncode, 4)
        self.assertIn("T&E skeleton (D-11)", str(caught.exception))
        self.assertIn("not met", str(caught.exception))

    def test_the_output_lists_the_bars_the_scores_and_the_detail_count(self):
        _code, output = self.call(results=complete_results(extra="\nPENDING-DETAIL: later\n"))
        for text in ("BAR-RT-MEDIAN-S: 10", "BAR-SAT-MEAN: 4.0", "UI-03: 5 of 5", "Pending detail-view checks: 1"):
            self.assertIn(text, output)

    def test_report_prints_markdown_tables(self):
        code, output = self.call("--report")
        self.assertEqual(code, 0)
        self.assertIn("| Task | Attempts |", output)
        self.assertIn("5 of 5", output)

    def test_the_real_report_shows_a_waiver_as_waived_never_as_a_pass(self):
        """State-agnostic: whichever checks the owner waived read "waived by owner (date)" in the report."""
        evaluation = ur.evaluate(ur.default_paths())
        out = StringIO()
        try:
            call_command("check_results", "--report", stdout=out)
        except CommandError:
            pass
        output = out.getvalue()
        self.assertIn("| Check | Verdict |", output)
        for name, verdict in evaluation.verdicts.items():
            if verdict == ur.WAIVED:
                words = ur.waived_words(evaluation, ur.WAIVER_OF[name])
                self.assertIn(f"| {name} | {words} |", output)
                self.assertNotRegex(output, rf"\| {re.escape(name)} \| (pass|met) \|")
        for identifier, when in evaluation.waivers.items():
            if identifier == ur.REVIEW_WAIVER:
                self.assertIn(f"| Domain review (UI-19) | waived by owner ({when}) |", output)


class ReportTests(GateCase):
    def test_the_report_holds_no_bar_prefix_marker_or_dash(self):
        for evaluation in (self.run_gate(), ur.evaluate(ur.default_paths())):
            report = ur.report_markdown(evaluation)
            self.assertNotIn("BAR-", report)
            self.assertNotIn("PENDING-", report)
            self.assertNotIn("—", report)
            self.assertNotIn("–", report)

    def test_the_report_shows_x_of_n_medians_and_verdicts(self):
        report = ur.report_markdown(self.run_gate())
        for text in ("5 of 5", "Which city should you not trust right now?", "| pass |", "Mean"):
            self.assertIn(text, report)

    def test_the_report_keeps_r1_apart(self):
        report = ur.report_markdown(self.run_gate(sheet=sheet_text(*five_testers(), make_row("R1", t1_s="9"))))
        self.assertIn("R1", report)
        self.assertIn("reported separately", report)

    def test_a_pipe_in_a_cell_cannot_break_the_table(self):
        report = ur.report_markdown(self.run_gate(review=review_text(reviewer="A|B")))
        self.assertNotIn("A|B", report)
        self.assertIn("A/B", report)


class RealDocumentTests(SimpleTestCase):
    def test_the_real_documents_have_nothing_open_or_invalid(self):
        """State-agnostic: true while waived and after real sessions and a real review are recorded."""
        evaluation = ur.evaluate(ur.default_paths())
        self.assertEqual(evaluation.open_items, [])
        self.assertLessEqual({tag for tag, _ in evaluation.items}, {"waived", "detail"})
        self.assertNotEqual(evaluation.exit_code, ur.EXIT_OPEN)
        self.assertEqual(evaluation.verdicts["SW-F12 lag"], ur.PASS)
        self.assertEqual(evaluation.verdicts["Live value match"], ur.PASS)

    def test_the_real_documents_are_in_the_owners_waived_state(self):
        """The one test that pins the owner's current waived state (D-13, 2026-11-29 and 2026-11-30).

        Every other test about the real documents is state-agnostic. When the real sessions, the real
        review or the T&E skeleton are recorded, change only this test.
        """
        text = ur.RESULTS_PATH.read_text(encoding="utf-8")
        evaluation = ur.evaluate(ur.default_paths())
        waivers, problems = ur.parse_waivers(text)
        self.assertEqual(problems, [])
        self.assertEqual(waivers, {"UI-03": "2026-11-29", "UI-17": "2026-11-29", "UI-19": "2026-11-29"})
        self.assertEqual(evaluation.waivers, waivers)
        for name in ("UI-03", "Response time (UI-17)", "Satisfaction (UI-17)"):
            self.assertEqual(evaluation.verdicts[name], ur.WAIVED, name)
        rows, _problems = ur.load_sheet(ur.SHEET_PATH)
        self.assertEqual({r["status"] for r in rows}, {ur.WAIVER_MARK})
        parsed = ur.parse_findings(text)
        self.assertTrue(parsed.waived)
        self.assertFalse(parsed.no_findings)
        self.assertEqual(ur.parse_no_skeleton(text), ("2026-11-30", []))
        self.assertFalse((ur.PHASE_DIR / ur.SKELETON_FILE).exists())
        self.assertEqual(evaluation.no_skeleton, "2026-11-30")
        self.assertEqual({tag for tag, _ in evaluation.items}, {"waived", "detail"})
        self.assertEqual(evaluation.exit_code, 4)  # never 0 while anything is waived
