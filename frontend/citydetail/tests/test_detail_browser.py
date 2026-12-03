"""Browser tests for detail.js against a live Django server in headless Chromium (plan 01-02).

Run with ``manage.py test citydetail.tests.test_detail_browser --tag browser``. Without Chromium
the base class skips the whole module with its install message (a skip is not a failure).

The detail app is not yet in the project's ``INSTALLED_APPS`` or URLconf (plan 03 wires both), so
the class mounts the app through the test URLconf, exactly as the server-render tests do. Both
database reads are stubbed; the test thread changes ``get_city_newest``'s answer between polls.
The fake clock is installed before every ``goto``; ``fast_forward`` jumps it and fires each due
timer, so the tests jump, wait for the answer and assert the page.
"""

import json
from datetime import datetime, timezone
from unittest import mock

from django.test import override_settings, tag
from playwright.sync_api import expect

from citydetail.tests.fixtures import ROW_POPULATED, _fake_newest, city_rating_row
from citydetail.tests.test_view import _APPS
from dlrcore.tests.browser import PlaywrightTestCase
from dlrcore.tests.fixtures import row as card_row

START = datetime(2026, 11, 26, 20, 0, tzinfo=timezone.utc)
PAGE = "/city/austin/"
DATA = "**/city/austin/data/"

# Both the 2:00 PM and 3:00 PM hours, Central; the page labels the details by the row's own hour.
HOUR_1 = "2026-11-27T20:00:00+00:00"
HOUR_2 = "2026-11-27T21:00:00+00:00"

# The four sections the script rewrites (the note slot is separate).
SECTIONS = "[data-detail-section='drivers'], [data-detail-section='forecast'], " \
           "[data-detail-section='about'], [data-detail-section='technical']"

# Counts every text, child and attribute change inside the four rewritten sections.
WATCH_SECTIONS = """(selector) => {
  window.__mutations = 0;
  const observer = new MutationObserver((records) => { window.__mutations += records.length; });
  for (const node of document.querySelectorAll(selector)) {
    observer.observe(node, {subtree: true, childList: true, characterData: true, attributes: true});
  }
}"""

# A tab hidden or shown again: visibilityState is read-only, so the getter is replaced.
SET_VISIBILITY = """(state) => {
  Object.defineProperty(document, 'visibilityState', {configurable: true, get: () => state});
  document.dispatchEvent(new Event('visibilitychange'));
}"""


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
@tag("browser")
class DetailBrowserTestCase(PlaywrightTestCase):
    """A detail page under the fake clock with both reads stubbed and a counted data endpoint."""

    def setUp(self):
        super().setUp()
        self.stub_fetch([card_row()])
        patcher = mock.patch("dlrcore.datalayer.get_city_newest", create=True)
        self.newest = patcher.start()
        self.addCleanup(patcher.stop)
        self.serve(ROW_POPULATED)
        self._data_requests = {}
        self.dialogs = []

    def serve(self, row, **envelope):
        """Make the next detail read answer with ``row`` (and optional envelope flags)."""
        self.newest.return_value = _fake_newest(row=row, **envelope)

    def load(self, **viewport):
        """Open the detail page under the fake clock and count calls to its data endpoint."""
        page = self.new_page(**viewport)
        page.clock.install(time=START)
        self._data_requests[page] = []
        page.on(
            "request",
            lambda request: self._data_requests[page].append(request.url)
            if "/city/austin/data/" in request.url
            else None,
        )
        page.on("dialog", lambda dialog: self.dialogs.append(dialog.message))
        page.goto(f"{self.live_server_url}{PAGE}")
        return page

    def data_count(self, page):
        return len(self._data_requests[page])

    def poll(self, page, step="02:00"):
        """Jump the clock, wait for the data answer to arrive and for the page to apply it."""
        with page.expect_response(DATA):
            page.clock.fast_forward(step)
        page.wait_for_timeout(250)

    def driver_values(self, page):
        return [
            (node.text_content() or "").strip()
            for node in page.locator("[data-detail-slot='driver-value']").all()
        ]

    def time_line(self, page):
        return (page.locator("[data-detail-slot='drivers-time']").text_content() or "").strip()

    def technical_value(self, page, column):
        selector = f"[data-detail-column='{column}'] [data-detail-slot='technical-value']"
        return (page.locator(selector).text_content() or "").strip()


