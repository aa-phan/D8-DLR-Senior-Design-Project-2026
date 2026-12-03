"""Consistency test for the ISO 9241 and ISA-101 traceability list (SW-F11).

The list is a planning document. These checks keep it in step with
REQUIREMENTS.md and DASHBOARD-REQUIREMENTS.md, so a renamed principle, a
cited ID that does not exist, or a drafted requirement that leaks into the
requirements documents before the owner approves it fails a test.
"""

import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

WORKSTREAM = Path(settings.BASE_DIR).parent / ".planning" / "workstreams" / "software-dashboard"
LIST_PATH = WORKSTREAM / "docs" / "ISO-9241-TRACEABILITY.md"
REQUIREMENTS_PATH = WORKSTREAM / "REQUIREMENTS.md"
DASHBOARD_REQUIREMENTS_PATH = WORKSTREAM / "docs" / "DASHBOARD-REQUIREMENTS.md"

# Principle names in the standard's published order (Part 110 clause 4.1 order;
# Part 112 in the 2025 contents order).
SECTIONS = [
    (
        "ISO 9241-110:2020 Interaction principles",
        [
            "Suitability for the user's tasks",
            "Self-descriptiveness",
            "Conformity with user expectations",
            "Learnability",
            "Controllability",
            "Use error robustness",
            "User engagement",
        ],
    ),
    (
        "ISO 9241-112:2025 Presentation of information",
        [
            "Detectability",
            "Discriminability",
            "Conciseness",
            "Unambiguous interpretability",
            "Freedom from distraction",
            "Consistency (internal and external)",
        ],
    ),
    (
        "ISO 9241-11:2018 Usability outcomes",
        ["Effectiveness", "Efficiency", "Satisfaction"],
    ),
    (
        "ISO 9241-210:2019 Human-centred design process",
        [
            "Explicit understanding of users, tasks and environments",
            "Users involved throughout design and development",
            "Design driven and refined by user-centred evaluation",
            "Iterative process",
            "Whole user experience",
            "Multidisciplinary skills and perspectives",
        ],
    ),
    (
        "ISO 9241-171:2025 Software accessibility",
        ["Software accessibility"],
    ),
    (
        "ANSI/ISA-101.01-2015 HMI for process automation",
        [
            "HMI lifecycle and system management (cl. 4)",
            "Human factors and ergonomics (cl. 5)",
            "Display styles and display hierarchy (cl. 6)",
            "User interaction (cl. 7)",
            "Performance: access and navigation (cl. 8)",
            "Training (cl. 9)",
        ],
    ),
]

STATUS_VALUES = {
    "covered",
    "partial",
    "gap (drafted)",
    "gap (approved)",
    "gap (rejected)",
    "not applicable",
    "process evidence",
}
GAP_STATUSES = {"gap (drafted)", "gap (approved)", "gap (rejected)"}
DRAFTED_IDS = {"UI-17", "UI-18", "UI-19"}
PROVED_IN_CODES = {"SD-1", "SD-2", "SD-3", "DD-1", "DD-2"}
EDITION_STRINGS = [
    "ISO 9241-11:2018",
    "ISO 9241-110:2020",
    "ISO 9241-112:2025",
    "ISO 9241-171:2025",
    "ISO 9241-210:2019",
    "ANSI/ISA-101.01-2015",
]
ID_PATTERN = re.compile(r"\b(?:OVR|STA|HEAD|FRESH|LBL|DET|UI|DATA|DEF)-\d{2}\b")

REQUIRED_COLUMNS = ["Requirement IDs", "How checked", "Proved in", "Status"]


def read(path):
    return path.read_text(encoding="utf-8")


def split_sections(text):
    """Map each level-2 heading to the text under it."""
    sections = {}
    current = None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            sections[current] = []
        elif current is not None:
            sections[current].append(line)
    return {heading: "\n".join(lines) for heading, lines in sections.items()}


