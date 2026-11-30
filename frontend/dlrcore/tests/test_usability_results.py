"""Tests for the criterion 3 gate: bars, sheet, scoring, review, findings, date order (UI-03, UI-17, UI-19)."""

import csv
import shutil
import tempfile
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from fractions import Fraction
from io import StringIO
from pathlib import Path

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
        self.assertEqual(bars["BAR-LAG-S"][0], "120")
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
        if shutil.which("git") is None:
            self.skipTest("git is not available on this machine")
        stamp = ur.bars_commit_time(ur.RESULTS_PATH)
        self.assertIsNotNone(stamp)
        self.assertIsNotNone(stamp.tzinfo)


class ResultsGateTests(SimpleTestCase):
    def test_check_results_is_open_while_the_bars_are_proposed(self):
        out = StringIO()
        with self.assertRaises(CommandError) as caught:
            call_command("check_results", stdout=out)
        self.assertEqual(caught.exception.returncode, 1)
        self.assertIn("bars not confirmed", out.getvalue())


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
        rows, problems = ur.load_sheet(ur.SHEET_PATH)
        self.assertEqual(problems, [])
        self.assertEqual([r["tester"] for r in rows], ["T1", "T2", "T3", "T4", "T5", "R1"])
        self.assertEqual({r["status"] for r in rows}, {"PENDING-HUMAN"})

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

    def test_the_task_verdict_fails_when_any_task_fails_and_passes_when_all_pass(self):
        self.assertEqual(self.tasks(five_testers())["verdict"], "pass")
        self.assertEqual(self.tasks(five_testers(t2_s="30"))["verdict"], "fail")

    def test_fewer_than_five_valid_testers_leaves_the_tasks_not_run(self):
        self.assertEqual(self.tasks(five_testers()[:3])["verdict"], "not run")

    def test_r1_is_scored_separately_with_one_sample(self):
        rows = five_testers() + [make_row("R1", viewport="1366x768", t1_s="9")]
        loaded, _ = load(*rows)
        r1 = ur.score_tasks([r for r in loaded if r["tester"] == "R1"], KEY_B, BARS, required=1)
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
            results.write_text(
                ur.RESULTS_PATH.read_text(encoding="utf-8").replace(
                    "- BAR-STATUS: proposed", "- BAR-STATUS: confirmed"
                ),
                encoding="utf-8",
            )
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
        evaluation = self.run_gate(ur.SHEET_PATH.read_text(encoding="utf-8"))
        pending = [i for i in evaluation.items if "PENDING-HUMAN" in i[1]]
        self.assertEqual(len(pending), 6)
        self.assertEqual({tag for tag, _ in pending}, {"human"})
        self.assertFalse([i for i in evaluation.items if i[0] == "invalid"])

    def test_the_blank_sheet_reports_ui_03_and_ui_17_as_not_run(self):
        evaluation = self.run_gate(ur.SHEET_PATH.read_text(encoding="utf-8"))
        shown = texts(evaluation.items)
        self.assertTrue(any("UI-03" in t and "not run" in t for t in shown), shown)
        self.assertTrue(any("UI-17" in t and "not run" in t for t in shown), shown)
        self.assertEqual(evaluation.scores["five_second"]["verdict"], "not run")
        self.assertEqual(evaluation.scores["tasks"]["verdict"], "not run")
        self.assertEqual(evaluation.scores["satisfaction"]["verdict"], "not run")

    def test_a_filled_sheet_stores_the_scores_and_adds_no_item(self):
        evaluation = self.run_gate(sheet_text(*five_testers()))
        self.assertEqual(evaluation.scores["five_second"]["verdict"], "pass")
        self.assertEqual(evaluation.scores["tasks"]["verdict"], "pass")
        self.assertEqual(evaluation.scores["satisfaction"]["verdict"], "pass")
        self.assertEqual(evaluation.items, [])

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
            (root / "TEST-RESULTS.md").write_text(
                ur.RESULTS_PATH.read_text(encoding="utf-8"), encoding="utf-8"
            )
            paths = ur.Paths(
                results=root / "TEST-RESULTS.md",
                sheet=root / "missing.csv",
                review=root / "x",
                requirements=ur.REQUIREMENTS_PATH,
                phase_dir=root,
            )
            evaluation = ur.evaluate(paths, bars_committed_at=NOW)
        self.assertIn("[human] USABILITY-RECORDING-SHEET.csv not written", texts(evaluation.items))
