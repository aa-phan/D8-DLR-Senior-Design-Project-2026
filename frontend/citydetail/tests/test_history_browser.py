"""Browser tests for the history and outlook refresh and interaction (plan 02-07).

Run with ``manage.py test citydetail.tests.test_history_browser --tag browser``. Without Chromium
the base class skips the whole module with its install message (a skip is not a failure).

The page runs under the same fake clock as the Phase 1 refresh tests: the tests jump the clock,
wait for the data answer and assert the page. Every database read is stubbed, and the test thread
changes the stubbed answers between polls, so the live server thread (which shares the patched
module) sees each new answer.
"""

import os
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

from django.test import override_settings, tag

from citydetail.tests import test_detail_browser as detail_browser
from citydetail.tests.fixtures import (
    NEWEST_HOUR,
    ROW_LATE,
    ROW_POPULATED,
    _fake_day_ahead,
    _fake_history,
    _fake_newest,
    _fake_status,
    history_rows,
    status_row,
    upcoming_row,
)
from citydetail.tests.test_view import _APPS
from dlrcore.supabase import UpstreamError
from dlrcore.tests.fixtures import ROW_LATE_91

UPCOMING_TIMES = (
    "2026-12-03T00:00:00+00:00",
    "2026-12-03T06:00:00+00:00",
    "2026-12-03T12:00:00+00:00",
    "2026-12-03T18:00:00+00:00",
)


def hour_after(iso, hours=1):
    return (datetime.fromisoformat(iso) + timedelta(hours=hours)).isoformat()


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
@tag("browser")
class HistoryBrowserTestCase(detail_browser.DetailBrowserTestCase):
    """The detail page with every read stubbed: card, newest, history, upcoming and status."""

    def setUp(self):
        super().setUp()
        for name, attribute in (
            ("get_city_history", "history"),
            ("get_day_ahead_upcoming", "upcoming"),
            ("get_day_ahead_status", "status"),
        ):
            patcher = mock.patch(f"dlrcore.datalayer.{name}", create=True)
            setattr(self, attribute, patcher.start())
            self.addCleanup(patcher.stop)
        self.serve_history(history_rows(24))
        self.serve_outlook()

    def serve_history(self, rows, **envelope):
        self.history.return_value = _fake_history(rows=rows, **envelope)

    def serve_outlook(self, times=UPCOMING_TIMES, **status):
        rows = tuple(upcoming_row(time) for time in times)
        self.upcoming.return_value = _fake_day_ahead({"AUSTIN": rows})
        self.status.return_value = _fake_status({"AUSTIN": status_row(**status)})

    def point(self, page, window="24h", time=None):
        selector = f"svg.history-chart[data-history-window='{window}'] [data-point]"
        if time is not None:
            selector += f"[data-time='{time}']"
        return page.locator(selector)


class ChartSwapTracerTests(HistoryBrowserTestCase):
    def test_a_changed_history_swaps_the_chart_in_place_and_keeps_the_table_open(self):
        """D-26, D-18: the new hour appears; the opened disclosure is the same node, still open."""
        page = self.load()
        newest = hour_after(NEWEST_HOUR)
        self.assertEqual(self.point(page, time=newest).count(), 0)
        page.click("details.chart-table summary")
        self.assertTrue(page.evaluate("document.querySelector('details.chart-table').open"))
        page.evaluate(
            "window.__details = document.querySelector('details.chart-table'); window.__marker = 1"
        )
        self.serve_history(history_rows(25, newest=newest))
        self.poll(page)
        self.assertEqual(self.point(page, time=newest).count(), 1)
        self.assertTrue(
            page.evaluate("document.querySelector('details.chart-table') === window.__details")
        )
        self.assertTrue(page.evaluate("document.querySelector('details.chart-table').open"))
        self.assertEqual(page.evaluate("window.__marker"), 1)  # no reload happened
        self.assertEqual(
            page.locator(f"[data-history-row][data-time='{newest}']").count(), 2
        )  # one row per window's table; the new hour is in both


# --- helpers shared by the interaction tests -------------------------------------------------

