"""Structure tests for the Phase 3 human-facing documents (UI-19, UI-03, UI-17, SW-F12, SW-NF3).

The domain review record, the facilitator protocol, the results document and the traceability row
are written for people, so these tests check only their structure: the fields the gate reads, the
exact wording that must match the code, the privacy rules and the claims that must not outgrow the
evidence.
"""

import re
import shutil
import subprocess
from pathlib import Path

from django.test import SimpleTestCase

from . import usability_results as ur
from .usability_fixtures import (
    QUESTIONS_A,
    SATISFACTION_QUESTION,
    SATISFACTION_SCALE,
    TASKS_B,
)

REVIEW_TEXT_PATH = ur.REVIEW_PATH
PROTOCOL_PATH = ur.DOCS_DIR / "USABILITY-PROTOCOL.md"
RESULTS_TEXT_PATH = ur.RESULTS_PATH
TRACEABILITY_PATH = ur.DOCS_DIR / "ISO-9241-TRACEABILITY.md"

EM_DASH, EN_DASH = "—", "–"
LIST_ID = re.compile(r"^- ([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+):", re.MULTILINE)


def read(path):
    return Path(path).read_text(encoding="utf-8")


class DomainReviewTemplateTests(SimpleTestCase):
    """DOMAIN-REVIEW.md is a ready-to-fill record that the gate reads as fields for a person."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.text = read(REVIEW_TEXT_PATH)
        cls.sections = ur._sections(cls.text)

    def test_the_record_is_either_waived_with_nothing_invented_or_filled_in(self):
        """Whichever state it is in: a waived review holds no name, role, start or finding, a real one holds them."""
        review = ur.parse_domain_review(self.text)
        self.assertEqual(review.items, [])
        if review.waived:
            self.assertIsNone(review.reviewer)
            self.assertIsNone(review.role)
            self.assertIsNone(review.start)
            self.assertEqual(review.findings, [])
            self.assertFalse(review.no_findings)
        else:
            self.assertTrue(review.reviewer)
            self.assertIn(review.role, ur.REVIEW_ROLES)
            self.assertIsNotNone(review.start)
            self.assertTrue(review.findings or review.no_findings)
        self.assertNotIn("PENDING-HUMAN", self.text)

    def test_every_checklist_id_exists(self):
        known = ur.known_requirement_ids(read(ur.REQUIREMENTS_PATH))
        for heading in ("Checklist", "IDs a finding may use"):
            ids = LIST_ID.findall(self.sections[heading])
            self.assertGreaterEqual(len(ids), 17, heading)
            for requirement_id in ids:
                with self.subTest(heading=heading, requirement=requirement_id):
                    self.assertIn(requirement_id, known)
        checklist = LIST_ID.findall(self.sections["Checklist"])
        allowed = LIST_ID.findall(self.sections["IDs a finding may use"])
        self.assertEqual(checklist, allowed)

    def test_no_em_or_en_dash(self):
        self.assertNotIn(EM_DASH, self.text)
        self.assertNotIn(EN_DASH, self.text)

    def test_the_gate_reads_a_waived_review_as_waived_never_as_done(self):
        result = ur.evaluate(ur.default_paths())
        review_items = [item for item in result.items if "DOMAIN-REVIEW.md" in item[1]]
        self.assertEqual(review_items, [])  # nothing open or invalid about the file itself
        waived = ur.parse_domain_review(self.text).waived
        self.assertEqual("UI-19" in result.waivers, waived)
        self.assertEqual(any(tag == "waived" and "UI-19" in text for tag, text in result.items), waived)
        if waived:
            self.assertNotEqual(result.exit_code, 0)


OFFLINE_PREFIX = (
    "DJANGO_DEBUG=1 SUPABASE_URL=https://supabase.invalid "
    "SUPABASE_PUBLISHABLE_KEY=offline-not-a-key"
)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


class ProtocolTests(SimpleTestCase):
    """USABILITY-PROTOCOL.md is word for word the same for every tester (D-07) and keeps testers anonymous (D-03)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.text = read(PROTOCOL_PATH)
        cls.sections = ur._sections(cls.text)

    def test_the_script_holds_every_question_and_task_exactly(self):
        for wording in (*QUESTIONS_A, *TASKS_B, SATISFACTION_QUESTION, SATISFACTION_SCALE):
            with self.subTest(wording=wording):
                self.assertIn(wording, self.text)

    def test_the_only_help_is_the_one_sentence(self):
        self.assertIn("Please do what you think is best.", self.text)
        self.assertRegex(self.text, r"(?i)no other help")

    def test_the_start_lines_use_the_offline_prefix_for_both_fixtures_and_the_small_screen(self):
        lines = [line for line in self.text.splitlines() if "usability_session" in line]
        for flag in ("--fixture a", "--fixture b", "--viewport 1366x768"):
            with self.subTest(flag=flag):
                matching = [line for line in lines if flag in line]
                self.assertTrue(matching, flag)
                self.assertTrue(all(OFFLINE_PREFIX in line for line in matching), matching)
        self.assertRegex(self.text, r"(?i)never put (a|the) real key")
        self.assertIn("--browser chromium", self.text)

    def test_every_recording_sheet_column_is_named(self):
        header = read(ur.SHEET_PATH).splitlines()[0].split(",")
        self.assertEqual(tuple(header), ur.SHEET_HEADER)
        for column in header:
            with self.subTest(column=column):
                self.assertIn(f"`{column}`", self.text)
        self.assertIn("Exposure:", self.text)
        self.assertIn('"cap"', self.text)

    def test_the_sections_the_plan_requires_are_present(self):
        for heading in (
            "Purpose and scope",
            "Recruit",
            "Privacy",
            "Setup",
            "Before session 1",
            "Script",
            "Help rule",
            "Things a tester may notice",
            "Interruption rule",
            "Recording",
            "After the sessions",
        ):
            with self.subTest(heading=heading):
                self.assertIn(heading, self.sections)

    def test_task_3_lands_on_history_and_the_wording_stays(self):
        notice = self.sections["Things a tester may notice"]
        for needle in (
            "Rating history is not available on this page yet.",
            "OVR-03",
            "DET-03",
            "WR-01",
            "WR-03",
            "UI-04",
            "OVR-02",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, notice)

    def test_testers_are_numbers_only(self):
        privacy = self.sections["Privacy"]
        for rule in ("numbers only", "outside the repository", "audio", "video", "screen recording"):
            with self.subTest(rule=rule):
                self.assertIn(rule, privacy)

    def test_the_five_second_view_measures_the_summary_line_and_the_cards(self):
        self.assertIn("summary line", self.sections["Purpose and scope"])
        self.assertIn("--kiosk", self.sections["Setup"])

    def test_no_em_or_en_dash_and_no_e_mail_address(self):
        self.assertNotIn(EM_DASH, self.text)
        self.assertNotIn(EN_DASH, self.text)
        self.assertIsNone(EMAIL.search(self.text))


