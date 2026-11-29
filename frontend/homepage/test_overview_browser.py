"""D-14 browser tests: the foundation script against the overview at ``/`` (plan 02-05).

The script writes the card slots the overview added (split headline, "Current until", the
Provisional badge) and recounts the summary from what the cards show. These tests drive the live
overview under Playwright's fake clock with the database stubbed, the way the foundation's
``test_live_browser`` drives the one-card page. Run with
``manage.py test homepage.test_overview_browser --tag browser``.
"""

import json
from pathlib import Path

from django.test import tag
from playwright.sync_api import expect

from dlrcore.datalayer import LatestRatings
from dlrcore.payload import build_payload, summary_lines
from dlrcore.supabase import UpstreamError
from dlrcore.tests.fixtures import (
    CITY_KEYS,
    ROW_FALLBACK_G4,
    row,
    rows_all_states,
)
from dlrcore.tests.test_live_browser import (
    API,
    HIDE,
    SHOW,
    START,
    WATCH_ANNOUNCER,
    WATCH_MAIN,
    LiveTestCase,
)

SUMMARY_VECTORS = (
    Path(__file__).resolve().parents[1] / "dlrcore" / "tests" / "summary_vectors.json"
)
DOT = "·"


def weather_based_rows():
    """One fresh row per city, all weather-based (2,150 of 1,825 A, 12 minutes old)."""
    return [row(key) for key in CITY_KEYS]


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

    def card_order(self, page):
        """The city keys of the cards, in the order they appear on the page."""
        return page.eval_on_selector_all(
            "[data-city]", "els => els.map(el => el.getAttribute('data-city'))"
        )

    def assert_fixed_order(self, page):
        self.assertEqual(self.card_order(page), list(CITY_KEYS))

    def boxes(self, page):
        """Position and size of the four cards and of the summary block."""
        found = [
            page.locator(f"[data-city='{key}']").bounding_box() for key in CITY_KEYS
        ]
        found.append(page.locator("div.overview-summary").bounding_box())
        return found

    def open_loading(self, handler):
        """A Loading overview (the first database read timed out), the API route set before goto."""
        self.stub_fetch(error=UpstreamError("timeout"))
        page = self.new_page()
        page.clock.install(time=START)
        page.route(API, handler)
        response = page.goto(f"{self.live_server_url}/")
        return page, response.text()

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

    def test_a_loading_overview_keeps_the_server_text_until_an_answer(self):
        """A3: while a card is Loading the script leaves the summary alone; the first answer
        turns it into counts."""
        held = []
        page, served = self.open_loading(lambda route: held.append(route))
        self.assertIn('aria-busy="true"', served)
        page.wait_for_timeout(250)
        self.assertEqual(len(held), 1)  # the first fetch is waiting for its answer
        self.assertEqual(self.summary(page), ("Loading ratings", ""))
        for key in CITY_KEYS:
            self.assertEqual(page.get_attribute(f"[data-city='{key}']", "data-state"), "loading")

        healthy = build_payload(
            LatestRatings(
                rows_by_city={r["city"]: r for r in weather_based_rows()},
                elapsed_s=0.0,
                db_ok=True,
                last_success_utc=START,
                never_had_data=False,
                timed_out=False,
            )
        )
        self.fulfill_json(held[0], healthy)
        expect(page.locator("[data-city='AUSTIN'] [data-slot='label']")).to_have_text(
            "Weather-based rating"
        )
        self.assertEqual(self.summary(page), ("4 weather-based", ""))

    def test_a_failed_first_fetch_shows_four_data_unavailable(self):
        """A Loading overview whose first fetch fails shows the server's unavailable text for
        every card, the count line to match, an empty named line and the never-had-data banner."""
        page, served = self.open_loading(lambda route: route.abort())
        self.assertIn('id="dlr-unavailable-payload"', served)
        expect(page.locator("[data-city='AUSTIN'] [data-slot='label']")).to_have_text(
            "Data unavailable"
        )
        self.assertEqual(self.summary(page), ("4 data unavailable", ""))
        expect(self.banners(page)).to_have_count(1)
        self.assertEqual(self.banners(page).first.get_attribute("data-banner"), "never")

    def test_the_database_banner_keeps_the_counts(self):
        """A cached answer, then the database fails: the counts of the cached states stay."""
        self.stub_fetch(rows_all_states())
        page = self.load_overview()
        before = self.summary(page)
        self.assertEqual(before[1], f"Data late: El Paso {DOT} Below normal: Corpus Christi")

        self.ttl_zero()
        self.fetch.side_effect = UpstreamError("connection")
        self.poll(page)
        expect(self.banners(page)).to_have_count(1)
        self.assertEqual(self.banners(page).first.get_attribute("data-banner"), "database")
        self.assertEqual(self.summary(page), before)
        self.assert_fixed_order(page)


