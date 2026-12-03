"""Tests for "Tomorrow's outlook" (plan 02-05): the pure model and the rendered section.

The three detail reads are stubbed through the shared fakes (``_both_reads``), so no test reaches a
real read. Fixture times are fixed 2026 instants; nothing here depends on the wall clock.
"""

import re

from django.core.cache import cache
from django.test import SimpleTestCase, override_settings

from citydetail import outlook
from citydetail.tests.fixtures import (
    _fake_day_ahead,
    city_rating_row,
    upcoming_row,
)
from citydetail.tests.test_view import _APPS, _both_reads

# Four Austin targets, 6 hours apart, nearest first: Dec 3, 6:00 AM CST onwards.
AUSTIN_TIMES = (
    "2026-12-03T12:00:00+00:00",
    "2026-12-03T18:00:00+00:00",
    "2026-12-04T00:00:00+00:00",
    "2026-12-04T06:00:00+00:00",
)

MISSING = '<span class="missing" title="No data">'


def austin_rows(**overrides):
    """Four Austin rows; the first predicts 1,862 A (2% above a 1,825 A normal rating)."""
    rows = []
    for index, time in enumerate(AUSTIN_TIMES):
        rows.append(
            upcoming_row(
                time,
                forecast_amps=1862 + index * 40,
                forecast_ci_lower_amps=1700 + index * 40,
                forecast_ci_upper_amps=2000 + index * 40,
                **overrides,
            )
        )
    return rows


def midland_rows():
    """Two Midland rows with values no Austin row carries."""
    return [
        upcoming_row(
            "2026-12-03T12:00:00+00:00",
            city="MIDLAND",
            forecast_amps=3777,
            forecast_ci_lower_amps=3555,
            forecast_ci_upper_amps=3999,
        ),
        upcoming_row(
            "2026-12-03T18:00:00+00:00",
            city="MIDLAND",
            forecast_amps=3888,
            forecast_ci_lower_amps=3666,
            forecast_ci_upper_amps=3111,
        ),
    ]


def outlook_rows(html):
    """Every ``<tr data-outlook-row ...>...</tr>`` in the html, as strings."""
    return re.findall(r"<tr data-outlook-row\b[^>]*>.*?</tr>", html, re.S)


class OutlookPageCase(SimpleTestCase):
    """Base: GET /city/austin/ with the card read and every detail read stubbed."""

    def setUp(self):
        cache.clear()

    def get(self, upcoming_by_city=None, *, detail_row=None, slug="austin", **envelope):
        day_ahead = _fake_day_ahead(
            upcoming_by_city if upcoming_by_city is not None else {"AUSTIN": austin_rows()},
            **envelope,
        )
        with _both_reads(detail_row=detail_row, day_ahead=day_ahead):
            response = self.client.get(f"/city/{slug}/")
        self.assertEqual(response.status_code, 200)
        return response.content.decode()

    @staticmethod
    def section(body):
        start = body.index('data-detail-section="outlook"')
        return body[start : body.index('data-detail-section="about"')]


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class OutlookTracerTests(OutlookPageCase):
    """The proven path: stubbed reads -> outlook model -> template -> page."""

    def test_four_austin_rows_are_four_table_rows_in_ascending_time(self):
        shuffled = list(reversed(austin_rows()))
        body = self.get({"AUSTIN": shuffled, "MIDLAND": midland_rows()})
        rows = outlook_rows(self.section(body))
        self.assertEqual(len(rows), 4)
        times = [re.search(r'data-time="([^"]*)"', row).group(1) for row in rows]
        self.assertEqual(times, list(AUSTIN_TIMES))
        self.assertIn("Dec 3, 6:00 AM CST", rows[0])
        self.assertIn("Dec 3, 12:00 PM CST", rows[1])

    def test_no_value_from_another_city_reaches_the_page(self):
        body = self.get({"AUSTIN": austin_rows(), "MIDLAND": midland_rows()})
        for text in ("3,777", "3,555", "3,999", "3,888", "3,666", "3,111"):
            with self.subTest(text=text):
                self.assertNotIn(text, body)

    def test_the_label_is_the_first_element_after_the_heading(self):
        section = self.section(self.get())
        heading_end = section.index("</h2>") + len("</h2>")
        after = section[heading_end:].lstrip()
        self.assertTrue(after.startswith('<p class="outlook-label"'), after[:80])
        self.assertIn(
            "Planning estimate, not validated. Does not affect the current rating.", after[:200]
        )

    def test_the_heading_and_columns(self):
        section = self.section(self.get())
        self.assertIn('<h2 id="outlook-heading">Tomorrow\'s outlook</h2>', section)
        for header in ("Time", "Predicted", "Range", "Compared with normal"):
            with self.subTest(header=header):
                self.assertIn(f">{header}</th>", section)

    def test_each_row_shows_predicted_range_and_percentage_against_the_newest_normal_rating(self):
        body = self.get(detail_row=city_rating_row(static_rating_amps=1825))
        first = outlook_rows(self.section(body))[0]
        self.assertIn("1,862 A", first)
        self.assertIn("Likely between 1,700 A and 2,000 A", first)
        self.assertIn("+2% above normal", first)

    def test_a_missing_band_value_shows_the_dash_in_range_never_a_partial_range(self):
        rows = austin_rows()
        rows[1] = {**rows[1], "forecast_ci_upper_amps": None}
        section = self.section(self.get({"AUSTIN": rows}))
        second = outlook_rows(section)[1]
        cells = re.findall(r"<td\b[^>]*>(.*?)</td>", second, re.S)
        self.assertEqual(len(cells), 4)
        self.assertIn(MISSING, cells[2])
        self.assertNotIn("Likely between", second)
        self.assertIn("1,902 A", cells[1])

    def test_the_section_sits_between_history_and_about(self):
        body = self.get()
        history = body.index('data-detail-section="history"')
        outlook_at = body.index('data-detail-section="outlook"')
        about = body.index('data-detail-section="about"')
        self.assertLess(history, outlook_at)
        self.assertLess(outlook_at, about)

    def test_the_section_carries_no_city_hook(self):
        self.assertNotIn("data-city", self.section(self.get()))

    def test_an_absent_reader_shows_the_unavailable_sentence(self):
        from types import SimpleNamespace
        from unittest import mock

        with _both_reads():
            with mock.patch("citydetail.views.datalayer", SimpleNamespace(
                get_city_newest=lambda key: None
            )):
                response = self.client.get("/city/austin/")
        section = self.section(response.content.decode())
        self.assertIn("Details unavailable right now.", section)
        self.assertNotIn("<table", section)


