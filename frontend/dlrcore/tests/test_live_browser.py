"""D-10 browser tests: the script against a live Django server in headless Chromium.

Run with ``manage.py test dlrcore.tests.test_live_browser --tag browser``. The fake clock is
installed before every ``goto`` (RESEARCH Pitfall 7). ``fast_forward`` jumps the clock and fires
each due timer at most once, so the tests jump, wait for the page to settle and assert state.
"""

import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from django.core.cache import cache
from django.test import tag
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import expect

from dlrcore.datalayer import LatestRatings
from dlrcore.payload import build_payload
from dlrcore.supabase import UpstreamError

from .browser import PlaywrightTestCase, one_card_path
from .fixtures import CITY_KEYS, ROW_FALLBACK_G4, day_ahead_row, row

START = datetime(2026, 11, 26, 20, 0, tzinfo=timezone.utc)
AUSTIN = "AUSTIN"
API = "**/api/ratings/"
SERVER_BANNER = (
    "Can't reach the dashboard server since {time}. "
    "Ratings below are from the last successful update."
)
DATABASE_BANNER = (
    "Can't reach the rating database since {time}. "
    "Ratings below are from the last successful update."
)
NEVER_BANNER = "Can't reach the rating database. No ratings have been received yet."
# Records, for each write into the announcer, which city's sentence changed.
WATCH_ANNOUNCER = """() => {
  window.__announced = [];
  const holder = document.querySelector("[data-slot='announcer']");
  new MutationObserver((records) => {
    for (const r of records) {
      const el = r.target.nodeType === 1 ? r.target : r.target.parentElement;
      window.__announced.push(el.getAttribute('data-announce-city'));
    }
  }).observe(holder, {subtree: true, childList: true, characterData: true});
}"""
# Counts every text, child and attribute change inside <main>.
WATCH_MAIN = """() => {
  window.__mutations = 0;
  new MutationObserver((records) => { window.__mutations += records.length; })
    .observe(document.querySelector('main'),
             {subtree: true, childList: true, characterData: true, attributes: true});
}"""


class LiveTestCase(PlaywrightTestCase):
    """Helpers for pages that run under the fake clock."""

    def setUp(self):
        super().setUp()
        self._api_requests = {}

    def load(self, city="Austin", **viewport):
        """Open a page under the fake clock (installed before goto) and count its API calls."""
        page = self.new_page(**viewport)
        page.clock.install(time=START)
        self._api_requests[page] = []
        page.on(
            "request",
            lambda request: self._api_requests[page].append(request.url)
            if "/api/ratings/" in request.url
            else None,
        )
        page.goto(f"{self.live_server_url}{one_card_path(city)}")
        return page

    def api_count(self, page):
        return len(self._api_requests[page])

    def poll(self, page, step="02:00"):
        """Jump the clock, wait for the answer to arrive and for the page to apply it."""
        with page.expect_response(API):
            page.clock.fast_forward(step)
        page.wait_for_timeout(250)

    def jump(self, page, step="02:00"):
        """Jump the clock and give a request that fails or never answers time to settle."""
        page.clock.fast_forward(step)
        page.wait_for_timeout(250)

    def banners(self, page):
        return page.locator("[data-slot='banner'] .banner")

    def banner_text(self, page):
        return " ".join(self.banners(page).first.text_content().split())

    def generated_display(self, page):
        return page.get_attribute("main", "data-generated-display")

    def ttl_zero(self):
        """Make the next read call the (stubbed) database instead of the cache."""
        self.enterContext(self.settings(DLR_CACHE_TTL_S=0))

    def api_json(self):
        """The payload the server would send now, through the test client."""
        return self.client.get("/api/ratings/").json()

    def fulfill_json(self, route, body):
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body))

    def label(self, page, city=AUSTIN):
        return self.panel_text(page, city, "label")


@tag("browser")
class LateFlipOfflineTests(LiveTestCase):
    def test_card_turns_late_offline(self):
        """FRESH-02 / D-10 case 1: a card 85 minutes old turns late with the network cut."""
        # age 85 min gives late_in_s 299 or 300: the server has held the row a few
        # milliseconds and late_in_s is floored, so the exact boundary second is never asserted.
        self.stub_fetch([row(age_minutes=85)])
        page = self.load()
        self.assertTrue(page.evaluate("typeof window.DLRLive === 'object'"))
        self.assertEqual(self.label(page), "Weather-based rating")
        initial = self.generated_display(page)

        page.context.set_offline(True)
        self.jump(page, "04:50")
        self.assertEqual(self.label(page), "Weather-based rating")
        # The first poll failed offline: the server banner shows and the values stay (UI E3).
        self.assertEqual(self.banners(page).count(), 1)
        self.assertEqual(self.banner_text(page), SERVER_BANNER.format(time=initial))

        page.clock.fast_forward("00:25")
        self.assertEqual(self.label(page), "Data late")
        self.assertEqual(self.panel_text(page, AUSTIN, "headline"), "Use normal rating")
        self.assertEqual(self.panel_text(page, AUSTIN, "amps"), "1,825 A per wire")
        self.assertTrue(
            self.panel_text(page, AUSTIN, "age").startswith("Last updated 1 h 30 min ago")
        )
        announcer = page.locator("[data-announce-city='AUSTIN']").text_content()
        self.assertEqual(
            announcer,
            "Austin, data late, use normal rating, last updated 1 hour 30 minutes ago",
        )
        # The old weather-based figure is nowhere in the panel (STA-02).
        self.assertNotIn("2,150", page.locator("[data-city='AUSTIN']").text_content())
        # The banner stays: the dashboard server is still unreachable.
        self.assertEqual(self.banners(page).count(), 1)


