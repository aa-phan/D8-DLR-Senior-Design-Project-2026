"""Doc-to-code consistency checks for DASHBOARD-REQUIREMENTS.md (plan 01-08, D-09).

The requirements document is the contract both workstreams and the Phase 3 review read. These
checks tie the restated text to the code so the two cannot drift apart silently: the column list
of DATA-02 against the data layer's select, and (later in this file) the banner sentences of
UI-14 against the banner template as it renders.
"""

import re
from pathlib import Path

from django.conf import settings
from django.template.loader import render_to_string
from django.test import SimpleTestCase

from dlrcore.datalayer import LATEST_SELECT

WORKSTREAM = Path(settings.BASE_DIR).parent / ".planning" / "workstreams" / "software-dashboard"
DOCUMENT_PATH = WORKSTREAM / "docs" / "DASHBOARD-REQUIREMENTS.md"


def requirement_bullet(text, requirement_id):
    """Return a requirement's bullet: from its '- **ID**' line to the next bullet or heading."""
    start = re.search(rf"^- \*\*{re.escape(requirement_id)}\b", text, flags=re.MULTILINE)
    if start is None:
        raise AssertionError(f"{requirement_id} has no bullet in the document")
    rest = text[start.start():]
    following = re.search(r"^(?:- \*\*|#{1,6} )", rest[1:], flags=re.MULTILINE)
    return rest if following is None else rest[: following.start() + 1]


def chapter(text, heading):
    """Return the text under one level-2 heading, up to the next level-2 heading."""
    start = text.index(heading)
    following = re.search(r"^## ", text[start + len(heading):], flags=re.MULTILINE)
    end = len(text) if following is None else start + len(heading) + following.start()
    return text[start:end]


def collapse(text):
    """Collapse every run of whitespace to one space."""
    return re.sub(r"\s+", " ", text).strip()


class RequirementsDocumentTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.text = DOCUMENT_PATH.read_text(encoding="utf-8")

    def test_data_02_column_list_equals_the_data_layer_select(self):
        bullet = requirement_bullet(self.text, "DATA-02")
        listed = re.search(r"columns the cards need:(.*?)\.(?:\s|$)", bullet, flags=re.DOTALL)
        self.assertIsNotNone(listed, "DATA-02 must introduce its list with 'columns the cards need:'")
        names = re.findall(r"`([^`]+)`", listed.group(1))
        self.assertEqual(names, LATEST_SELECT.split(","))

    def test_no_em_or_en_dash_in_the_document(self):
        self.assertNotIn("—", self.text)
        self.assertNotIn("–", self.text)

    def test_od_2_row_and_chapter_7_state_server_reads_plus_a_script(self):
        od_2 = next(line for line in self.text.splitlines() if line.startswith("| OD-2 "))
        chapter_7 = chapter(self.text, "## 7. Data access requirements")
        for scope, text in (("OD-2 row", od_2), ("chapter 7", chapter_7)):
            with self.subTest(scope=scope):
                self.assertNotIn("browser polls the database", text)
                self.assertNotIn("The browser polls", text)
                self.assertNotIn("read the browser's network log.", text)
        self.assertIn("browser script", od_2)
        self.assertIn("one shared cache", od_2)
        self.assertIn("Django's outbound request log", chapter_7)
        self.assertIn("browser's network log for the script's requests to Django", chapter_7)

    def test_ui_14_carries_each_banner_sentence_as_the_template_renders_it(self):
        bullet = collapse(requirement_bullet(self.text, "UI-14"))
        for kind in ("database", "never", "server"):
            with self.subTest(kind=kind):
                html = render_to_string("dlrcore/_banner.html", {"kind": kind, "time": "2:05 PM CST"})
                sentence = collapse(re.sub(r"<[^>]+>", "", html))
                self.assertTrue(sentence.startswith("Can't reach the"), sentence)
                self.assertIn(sentence, bullet)

    def test_ch_5_2_documents_a_row_the_table_cannot_place(self):
        """D-10 (plan 03-02): the display of a row with an unknown or missing ``status`` is
        recorded in the requirements text, with its source named."""
        text = collapse(chapter(self.text, "## 5."))
        self.assertIn("cannot place", text)
        self.assertIn("missing `status`", text)
        self.assertIn("FOUNDATION-INTERFACE.md", text)

    def test_data_05_still_bans_assert_fresh_and_keeps_its_numbers(self):
        bullet = requirement_bullet(self.text, "DATA-05")
        self.assertIn("`rpc/assert_fresh`", bullet)
        self.assertIn("60 seconds", bullet)

    def test_data_03_and_data_04_keep_their_numbers(self):
        data_03 = requirement_bullet(self.text, "DATA-03")
        data_04 = requirement_bullet(self.text, "DATA-04")
        for needle in ("168 rows", "1,000-row limit", "every 10 minutes", "newer `valid_time`"):
            with self.subTest(needle=needle):
                self.assertIn(needle, data_03)
        self.assertIn("every 10 minutes", data_04)

    def test_fresh_02_names_the_monotonic_timer_and_keeps_both_done_when_tests(self):
        bullet = collapse(requirement_bullet(self.text, "FRESH-02"))
        self.assertIn("monotonic timer", bullet)
        self.assertIn("never the desktop clock", bullet)
        self.assertIn(
            "with the network disconnected, a card whose rating passes 90 minutes old "
            "turns to **Data late** within one minute.",
            bullet,
        )
        self.assertIn(
            "With the desktop clock set two hours wrong, every card shows the same state "
            "and age as on a correct clock.",
            bullet,
        )

    def test_ui_13_loading_names_the_page_database_wait(self):
        bullet = collapse(requirement_bullet(self.text, "UI-13"))
        self.assertIn("never had a database answer", bullet)
        self.assertIn(f"{settings.SUPABASE_DEADLINE_S:g}-second database wait", bullet)
        self.assertIn('every card shows "Loading" and no digits', bullet)


INTERFACE_PATH = WORKSTREAM / "docs" / "FOUNDATION-INTERFACE.md"
README_PATH = Path(settings.BASE_DIR) / "README.md"


class TimeoutDocumentTests(SimpleTestCase):
    """UI-18: every document that states the database wait gives the figure settings.py holds."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.requirements = DOCUMENT_PATH.read_text(encoding="utf-8")
        cls.interface = INTERFACE_PATH.read_text(encoding="utf-8")
        cls.readme = README_PATH.read_text(encoding="utf-8")

    def test_the_readme_states_the_total_wait_tied_to_the_setting(self):
        wait = f"{settings.SUPABASE_DEADLINE_S:g} seconds"
        self.assertIn("SUPABASE_DEADLINE_S", self.readme)
        self.assertIn(wait, self.readme)
        # The old limitation, written here only so a test can notice it coming back.
        self.assertNotIn(
            "A very slow trickle of data can take longer than 5 seconds in total.", self.readme
        )

    def test_the_interface_document_states_the_total_deadline_tied_to_the_setting(self):
        self.assertIn("SUPABASE_DEADLINE_S", self.interface)
        self.assertIn(f"{settings.SUPABASE_DEADLINE_S:g}-second total deadline", self.interface)

    def test_ui_18_keeps_its_own_thresholds(self):
        bullet = collapse(requirement_bullet(self.requirements, "UI-18"))
        self.assertIn("within 5 seconds", bullet)
        self.assertIn("within 10 seconds", bullet)
