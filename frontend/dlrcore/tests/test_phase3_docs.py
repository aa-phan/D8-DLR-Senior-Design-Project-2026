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
