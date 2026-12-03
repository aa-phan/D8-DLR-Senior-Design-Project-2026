"""Tests for the detail refresh endpoint ``/city/<slug>/data/`` (plan 01-02, DATA-03, D-04/D-05).

The endpoint carries finished display strings, whole-second integers and an opaque ``valid_time``
only. Both database reads are stubbed (``get_city_newest`` is Aaron's function, D-01). The page and
the endpoint share one section composer, so the strings must match what the page shows.
"""

import inspect
import json
from contextlib import ExitStack
from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase, override_settings

from citydetail import views
from citydetail.tests.fixtures import (
    ROW_FALLBACK,
    ROW_FORECAST_COLD_START,
    ROW_MISSING_ALL_DRIVERS,
    ROW_POPULATED,
    _fake_day_ahead,
    _fake_history,
    _fake_newest,
    _fake_status,
    city_rating_row,
)
from citydetail.tests.test_view import _APPS
from citydetail.tests.test_wording import detail_get
from dlrcore.supabase import UpstreamError
from dlrcore.tests.fixtures import ROW_FALLBACK_G4, ROW_LATE_91, ROW_WEATHER_BASED
from dlrcore.tests.test_no_secret_in_output import leaks_in

UNAVAILABLE = "Details unavailable right now. This page updates automatically when they're back."
KEYS = {
    "schema",
    "refresh_after_s",
    "valid_time",
    "available",
    "note",
    "unavailable_text",
    "details_time",
    "missing",
    "drivers",
    "forecast",
    "about",
    "technical",
}


def data_get(
    client,
    *,
    card_rows=None,
    card_error=None,
    newest=None,
    history=None,
    upcoming=None,
    status=None,
    slug="austin",
    method="get",
):
    """One request to ``/city/<slug>/data/`` with the card read and every detail read stubbed.

    ``get_city_newest``, ``get_city_history``, ``get_day_ahead_upcoming`` and
    ``get_day_ahead_status`` are each patched (``create=True``) with an explicit envelope, so no
    unstubbed read ever runs (RESEARCH Pitfall 13). Pass an envelope to override a default.
    """
    cache.clear()
    fetch = (
        {"side_effect": UpstreamError(card_error)}
        if card_error
        else {"return_value": card_rows if card_rows is not None else [ROW_WEATHER_BASED]}
    )
    with ExitStack() as stack:
        stack.enter_context(mock.patch("dlrcore.supabase.fetch", **fetch))
        stack.enter_context(
            mock.patch(
                "dlrcore.datalayer.get_city_newest",
                create=True,
                return_value=newest if newest is not None else _fake_newest(row=ROW_POPULATED),
            )
        )
        for name, result in (
            ("get_city_history", history if history is not None else _fake_history()),
            (
                "get_day_ahead_upcoming",
                upcoming if upcoming is not None else _fake_day_ahead(),
            ),
            ("get_day_ahead_status", status if status is not None else _fake_status()),
        ):
            stack.enter_context(
                mock.patch(f"dlrcore.datalayer.{name}", create=True, return_value=result)
            )
        return getattr(client, method)(f"/city/{slug}/data/")


def body_of(response):
    return json.loads(response.content)


