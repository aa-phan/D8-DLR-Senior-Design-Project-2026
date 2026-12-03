"""The detail page and its endpoint through Aaron's real data layer (plan 02-08, DET-03, DET-04, DATA-04).

Every other detail test stubs the data-layer functions themselves. Here only ``dlrcore.supabase.fetch``
is stubbed, one answer per table and per parameter set, so ``get_latest_ratings``,
``get_city_newest``, ``get_city_history``, ``get_day_ahead_upcoming`` and ``get_day_ahead_status`` all
run for real, with their cache, their envelope and their own city checks. The answers include other
cities' rows so a leak between cities would show (T-02-22), and the recorded request parameters are
checked so a request that grew a clock or a caller value would show (T-02-21).
"""

import html
import json
import re
from contextlib import contextmanager
from datetime import datetime
from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase, override_settings

from citydetail.tests.fixtures import (
    NEWEST_HOUR,
    city_rating_row,
    history_row,
    history_rows,
    status_row,
    upcoming_row,
)
from citydetail.tests.test_outlook import ISSUED_TEXT, value_text
from citydetail.tests.test_view import _APPS
from dlrcore import datalayer
from dlrcore.states import CITIES
from dlrcore.tests.fixtures import rows_all_four

NOTICE = "Outlook delayed. Some expected values have not arrived yet."

# Austin's four outlook targets, and the numbers that tell the two cities' answers apart.
UPCOMING_TIMES = (
    "2026-12-03T00:00:00+00:00",
    "2026-12-03T06:00:00+00:00",
    "2026-12-03T12:00:00+00:00",
    "2026-12-03T18:00:00+00:00",
)
MIDLAND_RATING = 4321
MIDLAND_FORECAST = 1777
MIDLAND_BAND = "midland-live"
MIDLAND_ISSUED = "2026-12-02T07:41:00+00:00"


def _austin_history():
    """24 Austin rows (with the ``city`` column the real read checks), newest first as the
    database sends them, followed by one newer Midland row that must never be used."""
    rows = [dict(row, city="AUSTIN") for row in reversed(history_rows(24))]
    midland = dict(
        history_row("2026-12-02T21:00:00+00:00", rating_amps=MIDLAND_RATING), city="MIDLAND"
    )
    return [midland, *rows]


def _answers(*, austin_late=True, midland_late=False):
    """The database's answer for each table, keyed the way ``_fetch`` dispatches."""
    return {
        "latest_rating": rows_all_four(),
        "newest": [city_rating_row("AUSTIN")],
        "history": _austin_history(),
        "day_ahead_upcoming": [
            *(upcoming_row(time, city="AUSTIN") for time in UPCOMING_TIMES),
            upcoming_row(
                UPCOMING_TIMES[0],
                city="MIDLAND",
                forecast_amps=MIDLAND_FORECAST,
                band_source=MIDLAND_BAND,
            ),
            upcoming_row(
                UPCOMING_TIMES[1],
                city="MIDLAND",
                forecast_amps=MIDLAND_FORECAST,
                band_source=MIDLAND_BAND,
            ),
        ],
        "day_ahead_status": [
            status_row(city="AUSTIN", is_late=austin_late),
            status_row(
                city="CORPUS_CHRISTI",
            ),
            status_row(city="MIDLAND", is_late=midland_late, newest_issued_at=MIDLAND_ISSUED),
            status_row(city="EL_PASO"),
        ],
    }


@contextmanager
def real_reads(answers=None):
    """Patch only ``supabase.fetch``; yield the list of ``(table, params)`` requests it saw."""
    answers = answers if answers is not None else _answers()
    calls = []

    def fetch(table, params):
        calls.append((table, dict(params)))
        if table == "city_rating":
            return answers["history"] if params.get("limit") == "168" else answers["newest"]
        return answers[table]

    cache.clear()
    with mock.patch("dlrcore.supabase.fetch", side_effect=fetch):
        yield calls
    cache.clear()


