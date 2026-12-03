"""D-14 browser tests: the foundation script against the overview at ``/`` (plan 02-05).

The script writes the card slots the overview added (split headline, "Current until", the
Provisional badge) and recounts the summary from what the cards show. These tests drive the live
overview under Playwright's fake clock with the database stubbed, the way the foundation's
``test_live_browser`` drives the one-card page. Run with
``manage.py test homepage.test_overview_browser --tag browser``.
"""

import json
import logging
import os
import re
from pathlib import Path

from django.core.cache import cache
from django.test import tag
from playwright.sync_api import expect

from dlrcore.datalayer import LatestRatings
from dlrcore.payload import build_payload, summary_lines
from dlrcore.supabase import UpstreamError
from dlrcore.tests.axe import axe_findings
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
LOG = logging.getLogger(__name__)


def shot(page, name):
    """Save a full-page screenshot when DLR_SCREENSHOT_DIR is set (the manual review reads them)."""
    folder = os.environ.get("DLR_SCREENSHOT_DIR")
    if folder:
        Path(folder).mkdir(parents=True, exist_ok=True)
        page.bring_to_front()
        page.screenshot(path=str(Path(folder) / f"{name}.png"), full_page=True, timeout=60000)


def worst_case_rows():
    """Every card at its longest content: Austin provisional, Corpus Christi below normal, Midland
    on the normal rating with the G6 reason (the longest, two lines on a card), El Paso late."""
    return rows_all_states(midland_gates=("G6",))


def late_soon_rows():
    """Austin is 85 minutes old (late in about 300 s offline); the other three are fresh."""
    return [row("AUSTIN", age_minutes=85)] + [row(key) for key in CITY_KEYS[1:]]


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

    def open(self, rows, **viewport):
        """Load the overview with the database stubbed to these rows, on a clean cache."""
        cache.clear()
        if hasattr(self, "fetch"):
            self.fetch.side_effect = None
            self.fetch.return_value = rows
        else:
            self.stub_fetch(rows)
        return self.load_overview(**viewport)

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
        cache.clear()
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


# Elements inside a card that are wider than their own box, or that stick out of the card link.
OVERFLOWING_IN_CARDS = """() => {
  const found = [];
  for (const link of document.querySelectorAll('section.city-card a.city-link')) {
    const edge = link.getBoundingClientRect().right;
    for (const el of link.querySelectorAll('*')) {
      const rect = el.getBoundingClientRect();
      if (rect.width === 0 || el.closest('[hidden]') || el.classList.contains('sr-only')) continue;
      const inside = el.closest('.sr-only') === null;
      if (inside && rect.right > edge + 0.5) {
        found.push(el.tagName + '.' + el.className + ' sticks out ' + (rect.right - edge));
      }
      if (el.clientWidth > 0 && el.scrollWidth > el.clientWidth) {
        found.push(el.tagName + '.' + el.className + ' ' + el.scrollWidth + '>' + el.clientWidth);
      }
    }
  }
  return found;
}"""
PAGE_WIDTHS = """() => ({
  scroll: document.documentElement.scrollWidth,
  client: document.documentElement.clientWidth,
})"""
BADGE_WIDTHS = """() => [...document.querySelectorAll('p.state-badge')].map(
  el => ({scroll: el.scrollWidth, client: el.clientWidth}))"""


