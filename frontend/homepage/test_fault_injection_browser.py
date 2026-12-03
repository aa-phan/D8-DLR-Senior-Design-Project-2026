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

from django.core.cache import cache
from django.test import tag
from playwright.sync_api import expect

from dlrcore.supabase import UpstreamError
from dlrcore.tests.fixtures import (
    CITY_KEYS,
    ROW_FALLBACK_G4,
    ROW_LATE_91,
    ROW_STATUS_MISSING,
    row,
)
from dlrcore.tests.test_live_browser import DATABASE_BANNER, NEVER_BANNER
from homepage.test_overview_browser import (
    CARD_EDGE,
    ERROR_COLOURS,
    NEUTRAL_BG,
    NEUTRAL_EDGE,
    NEUTRAL_TEXT,
    WHITE,
    OverviewLiveTestCase,
    shot,
)

FAULT_CITY = "EL_PASO"
HEALTHY_CITIES = ("AUSTIN", "CORPUS_CHRISTI", "MIDLAND")
# Per card: the one visible icon, the card's edge colour and background, and the state capsule's
# tint, text and icon colours (the role cue since the role band was retired, 04-05).
VISIBLE_ICONS = """(key) => [...document.querySelectorAll(`[data-city='${key}'] svg[data-icon]`)]
  .filter(svg => getComputedStyle(svg).display !== 'none').map(svg => svg.dataset.icon)"""
ROLE_COLOURS = """(key) => {
  const link = document.querySelector(`[data-city='${key}'] a.city-link`);
  const badge = document.querySelector(`[data-city='${key}'] p.state-badge`);
  const icon = [...badge.querySelectorAll('svg[data-icon]')]
    .find(svg => getComputedStyle(svg).display !== 'none');
  const bar = getComputedStyle(link), tag = getComputedStyle(badge);
  return [bar.borderTopColor, bar.backgroundColor, tag.backgroundColor, tag.color,
          getComputedStyle(icon).color];
}"""