SHOWN = "(n) => getComputedStyle(n).display !== 'none'"
ACTIVE_TIME = "document.activeElement && document.activeElement.getAttribute('data-time')"
NOTICE_LATE = "Outlook delayed. Some expected values have not arrived yet."
OUTLOOK_TEXT = "[data-detail-slot='outlook-notice-text']"
HISTORY_TIME = "[data-detail-slot='history-time']"


def shown(locator):
    return locator.evaluate(SHOWN)


class FullHistoryTestCase(HistoryBrowserTestCase):
    """A week of hourly rows, so both windows have a chart, a gaps line and a table."""

    def setUp(self):
        super().setUp()
        self.serve_history(history_rows(168))

    def tab_to_newest_point(self, page):
        page.locator("a[data-window-link='7d']").focus()
        page.keyboard.press("Tab")

    def visible_tips(self, page):
        return page.evaluate(
            "[...document.querySelectorAll('[data-tip]')]"
            ".filter(n => getComputedStyle(n).display !== 'none').length"
        )


class HoverTests(FullHistoryTestCase):
    def test_hovering_an_hour_shows_the_crosshair_the_dot_and_the_four_line_tooltip(self):
        """UI-09: time, amps, percentage and state; no ring (the ring belongs to focus)."""
        page = self.load()
        point = self.point(page).nth(10)
        for part in (".point-cross", ".point-dot", "[data-tip]"):
            self.assertFalse(shown(point.locator(part)), part)
        point.locator(".point-hit").hover(force=True)
        for part in (".point-cross", ".point-dot", "[data-tip]"):
            self.assertTrue(shown(point.locator(part)), part)
        self.assertFalse(shown(point.locator(".point-ring")))
        lines = point.locator("[data-tip] text").all_text_contents()
        self.assertEqual(len(lines), 4)
        self.assertRegex(lines[0], r"^\d{1,2}:00 [AP]M C[SD]T$")
        self.assertRegex(lines[1], r"^[\d,]+ A$")
        self.assertIn("%", lines[2])
        self.assertTrue(lines[3].strip())


class KeyboardTests(FullHistoryTestCase):
    def test_the_chart_is_one_tab_stop_and_the_arrow_keys_move_along_it(self):
        """D-18: Tab lands on the newest point, the next Tab leaves the chart, keys move the point."""
        page = self.load()
        self.assertEqual(page.locator("[data-point][tabindex='0']").count(), 1)
        self.tab_to_newest_point(page)
        self.assertEqual(page.evaluate(ACTIVE_TIME), NEWEST_HOUR)
        focused = page.locator("[data-point]:focus")
        self.assertTrue(shown(focused.locator("[data-tip]")))
        self.assertTrue(shown(focused.locator(".point-ring")))
        page.keyboard.press("Tab")
        self.assertEqual(page.evaluate("document.activeElement.tagName"), "SUMMARY")
        page.keyboard.press("Shift+Tab")
        self.assertEqual(page.evaluate(ACTIVE_TIME), NEWEST_HOUR)
        page.keyboard.press("ArrowLeft")
        self.assertEqual(page.evaluate(ACTIVE_TIME), hour_after(NEWEST_HOUR, -1))
        self.assertEqual(page.locator("[data-point][tabindex='0']").count(), 1)
        page.keyboard.press("ArrowRight")
        self.assertEqual(page.evaluate(ACTIVE_TIME), NEWEST_HOUR)
        page.keyboard.press("ArrowRight")  # already the last point: stays
        self.assertEqual(page.evaluate(ACTIVE_TIME), NEWEST_HOUR)
        page.keyboard.press("Home")
        self.assertEqual(page.evaluate(ACTIVE_TIME), hour_after(NEWEST_HOUR, -23))
        page.keyboard.press("End")
        self.assertEqual(page.evaluate(ACTIVE_TIME), NEWEST_HOUR)

    def test_escape_leaves_no_point_focused_and_moves_no_scroll(self):
        page = self.load()
        self.tab_to_newest_point(page)
        before = page.evaluate("window.scrollY")
        page.keyboard.press("Escape")
        self.assertEqual(page.locator("[data-point]:focus").count(), 0)
        self.assertEqual(page.evaluate("window.scrollY"), before)

    def test_only_one_tooltip_shows_when_a_point_is_focused_and_another_is_hovered(self):
        page = self.load()
        self.tab_to_newest_point(page)
        self.assertEqual(self.visible_tips(page), 1)
        self.point(page).nth(3).locator(".point-hit").hover(force=True)
        self.assertEqual(self.visible_tips(page), 1)
        self.assertTrue(shown(self.point(page).nth(3).locator("[data-tip]")))
        self.assertEqual(page.evaluate(ACTIVE_TIME), NEWEST_HOUR)  # focus did not move