@tag("browser")
class WrongClockTests(LiveTestCase):
    """FRESH-02 / D-10 case 2: the desktop clock moves; no card changes."""

    def _run(self, shift):
        self.stub_fetch([row(age_minutes=85)])
        pages = [self.load(), self.load()]
        for page in pages:
            # Offline, so no answer can restore the fresh state while the test reads.
            page.context.set_offline(True)
        # set_system_time moves the desktop clock but not performance.now().
        pages[1].clock.set_system_time(START + shift)

        for page in pages:
            page.clock.fast_forward("00:15")
        first = [self.label(p) for p in pages]
        ages = [self.panel_text(p, AUSTIN, "age") for p in pages]
        self.assertEqual(first, ["Weather-based rating"] * 2)
        self.assertEqual(ages[0], ages[1])

        for page in pages:
            page.clock.fast_forward("05:00")
        self.assertEqual([self.label(p) for p in pages], ["Data late"] * 2)
        late_ages = [self.panel_text(p, AUSTIN, "age") for p in pages]
        self.assertEqual(late_ages[0], late_ages[1])
        self.assertTrue(late_ages[0].startswith("Last updated 1 h 30 min ago"))

    def test_two_hours_ahead(self):
        self._run(timedelta(hours=2))

    def test_two_hours_behind(self):
        self._run(timedelta(hours=-2))


@tag("browser")
class PollingTests(LiveTestCase):
    def test_one_request_per_two_minutes(self):
        """DATA-02 / DATA-05: a chained 2-minute timer, nothing faster."""
        self.stub_fetch([row()])
        page = self.load()
        self.assertEqual(self.api_count(page), 0)
        self.poll(page, "02:00")
        self.assertEqual(self.api_count(page), 1)
        self.poll(page, "02:00")
        self.assertEqual(self.api_count(page), 2)
        self.jump(page, "00:59")
        self.assertEqual(self.api_count(page), 2)

    def test_a_slow_answer_does_not_start_a_second_request(self):
        """One request in flight at a time, however many timers come due."""
        self.stub_fetch([row()])
        page = self.load()
        held = []
        page.route(API, lambda route: held.append(route))
        self.jump(page, "02:00")
        self.assertEqual(self.api_count(page), 1)
        self.jump(page, "00:09")  # inside the 10 s abort window, the tick comes due again
        self.assertEqual(self.api_count(page), 1)
        page.unroute_all(behavior="ignoreErrors")


@tag("browser")
class ServerBannerTests(LiveTestCase):
    def _assert_server_banner_and_values_stay(self, page, label, headline, initial):
        expect(self.banners(page)).to_have_count(1)
        self.assertEqual(self.banners(page).first.get_attribute("data-banner"), "server")
        self.assertEqual(self.banner_text(page), SERVER_BANNER.format(time=initial))
        self.assertEqual(self.label(page), label)
        self.assertEqual(self.panel_text(page, AUSTIN, "headline"), headline)

    def _before(self, page):
        return self.label(page), self.panel_text(page, AUSTIN, "headline")

    def test_network_error_shows_the_server_banner(self):
        self.stub_fetch([row()])
        page = self.load()
        label, headline = self._before(page)
        initial = self.generated_display(page)
        page.route(API, lambda route: route.abort())
        self.jump(page, "02:00")
        self._assert_server_banner_and_values_stay(page, label, headline, initial)

    def test_error_status_shows_the_server_banner(self):
        self.stub_fetch([row()])
        page = self.load()
        label, headline = self._before(page)
        initial = self.generated_display(page)
        page.route(API, lambda route: route.fulfill(status=500, body="boom"))
        self.jump(page, "02:00")
        self._assert_server_banner_and_values_stay(page, label, headline, initial)

    def test_no_answer_for_ten_seconds_shows_the_server_banner(self):
        self.stub_fetch([row()])
        page = self.load()
        label, headline = self._before(page)
        initial = self.generated_display(page)
        held = []
        page.route(API, lambda route: held.append(route))
        self.jump(page, "02:00")
        self.assertEqual(self.banners(page).count(), 0)  # still waiting
        self.jump(page, "00:11")
        self._assert_server_banner_and_values_stay(page, label, headline, initial)
        page.unroute_all(behavior="ignoreErrors")

    def test_bad_payload_shows_the_server_banner(self):
        self.stub_fetch([row()])
        page = self.load()
        label, headline = self._before(page)
        initial = self.generated_display(page)
        page.route(API, lambda route: self.fulfill_json(route, {"schema": 99}))
        self.jump(page, "02:00")
        self._assert_server_banner_and_values_stay(page, label, headline, initial)

    def test_ages_keep_counting_under_the_server_banner(self):
        self.stub_fetch([row(age_minutes=12)])
        page = self.load()
        page.context.set_offline(True)
        self.jump(page, "02:00")
        self.assertEqual(self.banners(page).count(), 1)
        self.assertEqual(self.panel_text(page, AUSTIN, "age"), "Updated 14 min ago")