@tag("browser")
class OverviewLayoutTests(OverviewLiveTestCase):
    """OVR-01, UI-01 and the UI-SPEC layout considerations E1, E2, E3, E5, E7, measured as
    bounding boxes and widths, not by eye. Set DLR_SCREENSHOT_DIR to save the screenshots."""

    def assert_no_horizontal_overflow(self, page):
        widths = page.evaluate(PAGE_WIDTHS)
        self.assertLessEqual(widths["scroll"], widths["client"], widths)

    def assert_four_in_view(self, page, width, height):
        """The four cards side by side in the fixed order, each box and the summary inside."""
        self.assert_fixed_order(page)
        *cards, summary = page.evaluate(
            """(keys) => [...keys.map(k => `[data-city='${k}']`), 'div.overview-summary'].map(
              s => { const r = document.querySelector(s).getBoundingClientRect();
                     return {x: r.x, y: r.y, width: r.width, height: r.height}; })""",
            list(CITY_KEYS),
        )
        self.assertEqual({round(card["y"], 1) for card in cards}, {round(cards[0]["y"], 1)})
        xs = [card["x"] for card in cards]
        self.assertEqual(xs, sorted(xs))
        self.assertEqual(len(set(xs)), 4)
        for card in cards:
            self.assertGreaterEqual(card["x"], 0)
            self.assertLessEqual(card["x"] + card["width"], width)
            self.assertGreaterEqual(card["y"], 0)
            self.assertLessEqual(card["y"] + card["height"], height, card)
        self.assertLessEqual(summary["y"] + summary["height"], height)
        self.assertEqual(page.locator("section.city-card").count(), 4)
        self.assertEqual(page.locator("select").count(), 0)  # OVR-01: no selector
        self.assert_no_horizontal_overflow(page)
        return max(card["y"] + card["height"] for card in cards)

    def test_four_cards_fit_1366_by_768(self):
        """OVR-01, UI-01: with every card at its longest content, all four sit side by side in
        the fixed order inside the 1366 by 768 viewport. A vertical scrollbar that only shows the
        page's empty bottom padding does not fail this (02-RESEARCH Pitfall 2)."""
        for name, rows, shot_name in (
            ("all states", rows_all_states(), "overview-1366x768"),
            ("worst case", worst_case_rows(), "overview-worst-1366x768"),
        ):
            with self.subTest(fixture=name):
                page = self.open(rows, width=1366, height=768)
                self.assertEqual(self.card_text(page, "MIDLAND", "label"), "Normal rating in use")
                self.assert_four_in_view(page, 1366, 768)
                shot(page, shot_name)

    def test_four_cards_fit_1920_by_1080(self):
        """UI-01: the same checks on the larger desk monitor."""
        page = self.open(worst_case_rows(), width=1920, height=1080)
        self.assert_four_in_view(page, 1920, 1080)
        shot(page, "overview-1920x1080")

    def test_one_column_at_390_by_844(self):
        """UI-01: on a phone the cards stack in the fixed order, one column, vertical scroll only."""
        page = self.open(worst_case_rows(), width=390, height=844)
        self.assert_fixed_order(page)
        cards = self.boxes(page)[:4]
        self.assertEqual({round(card["x"], 1) for card in cards}, {round(cards[0]["x"], 1)})
        ys = [card["y"] for card in cards]
        self.assertEqual(ys, sorted(ys))
        self.assertEqual(len(set(ys)), 4)
        for card in cards:
            self.assertGreaterEqual(card["x"], 0)
            self.assertLessEqual(card["x"] + card["width"], 390)
        self.assert_no_horizontal_overflow(page)
        shot(page, "overview-390x844")

    def test_no_horizontal_overflow_from_320_to_1920(self):
        """UI-01, E2, E3: nothing overflows sideways, no state label is clipped, and no element
        inside a card is wider than its box or sticks out of the card."""
        page = self.open(worst_case_rows(), width=1366, height=768)
        for width in (320, 768, 1024, 1280, 1366, 1920):
            with self.subTest(width=width):
                page.set_viewport_size({"width": width, "height": 768})
                page.wait_for_timeout(100)
                self.assert_no_horizontal_overflow(page)
                for badge in page.evaluate(BADGE_WIDTHS):
                    self.assertLessEqual(badge["scroll"], badge["client"], badge)
                self.assertEqual(page.evaluate(OVERFLOWING_IN_CARDS), [])

    def test_e1_a_database_banner_moves_no_card(self):
        """E1 (overflow, backstop): at 1366 and 1024 px wide a database banner on the overview is
        one line inside the 48 px slot and moves no card. Screenshots are saved for the review."""
        for width in (1366, 1024):
            with self.subTest(width=width):
                page = self.open(rows_all_states(), width=width, height=768)
                slot = "div.banner-slot"
                before = (self.boxes(page), page.locator(slot).bounding_box())
                self.ttl_zero()
                self.fetch.side_effect = UpstreamError("connection")
                self.poll(page)
                expect(self.banners(page)).to_have_count(1)
                self.assertEqual(self.banners(page).first.get_attribute("data-banner"), "database")
                after = (self.boxes(page), page.locator(slot).bounding_box())
                self.assertEqual(before, after)
                banner = self.banners(page).first.bounding_box()
                self.assertLessEqual(banner["height"], after[1]["height"])
                self.assertEqual(
                    self.card_text(page, "AUSTIN", "label"), "Weather-based rating"
                )  # cached values stay
                self.assert_no_horizontal_overflow(page)
                if width == 1366:
                    shot(page, "overview-e1-1366")
        # Below 1024 px a wrapped banner may grow the slot once (owner-accepted 2026-11-26).
        page = self.open(rows_all_states(), width=768, height=1024)
        self.ttl_zero()
        self.fetch.side_effect = UpstreamError("connection")
        self.poll(page)
        expect(self.banners(page)).to_have_count(1)
        self.assert_no_horizontal_overflow(page)
        shot(page, "overview-e1-768")

    def test_banner_text_wraps_inside_the_banner_e1_long_text(self):
        """E1 (long-text, covered): the banner text on the overview is never truncated or clipped."""
        page = self.open(rows_all_states(), width=320, height=768)
        self.ttl_zero()
        self.fetch.side_effect = UpstreamError("connection")
        self.poll(page)
        expect(self.banners(page)).to_have_count(1)
        banner = self.banners(page).first
        box, text = banner.bounding_box(), banner.locator("p").bounding_box()
        self.assertLessEqual(text["x"] + text["width"], box["x"] + box["width"] + 0.5)
        self.assertLessEqual(text["y"] + text["height"], box["y"] + box["height"] + 0.5)
        fit = banner.evaluate("el => ({s: el.scrollWidth, c: el.clientWidth, h: el.scrollHeight, k: el.clientHeight})")
        self.assertLessEqual(fit["s"], fit["c"], fit)
        self.assertLessEqual(fit["h"], fit["k"], fit)

    def test_e3_a_third_reason_line_moves_nothing_above_it(self):
        """E3 (long-text, covered): a synthetic third reason extends the card downward and moves
        nothing above it."""
        parts = ".card-name-row", "p.state-badge", ".headline-row", ".amps-line", ".age-line"
        found = {}
        for name, gates in (("one", ("G4",)), ("three", ("G4", "G1", "G6"))):
            page = self.open(rows_all_states(midland_gates=gates), width=1366, height=768)
            card = "[data-city='MIDLAND']"
            found[name] = {
                "reasons": page.locator(f"{card} li[data-slot='reason']:visible").count(),
                "card": page.locator(card).bounding_box(),
                "parts": [page.locator(f"{card} {part}").first.bounding_box() for part in parts],
            }
        self.assertEqual(found["one"]["reasons"], 1)
        self.assertEqual(found["three"]["reasons"], 3)
        self.assertEqual(found["one"]["parts"], found["three"]["parts"])
        self.assertGreater(found["three"]["card"]["height"], found["one"]["card"]["height"])
        self.assertEqual(found["one"]["card"]["y"], found["three"]["card"]["y"])

    def test_e5_nav_links_wrap_at_320(self):
        """E5 (overflow, covered): at 320 px the three nav links wrap to a second row, none is
        hidden or overlaps."""
        page = self.open(rows_all_states(), width=320, height=568)
        links = page.locator("nav.site-nav a")
        self.assertEqual(links.count(), 3)
        boxes = []
        for index in range(3):
            self.assertTrue(links.nth(index).is_visible())
            box = links.nth(index).bounding_box()
            self.assertGreaterEqual(box["x"], 0)
            self.assertLessEqual(box["x"] + box["width"], 320)
            boxes.append(box)
        for first in range(3):
            for second in range(first + 1, 3):
                a, b = boxes[first], boxes[second]
                apart = (
                    a["x"] + a["width"] <= b["x"]
                    or b["x"] + b["width"] <= a["x"]
                    or a["y"] + a["height"] <= b["y"]
                    or b["y"] + b["height"] <= a["y"]
                )
                self.assertTrue(apart, (a, b))

    def test_e7_longest_reason_at_200_percent_zoom(self):
        """E7 (long-text, backstop): the longest reason wraps within a card; at 200% zoom on a
        1366 px window (a 683 px wide layout) there is no horizontal scroll (WCAG 1.4.4)."""
        page = self.open(worst_case_rows(), width=683, height=384)
        self.assertEqual(
            self.card_text(page, "MIDLAND", "reason"),
            "An automatic check found the reading unusual, or could not run",
        )
        self.assert_no_horizontal_overflow(page)
        self.assertEqual(page.evaluate(OVERFLOWING_IN_CARDS), [])
        shot(page, "overview-e7-zoom200")

    def test_e9_data_unavailable_cards_fit_1366_by_768(self):
        """E9 (overflow, backstop): the Data unavailable sentence is the tallest card content; with
        the never-had-data fixture every card's bottom is inside the viewport."""
        page, _ = self.open_loading(lambda route: route.abort())
        expect(page.locator("[data-city='AUSTIN'] [data-slot='label']")).to_have_text(
            "Data unavailable"
        )
        self.assertEqual(self.summary(page), ("4 data unavailable", ""))
        self.assert_four_in_view(page, 1366, 768)
        shot(page, "overview-e9-unavailable-1366x768")