def strings_in(value):
    """Every leaf of a JSON value."""
    if isinstance(value, dict):
        for item in value.values():
            yield from strings_in(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings_in(item)
    else:
        yield value


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class DetailEndpointContractTests(SimpleTestCase):
    def test_a_healthy_read_returns_200_json_with_the_full_shape(self):
        response = data_get(self.client)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/json")
        body = body_of(response)
        self.assertEqual(set(body), KEYS)
        self.assertEqual(body["schema"], 1)
        self.assertIs(body["available"], True)
        self.assertIsInstance(body["valid_time"], str)
        self.assertIsNone(body["note"])
        self.assertIsNone(body["unavailable_text"])

    def test_refresh_after_s_is_a_whole_second_integer_of_at_least_60(self):
        body = body_of(data_get(self.client))
        self.assertIs(type(body["refresh_after_s"]), int)
        self.assertEqual(body["refresh_after_s"], 120)

    @override_settings(DLR_REFRESH_S=10)
    def test_refresh_after_s_is_never_below_60(self):
        self.assertEqual(body_of(data_get(self.client))["refresh_after_s"], 60)

    @override_settings(DLR_REFRESH_S=300)
    def test_refresh_after_s_follows_the_setting(self):
        self.assertEqual(body_of(data_get(self.client))["refresh_after_s"], 300)

    def test_valid_time_is_the_rows_value_as_an_opaque_string(self):
        body = body_of(data_get(self.client))
        self.assertEqual(body["valid_time"], ROW_POPULATED["valid_time"])
        other = city_rating_row(valid_time="2026-11-27T21:00:00+00:00")
        changed = body_of(data_get(self.client, newest=_fake_newest(row=other)))
        self.assertNotEqual(changed["valid_time"], body["valid_time"])

    def test_every_value_is_a_finished_string_never_a_raw_number(self):
        body = body_of(data_get(self.client))
        seen_numbers = {
            key: value
            for key, value in body.items()
            if isinstance(value, (int, float)) and not isinstance(value, bool)
        }
        # The only numbers in the whole response are the two whole-second integers.
        self.assertEqual(set(seen_numbers), {"schema", "refresh_after_s"})
        for leaf in strings_in({k: v for k, v in body.items() if k not in seen_numbers}):
            self.assertTrue(
                leaf is None or isinstance(leaf, (str, bool)),
                f"a raw value reached the response: {leaf!r}",
            )

    def test_the_sections_carry_the_finished_strings(self):
        body = body_of(data_get(self.client))
        self.assertEqual(body["details_time"].split(" ")[:2], ["Details", "for"])
        self.assertEqual(body["about"], ROW_POPULATED["rating_basis"])
        rows = body["drivers"]["rows"]
        self.assertEqual([r["name"] for r in rows][0], "Air temperature")
        self.assertEqual(rows[0]["value"], "86 °F")
        self.assertEqual(rows[1]["value"], "11 mph")
        self.assertEqual(rows[2]["value"], "612 W/m²")
        self.assertTrue(body["forecast"]["line"].startswith("Next hour: likely between"))
        self.assertTrue(body["forecast"]["percent_line"].startswith("That is "))
        self.assertTrue(body["forecast"]["note"])
        fields = [f for g in body["technical"] for f in g["fields"]]
        self.assertEqual(len(fields), 22)
        self.assertEqual(len(body["technical"]), 6)
        by_column = {f["column"]: f for f in fields}
        self.assertEqual(by_column["station_id"]["value"], "KAUS")
        self.assertEqual(by_column["station_id"]["column_label"], "(station_id)")

    def test_a_missing_value_is_null_and_the_missing_marks_are_sent(self):
        row = city_rating_row(station_id=None)
        body = body_of(data_get(self.client, newest=_fake_newest(row=row)))
        fields = {f["column"]: f for g in body["technical"] for f in g["fields"]}
        self.assertIsNone(fields["station_id"]["value"])
        self.assertEqual(body["missing"], {"mark": "—", "label": "No data"})

    def test_all_drivers_missing_sends_one_no_weather_line_and_no_rows(self):
        body = body_of(data_get(self.client, newest=_fake_newest(row=ROW_MISSING_ALL_DRIVERS)))
        self.assertEqual(body["drivers"]["no_weather"], "No weather reading")
        self.assertEqual(body["drivers"]["rows"], [])

    def test_one_missing_driver_says_no_weather_reading_never_zero(self):
        row = city_rating_row(air_temp_c=None)
        body = body_of(data_get(self.client, newest=_fake_newest(row=row)))
        self.assertIsNone(body["drivers"]["no_weather"])
        self.assertEqual(body["drivers"]["rows"][0]["value"], "No weather reading")

    def test_a_forecast_with_no_number_carries_no_percentage_line(self):
        body = body_of(data_get(self.client, newest=_fake_newest(row=ROW_FORECAST_COLD_START)))
        self.assertIsNone(body["forecast"]["percent_line"])
        self.assertIn("still collecting history", body["forecast"]["line"])

    def test_normal_rating_in_use_sends_the_reason_lines_first(self):
        body = body_of(
            data_get(
                self.client,
                card_rows=[ROW_FALLBACK_G4],
                newest=_fake_newest(row=ROW_FALLBACK),
            )
        )
        self.assertEqual(body["drivers"]["reason_label"], "Reason")
        self.assertEqual(body["drivers"]["weather_label"], "Weather at that time")
        self.assertTrue(body["drivers"]["reasons"])
        self.assertTrue(all(isinstance(line, str) for line in body["drivers"]["reasons"]))

    def test_a_rating_that_is_not_in_normal_use_sends_no_reason_block(self):
        body = body_of(data_get(self.client))
        self.assertIsNone(body["drivers"]["reason_label"])
        self.assertEqual(body["drivers"]["reasons"], [])


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class DetailEndpointStateTests(SimpleTestCase):
    def test_a_never_succeeded_detail_read_is_unavailable_with_the_notice(self):
        newest = _fake_newest(row=None, db_ok=False, never_had_data=True)
        response = data_get(self.client, newest=newest)
        self.assertEqual(response.status_code, 200)
        body = body_of(response)
        self.assertIs(body["available"], False)
        self.assertEqual(body["unavailable_text"], UNAVAILABLE)
        self.assertIsNone(body["valid_time"])
        for name in ("drivers", "forecast", "about", "technical"):
            self.assertIsNone(body[name])

    def test_a_detail_only_failure_keeps_the_values_and_says_as_of(self):
        newest = _fake_newest(row=ROW_POPULATED, db_ok=False)
        body = body_of(data_get(self.client, newest=newest))
        self.assertIs(body["available"], True)
        self.assertTrue(body["details_time"].startswith("Details as of "))
        self.assertTrue(body["note"].startswith("Can't refresh these details right now"))
        self.assertEqual(body["valid_time"], ROW_POPULATED["valid_time"])
        self.assertEqual(body["about"], ROW_POPULATED["rating_basis"])

    def test_a_detail_only_failure_does_not_fire_the_card_banner(self):
        # The shared banner reads only the card read; the note slot carries this case.
        page = detail_get(
            self.client, newest=_fake_newest(row=ROW_POPULATED, db_ok=False)
        ).content.decode()
        self.assertNotIn("data-banner-kind", page)
        self.assertIn("Can&#x27;t refresh these details right now", page)

    def test_a_late_card_sends_the_late_note_and_as_of(self):
        body = body_of(data_get(self.client, card_rows=[ROW_LATE_91]))
        self.assertTrue(body["note"].startswith("This rating is late."))
        self.assertTrue(body["details_time"].startswith("Details as of "))

    def test_a_failed_card_read_still_answers_200(self):
        response = data_get(self.client, card_error="connection")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(body_of(response)), KEYS)

    def test_an_unknown_slug_is_200_and_unavailable_without_reading_anything(self):
        with mock.patch("dlrcore.supabase.fetch") as fetch, mock.patch(
            "dlrcore.datalayer.get_city_newest", create=True
        ) as newest:
            response = self.client.get("/city/atlantis/data/")
        self.assertEqual(response.status_code, 200)
        body = body_of(response)
        self.assertEqual(set(body), KEYS)
        self.assertIs(body["available"], False)
        self.assertIsNone(body["valid_time"])
        fetch.assert_not_called()
        newest.assert_not_called()


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class DetailEndpointMethodAndLeakTests(SimpleTestCase):
    def test_post_is_405(self):
        self.assertEqual(data_get(self.client, method="post").status_code, 405)

    def test_put_and_delete_are_405(self):
        for method in ("put", "delete"):
            with self.subTest(method=method):
                self.assertEqual(data_get(self.client, method=method).status_code, 405)

    def test_the_response_is_never_cached(self):
        control = data_get(self.client)["Cache-Control"]
        self.assertIn("no-cache", control)
        self.assertIn("no-store", control)

    def test_the_endpoint_leaks_no_key_or_host_in_any_state(self):
        states = (
            {},
            {"newest": _fake_newest(row=None, db_ok=False, never_had_data=True)},
            {"newest": _fake_newest(row=ROW_POPULATED, db_ok=False)},
            {"card_error": "connection"},
            {"slug": "atlantis"},
        )
        for kwargs in states:
            with self.subTest(state=sorted(kwargs)):
                self.assertEqual(leaks_in(data_get(self.client, **kwargs)), [])