@tag("browser")
class DatabaseBannerTests(LiveTestCase):
    def test_database_down_shows_the_database_banner(self):
        """D-07 / D-10 case 3: Django answers, the payload says the database is down."""
        self.stub_fetch([row()])
        page = self.load()
        last_success = self.api_json()["database"]["last_success_display"]
        label = self.label(page)
        self.ttl_zero()
        self.fetch.side_effect = UpstreamError("connection")
        self.poll(page)
        expect(self.banners(page)).to_have_count(1)
        self.assertEqual(self.banners(page).first.get_attribute("data-banner"), "database")
        self.assertEqual(self.banner_text(page), DATABASE_BANNER.format(time=last_success))
        self.assertEqual(self.label(page), label)

    def test_never_had_data_shows_the_never_banner_and_unavailable_cards(self):
        self.stub_fetch([row()])
        page = self.load()
        cache.clear()
        self.fetch.side_effect = UpstreamError("connection")
        self.poll(page)
        expect(self.banners(page)).to_have_count(1)
        self.assertEqual(self.banners(page).first.get_attribute("data-banner"), "never")
        self.assertEqual(self.banner_text(page), NEVER_BANNER)
        self.assertEqual(self.label(page), "Data unavailable")
        self.assertEqual(
            self.panel_text(page, AUSTIN, "age"),
            "Can't show a rating for Austin right now. "
            "This page updates automatically when the rating is back.",
        )

    def test_at_most_one_banner_and_a_healthy_answer_clears_it(self):
        self.stub_fetch([row()])
        page = self.load()
        self.ttl_zero()
        self.fetch.side_effect = UpstreamError("connection")
        self.poll(page)
        self.assertEqual(self.banners(page).first.get_attribute("data-banner"), "database")

        # The browser can no longer reach Django: the server banner replaces the database one.
        page.route(API, lambda route: route.abort())
        self.jump(page)
        expect(self.banners(page)).to_have_count(1)
        self.assertEqual(self.banners(page).first.get_attribute("data-banner"), "server")

        # A healthy answer clears it. The failed read set a 60 s back-off in the data layer;
        # drop it so the healthy stub is read at once.
        page.unroute_all(behavior="ignoreErrors")
        cache.delete("dlr:latest:backoff_until")
        self.fetch.side_effect = None
        self.fetch.return_value = [row()]
        self.poll(page)
        expect(self.banners(page)).to_have_count(0)

    def test_banner_appearing_moves_nothing_at_1366_by_768(self):
        """UI-04: the banner slot is always 48px, so a banner moves no panel."""
        self.stub_fetch([row()])
        page = self.load(width=1366, height=768)
        slot = page.locator("[data-slot='banner']")
        panel = page.locator("[data-city='AUSTIN']")
        top = panel.bounding_box()["y"]
        self.assertEqual(slot.bounding_box()["height"], 48)
        self.ttl_zero()
        self.fetch.side_effect = UpstreamError("connection")
        self.poll(page)
        expect(self.banners(page)).to_have_count(1)
        self.assertEqual(panel.bounding_box()["y"], top)
        self.assertEqual(slot.bounding_box()["height"], 48)


@tag("browser")
class InPlaceUpdateTests(LiveTestCase):
    def test_a_refresh_that_changes_state_moves_nothing(self):
        """UI-04: boxes, scroll, focus and the window itself are untouched."""
        self.stub_fetch([row()])
        page = self.load()
        self.assertEqual(self.label(page), "Weather-based rating")
        page.evaluate("window.__dlrMarker = 1")
        page.focus("#city-select")
        panel = page.locator("[data-city='AUSTIN']")
        slot = page.locator("[data-slot='banner']")
        before = (
            panel.bounding_box(),
            slot.bounding_box(),
            page.evaluate("window.scrollY"),
            page.evaluate("document.activeElement.id"),
        )
        self.ttl_zero()
        self.fetch.return_value = [ROW_FALLBACK_G4]
        self.poll(page)
        self.assertEqual(self.label(page), "Normal rating in use")
        self.assertEqual(
            self.panel_text(page, AUSTIN, "reason"),
            "The calculated rating was outside the believable range",
        )
        reason = page.locator("[data-city='AUSTIN'] [data-slot='reason']").first
        self.assertTrue(reason.is_visible())
        after = (
            panel.bounding_box(),
            slot.bounding_box(),
            page.evaluate("window.scrollY"),
            page.evaluate("document.activeElement.id"),
        )
        self.assertEqual(before, after)
        self.assertEqual(page.evaluate("window.__dlrMarker"), 1)

    def test_the_same_payload_twice_changes_nothing_the_second_time(self):
        """UI-04 idempotency: no text node, attribute or announcement the second time."""
        self.stub_fetch([row()])
        page = self.load()
        crafted = self.api_json()
        for entry in crafted["cities"]:
            entry["age_s"] = None  # a dash, so no tick rewrites the age between the polls
            entry["late_in_s"] = 100000
        page.route(API, lambda route: self.fulfill_json(route, crafted))
        self.poll(page)  # the first application
        page.evaluate(WATCH_MAIN)
        page.evaluate(WATCH_ANNOUNCER)
        self.poll(page)  # the same payload again
        self.assertEqual(page.evaluate("window.__mutations"), 0)
        self.assertEqual(page.evaluate("window.__announced"), [])

    def test_an_answer_that_is_still_late_changes_no_state_and_says_nothing(self):
        """STA-02 concurrency: only an answer with late_in_s above 0 restores a fresh state."""
        stub = self.stub_fetch([row(age_minutes=85)])
        page = self.load()
        page.context.set_offline(True)
        self.jump(page, "05:15")
        self.assertEqual(self.label(page), "Data late")

        page.context.set_offline(False)
        self.ttl_zero()
        stub.return_value = [row(age_minutes=95)]  # already late on the server too
        page.evaluate(WATCH_ANNOUNCER)
        self.poll(page)
        self.assertEqual(self.label(page), "Data late")
        self.assertEqual(self.panel_text(page, AUSTIN, "headline"), "Use normal rating")
        self.assertEqual(page.evaluate("window.__announced"), [])
        expect(self.banners(page)).to_have_count(0)

        stub.return_value = [row(age_minutes=85)]  # late_in_s above 0: fresh again
        self.poll(page)
        self.assertEqual(self.label(page), "Weather-based rating")
        self.assertEqual(page.evaluate("window.__announced"), [AUSTIN])

    def test_two_cards_flipping_in_one_tick_are_announced_in_city_order(self):
        """FRESH-02 ordering: the tick walks the payload's fixed city order."""
        self.stub_fetch([row(city, age_minutes=85) for city in CITY_KEYS])
        page = self.load()
        page.evaluate(
            """() => {
              const austin = document.querySelector("[data-city='AUSTIN']");
              const midland = austin.cloneNode(true);
              midland.setAttribute('data-city', 'MIDLAND');
              austin.after(midland);
              const p = document.createElement('p');
              p.setAttribute('data-announce-city', 'MIDLAND');
              document.querySelector("[data-slot='announcer']").appendChild(p);
            }"""
        )
        crafted = self.api_json()
        for entry in crafted["cities"]:
            if entry["key"] in ("AUSTIN", "MIDLAND"):
                entry["late_in_s"] = 300
        served = []

        def handler(route):
            if served:
                route.abort()
            else:
                served.append(1)
                self.fulfill_json(route, crafted)

        page.route(API, handler)
        self.poll(page)  # applies the crafted payload at 120 s
        self.assertEqual(self.label(page, "AUSTIN"), "Weather-based rating")
        self.assertEqual(self.label(page, "MIDLAND"), "Weather-based rating")
        page.evaluate(WATCH_ANNOUNCER)
        self.jump(page, "05:15")
        self.assertEqual(self.label(page, "AUSTIN"), "Data late")
        self.assertEqual(self.label(page, "MIDLAND"), "Data late")
        self.assertEqual(page.evaluate("window.__announced"), ["AUSTIN", "MIDLAND"])