CRITERION_1 = "Criterion 1: displayed values match their source rows"
CRITERION_2 = "Criterion 2: injected faults show the documented display"
ISO_ROWS = "ISO 9241 rows this evidence supports (SW-NF3)"
DETAIL_CHECKS = "Pending detail-view checks (D-02)"
LIMITS = "Known limits and waivers"
FAULT_COLUMNS = ["Fault", "Injection", "Documented display", "Where documented", "Proved by", "Screenshot"]
FAULT_TESTS = ur.REPO_ROOT / "frontend" / "homepage" / "test_fault_injection_browser.py"

def table_rows(section):
    """The rows of the first Markdown table in ``section`` as (header, [row cells])."""
    lines = [line.strip() for line in section.splitlines() if line.strip().startswith("|")]
    cells = [[cell.strip() for cell in line.strip("|").split("|")] for line in lines]
    cells = [row for row in cells if not all(set(cell) <= set("- :") for cell in row)]
    return (cells[0], cells[1:]) if cells else ([], [])


class ResultsEvidenceTests(SimpleTestCase):
    """TEST-RESULTS.md carries what the automated plans proved, and no more than the evidence shows."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.text = read(RESULTS_TEXT_PATH)
        cls.sections = ur._sections(cls.text)

    def test_criterion_2_is_a_five_row_table_with_existing_tests_and_screenshots(self):
        section = self.sections[CRITERION_2]
        self.assertNotIn("PENDING-RESULTS", section)
        header, rows = table_rows(section)
        self.assertEqual(header, FAULT_COLUMNS)
        self.assertEqual(len(rows), 5)
        fault_test_source = read(FAULT_TESTS)
        for row in rows:
            fault = row[0]
            with self.subTest(fault=fault):
                self.assertTrue(all(row), row)
                test_name = re.search(r"FaultDisplayTests\.(test_\w+)", row[4])
                self.assertIsNotNone(test_name, row[4])
                self.assertIn(f"def {test_name.group(1)}(", fault_test_source)
                shot = row[5].strip("`")
                self.assertTrue(shot.startswith("03-screenshots/fault-"), row[5])
                self.assertTrue((ur.PHASE_DIR / shot).is_file(), row[5])
        documented = " ".join(row[3] for row in rows)
        for needle in ("ch. 5.2", "ch. 6.8", "FOUNDATION-INTERFACE.md", "STA-02", "STA-03", "UI-14", "UI-15"):
            with self.subTest(needle=needle):
                self.assertIn(needle, documented)

    def test_criterion_1_names_the_twin_command_and_the_live_run(self):
        section = self.sections[CRITERION_1]
        self.assertIn("manage.py test dlrcore.tests.test_valuematch", section)
        for needle in ("CST", "CDT", "DST", "negative control"):
            with self.subTest(needle=needle):
                self.assertIn(needle, section)
        live = ur.PHASE_DIR / ur.LIVE_FILE
        report = live.read_text(encoding="utf-8") if live.is_file() else ""
        mismatches = re.search(r"^Mismatches: (\d+)", report, re.MULTILINE)
        fields = re.search(r"^Fields checked: (\d+)", report, re.MULTILINE)
        if mismatches and fields:
            self.assertIn(f"{fields.group(1)} fields", section)
            self.assertIn(f"{mismatches.group(1)} mismatches", section)
            self.assertNotIn("PENDING-RESULTS", section)
        else:
            self.assertIn("Live run: PENDING-RESULTS", section)

    def test_pending_detail_checks_are_listed_one_per_line_and_only_there(self):
        lines = [line for line in self.sections[DETAIL_CHECKS].splitlines() if line.startswith("PENDING-DETAIL:")]
        self.assertGreaterEqual(len(lines), 13)
        named = " ".join(lines)
        for needle in (
            "DET-01", "DET-02", "DET-03", "DET-04", "DET-05", "DET-06", "DATA-03", "DATA-04",
            "UI-09", "UI-10", "value match", "task 3", "keyboard walk", "Whole user experience",
        ):
            with self.subTest(check=needle):
                self.assertIn(needle, named)
        for heading, body in self.sections.items():
            if heading in (DETAIL_CHECKS, "How to use this document"):
                continue
            with self.subTest(heading=heading):
                self.assertNotIn("PENDING-DETAIL", body)

    def test_whole_user_experience_is_partial_with_the_missing_part_named(self):
        rows = {}
        for line in read(TRACEABILITY_PATH).splitlines():
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if line.startswith("|") and len(cells) == 6:
                rows[cells[0]] = cells
        whole = rows["Whole user experience"]
        self.assertEqual(whole[5], "partial")
        self.assertEqual(whole[4], "SD-3, DD-2")
        self.assertIn("D-02", whole[3])
        self.assertIn("detail view", whole[3])
        for principle in ("Efficiency", "Satisfaction"):
            with self.subTest(principle=principle):
                self.assertEqual(rows[principle][5], "gap (approved)")

    def test_the_iso_rows_do_not_claim_more_than_the_evidence(self):
        section = self.sections[ISO_ROWS]
        header, rows = table_rows(section)
        self.assertGreaterEqual(len(rows), 6)
        by_name = {row[0]: row for row in rows}
        for outcome in ("effectiveness", "efficiency", "satisfaction"):
            with self.subTest(outcome=outcome):
                self.assertRegex(section, rf"(?i){outcome}")
        for principle in (
            "Users involved throughout design and development",
            "Design driven and refined by user-centred evaluation",
            "Whole user experience",
        ):
            with self.subTest(principle=principle):
                self.assertIn(principle, by_name)
        whole = " ".join(by_name["Whole user experience"])
        self.assertIn("partial", whole)
        self.assertNotRegex(whole, r"(?i)\bcovered\b")
        waivers, _problems = ur.parse_waivers(self.text)
        for outcome, identifier in (("Effectiveness", "UI-03"), ("Efficiency", "UI-17"), ("Satisfaction", "UI-17")):
            if identifier in waivers:  # a waived check claims nothing, whatever the date of the waiver
                with self.subTest(outcome=outcome):
                    self.assertIn(f"waived by owner, {waivers[identifier]}", by_name[outcome][4])
        self.assertNotIn("PENDING-RESULTS", " ".join(" ".join(row) for row in rows))

    def test_known_limits_hold_the_waiver_and_every_accepted_limit(self):
        section = self.sections[LIMITS]
        self.assertNotIn("PENDING-RESULTS", section)
        for needle in (
            "D-01", "dashboard-detail", "waived", "WR-01", "WR-02", "UI-04", "WR-03",
            "OVR-02", "History page", "Chromium", "descriptive", "satisfaction", "lag",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, section)

    def test_the_summary_line_is_named_as_part_of_the_five_second_measure(self):
        self.assertIn("summary line", self.text)
        self.assertIn("--kiosk", self.text)

    def test_the_bar_prefix_stays_in_the_bars_section(self):
        for heading, body in self.sections.items():
            if heading == "Pre-registered bars":
                continue
            with self.subTest(heading=heading):
                self.assertNotIn(ur.BAR_PREFIX, body)

    def test_no_em_or_en_dash(self):
        self.assertNotIn(EM_DASH, self.text)
        self.assertNotIn(EN_DASH, self.text)


PASTE_MAP = "Paste map"
PASTE_HEADER = ["Criterion", "Paste from", "What it holds", "Status"]
OBSERVATION_PATH = ur.PHASE_DIR / ur.OBSERVATION_FILE
SKELETON_PATH = ur.PHASE_DIR / ur.SKELETON_FILE
WAIVED_SECTIONS = ("Domain review (UI-19)", "Five-second test (UI-03)", "Timed tasks and satisfaction (UI-17)")
SF12 = "SW-F12 end to end: a new hourly row reaches the overview"
USABILITY = "Criterion 3: usability review"


def headings_of(text):
    return {line.lstrip("#").strip() for line in text.splitlines() if re.match(r"^#{1,6} ", line)}


def table_lines(section):
    return [line.strip() for line in section.splitlines() if line.strip().startswith("|")]


def subsection(section, name):
    return section.split(f"### {name}")[1].split("###")[0]


class FinishedResultsTests(SimpleTestCase):
    """The finished state of TEST-RESULTS.md: every figure from the gate, nothing the evidence does not show."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.text = read(RESULTS_TEXT_PATH)
        cls.sections = ur._sections(cls.text)
        cls.evaluation = ur.evaluate(ur.default_paths())
        cls.report = ur.report_markdown(cls.evaluation)

    def test_the_paste_map_points_every_criterion_at_an_existing_heading(self):
        header, rows = table_rows(self.sections[PASTE_MAP])
        self.assertEqual(header, PASTE_HEADER)
        headings = headings_of(self.text)
        for row in rows:
            with self.subTest(row=row[0]):
                self.assertTrue(all(row), row)
                self.assertIn(row[1], headings)
        pasted = " ".join(row[1] for row in rows)
        for needle in ("Criterion 1", "Criterion 2", "SW-F12", "Criterion 3", "ISO 9241", "Pending detail-view"):
            with self.subTest(needle=needle):
                self.assertIn(needle, pasted)
        order = list(self.sections)
        self.assertLess(order.index(PASTE_MAP), order.index("Pre-registered bars"))

    def test_a_skeleton_is_mapped_placeholder_by_placeholder_or_the_owner_recorded_going_without(self):
        if SKELETON_PATH.is_file() and SKELETON_PATH.read_text(encoding="utf-8").strip():
            left = " ".join(row[0] for row in table_rows(self.sections[PASTE_MAP])[1])
            for line in SKELETON_PATH.read_text(encoding="utf-8").splitlines():
                placeholder = line.lstrip("#").strip()
                if placeholder:
                    with self.subTest(placeholder=placeholder):
                        self.assertIn(placeholder, left)
        else:
            found, problems = ur.parse_no_skeleton(self.text)
            self.assertEqual(problems, [])
            self.assertIsNotNone(found, "no skeleton file and no OWNER-NO-SKELETON record")
            self.assertEqual(self.evaluation.no_skeleton, found)
            self.assertNotEqual(self.evaluation.exit_code, 0)

    def test_no_pending_human_or_results_marker_and_the_detail_lines_remain(self):
        self.assertNotIn("PENDING-HUMAN", self.text)
        self.assertNotIn("PENDING-RESULTS", self.text)
        lines = [line for line in self.text.splitlines() if line.startswith("PENDING-DETAIL:")]
        self.assertGreaterEqual(len(lines), 13)
        self.assertEqual(self.evaluation.open_items, [])

    def test_every_missed_bar_is_named_and_filed_or_none_is_missed(self):
        missed = [name for name, verdict in self.evaluation.verdicts.items() if verdict == ur.FAIL]
        limits = self.sections[LIMITS]
        if not missed:
            self.assertIn("Bars missed: none", limits)
            return
        self.assertIn("Bars missed", limits)
        findings = ur.parse_findings(self.text)
        filed = " ".join(f"{row['Source']} {row['Requirement ID']} {row['Finding']}" for row in findings.rows)
        for name in missed:
            with self.subTest(bar=name):
                self.assertIn(name, limits)
                self.assertIn("Results", filed)

    def test_the_bar_lines_have_a_commit_history(self):
        """At least one commit changed a bar line. It does not count them: a squash, a rebase or a later
        legitimate bar commit changes the number, and a shallow clone or a tarball has no history at all."""
        gap = ur.bar_history_gap(RESULTS_TEXT_PATH)
        if gap:
            self.skipTest(f"the bar commit history cannot be read here: {gap}")
        relative = str(RESULTS_TEXT_PATH.resolve().relative_to(ur.REPO_ROOT))
        done = subprocess.run(
            [shutil.which("git"), "log", "-G", ur.BAR_PREFIX, "--oneline", "--", relative],
            cwd=ur.REPO_ROOT, capture_output=True, text=True, check=True,
        )  # fmt: skip
        self.assertGreaterEqual(len(done.stdout.strip().splitlines()), 1, done.stdout)

    def test_waived_sections_claim_nothing(self):
        """Each section whose check the owner waived says so with its own recorded date and claims no figure."""
        section = self.sections[USABILITY]
        waivers, _problems = ur.parse_waivers(self.text)
        waived_by = {
            "Domain review (UI-19)": "UI-19",
            "Five-second test (UI-03)": "UI-03",
            "Timed tasks and satisfaction (UI-17)": "UI-17",
        }
        for name in WAIVED_SECTIONS:
            identifier = waived_by[name]
            if identifier not in waivers:
                continue  # recorded for real: its figures come from the gate, checked elsewhere
            body = subsection(section, name)
            with self.subTest(section=name):
                self.assertIn(waivers[identifier], body)
                self.assertRegex(body, r"(?i)(not run|waived)")
                self.assertNotRegex(body, r"(?i)\bmedian of\b|\bmean of\b|\d+ of 5 testers (answered|were)")
        if waivers:
            self.assertIn("not met", section)

    def test_the_gate_tables_are_copied_not_retyped(self):
        review = subsection(self.sections[USABILITY], "Domain review (UI-19)")
        observed = self.sections[SF12]
        gate_lines = {line.strip() for line in self.report.splitlines()}
        for line in table_lines(review) + table_lines(observed)[:3]:
            with self.subTest(line=line):
                self.assertIn(line, gate_lines)

    def test_the_per_city_lag_rows_equal_the_observation_file(self):
        observation = OBSERVATION_PATH.read_text(encoding="utf-8")
        section = self.sections[SF12]
        rows = table_lines(observation)
        self.assertGreaterEqual(len(rows), 5)
        for line in rows:
            with self.subTest(line=line[:40]):
                self.assertIn(line, section)
        self.assertIn(ur.parse_bars(self.text)["BAR-LAG-S"][0], section)  # the lag bar, whatever the owner set
        observed = re.search(r"^Observed: (\d+ of \d+)$", observation, re.MULTILINE)
        self.assertIsNotNone(observed)
        self.assertIn(observed.group(1), section)

    def test_the_iso_rows_are_filled_and_claim_no_more_than_the_waived_evidence(self):
        header, rows = table_rows(self.sections[ISO_ROWS])
        self.assertEqual(len(rows), 6)
        for row in rows:
            with self.subTest(principle=row[0]):
                self.assertTrue(all(row), row)
                self.assertNotRegex(row[4], r"PENDING-")
        by_name = {row[0]: row for row in rows}
        waivers, _problems = ur.parse_waivers(self.text)
        for name, identifier in (("Effectiveness", "UI-03"), ("Efficiency", "UI-17"), ("Satisfaction", "UI-17")):
            if identifier in waivers:  # only a waived check must read "Not run"
                with self.subTest(outcome=name):
                    self.assertIn("Not run", by_name[name][4])