def get_page(client, answers=None, slug="austin"):
    with real_reads(answers) as calls:
        response = client.get(f"/city/{slug}/")
    return response.content.decode(), calls


def get_data(client, answers=None, slug="austin"):
    with real_reads(answers) as calls:
        response = client.get(f"/city/{slug}/data/")
    return json.loads(response.content), calls


def _attribute(page, name):
    return html.unescape(re.search(rf'{name}="([^"]*)"', page).group(1))


def _24h_svg(markup):
    return re.search(r'<svg[^>]*data-history-window="24h".*?</svg>', markup, re.S).group(0)


def _point_times(svg):
    return re.findall(r'<g data-point data-time="([^"]*)"', svg)


def _notice_slot(page):
    return re.search(r'data-detail-slot="outlook-notice".*?</div>', page, re.S).group(0)


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class RealReadsPageTests(SimpleTestCase):
    """/city/austin/ with every data-layer function real and only the database client stubbed."""

    def setUp(self):
        cache.clear()

    def test_the_real_functions_are_the_ones_the_page_calls(self):
        for name in ("get_city_history", "get_day_ahead_status"):
            with self.subTest(name):
                self.assertTrue(callable(getattr(datalayer, name, None)))

    def test_the_history_chart_draws_24_points_in_ascending_time(self):
        page, _ = get_page(self.client)
        times = _point_times(_24h_svg(page))
        self.assertEqual(len(times), 24)
        parsed = [datetime.fromisoformat(time) for time in times]
        self.assertEqual(parsed, sorted(parsed))
        self.assertEqual(parsed[-1], datetime.fromisoformat(NEWEST_HOUR))

    def test_the_outlook_lists_four_rows_in_time_order(self):
        page, _ = get_page(self.client)
        times = re.findall(r"<tr data-outlook-row data-time=\"([^\"]*)\"", page)
        self.assertEqual(times, list(UPCOMING_TIMES))

    def test_a_late_status_row_shows_the_outlook_delayed_notice(self):
        page, _ = get_page(self.client)
        slot = _notice_slot(page)
        self.assertIn(NOTICE, slot)
        self.assertNotRegex(slot, r'<p class="note"[^>]*\bhidden')

    def test_an_on_time_status_row_shows_no_notice(self):
        page, _ = get_page(self.client, _answers(austin_late=False))
        slot = _notice_slot(page)
        self.assertRegex(slot, r'<p class="note"[^>]*\bhidden')
        self.assertNotIn("Outlook delayed", page)

    def test_the_day_ahead_technical_fields_are_filled(self):
        page, _ = get_page(self.client)
        self.assertEqual(value_text(page, "band_source"), "test-split")
        self.assertEqual(value_text(page, "issued_at"), ISSUED_TEXT)
        self.assertEqual(value_text(page, "missing_targets"), "None")

    def test_another_citys_rows_reach_the_austin_page_nowhere(self):
        page, _ = get_page(self.client)
        self.assertNotIn(MIDLAND_BAND, page)
        self.assertNotIn(f"{MIDLAND_RATING:,}", page)
        self.assertNotIn(f"{MIDLAND_FORECAST:,}", page)
        self.assertNotIn("1:41 AM", page)  # Midland's issue time: 07:41 UTC is 1:41 AM CST
        self.assertEqual(len(_point_times(_24h_svg(page))), 24)

    def test_a_late_midland_status_row_does_not_delay_austins_outlook(self):
        page, _ = get_page(self.client, _answers(austin_late=False, midland_late=True))
        self.assertNotIn("Outlook delayed", page)

    def test_the_history_request_has_the_fixed_parameters_and_no_clock(self):
        _, calls = get_page(self.client)
        history_calls = [
            params for table, params in calls if table == "city_rating" and params.get("limit") == "168"
        ]
        self.assertEqual(len(history_calls), 1)
        params = history_calls[0]
        self.assertEqual(params["order"], "valid_time.desc")
        self.assertEqual(params["limit"], "168")
        self.assertEqual(params["city"], "eq.AUSTIN")
        self.assertEqual(params["select"], datalayer.CITY_HISTORY_SELECT)
        self.assertNotIn("valid_time", params)
        self.assertEqual(set(params), {"select", "city", "order", "limit"})

    def test_the_page_makes_one_request_per_table_and_none_for_another_city(self):
        _, calls = get_page(self.client)
        tables = sorted(table for table, _params in calls)
        self.assertEqual(
            tables,
            ["city_rating", "city_rating", "day_ahead_status", "day_ahead_upcoming", "latest_rating"],
        )
        for _table, params in calls:
            self.assertNotIn(params.get("city", ""), {f"eq.{key}" for key, _ in CITIES if key != "AUSTIN"})

    def test_a_query_string_never_reaches_a_request(self):
        with real_reads() as calls:
            self.client.get("/city/austin/?window=7d&hours=1&city=MIDLAND")
        for _table, params in calls:
            self.assertNotIn("MIDLAND", " ".join(str(value) for value in params.values()))
        history_calls = [p for t, p in calls if t == "city_rating" and p.get("limit") == "168"]
        self.assertEqual(len(history_calls), 1)


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class RealReadsEndpointTests(SimpleTestCase):
    """/city/austin/data/ carries the same history and outlook as the page, through the same reads."""

    def setUp(self):
        cache.clear()

    def test_the_change_values_equal_the_ones_the_page_renders(self):
        page, _ = get_page(self.client)
        body, _ = get_data(self.client)
        self.assertEqual(_attribute(page, "data-history-change"), body["history"]["change"])
        self.assertEqual(_attribute(page, "data-outlook-change"), body["outlook"]["change"])
        self.assertTrue(body["history"]["change"].startswith("chart|"))
        self.assertIn(NEWEST_HOUR, body["history"]["change"])
        self.assertTrue(body["outlook"]["change"].startswith("rows|"))

    def test_the_history_fragment_draws_24_ascending_points(self):
        body, _ = get_data(self.client)
        times = _point_times(_24h_svg(body["history"]["fragments"]["body"]))
        self.assertEqual(len(times), 24)
        parsed = [datetime.fromisoformat(time) for time in times]
        self.assertEqual(parsed, sorted(parsed))

    def test_the_outlook_fragment_lists_the_four_rows_and_the_notice_is_late(self):
        body, _ = get_data(self.client)
        fragment = body["outlook"]["fragments"]["body"]
        self.assertEqual(fragment.count("data-outlook-row"), 4)
        self.assertEqual(body["outlook"]["notice"], NOTICE)
        self.assertTrue(body["outlook"]["time_line"].startswith("Issued "))

    def test_the_day_ahead_group_is_filled_in_the_endpoint(self):
        body, _ = get_data(self.client)
        fields = {f["column"]: f for g in body["technical"] for f in g["fields"]}
        self.assertEqual(len(fields), 22)
        self.assertEqual(fields["band_source"]["value"], "test-split")
        self.assertEqual(fields["issued_at"]["value"], ISSUED_TEXT)
        self.assertEqual(fields["missing_targets"]["value"], "None")

    def test_another_citys_rows_reach_the_endpoint_nowhere(self):
        body, _ = get_data(self.client)
        text = json.dumps(body)
        for leak in (MIDLAND_BAND, f"{MIDLAND_RATING:,}", f"{MIDLAND_FORECAST:,}", "1:41 AM"):
            with self.subTest(leak):
                self.assertNotIn(leak, text)

    def test_the_endpoint_makes_the_same_history_request_as_the_page(self):
        _, calls = get_data(self.client)
        history_calls = [p for t, p in calls if t == "city_rating" and p.get("limit") == "168"]
        self.assertEqual(len(history_calls), 1)
        self.assertEqual(history_calls[0]["order"], "valid_time.desc")
        self.assertNotIn("valid_time", history_calls[0])