# Per card: the label, the one visible icon, the role and the computed colours STA-01 and STA-04 name.
CARD_CUES = """() => [...document.querySelectorAll('section.city-card')].map(card => {
  const link = card.querySelector('a.city-link');
  const badge = card.querySelector('p.state-badge');
  const icons = [...card.querySelectorAll('svg[data-icon]')]
    .filter(svg => getComputedStyle(svg).display !== 'none').map(svg => svg.dataset.icon);
  const bar = getComputedStyle(link), tag = getComputedStyle(badge);
  const icon = [...badge.querySelectorAll('svg[data-icon]')]
    .find(svg => getComputedStyle(svg).display !== 'none');
  return {
    key: card.dataset.city,
    label: card.querySelector('[data-slot=label]').textContent.trim(),
    icons: icons,
    role: card.dataset.role,
    edge: [bar.borderTopColor, bar.borderTopWidth, bar.borderLeftColor, bar.borderLeftWidth],
    background: bar.backgroundColor,
    badgeBorder: tag.borderTopWidth,
    badgeBackground: tag.backgroundColor,
    badgeText: tag.color,
    iconColour: icon ? getComputedStyle(icon).color : null,
  };
})"""
# The role colours of the owner-approved macOS revision (04-UI-SPEC.md token table).
INFO_EDGE = "rgb(10, 98, 204)"
INFO_BG = "rgb(226, 237, 252)"
INFO_TEXT = "rgb(10, 63, 130)"
CAUTION_EDGE = "rgb(158, 90, 0)"
CAUTION_BG = "rgb(255, 239, 207)"
CAUTION_TEXT = "rgb(100, 62, 0)"
NEUTRAL_EDGE = "rgb(99, 99, 102)"
NEUTRAL_BG = "rgb(234, 234, 238)"
NEUTRAL_TEXT = "rgb(58, 58, 60)"
ERROR_COLOURS = {
    "rgb(196, 22, 28)",
    "rgb(253, 235, 234)",
    "rgb(138, 17, 17)",
    "rgb(237, 176, 176)",
}
# Owner decision 2: the 1px card edge, the same in every role (#86868B).
CARD_EDGE = ["rgb(134, 134, 139)", "1px", "rgb(134, 134, 139)", "1px"]
WHITE = "rgb(255, 255, 255)"