class WindowSwitchTests(FullHistoryTestCase):
    def test_choosing_seven_days_switches_in_place(self):
        """D-17: no request, no navigation, aria-current and the address follow, focus stays."""
        page = self.load()
        page.evaluate("window.__marker = 1")
        height = page.evaluate("document.querySelector('#history').getBoundingClientRect().height")
        requests = self.data_count(page)
        page.click("a[data-window-link='7d']")
        self.assertTrue(shown(page.locator("svg.history-chart[data-history-window='7d']")))
        self.assertFalse(shown(page.locator("svg.history-chart[data-history-window='24h']")))
        for selector in ("p.history-gaps", "p.history-caption"):
            self.assertTrue(shown(page.locator(f"{selector}[data-history-window='7d']")), selector)
            self.assertFalse(shown(page.locator(f"{selector}[data-history-window='24h']")), selector)
        self.assertTrue(page.locator("table[data-history-window='24h']").evaluate("n => n.hidden"))
        self.assertFalse(page.locator("table[data-history-window='7d']").evaluate("n => n.hidden"))
        self.assertEqual(
            page.locator("[data-window-link][aria-current]").get_attribute("data-window-link"), "7d"
        )
        self.assertTrue(page.url.endswith("?window=7d"), page.url)
        self.assertEqual(self.data_count(page), requests)
        self.assertEqual(page.evaluate("window.__marker"), 1)  # no navigation
        self.assertEqual(
            page.evaluate("document.querySelector('#history').getBoundingClientRect().height"),
            height,
        )
        self.assertEqual(
            page.evaluate("document.activeElement.getAttribute('data-window-link')"), "7d"
        )
        page.click("a[data-window-link='24h']")
        self.assertTrue(shown(page.locator("svg.history-chart[data-history-window='24h']")))
        self.assertTrue(page.url.endswith("?window=24h"), page.url)
        self.assertEqual(page.evaluate("window.__marker"), 1)

    def test_the_seven_day_newest_point_is_the_one_tab_stop_after_the_switch(self):
        page = self.load()
        page.click("a[data-window-link='7d']")
        stops = page.locator("[data-point][tabindex='0']")
        self.assertEqual(stops.count(), 1)
        self.assertEqual(stops.get_attribute("data-time"), NEWEST_HOUR)
        self.assertEqual(
            stops.evaluate("n => n.closest('svg').getAttribute('data-history-window')"), "7d"
        )

    def test_the_chosen_window_survives_a_refresh_swap(self):
        page = self.load()
        page.click("a[data-window-link='7d']")
        newest = hour_after(NEWEST_HOUR)
        self.serve_history(history_rows(169, newest=newest))
        self.poll(page)
        self.assertEqual(self.point(page, "7d", newest).count(), 1)
        self.assertTrue(shown(page.locator("svg.history-chart[data-history-window='7d']")))
        self.assertFalse(shown(page.locator("svg.history-chart[data-history-window='24h']")))
        self.assertTrue(shown(page.locator("p.history-caption[data-history-window='7d']")))
        self.assertFalse(shown(page.locator("p.history-caption[data-history-window='24h']")))
        stops = page.locator("[data-point][tabindex='0']")
        self.assertEqual(stops.count(), 1)
        self.assertEqual(stops.get_attribute("data-time"), newest)
        self.assertEqual(
            page.locator("[data-window-link][aria-current]").get_attribute("data-window-link"), "7d"
        )