class PollInPlaceTests(DetailBrowserTestCase):
    def test_a_changed_valid_time_rewrites_the_sections_in_place(self):
        """D-05: a new hour's numbers and the Details-for line change; nothing else is replaced."""
        page = self.load()
        self.assertEqual(self.driver_values(page), ["86 °F", "11 mph", "612 W/m²"])
        self.assertEqual(self.time_line(page), "Details for 2:00 PM CST")
        page.evaluate("window.__marker = 1")
        self.serve(
            city_rating_row(
                valid_time=HOUR_2, air_temp_c=35, wind_perp_ms=2, solar_radiation_wm2=300
            )
        )
        self.poll(page)
        self.assertEqual(self.driver_values(page), ["95 °F", "4 mph", "300 W/m²"])
        self.assertEqual(self.time_line(page), "Details for 3:00 PM CST")
        for name in ("forecast-time", "about-time", "technical-time"):
            with self.subTest(slot=name):
                text = page.locator(f"[data-detail-slot='{name}']").text_content()
                self.assertEqual(text.strip(), "Details for 3:00 PM CST")
        self.assertEqual(page.evaluate("window.__marker"), 1)  # no reload happened

    def test_forecast_and_about_follow_the_new_hour(self):
        page = self.load()
        self.serve(
            city_rating_row(
                valid_time=HOUR_2,
                forecast_amps=2000,
                forecast_ci_lower_amps=1900,
                forecast_ci_upper_amps=2100,
                rating_basis="A new basis <b>not markup</b>",
            )
        )
        self.poll(page)
        line = page.locator("[data-detail-slot='forecast-line']").text_content()
        self.assertIn("likely between 1,900", line.replace("1900", "1,900"))
        self.assertEqual(
            page.locator("[data-detail-slot='rating-basis']").text_content(),
            "A new basis <b>not markup</b>",
        )
        # The text is shown as text: no element was made from it.
        self.assertEqual(page.locator("[data-detail-slot='rating-basis'] b").count(), 0)

    def test_an_unchanged_valid_time_changes_no_section_text(self):
        """D-05: the same hour on the next poll rewrites nothing."""
        page = self.load()
        before = self.driver_values(page)
        page.evaluate(WATCH_SECTIONS, SECTIONS)
        # The reading differs but the hour does not: the script must leave the page alone.
        self.serve(city_rating_row(valid_time=HOUR_1, air_temp_c=40))
        self.poll(page)
        self.assertEqual(self.data_count(page), 1)
        self.assertEqual(self.driver_values(page), before)
        self.assertEqual(page.evaluate("window.__mutations"), 0)

    def test_two_polls_in_a_row_still_reach_the_endpoint_every_two_minutes(self):
        page = self.load()
        self.poll(page)
        self.poll(page)
        self.assertEqual(self.data_count(page), 2)

    def test_the_poll_is_not_faster_than_the_refresh_interval(self):
        page = self.load()
        page.clock.fast_forward("00:59")
        page.wait_for_timeout(250)
        self.assertEqual(self.data_count(page), 0)


class TechnicalDetailsStateTests(DetailBrowserTestCase):
    def test_an_opened_technical_details_stays_open_through_a_rewrite(self):
        """D-06: the element is the same element and still open after an in-place update."""
        page = self.load()
        details = page.locator("details.technical")
        self.assertFalse(details.evaluate("node => node.open"))
        page.click("details.technical summary")
        self.assertTrue(details.evaluate("node => node.open"))
        page.evaluate("window.__details = document.querySelector('details.technical')")
        self.serve(city_rating_row(valid_time=HOUR_2, station_id="KGTU"))
        self.poll(page)
        self.assertEqual(self.technical_value(page, "station_id"), "KGTU")
        self.assertTrue(
            page.evaluate("document.querySelector('details.technical') === window.__details")
        )
        self.assertTrue(page.evaluate("document.querySelector('details.technical').open"))

    def test_a_closed_technical_details_stays_closed_through_a_rewrite(self):
        page = self.load()
        self.serve(city_rating_row(valid_time=HOUR_2, station_id="KGTU"))
        self.poll(page)
        self.assertEqual(self.technical_value(page, "station_id"), "KGTU")
        self.assertFalse(page.evaluate("document.querySelector('details.technical').open"))

    def test_a_full_reload_returns_technical_details_to_collapsed(self):
        """D-06 / DET-06: the browser stores nothing, so a reload starts collapsed."""
        page = self.load()
        page.click("details.technical summary")
        self.assertTrue(page.evaluate("document.querySelector('details.technical').open"))
        page.reload()
        self.assertFalse(page.evaluate("document.querySelector('details.technical').open"))
        self.assertEqual(page.evaluate("window.localStorage.length"), 0)
        self.assertEqual(page.evaluate("window.sessionStorage.length"), 0)