class SharedComposerTests(SimpleTestCase):
    """The page and the endpoint use ONE section composer, so their wording cannot drift."""

    def test_both_views_call_the_same_composer(self):
        for view in (views.city_detail, views.city_detail_data):
            with self.subTest(view=view.__name__):
                source = inspect.getsource(inspect.unwrap(view))
                self.assertIn("_compose_sections(", source)
                self.assertIn("_read_card(", source)

    def test_the_wording_literals_live_in_one_place(self):
        source = inspect.getsource(views)
        for literal in (
            "Details unavailable right now.",
            "Can't refresh these details right now.",
            "This rating is late.",
        ):
            with self.subTest(literal=literal):
                self.assertEqual(source.count(literal), 1)


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class PageAndEndpointAgreeTests(SimpleTestCase):
    """The endpoint's section strings equal the strings the server-rendered page shows."""

    def test_the_same_strings_appear_in_the_page(self):
        import html

        page = html.unescape(detail_get(self.client).content.decode())
        body = body_of(data_get(self.client))
        self.assertIn(body["details_time"], page)
        self.assertIn(body["about"], page)
        self.assertIn(body["forecast"]["line"], page)
        self.assertIn(body["forecast"]["percent_line"], page)
        self.assertIn(body["forecast"]["note"], page)
        for row in body["drivers"]["rows"]:
            self.assertIn(row["value"], page)
            self.assertIn(row["explanation"], page)
        for group in body["technical"]:
            for field in group["fields"]:
                self.assertIn(field["label"], page)
                if field["value"] is not None:
                    self.assertIn(field["value"], page)
