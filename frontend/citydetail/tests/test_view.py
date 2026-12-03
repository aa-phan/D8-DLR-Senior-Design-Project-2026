"""Server-render tests for the detail page at ``/city/<slug>/`` (plan 01-01).

The app is not yet in the project's ``INSTALLED_APPS`` or ``frontend/frontend/urls.py`` (plan 03
wires both). These tests mount the app's own ``urls.py`` through a test URLconf and add
``citydetail`` to ``INSTALLED_APPS`` so ``APP_DIRS`` finds the templates. The single detail read
``dlrcore.datalayer.get_city_newest`` is Aaron's function (D-01); the tracer does not call it yet.
"""

from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase, override_settings

from citydetail.tests.fixtures import (
    ROW_FALLBACK,
    ROW_FORECAST_COLD_START,
    ROW_FORECAST_FAILED,
    ROW_FORECAST_NULL,
    ROW_FORECAST_PARTIAL,
    ROW_LATE,
    ROW_MISSING_ALL_DRIVERS,
    ROW_MISSING_ONE_DRIVER,
    ROW_POPULATED,
    _fake_newest,
    city_rating_row,
    without,
)
from dlrcore.tests.fixtures import row as latest_row

# citydetail must be installed for APP_DIRS template discovery; it reaches INSTALLED_APPS for real
# in plan 03. The project's apps are listed so the override is additive, not a replacement.
_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "dlrcore",
    "homepage",
    "citydetail",
]


def _card_rows(**overrides):
    """Latest-read rows for the four cities so build_payload places Austin's card.

    ``overrides`` apply to the Austin row only (the card the detail page shows for /city/austin/).
    """
    from dlrcore.tests.fixtures import CITY_KEYS

    rows = []
    for key in CITY_KEYS:
        rows.append(latest_row(key, **overrides) if key == "AUSTIN" else latest_row(key))
    return rows