class RefreshTests(FullHistoryTestCase):
    def test_a_poll_with_unchanged_values_swaps_nothing(self):
        page = self.load()
        page.evaluate(
            "document.querySelector('[data-history-body]').firstElementChild.__kept = 1;"
            "document.querySelector('[data-outlook-body]').firstElementChild.__kept = 1;"
            "window.__watch = 0;"
            "new MutationObserver(r => { window.__watch += r.length; })"
            ".observe(document.querySelector('#history'), {subtree: true, childList: true, "
            "characterData: true, attributes: true});"
        )
        self.poll(page)
        self.assertEqual(self.data_count(page), 1)
        self.assertEqual(
            page.evaluate("document.querySelector('[data-history-body]').firstElementChild.__kept"), 1
        )
        self.assertEqual(
            page.evaluate("document.querySelector('[data-outlook-body]').firstElementChild.__kept"), 1
        )
        self.assertEqual(page.evaluate("window.__watch"), 0)

    def test_a_focused_point_defers_the_chart_swap_but_not_the_time_line(self):
        """UI-SPEC Refresh rule 4: the swap waits for focus to leave; the time line does not."""
        page = self.load()
        page.mouse.move(2, 2)
        self.tab_to_newest_point(page)
        page.evaluate("window.__point = document.activeElement")
        newest = hour_after(NEWEST_HOUR)
        self.serve_history(history_rows(169, newest=newest))
        self.poll(page)
        self.assertTrue(page.evaluate("window.__point.isConnected"))
        self.assertTrue(page.evaluate("document.activeElement === window.__point"))
        self.assertEqual(self.point(page, time=newest).count(), 0)
        self.assertEqual(page.locator(HISTORY_TIME).text_content().strip(), "Up to 3:00 PM CST")
        page.keyboard.press("Escape")
        self.poll(page)
        self.assertEqual(self.point(page, time=newest).count(), 1)
        self.assertFalse(page.evaluate("window.__point.isConnected"))

    def test_a_pointer_over_the_chart_defers_the_chart_swap(self):
        page = self.load()
        self.point(page).nth(5).locator(".point-hit").hover(force=True)
        newest = hour_after(NEWEST_HOUR)
        self.serve_history(history_rows(169, newest=newest))
        self.poll(page)
        self.assertEqual(self.point(page, time=newest).count(), 0)
        page.mouse.move(2, 2)
        self.poll(page)
        self.assertEqual(self.point(page, time=newest).count(), 1)

    def test_a_late_outlook_shows_its_notice_without_reload_and_keeps_the_label(self):
        page = self.load()
        page.evaluate("window.__marker = 1")
        label = page.locator("[data-detail-slot='outlook-label']")
        self.assertTrue(shown(label))
        self.assertTrue(page.locator("#outlook .note").evaluate("n => n.hidden"))
        self.serve_outlook(is_late=True)
        self.poll(page)
        self.assertEqual(page.locator(OUTLOOK_TEXT).text_content().strip(), NOTICE_LATE)
        self.assertFalse(page.locator("#outlook .note").evaluate("n => n.hidden"))
        self.assertTrue(shown(label))
        self.assertEqual(page.evaluate("window.__marker"), 1)
        self.serve_outlook(is_late=False)
        self.poll(page)
        self.assertEqual(page.locator(OUTLOOK_TEXT).text_content().strip(), "")
        self.assertTrue(page.locator("#outlook .note").evaluate("n => n.hidden"))

    def test_a_new_outlook_issue_replaces_the_table_rows_in_place(self):
        page = self.load()
        page.evaluate("window.__marker = 1")
        self.assertEqual(page.locator("[data-outlook-row]").count(), 4)
        self.serve_outlook(times=UPCOMING_TIMES[1:], newest_issued_at="2026-12-03T12:03:00+00:00")
        self.poll(page)
        self.assertEqual(page.locator("[data-outlook-row]").count(), 3)
        self.assertEqual(
            page.locator("[data-outlook-row]").first.get_attribute("data-time"), UPCOMING_TIMES[1]
        )
        self.assertEqual(page.evaluate("window.__marker"), 1)

    def test_a_chart_that_was_slid_sideways_keeps_its_place_through_a_swap(self):
        page = self.load(width=390, height=800)
        page.evaluate("document.querySelector('.chart-scroll').scrollLeft = 200")
        offset = page.evaluate("document.querySelector('.chart-scroll').scrollLeft")
        self.assertGreater(offset, 0)
        self.serve_history(history_rows(169, newest=hour_after(NEWEST_HOUR)))
        self.poll(page)
        self.assertEqual(
            page.evaluate("document.querySelector('.chart-scroll').scrollLeft"), offset
        )