class NothingBlinksTests(DetailBrowserTestCase):
    def test_an_update_moves_no_scroll_no_focus_and_runs_no_animation(self):
        """UI-04 / UI-11: scroll, focus and horizontal fit are untouched; nothing animates."""
        page = self.load(width=390, height=500)
        page.click("details.technical summary")  # open, so the page is tall enough to scroll
        page.focus("details.technical summary")
        page.evaluate("window.scrollTo(0, 200)")
        before = page.evaluate(
            "({y: window.scrollY, tag: document.activeElement.tagName,"
            " inDetails: !!document.activeElement.closest('details.technical')})"
        )
        self.assertGreater(before["y"], 0)
        self.assertTrue(before["inDetails"])
        self.serve(city_rating_row(valid_time=HOUR_2, air_temp_c=35))
        self.poll(page)
        self.assertEqual(self.driver_values(page)[0], "95 °F")
        after = page.evaluate(
            "({y: window.scrollY, tag: document.activeElement.tagName,"
            " inDetails: !!document.activeElement.closest('details.technical')})"
        )
        self.assertEqual(before, after)
        self.assertEqual(
            page.evaluate(
                "document.documentElement.scrollWidth <= document.documentElement.clientWidth"
            ),
            True,
        )
        self.assertEqual(page.evaluate("document.getAnimations().length"), 0)
        self.assertEqual(self.dialogs, [])

    def test_the_card_and_the_page_keep_their_boxes_through_an_update(self):
        page = self.load()
        panel = page.locator("[data-city='AUSTIN']")
        top = panel.bounding_box()
        self.serve(city_rating_row(valid_time=HOUR_2, air_temp_c=35))
        self.poll(page)
        self.assertEqual(panel.bounding_box(), top)


class LifecycleTests(DetailBrowserTestCase):
    def test_no_request_is_made_while_the_tab_is_hidden(self):
        page = self.load()
        page.evaluate(SET_VISIBILITY, "hidden")
        page.clock.fast_forward("10:00")
        page.wait_for_timeout(250)
        self.assertEqual(self.data_count(page), 0)

    def test_becoming_visible_fetches_at_once_and_resumes_polling(self):
        page = self.load()
        page.evaluate(SET_VISIBILITY, "hidden")
        page.clock.fast_forward("10:00")
        self.serve(city_rating_row(valid_time=HOUR_2, air_temp_c=35))
        with page.expect_response(DATA):
            page.evaluate(SET_VISIBILITY, "visible")
        page.wait_for_timeout(250)
        self.assertEqual(self.data_count(page), 1)
        self.assertEqual(self.driver_values(page)[0], "95 °F")
        # Polling resumed on the normal interval after the immediate request.
        self.poll(page)
        self.assertEqual(self.data_count(page), 2)

    def test_a_page_restored_from_the_back_forward_cache_fetches_at_once(self):
        page = self.load()
        with page.expect_response(DATA):
            page.evaluate("window.dispatchEvent(new PageTransitionEvent('pageshow', {persisted: true}))")
        self.assertEqual(self.data_count(page), 1)

    def test_an_ordinary_pageshow_does_not_fetch(self):
        page = self.load()
        page.evaluate("window.dispatchEvent(new PageTransitionEvent('pageshow', {persisted: false}))")
        page.wait_for_timeout(250)
        self.assertEqual(self.data_count(page), 0)

    def test_a_failed_poll_keeps_every_value_and_polling_goes_on(self):
        page = self.load()
        before = self.driver_values(page)
        page.route(DATA, lambda route: route.fulfill(status=500, body="no"))
        self.poll(page)
        self.assertEqual(self.driver_values(page), before)
        page.unroute(DATA)
        self.serve(city_rating_row(valid_time=HOUR_2, air_temp_c=35))
        self.poll(page)
        self.assertEqual(self.driver_values(page)[0], "95 °F")

    def test_a_malformed_answer_keeps_every_value(self):
        page = self.load()
        before = self.driver_values(page)
        page.route(
            DATA,
            lambda route: route.fulfill(
                status=200, content_type="application/json", body=json.dumps({"schema": 2})
            ),
        )
        self.poll(page)
        self.assertEqual(self.driver_values(page), before)