@tag("browser")
class LateFlipOverviewTests(OverviewLiveTestCase):
    def late_flip_rows(self):
        """Austin is 85 minutes old and provisional (late in about 300 s); the rest are fresh."""
        return [row("AUSTIN", age_minutes=85, is_provisional=True)] + [
            row(key) for key in CITY_KEYS[1:]
        ]

    def test_a_card_that_turns_late_offline_hides_current_until_keeps_provisional_and_is_counted_late(
        self,
    ):
        """FRESH-01, D-14: with the network cut, Austin keeps its state and 'Current until' until
        its late moment, then shows Data late with no until text, still Provisional, and the
        summary counts it late within one tick."""
        self.stub_fetch(self.late_flip_rows())
        page = self.load_overview()
        self.assertFalse(self.card_hidden(page, "AUSTIN", "until"))
        self.assertFalse(self.card_hidden(page, "AUSTIN", "provisional"))
        self.assertEqual(self.summary(page), ("4 weather-based", ""))

        page.context.set_offline(True)
        # EDGE FRESH-01 (boundary): 285 s is one tick before the late moment (299 or 300 s).
        self.jump(page, "04:45")
        self.assertEqual(self.card_text(page, "AUSTIN", "label"), "Weather-based rating")
        self.assertFalse(self.card_hidden(page, "AUSTIN", "until"))
        self.assertNotEqual(self.card_text(page, "AUSTIN", "until-time"), "")
        self.assertEqual(self.summary(page), ("4 weather-based", ""))

        self.jump(page, "00:30")
        self.assertEqual(self.card_text(page, "AUSTIN", "label"), "Data late")
        self.assertEqual(self.card_text(page, "AUSTIN", "headline-figure"), "Use normal rating")
        self.assertTrue(self.card_hidden(page, "AUSTIN", "headline-words"))
        self.assertTrue(self.card_hidden(page, "AUSTIN", "until"))
        self.assertEqual(self.card_text(page, "AUSTIN", "until-time"), "")
        self.assertFalse(self.card_hidden(page, "AUSTIN", "provisional"))
        self.assertEqual(
            self.summary(page), (f"3 weather-based {DOT} 1 data late", "Data late: Austin")
        )
        # The other three cards still show their rating and their until line.
        for key in CITY_KEYS[1:]:
            self.assertEqual(self.card_text(page, key, "label"), "Weather-based rating")
            self.assertFalse(self.card_hidden(page, key, "until"))
        self.assert_fixed_order(page)

    def test_a_flip_opens_no_dialog_and_plays_no_sound(self):
        """UI-12: the late flip is silent and shows no pop-up."""
        self.stub_fetch(self.late_flip_rows())
        page = self.load_overview()
        dialogs = []
        page.on("dialog", lambda dialog: (dialogs.append(dialog.message), dialog.dismiss()))
        page.context.set_offline(True)
        self.jump(page, "04:45")
        self.jump(page, "00:30")
        self.assertEqual(self.card_text(page, "AUSTIN", "label"), "Data late")
        self.assertEqual(dialogs, [])
        self.assertEqual(page.locator("audio, video").count(), 0)

    def test_the_sleep_rule_counts_every_card_late(self):
        """The owner's sleep rule: a page seen again whose refresh fails shows every card Data
        late, and the summary says so."""
        self.stub_fetch(weather_based_rows())
        page = self.load_overview()
        self.assertEqual(self.summary(page), ("4 weather-based", ""))
        page.evaluate(HIDE)
        page.context.set_offline(True)
        page.evaluate(SHOW)
        page.wait_for_timeout(300)

        for key in CITY_KEYS:
            self.assertEqual(self.card_text(page, key, "label"), "Data late")
            self.assertTrue(self.card_hidden(page, key, "until"))
        self.assertEqual(
            self.summary(page),
            ("4 data late", "Data late: Austin, Corpus Christi, Midland, El Paso"),
        )
        self.assert_fixed_order(page)

    def test_an_error_in_the_summary_recount_does_not_stop_the_late_flip(self):
        """FRESH-02, T-02-12: if the recount throws on every tick, both lines are blanked (never
        left to contradict a card) and the ticker still flips the card to Data late."""
        self.stub_fetch(self.late_flip_rows())
        page = self.load_overview()
        page.context.set_offline(True)
        # The recount builds its counts with Object.create(null); make exactly that call throw.
        page.evaluate(
            """() => {
              const original = Object.create;
              Object.create = function (proto) {
                if (proto === null) { throw new Error('the recount fails'); }
                return original.apply(this, arguments);
              };
            }"""
        )
        self.jump(page, "04:45")
        self.assertEqual(self.summary(page), ("", ""))
        self.assertEqual(self.card_text(page, "AUSTIN", "label"), "Weather-based rating")
        self.jump(page, "00:30")
        self.assertEqual(self.card_text(page, "AUSTIN", "label"), "Data late")
        self.assertTrue(self.card_hidden(page, "AUSTIN", "until"))
        self.assertEqual(self.summary(page), ("", ""))