UNSAFE_BODIES = (
    ("script element", '<div class="chart-scroll"><script>window.__pwned = 1</script></div>'),
    ("error handler", '<div class="chart-scroll"><img src="x" onerror="window.__pwned = 2"></div>'),
    ("pointer handler", '<div class="chart-scroll" onmouseover="window.__pwned = 3">x</div>'),
    ("javascript link", '<div class="chart-scroll"><a href="javascript:window.__pwned = 4">x</a></div>'),
    ("padded javascript link", '<div><a href=" JavaScript:window.__pwned = 5">x</a></div>'),
    ("frame", '<div class="chart-scroll"><iframe src="about:blank"></iframe></div>'),
    ("object", '<div class="chart-scroll"><object data="x"></object></div>'),
    ("embed", '<div class="chart-scroll"><embed src="x"></div>'),
    (
        "svg link",
        '<svg><a xlink:href="javascript:window.__pwned = 6"><text>x</text></a></svg>',
    ),
    ("script first", '<script>window.__pwned = 7</script><div class="chart-scroll">x</div>'),
)


class RefusalTests(FullHistoryTestCase):
    def tamper(self, page, body, tables="", outlook=None):
        """Answer the next data requests with a changed history (and optionally outlook) whose
        fragments carry the given markup."""

        def handler(route):
            response = route.fetch()
            answer = response.json()
            answer["history"]["change"] = "chart|tampered|Up to 9:00 PM CST"
            answer["history"]["fragments"] = {"body": body, "tables": tables}
            if outlook is not None:
                answer["outlook"]["change"] = "rows|tampered"
                answer["outlook"]["fragments"] = {"body": outlook}
            route.fulfill(response=response, json=answer)

        page.route(detail_browser.DATA, handler)
        self.addCleanup(page.unroute_all, behavior="ignoreErrors")

    def test_unsafe_fragments_are_refused_and_the_page_stays_as_it_was(self):
        """T-02-18: nothing runs, nothing changes, and the stored change value is kept."""
        page = self.load()
        page.evaluate("window.__marker = 1")
        change = page.locator("#history").get_attribute("data-history-change")
        chart = page.locator("[data-history-body]").evaluate("n => n.innerHTML")
        for label, body in UNSAFE_BODIES:
            with self.subTest(markup=label):
                page.unroute_all()
                self.tamper(page, body)
                self.poll(page)
                self.assertIsNone(page.evaluate("window.__pwned"))
                self.assertEqual(page.locator("#history").get_attribute("data-history-change"), change)
                self.assertEqual(page.locator("[data-history-body]").evaluate("n => n.innerHTML"), chart)
                self.assertEqual(page.locator("[data-history-body] script").count(), 0)
        self.assertEqual(page.evaluate("window.__marker"), 1)

    def test_one_unsafe_fragment_stops_the_whole_history_update(self):
        """A safe body with an unsafe tables fragment swaps neither."""
        page = self.load()
        change = page.locator("#history").get_attribute("data-history-change")
        chart = page.locator("[data-history-body]").evaluate("n => n.innerHTML")
        self.tamper(page, '<div class="chart-scroll">safe</div>', '<script>window.__pwned = 8</script>')
        self.poll(page)
        self.assertIsNone(page.evaluate("window.__pwned"))
        self.assertEqual(page.locator("#history").get_attribute("data-history-change"), change)
        self.assertEqual(page.locator("[data-history-body]").evaluate("n => n.innerHTML"), chart)

    def test_an_unsafe_outlook_fragment_is_refused(self):
        page = self.load()
        change = page.locator("#outlook").get_attribute("data-outlook-change")
        table = page.locator("[data-outlook-body]").evaluate("n => n.innerHTML")
        self.tamper(
            page,
            '<div class="chart-scroll">x</div>',
            outlook='<img src="x" onerror="window.__pwned = 9">',
        )
        self.poll(page)
        self.assertIsNone(page.evaluate("window.__pwned"))
        self.assertEqual(page.locator("#outlook").get_attribute("data-outlook-change"), change)
        self.assertEqual(page.locator("[data-outlook-body]").evaluate("n => n.innerHTML"), table)

    def test_a_refused_answer_is_tried_again_on_the_next_poll(self):
        page = self.load()
        newest = hour_after(NEWEST_HOUR)
        self.tamper(page, '<script>window.__pwned = 10</script>')
        self.poll(page)
        self.assertEqual(self.point(page, time=newest).count(), 0)
        page.unroute_all()
        self.serve_history(history_rows(169, newest=newest))
        self.poll(page)
        self.assertEqual(self.point(page, time=newest).count(), 1)
        self.assertIsNone(page.evaluate("window.__pwned"))

    def test_a_malformed_block_leaves_the_phase_1_sections_refreshing(self):
        page = self.load()

        def handler(route):
            response = route.fetch()
            answer = response.json()
            answer["history"] = {"change": 5}
            answer["outlook"] = "nonsense"
            route.fulfill(response=response, json=answer)

        page.route(detail_browser.DATA, handler)
        self.addCleanup(page.unroute_all, behavior="ignoreErrors")
        self.serve(
            detail_browser.city_rating_row(
                valid_time=detail_browser.HOUR_2, air_temp_c=35, wind_perp_ms=2
            )
        )
        self.poll(page)
        self.assertEqual(self.time_line(page), "Details for 3:00 PM CST")
        self.assertEqual(self.point(page).count(), 24)


