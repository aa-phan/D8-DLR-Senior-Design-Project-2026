"""D-14 browser tests: the foundation script against the overview at ``/`` (plan 02-05).

The script writes the card slots the overview added (split headline, "Current until", the
Provisional badge) and recounts the summary from what the cards show. These tests drive the live
overview under Playwright's fake clock with the database stubbed, the way the foundation's
``test_live_browser`` drives the one-card page. Run with
``manage.py test homepage.test_overview_browser --tag browser``.
"""

from django.test import tag

from dlrcore.payload import summary_lines
from dlrcore.tests.fixtures import ROW_FALLBACK_G4, row, rows_all_states
from dlrcore.tests.test_live_browser import START, WATCH_ANNOUNCER, LiveTestCase

CITY_KEYS = ("AUSTIN", "CORPUS_CHRISTI", "MIDLAND", "EL_PASO")


def changed_rows():
    """A second answer in which every city is in a different state than ``rows_all_states``.

    Austin is below normal (1,500 of 1,825 A, not provisional), Corpus Christi is normal rating
    in use (a fallback row), Midland is data late (91 minutes old, flagged stale) and El Paso is
    weather-based (2,150 of 1,825 A) and provisional.
    """
    return [
        row("AUSTIN", rating_amps=1500),
        dict(ROW_FALLBACK_G4, city="CORPUS_CHRISTI"),
        row("MIDLAND", age_minutes=91, is_stale=True),
        row("EL_PASO", is_provisional=True),
    ]


class OverviewLiveTestCase(LiveTestCase):
    """Helpers for the overview under the fake clock."""

    def load_overview(self, **viewport):
        """Open ``/`` under the fake clock (installed before goto) and count its API calls."""
        page = self.new_page(**viewport)
        page.clock.install(time=START)
        self._api_requests[page] = []
        page.on(
            "request",
            lambda request: self._api_requests[page].append(request.url)
            if "/api/ratings/" in request.url
            else None,
        )
        page.goto(f"{self.live_server_url}/")
        return page

    def card_text(self, page, key, slot):
        """The text of one data-slot inside one card, with surrounding white space removed."""
        return self.panel_text(page, key, slot)

    def card_hidden(self, page, key, slot):
        """True when the first element with that data-slot inside the card is not shown."""
        return page.locator(f"[data-city='{key}'] [data-slot='{slot}']").first.is_hidden()

    def summary(self, page):
        """The two summary lines as the page shows them."""
        count = page.locator("[data-slot='summary-count']").text_content() or ""
        named = page.locator("[data-slot='summary-named']").text_content() or ""
        return count.strip(), named.strip()

    def assert_cards_match(self, page, answer):
        """Every card and both summary lines equal what the answer says (the tracer's checks)."""
        for entry in answer["cities"]:
            key = entry["key"]
            with self.subTest(city=key):
                self.assertEqual(self.card_text(page, key, "label"), entry["label"])
                self.assertEqual(
                    page.get_attribute(f"[data-city='{key}']", "data-state"), entry["state"]
                )
                self.assertEqual(
                    self.card_text(page, key, "headline-figure"), entry["headline_figure"]
                )
                if entry["headline_words"] is None:
                    self.assertTrue(self.card_hidden(page, key, "headline-words"))
                else:
                    self.assertFalse(self.card_hidden(page, key, "headline-words"))
                    self.assertEqual(
                        self.card_text(page, key, "headline-words"), entry["headline_words"]
                    )
                self.assertEqual(
                    self.card_hidden(page, key, "provisional"), not entry["is_provisional"]
                )
                until = entry["current_until_display"]
                self.assertEqual(self.card_hidden(page, key, "until"), until is None)
                self.assertEqual(self.card_text(page, key, "until-time"), until or "")
        expected = summary_lines(
            answer["summary"], [(c["name"], c["state"]) for c in answer["cities"]]
        )
        self.assertEqual(self.summary(page), expected)


@tag("browser")
class SummaryLiveTests(OverviewLiveTestCase):
    def test_a_refresh_that_changes_every_state_updates_every_card_and_the_summary(self):
        """D-14, D-08, STA-05: one refresh rewrites the split headline, the until line, the
        Provisional badge and both summary lines of every card, in place."""
        self.stub_fetch(rows_all_states())
        page = self.load_overview()
        self.assertEqual(
            self.summary(page),
            (
                "1 weather-based · 1 below normal · 1 normal rating in use · 1 data late",
                "Data late: El Paso · Below normal: Corpus Christi",
            ),
        )

        self.ttl_zero()
        self.fetch.return_value = changed_rows()
        page.evaluate(WATCH_ANNOUNCER)
        self.poll(page)

        answer = self.api_json()
        self.assertEqual(
            [entry["state"] for entry in answer["cities"]],
            ["below_normal", "normal_in_use", "data_late", "weather_based"],
        )
        self.assert_cards_match(page, answer)
        self.assertEqual(
            self.summary(page),
            (
                "1 weather-based · 1 below normal · 1 normal rating in use · 1 data late",
                "Data late: Midland · Below normal: Austin",
            ),
        )
        # Each card's label changed, so the Phase 1 announcer spoke once per city, in order.
        self.assertEqual(page.evaluate("window.__announced"), list(CITY_KEYS))