@tag("browser")
class StateCuesTests(OverviewLiveTestCase):
    """STA-01, STA-04, D-09: each state is told apart by words and icon, and its colours follow
    its role."""

    def cues(self, page):
        return {cue["key"]: cue for cue in page.evaluate(CARD_CUES)}

    def test_each_state_has_its_own_words_and_icon(self):
        """STA-01: the four (label, visible icon) pairs are pairwise distinct; the caution colour
        is shared by Below normal and Data late, which icon and words separate (adjacency)."""
        self.stub_fetch(rows_all_states())
        page = self.load_overview(width=1366, height=768)
        cues = self.cues(page)
        pairs = {key: (cue["label"], ",".join(cue["icons"])) for key, cue in cues.items()}
        self.assertEqual(
            pairs,
            {
                "AUSTIN": ("Weather-based rating", "info"),
                "CORPUS_CHRISTI": ("Below normal", "down"),
                "MIDLAND": ("Normal rating in use", "equal"),
                "EL_PASO": ("Data late", "clock"),
            },
        )
        self.assertEqual(len(set(pairs.values())), 4)
        self.assertEqual(len({label for label, _ in pairs.values()}), 4)
        self.assertEqual(len({icon for _, icon in pairs.values()}), 4)
        # EDGE STA-01 (adjacency): same colour role, different icon and different words.
        below, late = cues["CORPUS_CHRISTI"], cues["EL_PASO"]
        self.assertEqual(below["role"], late["role"])
        self.assertEqual(below["badgeBackground"], late["badgeBackground"])
        self.assertEqual(below["iconColour"], late["iconColour"])
        self.assertNotEqual(below["icons"], late["icons"])
        self.assertNotEqual(below["label"], late["label"])

        # The greyscale picture a person reads in the manual check (achromatopsia).
        session = page.context.new_cdp_session(page)
        session.send("Emulation.setEmulatedVisionDeficiency", {"type": "achromatopsia"})
        shot(page, "overview-greyscale-1366")
        session.send("Emulation.setEmulatedVisionDeficiency", {"type": "none"})

    def test_shared_icons_are_told_apart_by_words(self):
        """EDGE STA-01 (adjacency): Data late and Data unavailable share the clock icon and differ
        in their words."""
        self.stub_fetch(rows_all_states())
        late_page = self.load_overview()
        late = self.cues(late_page)["EL_PASO"]
        self.assertEqual((late["label"], late["icons"]), ("Data late", ["clock"]))

        page, _ = self.open_loading(lambda route: route.abort())
        expect(page.locator("[data-city='AUSTIN'] [data-slot='label']")).to_have_text(
            "Data unavailable"
        )
        failed = self.cues(page)
        for key in CITY_KEYS:
            self.assertEqual(failed[key]["icons"], ["clock"], key)
            self.assertEqual(failed[key]["label"], "Data unavailable", key)
            self.assertNotEqual(failed[key]["label"], late["label"])
            self.assertEqual(failed[key]["icons"], late["icons"])

    def test_badge_and_background_colours_follow_the_role(self):
        """STA-04, D-09: the state capsule takes the role's tint, text and icon colour; the Normal
        rating in use card never borrows a caution or error colour; every card is white with the
        same 1px edge (no role band, by the approved design); and an offline flip to Data late
        turns the flipped card's capsule caution with no reload."""
        self.stub_fetch(rows_all_states())
        page = self.load_overview(width=1366, height=768)
        cues = self.cues(page)

        def capsule(cue):
            return (cue["badgeBackground"], cue["badgeText"], cue["iconColour"])

        self.assertEqual(capsule(cues["AUSTIN"]), (INFO_BG, INFO_TEXT, INFO_EDGE))
        self.assertEqual(capsule(cues["CORPUS_CHRISTI"]), (CAUTION_BG, CAUTION_TEXT, CAUTION_EDGE))
        midland = cues["MIDLAND"]
        self.assertEqual(capsule(midland), (NEUTRAL_BG, NEUTRAL_TEXT, NEUTRAL_EDGE))
        for colour in (*midland["edge"], *capsule(midland)):
            self.assertNotIn(colour, ERROR_COLOURS | {CAUTION_EDGE, CAUTION_BG, CAUTION_TEXT})
        self.assertEqual(capsule(cues["EL_PASO"]), (CAUTION_BG, CAUTION_TEXT, CAUTION_EDGE))
        for key in CITY_KEYS:
            self.assertEqual(cues[key]["background"], WHITE, key)  # D-09
            self.assertEqual(cues[key]["edge"], CARD_EDGE, key)
            self.assertEqual(cues[key]["badgeBorder"], "0px", key)

        # The late flip recolours the capsule in place: Austin goes from info to caution.
        self.fetch.return_value = late_soon_rows()
        cache.clear()
        flip_page = self.load_overview(width=1366, height=768)
        self.assertEqual(capsule(self.cues(flip_page)["AUSTIN"]), (INFO_BG, INFO_TEXT, INFO_EDGE))
        flip_page.context.set_offline(True)
        self.jump(flip_page, "04:45")
        self.jump(flip_page, "00:30")
        flipped = self.cues(flip_page)["AUSTIN"]
        self.assertEqual(flipped["label"], "Data late")
        self.assertEqual(capsule(flipped), (CAUTION_BG, CAUTION_TEXT, CAUTION_EDGE))
        self.assertEqual(flipped["edge"], CARD_EDGE)
        self.assertEqual(flipped["background"], WHITE)


