"""D-10, SW-F12 (ROADMAP Phase 3 criterion 2): injected faults on the overview at ``/``.

Each test injects one fault, shows it on the overview at 1366 by 768 beside three healthy
weather-based cities, asserts the displayed words and saves a full-page screenshot for the T&E
report. The unit and one-card tests of Phases 1 and 2 already prove each fault (they are cited in
each docstring); these tests add the overview-level evidence and the picture.

Faults enter only through the patched ``dlrcore.supabase.fetch`` (``stub_fetch``). The real
database and the Data Science pipeline are never written to, changed or blocked: under the test
runner the Supabase address is ``https://supabase.invalid`` with a fake key, so no request can
leave the machine (T-03-03).

Run, from ``frontend/``::

    DLR_SCREENSHOT_DIR=../.planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-screenshots \\
        .venv/bin/python manage.py test homepage.test_fault_injection_browser --tag browser -v 2
"""

from django.test import tag
from playwright.sync_api import expect

from dlrcore.tests.fixtures import ROW_LATE_91, row
from homepage.test_overview_browser import OverviewLiveTestCase, shot

FAULT_CITY = "EL_PASO"
HEALTHY_CITIES = ("AUSTIN", "CORPUS_CHRISTI", "MIDLAND")
# Per card: the one visible icon and the computed border and background colours of the card's band.
VISIBLE_ICONS = """(key) => [...document.querySelectorAll(`[data-city='${key}'] svg[data-icon]`)]
  .filter(svg => getComputedStyle(svg).display !== 'none').map(svg => svg.dataset.icon)"""
BAND_COLOURS = """(key) => {
  const link = document.querySelector(`[data-city='${key}'] a.city-link`);
  const badge = document.querySelector(`[data-city='${key}'] p.state-badge`);
  const bar = getComputedStyle(link), tag = getComputedStyle(badge);
  return [bar.borderTopColor, bar.backgroundColor, tag.borderTopColor, tag.backgroundColor,
          tag.color];
}"""


def fault_rows(fault_row):
    """Three healthy weather-based rows plus the fault row, which takes El Paso's place."""
    return [row(key) for key in HEALTHY_CITIES] + [dict(fault_row, city=FAULT_CITY)]


@tag("browser")
class FaultDisplayTests(OverviewLiveTestCase):
    """The five faults of D-10, each on the overview, in words, with a screenshot."""

    def assert_healthy_cards(self, page):
        for key in HEALTHY_CITIES:
            with self.subTest(healthy=key):
                self.assertEqual(self.card_text(page, key, "label"), "Weather-based rating")

    def test_stale_row_shows_data_late_and_the_normal_rating(self):
        """D-10, STA-02: a row 91 minutes old shows Data late and the normal rating, never the
        2,150 A weather-based value.

        Already proven at the unit level by ``dlrcore/tests/test_states.py`` (the ``ROW_LATE_91``
        cases) and for the wording by ``dlrcore/tests/test_wording.py``. This adds the overview
        frame and the screenshot.
        """
        page = self.open(fault_rows(ROW_LATE_91), width=1366, height=768)
        card = f"[data-city='{FAULT_CITY}']"
        expect(page.locator(f"{card} [data-slot='label']")).to_have_text("Data late")
        self.assertEqual(self.card_text(page, FAULT_CITY, "label"), "Data late")
        self.assertEqual(self.card_text(page, FAULT_CITY, "headline-figure"), "Use normal rating")
        self.assertEqual(self.card_text(page, FAULT_CITY, "amps"), "1,825 A per wire")
        self.assertEqual(
            self.card_text(page, FAULT_CITY, "age"), "Last updated 1 h 31 min ago"
        )
        self.assertTrue(self.card_hidden(page, FAULT_CITY, "until"))
        self.assertEqual(page.get_attribute(card, "data-role"), "caution")
        self.assertEqual(page.evaluate(VISIBLE_ICONS, FAULT_CITY), ["clock"])
        self.assertNotIn("2,150", page.locator(card).inner_text())
        self.assertNotIn("2,150", page.locator(card).text_content())
        self.assert_healthy_cards(page)
        shot(page, "fault-stale-row")