@tag("browser")
class SummaryVectorScriptTests(OverviewLiveTestCase):
    def test_summary_lines_matches_every_vector(self):
        """EDGE OVR-02 (encoding): the script's composer returns the same two lines as Python's
        summary_lines for every shared vector, separators and all."""
        self.stub_fetch(rows_all_states())
        page = self.load_overview()
        summary = self.api_json()["summary"]
        vectors = json.loads(SUMMARY_VECTORS.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(vectors), 8)
        self.assertTrue(page.evaluate("Object.isFrozen(window.DLRLive)"))
        for vector in vectors:
            with self.subTest(name=vector["name"]):
                lines = page.evaluate(
                    "([summary, cards]) => window.DLRLive.summaryLines(summary, cards)",
                    [summary, vector["cards"]],
                )
                self.assertEqual(lines["count"], vector["count"])
                self.assertEqual(lines["named"], vector["named"])
                expected = summary_lines(
                    summary, [(card["name"], card["state"]) for card in vector["cards"]]
                )
                self.assertEqual((lines["count"], lines["named"]), expected)

    def test_a_malformed_summary_gives_two_empty_lines(self):
        self.stub_fetch(rows_all_states())
        page = self.load_overview()
        cards = [{"name": "Austin", "state": "weather_based"}]
        for bad in (None, {}, {"count": "x", "named": []}, {"count": [{"state": 1}], "named": []}):
            with self.subTest(summary=bad):
                lines = page.evaluate(
                    "([summary, cards]) => window.DLRLive.summaryLines(summary, cards)",
                    [bad, cards],
                )
                self.assertEqual(lines, {"count": "", "named": ""})


@tag("browser")
class StabilityTests(OverviewLiveTestCase):
    def test_a_poll_that_changes_every_state_moves_no_card(self):
        """UI-04: every card and the summary block keep their x, y, width and height."""
        self.stub_fetch(rows_all_states())
        page = self.load_overview(width=1366, height=768)
        before = self.boxes(page)
        self.ttl_zero()
        self.fetch.return_value = changed_rows()
        self.poll(page)
        self.assertEqual(self.card_text(page, "AUSTIN", "label"), "Below normal")
        self.assertEqual(self.boxes(page), before)
        self.assert_fixed_order(page)

        self.fetch.return_value = rows_all_states()
        self.poll(page)
        self.assertEqual(self.card_text(page, "AUSTIN", "label"), "Weather-based rating")
        self.assertEqual(self.boxes(page), before)
        self.assert_fixed_order(page)

    def test_a_second_identical_answer_changes_nothing(self):
        """UI-04 idempotency: the second identical answer writes nothing inside main."""
        self.stub_fetch(rows_all_states())
        page = self.load_overview()
        crafted = self.api_json()
        for entry in crafted["cities"]:
            entry["age_s"] = None  # a dash, so no tick rewrites the age between the polls
            entry["late_in_s"] = 100000
        page.route(API, lambda route: self.fulfill_json(route, crafted))
        self.poll(page)  # the first application
        page.evaluate(WATCH_MAIN)
        page.evaluate(WATCH_ANNOUNCER)
        self.poll(page)  # the same answer again
        self.assertEqual(page.evaluate("window.__mutations"), 0)
        self.assertEqual(page.evaluate("window.__announced"), [])

    def test_focus_and_scroll_survive_a_refresh(self):
        """UI-04, ISO 9241 Controllability: a refresh moves neither focus nor the scroll position."""
        self.stub_fetch(rows_all_states())
        page = self.load_overview(width=1366, height=600)
        focused = "document.activeElement.closest('[data-city]')?.getAttribute('data-city')"
        for _ in range(30):
            if page.evaluate(focused) == "MIDLAND":
                break
            page.keyboard.press("Tab")
        self.assertEqual(page.evaluate(focused), "MIDLAND")
        self.assertEqual(page.evaluate("document.activeElement.tagName"), "A")
        page.evaluate("window.scrollBy(0, 100)")
        scroll_before = page.evaluate("window.scrollY")
        self.assertGreater(scroll_before, 0)

        self.ttl_zero()
        self.fetch.return_value = changed_rows()
        self.poll(page)
        self.assertEqual(self.card_text(page, "MIDLAND", "label"), "Data late")
        self.assertEqual(page.evaluate(focused), "MIDLAND")
        self.assertEqual(page.evaluate("document.activeElement.tagName"), "A")
        self.assertEqual(page.evaluate("window.scrollY"), scroll_before)

    def test_cards_keep_the_fixed_order(self):
        """EDGE STA-01 (ordering): after a refresh and after a flip the order is fixed."""
        self.stub_fetch(rows_all_states())
        page = self.load_overview()
        self.assert_fixed_order(page)
        self.ttl_zero()
        self.fetch.return_value = changed_rows()
        self.poll(page)
        self.assert_fixed_order(page)
        page.context.set_offline(True)
        self.jump(page, "05:00")
        self.jump(page, "05:00")
        self.assert_fixed_order(page)