# Font sizes of every visible element that has a text node of its own, and the class of each.
TEXT_SIZES = """() => [...document.body.querySelectorAll('*')]
  .filter(el => !['SCRIPT', 'STYLE', 'TEMPLATE'].includes(el.tagName)
                && el.getClientRects().length > 0
                && getComputedStyle(el).visibility !== 'hidden'
                && [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()))
  .map(el => ({size: parseFloat(getComputedStyle(el).fontSize), cls: el.className,
               slot: el.dataset.slot || '', text: el.textContent.trim()}))"""
# Owner decision 1: the only overview text below 16px, by class or data-slot, at its exact size.
SECONDARY_SIZES = {"estimate-label": 13, "reasons-label": 13, "reason": 14}


def secondary_kind(item):
    """The SECONDARY_SIZES key an element of TEXT_SIZES belongs to, or None for primary text."""
    for kind in SECONDARY_SIZES:
        if kind in item["cls"].split() or item["slot"] == kind:
            return kind
    return None
# The top edge of each row of a card, in the UI-02 order.
ROW_TOPS = """() => [...document.querySelectorAll('section.city-card')].map(card => {
  const top = (s) => card.querySelector(s).getBoundingClientRect().top;
  const link = card.querySelector('a.city-link');
  return {
    key: card.dataset.city,
    tops: [top('[data-slot=label]'), top('.headline-figure'), top('.amps-line'),
           top('.age-line'), top('.until-line'), top('.estimate-label')],
    lastIsEstimate: link.lastElementChild.classList.contains('estimate-label'),
  };
})"""
ROW_HEIGHTS = """(key) => {
  const card = document.querySelector(`[data-city='${key}']`);
  const h = (s) => card.querySelector(s).getBoundingClientRect().height;
  return {headline: h('.headline-row'), amps: h('.amps-line'), age: h('.age-line')};
}"""