# The G4 reason, from COLUMN-GUIDE.md ch. 3.
G4_REASON = "The calculated rating was outside the believable range"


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

    def test_fallback_row_shows_normal_rating_in_use_without_error_style(self):
        """D-10, STA-03: a fallback row shows Normal rating in use at 1,825 A, with the G4 reason,
        in the neutral role and none of the error colours.

        Already proven at the unit level by ``dlrcore/tests/test_states.py`` (the fallback cases
        near line 35) and on one card by ``homepage/tests.py``
        ``FallbackPageTests.test_fallback_is_neutral_and_never_an_error``. This adds the overview
        frame and the screenshot.
        """
        page = self.open(fault_rows(ROW_FALLBACK_G4), width=1366, height=768)
        card = f"[data-city='{FAULT_CITY}']"
        expect(page.locator(f"{card} [data-slot='label']")).to_have_text("Normal rating in use")
        self.assertEqual(self.card_text(page, FAULT_CITY, "headline-figure"), "At normal rating")
        self.assertEqual(self.card_text(page, FAULT_CITY, "amps"), "1,825 A per wire")
        self.assertFalse(self.card_hidden(page, FAULT_CITY, "reasons-label"))
        self.assertEqual(self.card_text(page, FAULT_CITY, "reasons-label"), "Reason")
        reasons = page.locator(f"{card} li[data-slot='reason']")
        visible = [
            " ".join(reasons.nth(i).text_content().split())
            for i in range(reasons.count())
            if reasons.nth(i).is_visible()
        ]
        self.assertEqual(visible, [G4_REASON])
        self.assertEqual(page.get_attribute(card, "data-role"), "neutral")
        self.assertEqual(page.evaluate(VISIBLE_ICONS, FAULT_CITY), ["equal"])
        edge, background, badge_background, badge_text, icon = page.evaluate(
            ROLE_COLOURS, FAULT_CITY
        )
        self.assertEqual(edge, CARD_EDGE[0])
        self.assertEqual(background, WHITE)
        self.assertEqual((badge_background, badge_text, icon), (NEUTRAL_BG, NEUTRAL_TEXT, NEUTRAL_EDGE))
        for colour in (edge, background, badge_background, badge_text, icon):
            self.assertNotIn(colour, ERROR_COLOURS)
        self.assert_healthy_cards(page)
        shot(page, "fault-fallback")

    def test_missing_status_row_shows_data_late(self):
        """D-10: a row with no ``status`` is a row the ch. 5.2 table cannot place, so it takes
        order 1 and shows Data late on the normal rating.

        Already proven at the unit level by ``dlrcore/tests/test_states.py``
        ``MalformedRowTests.test_unknown_or_missing_status_is_data_late_with_normal_amps``. The
        display is documented in ``FOUNDATION-INTERFACE.md`` (state code ``data_late``: "a row the
        table cannot place") and in one sentence under the ch. 5.2 table of
        ``DASHBOARD-REQUIREMENTS.md``, which ``dlrcore/tests/test_docs.py`` checks.
        """
        page = self.open(fault_rows(ROW_STATUS_MISSING), width=1366, height=768)
        card = f"[data-city='{FAULT_CITY}']"
        expect(page.locator(f"{card} [data-slot='label']")).to_have_text("Data late")
        self.assertEqual(self.card_text(page, FAULT_CITY, "headline-figure"), "Use normal rating")
        self.assertEqual(self.card_text(page, FAULT_CITY, "amps"), "1,825 A per wire")
        self.assertEqual(self.card_text(page, FAULT_CITY, "age"), "Last updated 12 min ago")
        self.assertTrue(self.card_hidden(page, FAULT_CITY, "until"))
        self.assertEqual(page.get_attribute(card, "data-role"), "caution")
        self.assertNotIn("2,150", page.locator(card).text_content())
        self.assert_healthy_cards(page)
        shot(page, "fault-missing-status")

    def test_database_never_reached_shows_four_unavailable_cards_and_the_never_banner(self):
        """D-10, UI-14, UI-15: with no successful read on record, all four cards say Data
        unavailable and the one banner says no ratings have been received yet.

        Already proven for one card by ``dlrcore/tests/test_live_browser.py``
        ``DatabaseBannerTests.test_never_had_data_shows_the_never_banner_and_unavailable_cards``.
        This adds the four-card overview frame and the screenshot.
        """
        cache.clear()
        self.stub_fetch(error=UpstreamError("connection"))
        page = self.load_overview(width=1366, height=768)
        expect(page.locator("[data-city='AUSTIN'] [data-slot='label']")).to_have_text(
            "Data unavailable"
        )
        for key in CITY_KEYS:
            with self.subTest(city=key):
                self.assertEqual(self.card_text(page, key, "label"), "Data unavailable")
        expect(self.banners(page)).to_have_count(1)
        self.assertEqual(self.banners(page).first.get_attribute("data-banner"), "never")
        self.assertEqual(self.banner_text(page), NEVER_BANNER)
        shot(page, "fault-database-never")

    def test_database_lost_after_success_keeps_the_cards_and_shows_the_database_banner(self):
        """D-10, UI-14: after a good read the database goes away. The one banner is the database
        banner with the last successful read time, and every card keeps its label and headline.

        Already proven for one card by ``dlrcore/tests/test_live_browser.py``
        ``DatabaseBannerTests.test_database_down_shows_the_database_banner``. This adds the
        four-card overview frame and the screenshot.
        """
        page = self.open([row(key) for key in CITY_KEYS], width=1366, height=768)
        expect(page.locator("[data-city='AUSTIN'] [data-slot='label']")).to_have_text(
            "Weather-based rating"
        )
        last_success = self.api_json()["database"]["last_success_display"]
        before = {
            key: (
                self.card_text(page, key, "label"),
                self.card_text(page, key, "headline-figure"),
            )
            for key in CITY_KEYS
        }
        self.ttl_zero()
        self.fetch.side_effect = UpstreamError("connection")
        self.poll(page)
        expect(self.banners(page)).to_have_count(1)
        self.assertEqual(self.banners(page).first.get_attribute("data-banner"), "database")
        self.assertEqual(self.banner_text(page), DATABASE_BANNER.format(time=last_success))
        for key in CITY_KEYS:
            with self.subTest(city=key):
                self.assertEqual(
                    (
                        self.card_text(page, key, "label"),
                        self.card_text(page, key, "headline-figure"),
                    ),
                    before[key],
                )
        shot(page, "fault-database-after-success")
