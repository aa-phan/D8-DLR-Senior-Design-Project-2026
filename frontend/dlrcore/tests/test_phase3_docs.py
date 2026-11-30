"""Structure tests for the Phase 3 human-facing documents (UI-19, UI-03, UI-17, SW-F12, SW-NF3).

The domain review record, the facilitator protocol, the results document and the traceability row
are written for people, so these tests check only their structure: the fields the gate reads, the
exact wording that must match the code, the privacy rules and the claims that must not outgrow the
evidence.
"""

import re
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

    def test_the_template_parses_as_pending_fields(self):
        review = ur.parse_domain_review(self.text)
        tags = {tag for tag, _text in review.items}
        self.assertEqual(tags, {"human"}, review.items)
        named = " ".join(text for _tag, text in review.items)
        for label in ("Reviewer", "Reviewer role", "Review start", "Findings"):
            with self.subTest(label=label):
                self.assertIn(label, named)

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

    def test_the_gate_reads_the_review_as_pending(self):
        result = ur.evaluate(ur.default_paths())
        review_items = [item for item in result.items if "DOMAIN-REVIEW.md" in item[1]]
        self.assertTrue(review_items)
        self.assertTrue(all(tag == "human" for tag, _text in review_items), review_items)
        self.assertFalse(any("not written" in text for _tag, text in review_items))
        self.assertTrue(any("Review start" in text for _tag, text in review_items))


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