@tag("browser")
class LoadingFirstFetchTests(LiveTestCase):
    def test_a_loading_page_fetches_at_once(self):
        """UI-13: a page served in the Loading state asks for its values before any timer."""
        self.stub_fetch(error=UpstreamError("timeout"))
        page = self.new_page()
        page.clock.install(time=START)
        requests = []
        page.on(
            "request",
            lambda r: requests.append(r.url) if "/api/ratings/" in r.url else None,
        )
        response = page.goto(f"{self.live_server_url}{one_card_path('Austin')}")
        served = response.text()
        self.assertIn('aria-busy="true"', served)
        self.assertNotIn("dlr-initial-payload", served)
        # No fast_forward: the first request comes from the script's start-up.
        expect(page.locator("[data-city='AUSTIN'] [data-slot='label']")).to_have_text(
            "Data unavailable"
        )
        self.assertEqual(len(requests), 1)
        self.assertEqual(self.banners(page).first.get_attribute("data-banner"), "never")
        self.assertIsNone(page.locator("[data-city='AUSTIN']").get_attribute("aria-busy"))
        self.assertEqual(
            page.locator("[data-city='AUSTIN'] [data-slot='placeholder']:visible").count(), 0
        )


@tag("browser")
class LoadingFailureTests(LiveTestCase):
    """WR-04: a Loading card whose first fetch fails resolves to the server's own Data
    unavailable entry under the never-had-data banner, which claims no earlier update
    (UI-13, UI-14, D-02, D-07)."""

    UNAVAILABLE_AGE = (
        "Can't show a rating for Austin right now. "
        "This page updates automatically when the rating is back."
    )

    def open_loading(self, handler):
        """A Loading page (the first database read timed out) with the API route set before goto."""
        self.stub_fetch(error=UpstreamError("timeout"))
        page = self.new_page()
        page.clock.install(time=START)
        page.route(API, handler)
        response = page.goto(f"{self.live_server_url}{one_card_path('Austin')}")
        return page, response.text()

    def assert_unavailable(self, page, served):
        self.assertIn('id="dlr-unavailable-payload"', served)
        expect(page.locator("[data-city='AUSTIN'] [data-slot='label']")).to_have_text(
            "Data unavailable"
        )
        self.assertEqual(self.panel_text(page, AUSTIN, "headline"), "Use normal rating")
        self.assertEqual(self.panel_text(page, AUSTIN, "age"), self.UNAVAILABLE_AGE)
        self.assertIsNone(page.locator("[data-city='AUSTIN']").get_attribute("aria-busy"))
        self.assertEqual(
            page.locator("[data-city='AUSTIN'] [data-slot='placeholder']:visible").count(), 0
        )
        expect(self.banners(page)).to_have_count(1)
        self.assertEqual(self.banners(page).first.get_attribute("data-banner"), "never")
        self.assertEqual(self.banner_text(page), NEVER_BANNER)

    def test_a_loading_page_whose_first_fetch_fails_shows_data_unavailable_and_the_never_banner(
        self,
    ):
        page, served = self.open_loading(lambda route: route.abort())
        self.assert_unavailable(page, served)

    def test_an_error_status_on_the_first_fetch_does_the_same(self):
        page, served = self.open_loading(lambda route: route.fulfill(status=500, body="boom"))
        self.assert_unavailable(page, served)

    def test_a_later_good_answer_replaces_the_unavailable_state(self):
        page, served = self.open_loading(lambda route: route.abort())
        self.assert_unavailable(page, served)
        # The server's own back-off would answer never-had-data for 60 real seconds, so a
        # crafted healthy answer is served instead.
        healthy = build_payload(
            LatestRatings(
                rows_by_city={AUSTIN: row()},
                elapsed_s=0.0,
                db_ok=True,
                last_success_utc=START,
                never_had_data=False,
                timed_out=False,
            )
        )
        page.unroute_all(behavior="ignoreErrors")
        page.route(API, lambda route: self.fulfill_json(route, healthy))
        self.poll(page, "02:00")
        self.assertEqual(self.label(page), "Weather-based rating")
        expect(self.banners(page)).to_have_count(0)