# The Phase 1 sections the refresh script fills in. The history section (plan 02-01) is server
# markup the script does not drive until plans 02-06 and 02-07, so these counts leave it out.
PHASE1_UNAVAILABLE = (
    "[data-detail-section]:not([data-detail-section='history']) .section-unavailable"
)


class StateChangeTests(DetailBrowserTestCase):
    def test_the_refresh_note_appears_and_the_values_stay(self):
        """D-03: a detail-only failure keeps the values and shows the server's note."""
        page = self.load()
        note = page.locator("[data-detail-slot='note']")
        expect(note).to_be_hidden()
        self.serve(ROW_POPULATED, db_ok=False)
        self.poll(page)
        expect(note).to_be_visible()
        self.assertIn("Can't refresh these details right now", note.text_content())
        self.assertEqual(self.driver_values(page), ["86 °F", "11 mph", "612 W/m²"])
        self.assertEqual(self.time_line(page), "Details as of 2:00 PM CST")
        # It clears again when the read comes back.
        self.serve(ROW_POPULATED)
        self.poll(page)
        expect(note).to_be_hidden()
        self.assertEqual(self.time_line(page), "Details for 2:00 PM CST")

    def test_a_page_served_unavailable_fills_in_when_the_details_return(self):
        """D-03: never-succeeded, then a good read: the sections appear and Technical details
        is created collapsed."""
        self.serve(None, db_ok=False, never_had_data=True)
        page = self.load()
        self.assertEqual(page.locator("details.technical").count(), 0)
        self.assertEqual(page.locator(PHASE1_UNAVAILABLE).count(), 4)
        self.serve(ROW_POPULATED)
        self.poll(page)
        self.assertEqual(page.locator(PHASE1_UNAVAILABLE).count(), 0)
        self.assertEqual(self.driver_values(page), ["86 °F", "11 mph", "612 W/m²"])
        self.assertEqual(page.locator("details.technical").count(), 1)
        self.assertFalse(page.evaluate("document.querySelector('details.technical').open"))
        self.assertEqual(
            page.locator("details.technical summary").text_content().strip(), "Technical details"
        )
        self.assertEqual(self.technical_value(page, "station_id"), "KAUS")

    def test_details_that_go_unavailable_show_the_notice_in_every_section(self):
        page = self.load()
        self.serve(None, db_ok=False, never_had_data=True)
        self.poll(page)
        notices = page.locator(PHASE1_UNAVAILABLE)
        self.assertEqual(notices.count(), 4)
        for text in notices.all_text_contents():
            self.assertEqual(
                text.strip(),
                "Details unavailable right now. This page updates automatically when they're back.",
            )
        self.assertEqual(page.locator("details.technical").count(), 0)

    def test_a_missing_value_shows_the_dash_with_words_for_a_screen_reader(self):
        page = self.load()
        self.serve(city_rating_row(valid_time=HOUR_2, station_id=None, rating_basis=None))
        self.poll(page)
        cell = page.locator("[data-detail-column='station_id'] [data-detail-slot='technical-value']")
        self.assertEqual(cell.locator(".missing").count(), 1)
        self.assertEqual(cell.locator(".sr-only").text_content(), "No data")
        about = page.locator("[data-detail-slot='rating-basis'] .missing")
        self.assertEqual(about.count(), 1)