class NothingMovesTests(FullHistoryTestCase):
    def test_a_swap_moves_no_scroll_no_focus_and_runs_no_animation(self):
        """UI-12: scroll, the focused element and the animation list are all unchanged."""
        page = self.load(width=1366, height=500)
        page.locator("details.technical summary").focus()
        page.evaluate("window.scrollTo(0, 250)")  # the scrolled-down page a visitor is reading
        scroll = page.evaluate("window.scrollY")
        self.assertGreater(scroll, 0)
        page.evaluate("window.__active = document.activeElement")
        page.mouse.move(2, 2)
        newest = hour_after(NEWEST_HOUR)
        self.serve_history(history_rows(169, newest=newest))
        self.serve_outlook(is_late=True)
        page.evaluate(
            "window.__anims = 0; new MutationObserver(() => { window.__anims += "
            "document.getAnimations().length; }).observe(document.body, "
            "{subtree: true, childList: true, attributes: true});"
        )
        self.poll(page)
        self.assertEqual(self.point(page, time=newest).count(), 1)  # the swap did happen
        self.assertEqual(page.evaluate("window.scrollY"), scroll)
        self.assertTrue(page.evaluate("document.activeElement === window.__active"))
        self.assertEqual(page.evaluate("document.getAnimations().length"), 0)
        self.assertEqual(page.evaluate("window.__anims"), 0)
        self.assertEqual(self.dialogs, [])


FAILED_REFRESH = "Can't refresh right now."