# The next call of querySelectorAll('[data-city]') throws once, then the original is restored.
THROW_ONCE = """() => {
  const original = Element.prototype.querySelectorAll;
  Element.prototype.querySelectorAll = function (selector) {
    if (selector === '[data-city]') {
      Element.prototype.querySelectorAll = original;
      throw new Error('one tick fails');
    }
    return original.apply(this, arguments);
  };
}"""


@tag("browser")
class TickerRobustnessTests(LiveTestCase):
    """WR-02 / FRESH-02: one exception in one tick never stops the late-flip ticker."""

    def test_a_tick_that_throws_does_not_stop_the_late_flip(self):
        self.stub_fetch([row(age_minutes=85)])
        page = self.load()
        self.assertEqual(self.label(page), "Weather-based rating")
        page.context.set_offline(True)
        page.evaluate(THROW_ONCE)
        try:
            self.jump(page, "00:15")  # the tick that throws
        except PlaywrightError:
            pass  # the fake clock hands a timer's uncaught error to fast_forward
        self.assertEqual(self.label(page), "Weather-based rating")
        self.jump(page, "05:00")
        self.assertEqual(self.label(page), "Data late")


# A second card (MIDLAND) cloned after the AUSTIN card, with its own announcer line.
ADD_MIDLAND = """() => {
  const austin = document.querySelector("[data-city='AUSTIN']");
  const midland = austin.cloneNode(true);
  midland.setAttribute('data-city', 'MIDLAND');
  austin.after(midland);
  const p = document.createElement('p');
  p.setAttribute('data-announce-city', 'MIDLAND');
  document.querySelector("[data-slot='announcer']").appendChild(p);
}"""
# The AUSTIN card's next label lookup throws once (only applying an answer reads the label;
# the 15 s tick does not), then the prototype's querySelector is used again.
THROW_ONCE_IN_AUSTIN = """() => {
  const el = document.querySelector("[data-city='AUSTIN']");
  const original = Element.prototype.querySelector;
  el.querySelector = function (selector) {
    if (selector.indexOf('label') !== -1) {
      delete el.querySelector;
      throw new Error('one card fails');
    }
    return original.apply(this, arguments);
  };
}"""
# The AUSTIN card's next two label lookups throw (the apply and its late fallback).
THROW_TWICE_IN_AUSTIN = """() => {
  const el = document.querySelector("[data-city='AUSTIN']");
  const original = Element.prototype.querySelector;
  let left = 2;
  el.querySelector = function (selector) {
    if (selector.indexOf('label') !== -1 && left > 0) {
      left -= 1;
      if (left === 0) { delete el.querySelector; }
      throw new Error('this card fails twice');
    }
    return original.apply(this, arguments);
  };
}"""
# The next lookup of the server banner template throws once.
THROW_ONCE_ON_SERVER_BANNER = """() => {
  const original = document.getElementById;
  document.getElementById = function (id) {
    if (id === 'dlr-banner-server') {
      document.getElementById = original;
      throw new Error('the failure handler fails');
    }
    return original.apply(this, arguments);
  };
}"""


@tag("browser")
class ApplyRobustnessTests(LiveTestCase):
    """WR-05 / UI-13 / FRESH-02: one card that throws while an answer is applied never leaves
    another card's old text under fresh ages, and a failure handler that throws never ends
    refreshing."""

    def test_one_card_that_throws_while_applying_does_not_stop_the_others(self):
        self.stub_fetch([row(city) for city in CITY_KEYS])
        page = self.load()
        page.evaluate(ADD_MIDLAND)
        crafted = self.api_json()
        page.route(API, lambda route: self.fulfill_json(route, crafted))
        page.evaluate(
            """() => { document.querySelector(
                 "[data-city='MIDLAND'] [data-slot='label']").textContent = 'stale'; }"""
        )
        page.evaluate(THROW_ONCE_IN_AUSTIN)
        self.poll(page)
        self.assertEqual(self.label(page, "MIDLAND"), "Weather-based rating")
        expect(self.banners(page)).to_have_count(0)
        # The card that failed shows no current-looking text it could not refresh.
        self.assertEqual(self.label(page), "Data late")

    def test_a_card_that_fails_twice_while_applying_still_turns_late(self):
        """WR-06: a card whose apply and late fallback both throw is never left looking
        current; it turns late on the next tick."""
        self.stub_fetch([row()])
        page = self.load()
        self.assertEqual(self.label(page), "Weather-based rating")
        crafted = self.api_json()
        page.route(API, lambda route: self.fulfill_json(route, crafted))
        page.evaluate(THROW_TWICE_IN_AUSTIN)
        self.poll(page)
        self.jump(page, "00:15")  # the next tick
        self.assertEqual(self.label(page), "Data late")

    def test_a_failure_handler_that_throws_does_not_end_refreshing(self):
        self.stub_fetch([row()])
        page = self.load()
        page.route(API, lambda route: route.abort())
        page.evaluate(THROW_ONCE_ON_SERVER_BANNER)
        self.jump(page, "02:00")  # the refresh fails and its handler throws
        after_first = self.api_count(page)
        self.assertEqual(after_first, 1)
        self.jump(page, "02:00")
        self.jump(page, "02:00")
        self.assertGreater(self.api_count(page), after_first)


