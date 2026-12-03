"""Browser tests for the history and outlook refresh and interaction (plan 02-07).

Run with ``manage.py test citydetail.tests.test_history_browser --tag browser``. Without Chromium
the base class skips the whole module with its install message (a skip is not a failure).

The page runs under the same fake clock as the Phase 1 refresh tests: the tests jump the clock,
wait for the data answer and assert the page. Every database read is stubbed, and the test thread
changes the stubbed answers between polls, so the live server thread (which shares the patched
module) sees each new answer.
"""

from datetime import datetime, timedelta
from unittest import mock

from django.test import override_settings, tag

from citydetail.tests import test_detail_browser as detail_browser
from citydetail.tests.fixtures import (
    NEWEST_HOUR,
    _fake_day_ahead,
    _fake_history,
    _fake_status,
    history_rows,
    status_row,
    upcoming_row,
)
from citydetail.tests.test_view import _APPS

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