@tag("browser")
class HierarchyTests(OverviewLiveTestCase):
    """UI-02 and EDGE LBL-01: the headline leads by computed size and every card reads in order."""

    def test_the_headline_figure_is_the_largest_text_and_primary_text_is_16px_or_more(self):
        """UI-02 (encoding: computed pixels): at 1920 by 1080 the largest text is 44 px and it is
        the headline figures. Owner decision 1: every visible text is 16 px or more except the
        estimate label (13), the "Reason" caption (13) and the reasons (14)."""
        self.stub_fetch(rows_all_states())
        page = self.load_overview(width=1920, height=1080)
        found = page.evaluate(TEXT_SIZES)
        self.assertGreater(len(found), 20)
        sizes = [item["size"] for item in found]
        self.assertEqual(max(sizes), 44)
        seen = set()
        for item in found:
            kind = secondary_kind(item)
            with self.subTest(text=item["text"][:40], cls=item["cls"]):
                if kind is None:
                    self.assertGreaterEqual(item["size"], 16)
                else:
                    seen.add(kind)
                    self.assertEqual(item["size"], SECONDARY_SIZES[kind])
        self.assertEqual(seen, set(SECONDARY_SIZES))  # Midland shows a reason, so all three show
        biggest = [item for item in found if item["size"] == 44]
        self.assertEqual(len(biggest), 4)  # one headline figure per card
        for item in biggest:
            self.assertIn("headline-figure", item["cls"], item)

    def test_rows_follow_the_ui_02_order(self):
        """UI-02, EDGE LBL-01 (ordering, adjacency): in every card the badge label, headline, amps
        line, age line, Current until line and estimate label run top to bottom, and the estimate
        label is the last row, on its own line."""
        self.stub_fetch(rows_all_states())
        page = self.load_overview(width=1920, height=1080)
        for card in page.evaluate(ROW_TOPS):
            with self.subTest(city=card["key"]):
                tops = card["tops"]
                self.assertEqual(tops, sorted(set(tops)), tops)  # strictly increasing
                self.assertTrue(card["lastIsEstimate"])

    def test_loading_keeps_row_heights_without_numbers(self):
        """EDGE UI-02 (empty): in Loading the placeholder bars hold the headline, amps and age rows
        at their loaded heights and no number shows."""
        self.stub_fetch(weather_based_rows())
        loaded = self.load_overview(width=1366, height=768)
        loaded_heights = loaded.evaluate(ROW_HEIGHTS, "AUSTIN")

        held = []
        page, _ = self.open_loading(lambda route: held.append(route))
        page.wait_for_timeout(250)
        for key in CITY_KEYS:
            self.assertEqual(page.get_attribute(f"[data-city='{key}']", "data-state"), "loading")
            bars = page.locator(f"[data-city='{key}'] [data-slot='placeholder']:visible")
            self.assertEqual(bars.count(), 3, key)  # headline, amps and age rows
            self.assertEqual(page.evaluate(ROW_HEIGHTS, key), loaded_heights, key)
        text = page.evaluate("document.querySelector('main').innerText")
        self.assertNotRegex(text, r"\d")


@tag("browser")
class CardNavigationTests(OverviewLiveTestCase):
    """OVR-03, D-01, D-03, D-11: each card opens its city by mouse and keyboard. The tests assert the
    request, so they keep passing when dashboard-detail takes over /city/<slug>/."""

    NAV = ["/", "/history/", "/forecast/"]
    CARDS = ["/city/austin/", "/city/corpus-christi/", "/city/midland/", "/city/el-paso/"]

    def tab_to(self, page, presses):
        for _ in range(presses):
            page.keyboard.press("Tab")
        return page.evaluate("document.activeElement.getAttribute('href')")

    def test_each_card_opens_its_city_by_mouse(self):
        """OVR-03: the hrefs run in the fixed order; a click on the Midland card requests
        /city/midland/ and lands on Midland's one-city card; Back returns to the overview."""
        self.stub_fetch(rows_all_states())
        page = self.load_overview()
        hrefs = page.locator("section.city-card a.city-link").evaluate_all(
            "els => els.map(el => el.getAttribute('href'))"
        )
        self.assertEqual(hrefs, self.CARDS)
        with page.expect_request("**/city/midland/"):
            page.locator("[data-city='MIDLAND'] a.city-link").click()
        page.wait_for_url(re.compile(r"/(history|city)/"))
        expect(page.locator("[data-city]")).to_have_count(1)
        self.assertEqual(page.locator("[data-city]").first.get_attribute("data-city"), "MIDLAND")
        page.go_back()
        page.wait_for_url(lambda url: "/history/" not in url and "/city/" not in url)
        expect(page.locator("section.city-card")).to_have_count(4)

    def test_tab_order_and_enter(self):
        """OVR-03: Tab from the page start reaches Overview, History, Forecast, then the four cards
        in order; each focused card link has a 3 px solid rgb(0, 102, 204) outline at a 2 px offset;
        Enter on the Austin link requests /city/austin/."""
        self.stub_fetch(rows_all_states())
        page = self.load_overview()
        reached = []
        for press in range(1, 8):
            page.keyboard.press("Tab")
            reached.append(page.evaluate("document.activeElement.getAttribute('href')"))
            if press > 3:
                outline = page.evaluate(
                    """() => { const s = getComputedStyle(document.activeElement);
                              return [s.outlineWidth, s.outlineStyle, s.outlineColor, s.outlineOffset]; }"""
                )
                self.assertEqual(outline, ["3px", "solid", "rgb(0, 102, 204)", "2px"], reached[-1])
        self.assertEqual(reached, self.NAV + self.CARDS)

        page = self.load_overview()
        self.assertEqual(self.tab_to(page, 4), "/city/austin/")
        with page.expect_request("**/city/austin/"):
            page.keyboard.press("Enter")

    def test_the_overview_link_returns_from_the_city_page(self):
        """D-03, D-11: from the page a card opens, the Overview nav link loads / with four cards,
        and browser Back from there also returns to the overview."""
        self.stub_fetch(rows_all_states())
        page = self.load_overview()
        self.assertEqual(self.tab_to(page, 4), "/city/austin/")
        with page.expect_request("**/city/austin/"):
            page.keyboard.press("Enter")
        page.wait_for_url(re.compile(r"/(history|city)/"))
        page.get_by_role("link", name="Overview").click()
        page.wait_for_url(lambda url: "/history/" not in url and "/city/" not in url)
        expect(page.locator("section.city-card")).to_have_count(4)

        with page.expect_request("**/city/austin/"):
            page.locator("[data-city='AUSTIN'] a.city-link").click()
        page.wait_for_url(re.compile(r"/(history|city)/"))
        page.go_back()
        page.wait_for_url(lambda url: "/history/" not in url and "/city/" not in url)
        expect(page.locator("section.city-card")).to_have_count(4)