@tag("browser")
class UI18RefreshTimeTests(LiveTestCase):
    """UI-18 refresh half, DASHBOARD-REQUIREMENTS.md ch. 6.8: a refresh shows its values or an
    explicit state within 10 seconds."""

    def test_ui_18_a_refresh_with_no_answer_shows_the_server_banner_by_10_s(self):
        self.stub_fetch([row()])
        page = self.load()
        label, headline = self.label(page), self.panel_text(page, AUSTIN, "headline")
        initial = self.generated_display(page)
        held = []
        page.route(API, lambda route: held.append(route))  # never answered
        self.jump(page, "02:00")  # the scheduled refresh starts and gets no answer
        self.assertEqual(self.api_count(page), 1)
        self.jump(page, "00:09")
        self.assertEqual(self.banners(page).count(), 0)
        self.assertEqual(self.label(page), label)
        self.assertEqual(self.panel_text(page, AUSTIN, "headline"), headline)
        self.assertEqual(self.generated_display(page), initial)
        self.jump(page, "00:01")
        # No auto-waiting expect here: the banner must be there 250 ms after the 10 s mark.
        self.assertEqual(self.banners(page).count(), 1)
        self.assertEqual(self.banners(page).first.get_attribute("data-banner"), "server")
        self.assertEqual(self.banner_text(page), SERVER_BANNER.format(time=initial))
        page.unroute_all(behavior="ignoreErrors")

    def test_ui_18_a_loading_page_whose_first_fetch_gets_no_answer_shows_data_unavailable_by_10_s(
        self,
    ):
        self.stub_fetch(error=UpstreamError("timeout"))
        page = self.new_page()
        page.clock.install(time=START)
        held = []
        page.route(API, lambda route: held.append(route))  # never answered
        page.goto(f"{self.live_server_url}{one_card_path('Austin')}")
        self.assertEqual(self.label(page), "Loading")
        self.jump(page, "00:09")
        self.assertEqual(self.label(page), "Loading")
        self.assertEqual(self.banners(page).count(), 0)
        self.jump(page, "00:01")
        # No auto-waiting expect here: the state must be there 250 ms after the 10 s mark.
        self.assertEqual(self.label(page), "Data unavailable")
        self.assertEqual(self.banners(page).count(), 1)
        self.assertEqual(self.banners(page).first.get_attribute("data-banner"), "never")
        self.assertEqual(self.banner_text(page), NEVER_BANNER)
        page.unroute_all(behavior="ignoreErrors")


@tag("browser")
class PayloadCheckTests(LiveTestCase):
    """WR-02: the initial payload and every answer pass one check."""

    def crafted_answer(self, cities=None):
        """A schema 1 answer with a reachable database, for a stubbed healthy page."""
        answer = self.api_json()
        if cities is not None:
            answer["cities"] = cities
        return answer

    def break_the_initial_payload(self):
        """The served page's embedded payload loses late_in_s from every city entry."""
        real = build_payload

        def wrapper(*args, **kwargs):
            built = real(*args, **kwargs)
            for entry in built["cities"]:
                del entry["late_in_s"]
            return built

        patcher = mock.patch("homepage.views.build_payload", side_effect=wrapper)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_an_answer_without_the_page_city_is_a_failed_refresh(self):
        self.stub_fetch([row(age_minutes=85)])
        page = self.load()
        label = self.label(page)
        initial = self.generated_display(page)
        page.route(API, lambda route: self.fulfill_json(route, self.crafted_answer(cities=[])))
        self.jump(page, "02:00")
        expect(self.banners(page)).to_have_count(1)
        self.assertEqual(self.banners(page).first.get_attribute("data-banner"), "server")
        self.assertEqual(self.banner_text(page), SERVER_BANNER.format(time=initial))
        self.assertEqual(self.label(page), label)

        # The old payload kept ageing: with the network cut it still turns late on time.
        page.unroute_all(behavior="ignoreErrors")
        page.context.set_offline(True)
        self.jump(page, "03:15")
        self.assertEqual(self.label(page), "Data late")

    def test_an_answer_with_a_non_numeric_late_in_s_is_a_failed_refresh(self):
        self.stub_fetch([row()])
        page = self.load()
        label = self.label(page)
        initial = self.generated_display(page)
        crafted = self.api_json()
        for entry in crafted["cities"]:
            if entry["key"] == AUSTIN:
                entry["late_in_s"] = "soon"
        page.route(API, lambda route: self.fulfill_json(route, crafted))
        self.jump(page, "02:00")
        expect(self.banners(page)).to_have_count(1)
        self.assertEqual(self.banners(page).first.get_attribute("data-banner"), "server")
        self.assertEqual(self.banner_text(page), SERVER_BANNER.format(time=initial))
        self.assertEqual(self.label(page), label)
        self.assertEqual(self.panel_text(page, AUSTIN, "headline"), "+18% above normal")

    def test_an_initial_payload_that_fails_the_check_is_replaced_at_once(self):
        self.stub_fetch([row()])
        self.break_the_initial_payload()
        page = self.load()  # no fast_forward: the request comes from the script's start-up
        page.wait_for_timeout(400)
        self.assertEqual(self.api_count(page), 1)
        self.assertEqual(self.label(page), "Weather-based rating")
        self.assertEqual(self.panel_text(page, AUSTIN, "age"), "Updated 12 min ago")
        self.assertEqual(self.banners(page).count(), 0)

    def test_an_initial_payload_that_fails_the_check_and_a_failed_first_fetch_show_data_unavailable(
        self,
    ):
        self.stub_fetch([row()])
        self.break_the_initial_payload()
        page = self.new_page()
        page.clock.install(time=START)
        page.route(API, lambda route: route.abort())
        page.goto(f"{self.live_server_url}{one_card_path('Austin')}")
        expect(page.locator("[data-city='AUSTIN'] [data-slot='label']")).to_have_text(
            "Data unavailable"
        )
        expect(self.banners(page)).to_have_count(1)
        self.assertEqual(self.banners(page).first.get_attribute("data-banner"), "never")
        self.assertEqual(self.banner_text(page), NEVER_BANNER)