class BuildOutlookTests(SimpleTestCase):
    """The pure model: kept rows, the aged-lead rule, and the cell strings."""

    def test_rows_are_listed_in_time_order_with_finished_strings(self):
        rows = list(reversed(austin_rows()))
        model = outlook.build_outlook(rows, elapsed_s=1.0, normal_amps=1825)
        self.assertEqual([r["time"] for r in model["rows"]], list(AUSTIN_TIMES))
        first = model["rows"][0]
        self.assertEqual(first["time_text"], "Dec 3, 6:00 AM CST")
        self.assertEqual(first["predicted"], "1,862 A")
        self.assertEqual(first["range"], "Likely between 1,700 A and 2,000 A")
        self.assertEqual(first["compared"], "+2% above normal")

    def test_fixture_rows_with_fixed_past_times_are_kept(self):
        # No wall-clock filter: the fixtures' 2026 times are long past.
        model = outlook.build_outlook(austin_rows(), elapsed_s=0, normal_amps=1825)
        self.assertEqual(len(model["rows"]), 4)

    def test_only_a_row_whose_aged_lead_time_is_used_up_is_dropped(self):
        rows = [
            upcoming_row(AUSTIN_TIMES[0], lead_minutes=10),
            upcoming_row(AUSTIN_TIMES[1], lead_minutes=360),
        ]
        kept = outlook.build_outlook(rows, elapsed_s=599.0, normal_amps=1825)
        self.assertEqual(len(kept["rows"]), 2)
        at_the_edge = outlook.build_outlook(rows, elapsed_s=600.0, normal_amps=1825)
        self.assertEqual([r["time"] for r in at_the_edge["rows"]], [AUSTIN_TIMES[1]])
        past = outlook.build_outlook(rows, elapsed_s=601.0, normal_amps=1825)
        self.assertEqual([r["time"] for r in past["rows"]], [AUSTIN_TIMES[1]])

    def test_a_row_with_missing_or_unreadable_lead_minutes_is_kept(self):
        for lead in (None, "soon", True, float("nan"), float("inf"), 10**12):
            with self.subTest(lead=lead):
                model = outlook.build_outlook(
                    [upcoming_row(AUSTIN_TIMES[0], lead_minutes=lead)],
                    elapsed_s=10**6,
                    normal_amps=1825,
                )
                self.assertEqual(len(model["rows"]), 1)

    def test_a_missing_band_number_leaves_range_none(self):
        for column in ("forecast_amps", "forecast_ci_lower_amps", "forecast_ci_upper_amps"):
            with self.subTest(column=column):
                row = upcoming_row(AUSTIN_TIMES[0], **{column: None})
                model = outlook.build_outlook([row], elapsed_s=0, normal_amps=1825)
                self.assertIsNone(model["rows"][0]["range"])

    def test_a_missing_normal_rating_leaves_compared_none(self):
        for normal in (None, 0, "x", True):
            with self.subTest(normal=normal):
                model = outlook.build_outlook(
                    [upcoming_row(AUSTIN_TIMES[0])], elapsed_s=0, normal_amps=normal
                )
                self.assertIsNone(model["rows"][0]["compared"])
                self.assertEqual(model["rows"][0]["predicted"], "2,100 A")

    def test_below_and_same_as_normal_wording(self):
        rows = [
            upcoming_row(AUSTIN_TIMES[0], forecast_amps=1752),
            upcoming_row(AUSTIN_TIMES[1], forecast_amps=1825),
        ]
        model = outlook.build_outlook(rows, elapsed_s=0, normal_amps=1825)
        self.assertEqual(model["rows"][0]["compared"], "4% below normal")
        self.assertEqual(model["rows"][1]["compared"], "Same as normal")