def _both_reads(detail_row=None):
    """A context manager stubbing both the card read and get_city_newest for a known-slug GET."""
    from contextlib import ExitStack

    stack = ExitStack()
    stack.enter_context(mock.patch("dlrcore.supabase.fetch", return_value=_card_rows()))
    stack.enter_context(
        mock.patch(
            "dlrcore.datalayer.get_city_newest",
            create=True,
            return_value=_fake_newest(row=detail_row or ROW_POPULATED),
        )
    )
    return stack


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class DetailTracerTests(SimpleTestCase):
    """The one proven path: url -> view -> template -> 200 for a known and an unknown slug.

    A known slug now reads the card and get_city_newest (Task 3), so both are stubbed; an unknown
    slug returns before either read and needs no stub.
    """

    def setUp(self):
        cache.clear()

    def test_known_slug_returns_200(self):
        with _both_reads():
            response = self.client.get("/city/austin/")
        self.assertEqual(response.status_code, 200)

    def test_all_four_known_slugs_return_200(self):
        for slug in ("austin", "corpus-christi", "midland", "el-paso"):
            with self.subTest(slug=slug):
                cache.clear()
                with _both_reads():
                    self.assertEqual(self.client.get(f"/city/{slug}/").status_code, 200)

    def test_unknown_slug_returns_200_with_the_empty_state_and_no_card(self):
        response = self.client.get("/city/atlantis/")
        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        self.assertIn("Choose a city", body)
        self.assertNotIn("data-city", body)

    def test_the_detail_page_extends_the_shared_shell(self):
        response = self.client.get("/city/atlantis/")
        self.assertTemplateUsed(response, "citydetail/detail.html")
        self.assertTemplateUsed(response, "dlrcore/base.html")
        body = response.content.decode()
        self.assertTrue(body.startswith("<!DOCTYPE html>"))
        self.assertIn("<title>City details - Line ratings</title>", body)
        self.assertEqual(response.content.decode().count("<h1>Rating details</h1>"), 1)

    def test_the_data_endpoint_route_resolves(self):
        # The body was a {"schema": 1} stub in plan 01; plan 02 fills it (see test_endpoint).
        with _both_reads():
            response = self.client.get("/city/austin/data/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["schema"], 1)


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class DetailSectionsTests(SimpleTestCase):
    """DET-01, DET-02, DET-05, DET-06 rendered server-side with get_city_newest stubbed."""

    def setUp(self):
        cache.clear()

    def get(self, detail_row, *, card_overrides=None, newest_kwargs=None, slug="austin"):
        """GET /city/<slug>/ with the card read and get_city_newest both stubbed."""
        newest = _fake_newest(row=detail_row, **(newest_kwargs or {}))
        with mock.patch("dlrcore.supabase.fetch", return_value=_card_rows(**(card_overrides or {}))):
            with mock.patch(
                "dlrcore.datalayer.get_city_newest", create=True, return_value=newest
            ):
                response = self.client.get(f"/city/{slug}/")
        self.assertEqual(response.status_code, 200)
        return response, response.content.decode()

    def _slice(self, body, start_marker, end_marker):
        return body[body.index(start_marker):body.index(end_marker)]

    def _drivers(self, body):
        return self._slice(body, 'data-detail-section="drivers"', 'data-detail-section="forecast"')

    def _forecast(self, body):
        return self._slice(body, 'data-detail-section="forecast"', 'data-detail-section="history"')

    def _about(self, body):
        return self._slice(body, 'data-detail-section="about"', 'data-detail-section="technical"')

    def _technical(self, body):
        return body[body.index('data-detail-section="technical"'):]

    def _forecast_line(self, forecast_html):
        start = forecast_html.index('data-detail-slot="forecast-line"')
        return forecast_html[start:forecast_html.index("</p>", start)]

    # --- DET-01 drivers ---

    def test_all_three_drivers_render_in_their_units_with_explanations(self):
        _, body = self.get(ROW_POPULATED)
        self.assertIn("86 °F", body)
        self.assertIn("11 mph", body)
        self.assertIn("612 W/m²", body)
        self.assertIn("Hotter air lowers the rating.", body)
        self.assertIn("Wind across the wires cools them and raises the rating.", body)
        self.assertIn("Strong sun heats the wires and lowers the rating.", body)

    def test_a_missing_driver_shows_no_weather_reading_and_no_zero(self):
        _, body = self.get(ROW_MISSING_ONE_DRIVER)
        drivers = self._drivers(body)
        self.assertIn("No weather reading", drivers)
        self.assertIn("11 mph", drivers)
        self.assertNotIn("0 °F", drivers)

    def test_all_three_drivers_missing_shows_a_single_line(self):
        _, body = self.get(ROW_MISSING_ALL_DRIVERS)
        drivers = self._drivers(body)
        self.assertEqual(drivers.count("No weather reading"), 1)
        self.assertNotIn("°F", drivers)
        self.assertNotIn("mph", drivers)

    def test_normal_rating_in_use_shows_the_reason_first_then_weather(self):
        _, body = self.get(
            ROW_FALLBACK,
            card_overrides={"status": "fallback", "fallback_gates": ["G4"], "rating_amps": 1825},
        )
        drivers = self._drivers(body)
        self.assertIn("Reason", drivers)
        self.assertIn("The calculated rating was outside the believable range", drivers)
        self.assertIn("Weather at that time", drivers)
        self.assertLess(drivers.index("Reason"), drivers.index("Weather at that time"))

    # --- DET-02 forecast ---

    def test_ok_not_late_shows_next_hour_with_the_range_and_percentages(self):
        _, body = self.get(ROW_POPULATED)
        forecast = self._forecast(body)
        self.assertIn(
            "Next hour: likely between 1,950 A and 2,250 A (most likely 2,100 A)", forecast
        )
        self.assertIn("above normal", forecast)
        # The fixed safety note (the apostrophe is HTML-escaped to &#x27;).
        self.assertIn("rating fails a safety check, the normal rating applies instead.", forecast)

    def test_ok_late_names_the_hour(self):
        _, body = self.get(ROW_LATE, card_overrides={"age_minutes": 91, "is_stale": True})
        forecast = self._forecast(body)
        self.assertIn("For ", forecast)
        self.assertIn("likely between 1,950 A and 2,250 A (most likely 2,100 A)", forecast)
        self.assertNotIn("Next hour:", forecast)

    def test_cold_start_line_with_no_number(self):
        _, body = self.get(ROW_FORECAST_COLD_START)
        line = self._forecast_line(self._forecast(body))
        self.assertIn("still collecting history", line)
        self.assertFalse(any(ch.isdigit() for ch in line))

    def test_failed_line_with_no_number(self):
        _, body = self.get(ROW_FORECAST_FAILED)
        line = self._forecast_line(self._forecast(body))
        self.assertIn("Next-hour forecast not available this hour.", line)
        self.assertFalse(any(ch.isdigit() for ch in line))

    def test_null_status_line_with_no_number(self):
        _, body = self.get(ROW_FORECAST_NULL)
        line = self._forecast_line(self._forecast(body))
        self.assertIn("Next-hour forecast not available this hour.", line)
        self.assertFalse(any(ch.isdigit() for ch in line))

    def test_partial_ok_shows_the_failed_line_never_a_partial_range(self):
        _, body = self.get(ROW_FORECAST_PARTIAL)
        forecast = self._forecast(body)
        self.assertIn("Next-hour forecast not available this hour.", forecast)
        self.assertNotIn("likely between", forecast)

    # --- DET-05 About ---

    def test_about_equals_rating_basis_character_for_character(self):
        row = city_rating_row(rating_basis="Line one.\nLine two with <b>markup</b>.")
        _, body = self.get(row)
        about = self._about(body)
        self.assertIn("Line one.", about)
        self.assertIn("Line two with &lt;b&gt;markup&lt;/b&gt;.", about)
        self.assertNotIn("<b>markup</b>", about)

    def test_missing_rating_basis_shows_the_dash(self):
        _, body = self.get(without(ROW_POPULATED, "rating_basis"))
        about = self._about(body)
        self.assertIn("No data", about)
        self.assertIn("&mdash;", about)

    # --- DET-06 Technical ---

    def test_technical_is_collapsed_and_lists_all_19_fields(self):
        _, body = self.get(ROW_POPULATED)
        technical = self._technical(body)
        self.assertIn("<details", technical)
        open_tag = technical[technical.index("<details"):technical.index(">", technical.index("<details")) + 1]
        self.assertNotIn("open", open_tag)
        for column in (
            "station_id", "observation_time", "temp_source", "wind_source", "solar_source",
            "wind_speed_ms", "wind_direction_deg", "alerts", "detector_signal", "rating_mw",
            "static_rating_mw", "line_voltage_kv", "power_factor", "forecast_method",
            "forecast_horizon_min", "config_version", "run_id", "pipeline_version", "computed_at",
        ):
            with self.subTest(column=column):
                self.assertIn(f"({column})", technical)
        self.assertEqual(technical.count('data-detail-slot="technical-field"'), 19)

    def test_a_missing_technical_field_shows_the_dash(self):
        _, body = self.get(without(ROW_POPULATED, "line_voltage_kv"))
        technical = self._technical(body)
        row_html = technical[technical.index('data-detail-column="line_voltage_kv"'):]
        row_html = row_html[:row_html.index("</div>")]
        self.assertIn("No data", row_html)
        self.assertIn("&mdash;", row_html)

    # --- data-city hook discipline (RESEARCH Pitfall 9) ---

    def test_exactly_one_data_city_on_a_known_page_and_zero_on_unknown(self):
        _, known = self.get(ROW_POPULATED)
        self.assertEqual(known.count("data-city="), 1)
        with mock.patch("dlrcore.supabase.fetch", return_value=_card_rows()):
            with mock.patch(
                "dlrcore.datalayer.get_city_newest",
                create=True,
                return_value=_fake_newest(row=ROW_POPULATED),
            ):
                unknown = self.client.get("/city/atlantis/").content.decode()
        self.assertEqual(unknown.count("data-city="), 0)

    def test_detail_sections_never_use_data_city(self):
        _, body = self.get(ROW_POPULATED)
        sections = body[body.index('data-detail-section="drivers"'):]
        self.assertNotIn("data-city", sections)

    # --- Details-for / Details-as-of line ---

    def test_details_for_line_on_a_normal_card(self):
        _, body = self.get(ROW_POPULATED)
        self.assertIn("Details for ", self._drivers(body))

    def test_details_as_of_line_on_a_late_card(self):
        _, body = self.get(ROW_LATE, card_overrides={"age_minutes": 91, "is_stale": True})
        self.assertIn("Details as of ", self._drivers(body))

    # --- Stylesheet linked ---

    def test_the_detail_stylesheet_is_linked(self):
        _, body = self.get(ROW_POPULATED)
        self.assertIn("citydetail/detail.css", body)


def _hourly_rows(count=24, newest="2026-12-02T20:00:00+00:00"):
    """``count`` hourly Austin rows ending at ``newest`` (oldest first)."""
    from datetime import datetime, timedelta

    end = datetime.fromisoformat(newest)
    return [
        {
            "valid_time": (end - timedelta(hours=count - 1 - i)).isoformat(),
            "rating_amps": 2150,
            "static_rating_amps": 1825,
            "status": "ok",
        }
        for i in range(count)
    ]


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class HistoryTracerTests(SimpleTestCase):
    """DET-03 tracer: stubbed history read -> pure model -> template -> page (plan 02-01)."""

    def setUp(self):
        cache.clear()

    def get(self, history_result=None):
        """GET /city/austin/ with the card and newest reads stubbed; ``history_result`` None
        leaves ``get_city_history`` absent, as it is until Aaron's function lands."""
        from contextlib import ExitStack

        with ExitStack() as stack:
            stack.enter_context(mock.patch("dlrcore.supabase.fetch", return_value=_card_rows()))
            stack.enter_context(
                mock.patch(
                    "dlrcore.datalayer.get_city_newest",
                    create=True,
                    return_value=_fake_newest(row=ROW_POPULATED),
                )
            )
            if history_result is not None:
                stack.enter_context(
                    mock.patch(
                        "dlrcore.datalayer.get_city_history",
                        create=True,
                        return_value=history_result,
                    )
                )
            response = self.client.get("/city/austin/")
        self.assertEqual(response.status_code, 200)
        return response.content.decode()

    @staticmethod
    def _result(rows):
        from types import SimpleNamespace

        return SimpleNamespace(
            rows=tuple(rows),
            elapsed_s=1.0,
            db_ok=True,
            last_success_utc=None,
            never_had_data=False,
            timed_out=False,
        )

    @staticmethod
    def _window_block(body, tag, window):
        import re

        pattern = rf"<{tag}[^>]*data-history-{'table' if tag == 'table' else 'window'}[^>]*"
        for match in re.finditer(rf"<{tag}\b[^>]*>.*?</{tag}>", body, re.S):
            block = match.group(0)
            if f'data-history-window="{window}"' in block.split(">", 1)[0] and (
                tag == "svg" or "data-history-table" in block.split(">", 1)[0]
            ):
                return block
        raise AssertionError(f"no {tag} for window {window}: {pattern}")

    def test_history_sits_between_forecast_and_about(self):
        body = self.get(self._result(_hourly_rows()))
        forecast = body.index('data-detail-section="forecast"')
        history_at = body.index('data-detail-section="history"')
        about = body.index('data-detail-section="about"')
        self.assertLess(forecast, history_at)
        self.assertLess(history_at, about)
        self.assertEqual(body.count("Rating history</h2>"), 1)

    def test_the_24_hour_chart_draws_one_point_per_row(self):
        rows = _hourly_rows()
        body = self.get(self._result(rows))
        svg = self._window_block(body, "svg", "24h")
        self.assertEqual(svg.count("data-point"), 24)
        self.assertNotIn("<title", svg)
        self.assertNotIn(" id=", svg)

    def test_the_24_hour_table_lists_one_row_per_rating_newest_first(self):
        rows = _hourly_rows()
        body = self.get(self._result(rows))
        table = self._window_block(body, "table", "24h")
        import re

        times = re.findall(r'data-history-row data-time="([^"]+)"', table)
        self.assertEqual(len(times), 24)
        self.assertEqual(times, [row["valid_time"] for row in reversed(rows)])

    def test_the_7_day_blocks_are_hidden_and_the_24_hour_blocks_are_not(self):
        body = self.get(self._result(_hourly_rows()))
        self.assertNotIn(" hidden", self._window_block(body, "svg", "24h").split(">", 1)[0])
        self.assertIn(" hidden", self._window_block(body, "svg", "7d").split(">", 1)[0])

    def test_an_absent_reader_shows_the_unavailable_sentence_and_no_svg(self):
        body = self.get(None)
        start = body.index('data-detail-section="history"')
        history_html = body[start:body.index('data-detail-section="about"')]
        self.assertIn(
            "Details unavailable right now. This page updates automatically when they&#x27;re back.",
            history_html,
        )
        self.assertNotIn("<svg", history_html)