# Headless Chromium never hides a page by itself, so the tests redefine the two properties the
# script reads and dispatch the event (RESEARCH Browser Test Findings, code example 6).
HIDE = """() => {
  Object.defineProperty(document, 'visibilityState', {get: () => 'hidden', configurable: true});
  Object.defineProperty(document, 'hidden', {get: () => true, configurable: true});
  document.dispatchEvent(new Event('visibilitychange'));
}"""
SHOW = """() => {
  Object.defineProperty(document, 'visibilityState', {get: () => 'visible', configurable: true});
  Object.defineProperty(document, 'hidden', {get: () => false, configurable: true});
  document.dispatchEvent(new Event('visibilitychange'));
}"""
RESTORE = "() => window.dispatchEvent(new PageTransitionEvent('pageshow', {persisted: true}))"
VECTORS = Path(__file__).resolve().parent / "age_phrase_vectors.json"


@tag("browser")
class VisibilityTests(LiveTestCase):
    def test_a_hidden_tab_makes_no_request_and_no_tick(self):
        """D-03: nothing runs while the tab is hidden."""
        self.stub_fetch([row(age_minutes=12)])
        page = self.load()
        page.evaluate(HIDE)
        self.jump(page, "06:00")
        self.assertEqual(self.api_count(page), 0)
        self.assertEqual(self.panel_text(page, AUSTIN, "age"), "Updated 12 min ago")

    def test_becoming_visible_fetches_at_once_and_recomputes_ages(self):
        self.stub_fetch([row(age_minutes=12)])
        page = self.load()
        held = []
        page.route(API, lambda route: held.append(route))  # keep the answer back
        page.evaluate(HIDE)
        self.jump(page, "06:00")
        self.assertEqual(self.api_count(page), 0)
        page.evaluate(SHOW)
        page.wait_for_timeout(250)
        self.assertEqual(self.api_count(page), 1)  # before any further fast_forward
        self.assertEqual(self.panel_text(page, AUSTIN, "age"), "Updated 18 min ago")
        page.unroute_all(behavior="ignoreErrors")

    def test_a_page_restored_from_the_back_forward_cache_fetches_at_once(self):
        self.stub_fetch([row()])
        page = self.load()
        page.evaluate(RESTORE)
        page.wait_for_timeout(250)
        self.assertEqual(self.api_count(page), 1)

    def test_an_ordinary_pageshow_fetches_nothing(self):
        self.stub_fetch([row()])
        page = self.load()
        page.evaluate("() => window.dispatchEvent(new PageTransitionEvent('pageshow'))")
        page.wait_for_timeout(250)
        self.assertEqual(self.api_count(page), 0)

    def test_becoming_visible_during_a_request_starts_no_second_request(self):
        """UI-04 concurrency: only one request is ever in flight."""
        self.stub_fetch([row()])
        page = self.load()
        held = []
        page.route(API, lambda route: held.append(route))
        self.jump(page, "02:00")
        self.assertEqual(self.api_count(page), 1)
        page.evaluate(HIDE)
        page.evaluate(SHOW)
        page.wait_for_timeout(250)
        self.assertEqual(self.api_count(page), 1)
        page.evaluate(RESTORE)
        page.wait_for_timeout(250)
        self.assertEqual(self.api_count(page), 1)
        page.unroute_all(behavior="ignoreErrors")


@tag("browser")
class PhraseParityTests(LiveTestCase):
    def test_the_script_speaks_the_same_age_phrases_as_django(self):
        """The browser and Django show the same text for every shared vector."""
        self.stub_fetch([row()])
        page = self.new_page()
        page.goto(f"{self.live_server_url}{one_card_path('Austin')}")
        vectors = json.loads(VECTORS.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(vectors), 12)
        for vector in vectors:
            with self.subTest(minutes=vector["minutes"]):
                short = page.evaluate("m => window.DLRLive.agePhrase(m)", vector["minutes"])
                words = page.evaluate("m => window.DLRLive.ageWords(m)", vector["minutes"])
                self.assertEqual(short, vector["short"])
                self.assertEqual(words, vector["words"])