AXE_STATES = (
    "all_states",
    "loading",
    "data_unavailable",
    "database_banner",
    "offline_flip",
    "phone_390x844",
)


@tag("browser")
class AccessibilityTests(OverviewLiveTestCase):
    """UI-16, D-16, T-02-16: an axe-core 4.14.1 scan with the WCAG 2.1 A and AA tags finds no
    violation in any overview state, and a card link's name is its visible content."""

    def state_page(self, state):
        """The overview in one of the six states the scan covers, ready to scan."""
        if state == "all_states":  # a provisional card (Austin) and a reason (Midland, G4)
            return self.open(rows_all_states(), width=1366, height=768)
        if state == "phone_390x844":
            return self.open(rows_all_states(), width=390, height=844)
        if state == "loading":
            page, _ = self.open_loading(lambda route: None)  # the API route is held
            page.wait_for_timeout(250)
            self.assertEqual(page.get_attribute("[data-city='AUSTIN']", "data-state"), "loading")
            return page
        if state == "data_unavailable":
            page, _ = self.open_loading(lambda route: route.abort())
            expect(page.locator("[data-city='AUSTIN'] [data-slot='label']")).to_have_text(
                "Data unavailable"
            )
            self.assertEqual(self.banners(page).first.get_attribute("data-banner"), "never")
            return page
        if state == "database_banner":
            page = self.open(rows_all_states(), width=1366, height=768)
            self.ttl_zero()
            self.fetch.side_effect = UpstreamError("connection")
            self.poll(page)
            expect(self.banners(page)).to_have_count(1)
            self.assertEqual(self.banners(page).first.get_attribute("data-banner"), "database")
            return page
        if state == "offline_flip":
            page = self.open(late_soon_rows(), width=1366, height=768)
            page.context.set_offline(True)
            self.jump(page, "04:45")
            self.jump(page, "00:30")
            self.assertEqual(self.card_text(page, "AUSTIN", "label"), "Data late")
            return page
        raise AssertionError(state)

    def scan(self, state):
        """Scan one state; fail with every violation's id, impact and targets."""
        findings = axe_findings(self.state_page(state))
        self.assertGreater(findings["passes"], 0, "axe did not run")
        self.assertEqual(
            findings["violations"],
            [],
            f"axe violations in {state}: "
            + "; ".join(
                f"{v['id']} ({v['impact']}) {v['targets']}" for v in findings["violations"]
            ),
        )
        return findings

    def test_axe_all_states(self):
        self.scan("all_states")

    def test_axe_loading(self):
        self.scan("loading")

    def test_axe_data_unavailable(self):
        self.scan("data_unavailable")

    def test_axe_database_banner(self):
        self.scan("database_banner")

    def test_axe_after_an_offline_flip(self):
        self.scan("offline_flip")

    def test_axe_at_390_by_844(self):
        self.scan("phone_390x844")

    def test_incomplete_rules_are_reported(self):
        """The rule ids axe could not decide, per state, are printed for 02-07-SUMMARY.md. This
        fails only if axe did not run."""
        for state in AXE_STATES:
            with self.subTest(state=state):
                findings = axe_findings(self.state_page(state))
                self.assertGreater(findings["passes"], 0, f"axe did not run in {state}")
                LOG.info("axe incomplete rules in %s: %s", state, sorted(set(findings["incomplete"])))

    def link_names(self, page, key):
        """A function: text -> locator that resolves to this card's link when its accessible
        name contains the text."""
        link = page.locator(f"[data-city='{key}'] a.city-link")
        return lambda text: page.get_by_role("link", name=text).and_(link)

    def test_card_names_come_from_visible_content(self):
        """UI-16, D-16: each card link's name holds the city, the state label, the headline and
        the age phrase from the screen, with no aria-label or aria-labelledby; after an offline
        flip the flipped card's name says Data late and no longer its old label (T-02-16)."""
        page = self.open(rows_all_states(), width=1366, height=768)
        for key in CITY_KEYS:
            with self.subTest(city=key):
                named = self.link_names(page, key)
                parts = [
                    page.locator(f"[data-city='{key}'] h2").text_content().strip(),
                    self.card_text(page, key, "label"),
                    self.card_text(page, key, "headline-figure"),
                    self.card_text(page, key, "age"),
                ]
                for part in parts:
                    self.assertTrue(part)
                    self.assertEqual(named(part).count(), 1, part)
                link = page.locator(f"[data-city='{key}'] a.city-link")
                self.assertIsNone(link.get_attribute("aria-label"))
                self.assertIsNone(link.get_attribute("aria-labelledby"))

        flip_page = self.open(late_soon_rows(), width=1366, height=768)
        named = self.link_names(flip_page, "AUSTIN")
        self.assertEqual(named("Weather-based rating").count(), 1)
        self.assertEqual(named("Data late").count(), 0)
        old_age = self.card_text(flip_page, "AUSTIN", "age")
        flip_page.context.set_offline(True)
        self.jump(flip_page, "04:45")
        self.jump(flip_page, "00:30")
        self.assertEqual(named("Data late").count(), 1)
        self.assertEqual(named("Weather-based rating").count(), 0)
        self.assertNotEqual(self.card_text(flip_page, "AUSTIN", "age"), old_age)
        self.assertEqual(named(self.card_text(flip_page, "AUSTIN", "age")).count(), 1)
        link = flip_page.locator("[data-city='AUSTIN'] a.city-link")
        self.assertIsNone(link.get_attribute("aria-label"))
        self.assertIsNone(link.get_attribute("aria-labelledby"))

    def test_the_announcer_still_speaks_on_a_state_change(self):
        """T-02-16: an offline flip writes the flipped city's announcer paragraph once, with the
        late sentence."""
        page = self.open(late_soon_rows(), width=1366, height=768)
        page.evaluate(WATCH_ANNOUNCER)
        page.context.set_offline(True)
        self.jump(page, "04:45")
        self.jump(page, "00:30")
        self.assertEqual(self.card_text(page, "AUSTIN", "label"), "Data late")
        self.assertEqual(page.evaluate("window.__announced"), ["AUSTIN"])
        spoken = page.locator("[data-announce-city='AUSTIN']").text_content()
        self.assertTrue(
            spoken.startswith("Austin, data late, use normal rating, last updated"), spoken
        )