def parse_table(section_text):
    """Return (header cells, list of row dicts keyed by header) for the first table."""
    rows = [
        [cell.strip() for cell in line.strip().strip("|").split("|")]
        for line in section_text.splitlines()
        if line.strip().startswith("|")
    ]
    header, body = rows[0], rows[2:]
    return header, [dict(zip(header, row)) for row in body if len(row) == len(header)]


def all_rows(text):
    """Yield (section heading, principle name, row dict) for every principle row."""
    sections = split_sections(text)
    for heading, _names in SECTIONS:
        _header, rows = parse_table(sections[heading])
        for row in rows:
            yield heading, next(iter(row.values())), row


def drafted_status(text):
    """Map each drafted ID to the status line under its subsection."""
    section = split_sections(text)["Drafted requirements for gaps"]
    result = {}
    for block in re.split(r"^### ", section, flags=re.MULTILINE)[1:]:
        id_match = re.search(r"^- Drafted ID: (UI-\d{2})$", block, flags=re.MULTILINE)
        status_match = re.search(
            r"^- Status: (gap \((?:drafted|approved|rejected)\))", block, flags=re.MULTILINE
        )
        done_when = re.search(r"^- Done when: \S", block, flags=re.MULTILINE)
        result[id_match.group(1)] = {
            "status": status_match.group(1),
            "done_when": bool(done_when),
        }
    return result


class TraceabilityListTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.text = read(LIST_PATH)
        cls.requirements = read(REQUIREMENTS_PATH)
        cls.dashboard_requirements = read(DASHBOARD_REQUIREMENTS_PATH)

    def test_no_em_or_en_dash_anywhere(self):
        self.assertNotIn("—", self.text)
        self.assertNotIn("–", self.text)

    def test_every_standard_section_lists_its_principles_in_published_order(self):
        sections = split_sections(self.text)
        for heading, names in SECTIONS:
            with self.subTest(section=heading):
                self.assertIn(heading, sections)
                header, rows = parse_table(sections[heading])
                for column in REQUIRED_COLUMNS:
                    self.assertIn(column, header)
                first_column = [next(iter(row.values())) for row in rows]
                # Equality checks the exact names, their order and that each appears once.
                self.assertEqual(first_column, names)

    def test_document_has_the_planned_level_two_sections(self):
        headings = set(split_sections(self.text))
        for expected in [
            "How to read this list",
            "Sources and editions",
            "Drafted requirements for gaps",
            "Residual risks",
            "Notes for the owner",
        ]:
            self.assertIn(expected, headings)
        self.assertGreaterEqual(len(headings), 11)

    def test_every_row_has_exactly_one_status_from_the_vocabulary(self):
        for heading, name, row in all_rows(self.text):
            with self.subTest(section=heading, principle=name):
                self.assertIn(row["Status"], STATUS_VALUES)

    def test_not_applicable_rows_carry_a_reason(self):
        found = 0
        for heading, name, row in all_rows(self.text):
            if row["Status"] != "not applicable":
                continue
            found += 1
            with self.subTest(section=heading, principle=name):
                self.assertRegex(" ".join(row.values()), r"Reason: \S.{9,}")
        self.assertGreater(found, 0)

    def test_only_process_or_not_applicable_rows_may_lack_requirement_ids(self):
        for heading, name, row in all_rows(self.text):
            with self.subTest(section=heading, principle=name):
                self.assertTrue(row["Requirement IDs"])
                if row["Status"] not in {"process evidence", "not applicable"}:
                    self.assertTrue(ID_PATTERN.search(row["Requirement IDs"]))

    def test_gap_rows_name_a_drafted_id_that_has_a_done_when_test(self):
        drafted = drafted_status(self.text)
        self.assertEqual(set(drafted), DRAFTED_IDS)
        gap_rows = 0
        for heading, name, row in all_rows(self.text):
            if row["Status"] not in GAP_STATUSES:
                continue
            gap_rows += 1
            with self.subTest(section=heading, principle=name):
                named = set(ID_PATTERN.findall(row["Requirement IDs"])) & DRAFTED_IDS
                self.assertTrue(named, "a gap row must name a drafted ID")
                for requirement_id in named:
                    self.assertTrue(drafted[requirement_id]["done_when"])
                    self.assertEqual(drafted[requirement_id]["status"], row["Status"])
        self.assertGreaterEqual(gap_rows, 3)

    def test_every_drafted_id_has_a_done_when_test(self):
        for requirement_id, info in drafted_status(self.text).items():
            with self.subTest(requirement=requirement_id):
                self.assertTrue(info["done_when"])

    def test_proved_in_cells_use_only_the_known_codes(self):
        for heading, name, row in all_rows(self.text):
            if row["Status"] == "not applicable":
                continue
            with self.subTest(section=heading, principle=name):
                codes = [code.strip() for code in row["Proved in"].split(",")]
                self.assertTrue(codes)
                self.assertTrue(set(codes) <= PROVED_IN_CODES, codes)

    def test_every_cited_id_exists_in_requirements_except_drafted_gap_ids(self):
        cited = set(ID_PATTERN.findall(self.text)) - DRAFTED_IDS
        self.assertTrue(cited)
        for requirement_id in sorted(cited):
            with self.subTest(requirement=requirement_id):
                self.assertRegex(self.requirements, rf"\b{requirement_id}\b")

    def test_drafted_ids_enter_requirements_only_once_approved(self):
        for requirement_id, info in drafted_status(self.text).items():
            in_checklist = re.search(rf"\b{requirement_id}\b", self.requirements) is not None
            in_document = re.search(rf"\b{requirement_id}\b", self.dashboard_requirements) is not None
            with self.subTest(requirement=requirement_id, status=info["status"]):
                if info["status"] == "gap (approved)":
                    self.assertTrue(in_checklist and in_document)
                else:
                    # gap (drafted) and gap (rejected): nothing is added (D-14).
                    self.assertFalse(in_checklist)
                    self.assertFalse(in_document)

    def test_sources_section_names_all_six_editions(self):
        sources = split_sections(self.text)["Sources and editions"]
        for edition in EDITION_STRINGS:
            with self.subTest(edition=edition):
                self.assertIn(edition, sources)

    def test_owner_decisions_are_recorded(self):
        # D-14 and the owner's sleep decision (plan 01-03), applied by plan 01-08.
        self.assertNotIn("gap (drafted)", self.text)
        self.assertNotIn("Owner decision: pending", self.text)
        risks = split_sections(self.text)["Residual risks"]
        self.assertIn("Sleep decision: option-conservative", risks)
        self.assertIn("IMPLEMENTED", risks)
        self.assertIn("SleepChoiceTests", risks)
        for requirement_id, info in drafted_status(self.text).items():
            with self.subTest(requirement=requirement_id):
                self.assertEqual(info["status"], "gap (approved)")

    def test_approved_gaps_are_on_the_roadmap_requirements_line_of_their_phase(self):
        roadmap = read(WORKSTREAM / "ROADMAP.md")
        lines = [line for line in roadmap.splitlines() if line.startswith("**Requirements**:")]
        phase_1 = next(line for line in lines if "SW-F11" in line)
        phase_3 = next(line for line in lines if "SW-F12" in line)
        self.assertIn("UI-18", phase_1)
        for requirement_id in ("UI-17", "UI-19"):
            with self.subTest(requirement=requirement_id):
                self.assertIn(requirement_id, phase_3)
        # Each approved gap belongs to exactly one phase's Requirements line.
        # Plan-list prose elsewhere in the roadmap may name the ID freely.
        requirements_text = "\n".join(lines)
        for requirement_id in sorted(DRAFTED_IDS):
            with self.subTest(requirement=requirement_id):
                self.assertEqual(requirements_text.count(requirement_id), 1)