@tag("browser")
class SleepChoiceTests(LiveTestCase):
    """The owner's choice at plan 01-03 (option-conservative): after the page is seen again, a
    failed refresh marks every card Data late until a refresh succeeds."""

    def test_a_failed_refresh_on_return_marks_every_card_late_until_one_succeeds(self):
        self.stub_fetch([row(age_minutes=12)])  # well under 90 minutes old
        page = self.load()
        self.assertEqual(self.label(page), "Weather-based rating")
        page.evaluate(HIDE)
        page.context.set_offline(True)
        page.evaluate(SHOW)
        page.wait_for_timeout(300)

        self.assertEqual(self.label(page), "Data late")
        self.assertEqual(self.panel_text(page, AUSTIN, "headline"), "Use normal rating")
        self.assertEqual(self.panel_text(page, AUSTIN, "amps"), "1,825 A per wire")
        self.assertEqual(self.panel_text(page, AUSTIN, "age"), "Last updated 12 min ago")
        self.assertEqual(
            page.locator("[data-announce-city='AUSTIN']").text_content(),
            "Austin, data late, use normal rating, last updated 12 minutes ago",
        )
        self.assertEqual(self.banners(page).first.get_attribute("data-banner"), "server")

        # A scheduled refresh that fails leaves it late; the cards do not look current again.
        self.jump(page, "02:00")
        self.assertEqual(self.label(page), "Data late")

        # The next successful answer restores the weather-based state and clears the banner.
        page.context.set_offline(False)
        self.poll(page, "02:00")
        self.assertEqual(self.label(page), "Weather-based rating")
        self.assertEqual(self.banners(page).count(), 0)

    def test_a_successful_refresh_on_return_marks_nothing_late(self):
        self.stub_fetch([row(age_minutes=12)])
        page = self.load()
        page.evaluate(HIDE)
        page.evaluate(SHOW)
        page.wait_for_timeout(300)
        self.assertEqual(self.api_count(page), 1)
        self.assertEqual(self.label(page), "Weather-based rating")
        self.assertEqual(self.banners(page).count(), 0)

    def test_a_failed_scheduled_refresh_alone_does_not_mark_a_young_card_late(self):
        """The conservative rule applies only to a refresh started by being seen again."""
        self.stub_fetch([row(age_minutes=12)])
        page = self.load()
        page.context.set_offline(True)
        self.jump(page, "02:00")
        self.assertEqual(self.banners(page).first.get_attribute("data-banner"), "server")
        self.assertEqual(self.label(page), "Weather-based rating")


def box(page, selector):
    return page.locator(selector).first.bounding_box()


@tag("browser")
class LayoutBackstopTests(LiveTestCase):
    """UI-SPEC backstops E1, E6 and E7, measured instead of judged by eye. Set
    DLR_SCREENSHOT_DIR to also save a screenshot of each case."""

    PANEL = "[data-city='AUSTIN']"

    def shot(self, page, name):
        folder = os.environ.get("DLR_SCREENSHOT_DIR")
        if folder:
            Path(folder).mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(Path(folder) / f"{name}.png"), full_page=True)

    def test_e1_the_database_banner_moves_nothing_at_1024_and_wider(self):
        for width in (1366, 1024):
            with self.subTest(width=width):
                cache.clear()
                self.stub_fetch([row()])
                page = self.load(width=width, height=768)
                before = (box(page, self.PANEL), box(page, "[data-slot='banner']"))
                self.ttl_zero()
                self.fetch.side_effect = UpstreamError("connection")
                self.poll(page)
                expect(self.banners(page)).to_have_count(1)
                self.assertEqual(self.banners(page).first.get_attribute("data-banner"), "database")
                after = (box(page, self.PANEL), box(page, "[data-slot='banner']"))
                self.assertEqual(before, after)
                banner = self.banners(page).first.bounding_box()
                self.assertLessEqual(banner["height"], after[1]["height"])
                self.shot(page, f"e1-database-banner-{width}")

    def test_e6_the_forecast_table_scrolls_inside_its_wrapper_at_390(self):
        rows = [
            day_ahead_row("AUSTIN", f"2026-11-27T2{h}:00:00+00:00", lead_minutes=60 * (h + 1))
            for h in range(4)
        ]
        self.stub_fetch(rows)
        page = self.new_page(width=390, height=844)
        page.goto(f"{self.live_server_url}/forecast/?category=Austin")
        expect(page.locator(".data-table tbody tr")).to_have_count(4)
        widths = page.evaluate(
            """() => ({
              page: document.documentElement.scrollWidth,
              viewport: document.documentElement.clientWidth,
              wrap: document.querySelector('.table-wrap').clientWidth,
              overflow: getComputedStyle(document.querySelector('.table-wrap')).overflowX,
            })"""
        )
        self.assertLessEqual(widths["page"], widths["viewport"])  # no sideways page scroll
        self.assertLessEqual(widths["wrap"], widths["viewport"])
        self.assertEqual(widths["overflow"], "auto")
        self.shot(page, "e6-forecast-390x844")

    def reason_layout(self, gates):
        cache.clear()
        self.stub_fetch([row(status="fallback", fallback_gates=gates, rating_amps=1825)])
        page = self.load()
        reasons = page.locator(f"{self.PANEL} [data-slot='reason']:visible")
        return page, reasons.count(), box(page, self.PANEL), box(page, f"{self.PANEL} [data-slot='label']")

    def test_e7_a_third_reason_line_extends_the_panel_downward_only(self):
        _, one, panel_1, label_1 = self.reason_layout(["G4"])
        page, three, panel_3, label_3 = self.reason_layout(["G1", "G4", "G9"])
        self.assertEqual(one, 1)
        self.assertEqual(three, 3)
        for key in ("x", "y", "width"):
            self.assertEqual(panel_1[key], panel_3[key], key)
        self.assertEqual(label_1, label_3)
        self.assertGreater(panel_3["height"], panel_1["height"])
        self.shot(page, "e7-three-reasons-1366")