@tag("browser")
class ReducedMotionTests(OverviewLiveTestCase):
    """UI-11, D-11: nothing on the overview animates or transitions, with or without the
    reduced-motion preference."""

    def animations(self, page):
        return page.evaluate("document.getAnimations().length")

    def open_with_motion(self, reduced):
        cache.clear()
        if hasattr(self, "fetch"):
            self.fetch.side_effect = None
            self.fetch.return_value = late_soon_rows()
        else:
            self.stub_fetch(late_soon_rows())
        page = self.new_page()
        page.emulate_media(reduced_motion="reduce" if reduced else "no-preference")
        page.clock.install(time=START)
        page.goto(f"{self.live_server_url}/")
        return page

    def test_nothing_animates_or_transitions(self):
        for reduced in (True, False):
            with self.subTest(reduced_motion=reduced):
                page = self.open_with_motion(reduced)
                self.assertEqual(self.animations(page), 0, "after load")

                # A poll that changes the states.
                self.ttl_zero()
                self.fetch.return_value = changed_rows()
                self.poll(page)
                self.assertEqual(self.card_text(page, "AUSTIN", "label"), "Below normal")
                self.assertEqual(self.animations(page), 0, "after a refresh")

                # An offline flip of a card to Data late.
                self.fetch.return_value = late_soon_rows()
                self.poll(page)
                self.assertEqual(self.card_text(page, "AUSTIN", "label"), "Weather-based rating")
                page.context.set_offline(True)
                self.jump(page, "04:45")
                self.jump(page, "00:30")
                self.assertEqual(self.card_text(page, "AUSTIN", "label"), "Data late")
                self.assertEqual(self.animations(page), 0, "after a flip")

                page.hover("[data-city='AUSTIN'] a.city-link")
                duration = page.evaluate(
                    "getComputedStyle(document.querySelector('[data-city=AUSTIN] a.city-link'))"
                    ".transitionDuration"
                )
                self.assertEqual(duration, "0s")
                self.assertEqual(self.animations(page), 0, "while hovering")