class LayoutBackstopTests(FullHistoryTestCase):
    """The automated half of the E1, E4 and E5 backstops (the screenshots are the other half)."""

    PAGE_WIDE = "document.documentElement.scrollWidth - document.documentElement.clientWidth"

    def failed_refresh(self):
        times = UPCOMING_TIMES
        self.history.return_value = _fake_history(rows=history_rows(168), db_ok=False)
        self.upcoming.return_value = _fake_day_ahead(
            {"AUSTIN": tuple(upcoming_row(time) for time in times)}, db_ok=False
        )
        self.newest.return_value = _fake_newest(row=ROW_POPULATED, db_ok=False)

    def test_the_chart_wrapper_scrolls_and_the_page_does_not_at_narrow_widths(self):
        """E1: at 1366, 1024, 683 (200 percent zoom of 1366) and 390 px the page never scrolls
        sideways. Where the 904 px chart no longer fits (683 and 390) its wrapper scrolls; at 1024
        the column is still wide enough for the whole chart, so the wrapper has nothing to scroll
        (the plan expected it to scroll at 1024; recorded as a deviation)."""
        for width, scrolls in ((1366, False), (1024, False), (683, True), (390, True)):
            with self.subTest(width=width):
                page = self.load(width=width)
                self.assertEqual(page.evaluate(self.PAGE_WIDE), 0)
                over = page.evaluate(
                    "(() => { const n = document.querySelector('.chart-scroll'); "
                    "return n.scrollWidth - n.clientWidth; })()"
                )
                if scrolls:
                    self.assertGreater(over, 0)
                else:
                    self.assertEqual(over, 0)
                self.assertEqual(
                    page.locator(".chart-scroll").evaluate("n => getComputedStyle(n).overflowX"),
                    "auto",
                )

    def test_a_full_hd_window_lays_the_city_out_as_a_dashboard_grid(self):
        """At 1920 px the history chart takes the left half; the card and the three folded reading
        sections sit beside it, the outlook below them, and the whole city fits a 965 px window
        with no vertical scroll and no sideways scroll. Below 1600 px the single column is
        unchanged."""
        page = self.load(width=1920, height=965)
        self.assertEqual(page.evaluate(self.PAGE_WIDE), 0)

        def box(name):
            return page.locator(f"[data-detail-section=\x27{name}\x27]").bounding_box()

        card = page.locator(".detail-column > .city-panel").bounding_box()
        history, outlook = box("history"), box("outlook")
        self.assertLess(history["x"] + history["width"], card["x"] + 1)
        self.assertGreater(outlook["y"], card["y"] + card["height"] - 1)
        self.assertGreater(outlook["x"], history["x"] + history["width"] - 1)
        folds = [box(n) for n in ("drivers", "forecast", "about")]
        self.assertEqual(len({round(b["x"]) for b in folds}), 1)
        self.assertGreater(folds[0]["x"], card["x"] + card["width"] - 1)
        self.assertEqual(sorted(b["y"] for b in folds), [b["y"] for b in folds])
        chart = page.locator("svg.history-chart:not([hidden])")
        self.assertLessEqual(chart.bounding_box()["width"], history["width"])
        scroll = page.locator("#history .chart-scroll")
        self.assertEqual(scroll.evaluate("n => n.scrollWidth - n.clientWidth"), 0)
        self.assertEqual(page.locator("details[data-fold][open]").count(), 0)
        self.assertEqual(page.locator("details[data-fold]").count(), 3)
        self.assertLessEqual(page.evaluate("document.documentElement.scrollHeight"), 965)

    def test_a_fold_opens_with_its_heading_and_shows_its_body(self):
        page = self.load(width=1920, height=965)
        fold = page.locator("[data-detail-section=\x27forecast\x27] details[data-fold]")
        self.assertFalse(fold.locator(".forecast-line").is_visible())
        fold.locator("summary").click()
        self.assertTrue(fold.locator(".forecast-line").is_visible())

    def test_below_1600_the_single_column_is_unchanged(self):
        page = self.load(width=1366, height=900)
        self.assertEqual(page.locator("details[data-fold][open]").count(), 3)
        display = page.locator(".detail-column").evaluate("n => getComputedStyle(n).display")
        self.assertEqual(display, "flex")

    def test_the_outlook_rows_stack_and_nothing_scrolls_sideways_at_390(self):
        """E4: at 390 px each outlook row is a stack of labelled lines, so every column is in view
        with no sideways scroll in the table or the page."""
        page = self.load(width=390)
        wrap = page.locator("#outlook .table-wrap")
        self.assertEqual(page.evaluate(self.PAGE_WIDE), 0)
        self.assertEqual(wrap.evaluate("n => n.scrollWidth - n.clientWidth"), 0)
        cell = page.locator("#outlook tbody tr").first.locator("td").last
        self.assertEqual(cell.evaluate("n => getComputedStyle(n).display"), "flex")
        self.assertEqual(
            cell.evaluate("n => getComputedStyle(n, \"::before\").content"), "\"Compared with normal\""
        )
        box, wrap_box = cell.bounding_box(), wrap.bounding_box()
        self.assertLessEqual(box["x"] + box["width"], wrap_box["x"] + wrap_box["width"] + 0.5)

    def test_the_time_lines_and_notices_wrap_and_never_clip(self):
        """E5: with the failed-refresh answers, every line fits its box at 1366 and 390 px."""
        for width in (1366, 390):
            with self.subTest(width=width):
                self.failed_refresh()
                page = self.load(width=width)
                self.assertEqual(page.evaluate(self.PAGE_WIDE), 0)
                for selector in (
                    HISTORY_TIME,
                    "[data-detail-slot='outlook-time']",
                    OUTLOOK_TEXT,
                    "[data-detail-slot='note-text']",
                ):
                    node = page.locator(selector).first
                    self.assertTrue(shown(node.locator("xpath=.")), selector)
                    self.assertLessEqual(
                        node.evaluate("n => n.scrollWidth - n.clientWidth"), 0, f"{selector} {width}"
                    )
                    self.assertLessEqual(
                        node.evaluate("n => n.scrollHeight - n.clientHeight"), 1, f"{selector} {width}"
                    )
                self.assertIn(FAILED_REFRESH, page.locator(HISTORY_TIME).text_content())


class ScreenshotTests(FullHistoryTestCase):
    """Review screenshots for /gsd-ui-review. They are written only when ``DLR_SCREENSHOT_DIR``
    names a directory; with it unset every test here returns at once."""

    def shoot(self, page, name):
        folder = os.environ.get("DLR_SCREENSHOT_DIR")
        if not folder:
            return
        Path(folder).mkdir(parents=True, exist_ok=True)
        page.mouse.move(2, 2)
        page.screenshot(path=str(Path(folder) / f"{name}.png"), full_page=True)

    def test_the_chart_page_at_three_widths(self):
        for width in (1366, 1024, 390):
            with self.subTest(width=width):
                page = self.load(width=width)
                self.assertEqual(self.point(page).count(), 24)
                self.shoot(page, f"history-chart-{width}")

    def test_the_seven_day_window_with_the_table_open(self):
        page = self.load(width=1366)
        page.click("a[data-window-link='7d']")
        page.click("details.chart-table summary")
        self.assertTrue(shown(page.locator("table[data-history-window='7d']")))
        self.shoot(page, "history-seven-days-table-1366")

    def test_the_loading_shell_with_technical_details_opened(self):
        """E6: while the card is loading, every section shows a placeholder bar (never the
        "Details unavailable" sentence), and Technical details is a disclosure that opens onto one."""
        self.fetch.side_effect = UpstreamError("timeout")
        self.newest.return_value = _fake_newest(row=None, never_had_data=True, timed_out=True)
        self.history.return_value = _fake_history(never_had_data=True, db_ok=False, timed_out=True)
        self.upcoming.return_value = _fake_day_ahead(never_had_data=True, db_ok=False, timed_out=True)
        self.status.return_value = _fake_status(never_had_data=True, db_ok=False, timed_out=True)
        page = self.load(width=1366)
        self.assertEqual(page.locator(".history-state .placeholder-bar").count(), 1)
        self.assertEqual(page.locator(".outlook-state .placeholder-bar").count(), 1)
        page.evaluate("document.querySelectorAll('details').forEach(d => { d.open = true; })")
        self.assertEqual(page.locator(".section-unavailable").count(), 0)
        self.assertEqual(page.locator(".section-loading .placeholder-bar").count(), 4)
        self.assertTrue(shown(page.locator("details.technical .technical-body .placeholder-bar")))
        self.shoot(page, "loading-shell-technical-opened-1366")

    def test_a_data_late_page(self):
        """The chart ends at its newest row; the card badge, the note slot and the History as of
        line say the data is late (UI-SPEC Open Item 9)."""
        self.fetch.return_value = [ROW_LATE_91]
        self.serve(ROW_LATE)
        page = self.load(width=1366)
        self.assertTrue(page.locator(HISTORY_TIME).text_content().strip().startswith("History as of "))
        self.assertEqual(self.point(page).last.get_attribute("data-time"), NEWEST_HOUR)
        self.assertFalse(page.locator("[data-detail-slot='note']").evaluate("n => n.hidden"))
        self.shoot(page, "history-data-late-1366")
