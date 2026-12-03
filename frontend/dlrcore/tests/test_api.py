import json
from datetime import datetime, timezone
from unittest import mock

from django.conf import settings
from django.core.cache import cache
from django.test import SimpleTestCase, TestCase

from dlrcore.datalayer import LATEST_SELECT, LatestRatings
from dlrcore.payload import banner_for, build_payload, build_unavailable_payload
from dlrcore.states import CITIES
from dlrcore.supabase import UpstreamError
from dlrcore.tests import fixtures as fx
from dlrcore.tests.fixtures import ROW_FALLBACK_G4

AUSTIN_ROW = {
    "city": "AUSTIN",
    "valid_time": "2026-11-26T19:00:00+00:00",
    "rating_amps": 2150,
    "static_rating_amps": 1825,
    "status": "ok",
    "fallback_gates": [],
    "exhausted": False,
    "age_minutes": 12,
    "is_stale": False,
    "is_provisional": True,
}


def fake_response(rows):
    response = mock.MagicMock()
    response.json.return_value = rows
    response.raise_for_status.return_value = None
    return response


class ApiTracerTests(TestCase):
    """One database answer travels client, data layer, state function and builder to the JSON."""

    def setUp(self):
        cache.clear()

    def test_get_returns_schema_1_payload_for_four_cities(self):
        with mock.patch("dlrcore.supabase.requests.Session.get") as get:
            get.return_value = fake_response([dict(AUSTIN_ROW)])
            response = self.client.get("/api/ratings/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response["Cache-Control"])
        payload = response.json()
        self.assertEqual(payload["schema"], 1)
        self.assertEqual([c["key"] for c in payload["cities"]], [k for k, _ in CITIES])

        austin, *others = payload["cities"]
        self.assertEqual(austin["state"], "weather_based")
        self.assertEqual(austin["headline"], "+18% above normal")
        self.assertEqual(austin["amps_line"], "2,150 A per wire · normal 1,825 A")
        for city in others:
            self.assertEqual(city["state"], "data_late")
            self.assertEqual(city["age_text"], "No rating received yet")

        self.assertEqual(get.call_count, 1)
        self.assertEqual(set(get.call_args.kwargs["headers"]), {"apikey", "Accept"})
        self.assertEqual(get.call_args.kwargs["params"]["select"], LATEST_SELECT)

    def test_payload_has_every_schema_1_key(self):
        with mock.patch("dlrcore.supabase.requests.Session.get") as get:
            get.return_value = fake_response([dict(AUSTIN_ROW)])
            payload = self.client.get("/api/ratings/").json()

        self.assertEqual(
            set(payload),
            {"schema", "refresh_after_s", "generated_display", "database", "cities", "summary"},
        )
        self.assertEqual(
            set(payload["database"]), {"reachable", "never_had_data", "last_success_display"}
        )
        self.assertEqual(
            set(payload["cities"][0]),
            {
                "key", "name", "state", "role", "label", "headline", "headline_figure",
                "headline_words", "amps_line", "reasons",
                "age_prefix", "age_s", "age_text", "age_line", "late_in_s",
                "current_until_display", "is_provisional", "announce", "late",
            },
        )
        self.assertEqual(
            set(payload["cities"][0]["late"]),
            {
                "state", "role", "label", "headline", "headline_figure", "headline_words",
                "amps_line", "age_prefix", "announce",
            },
        )
        self.assertEqual(set(payload["summary"]), {"count", "named"})
        for group in payload["summary"].values():
            for item in group:
                self.assertEqual(set(item), {"state", "label"})

    def test_post_is_not_allowed(self):
        response = self.client.post("/api/ratings/")
        self.assertEqual(response.status_code, 405)

    def test_query_parameter_changes_nothing_and_adds_no_request(self):
        with mock.patch("dlrcore.supabase.requests.Session.get") as get:
            get.return_value = fake_response([dict(AUSTIN_ROW)])
            first = self.client.get("/api/ratings/")
            second = self.client.get("/api/ratings/?city=AUSTIN")

        self.assertEqual(get.call_count, 1)
        self.assertEqual(len(second.json()["cities"]), 4)
        self.assertEqual(
            [c["key"] for c in first.json()["cities"]],
            [c["key"] for c in second.json()["cities"]],
        )


def _strings(value):
    """Every string value (not key) in a nested JSON structure."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _strings(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _strings(item)


class FallbackReachesJsonTests(TestCase):
    """STA-03, defect V4: a fallback row that is not late shows Normal rating in use."""

    def setUp(self):
        cache.clear()

    def _austin(self):
        with mock.patch("dlrcore.supabase.fetch") as fetch:
            fetch.return_value = [dict(ROW_FALLBACK_G4)]
            return self.client.get("/api/ratings/").json()["cities"][0]

    def test_fallback_g4_is_normal_rating_in_use_with_its_plain_reason(self):
        austin = self._austin()
        self.assertEqual(austin["state"], "normal_in_use")
        self.assertEqual(austin["role"], "neutral")
        self.assertEqual(austin["label"], "Normal rating in use")
        self.assertEqual(austin["headline"], "At normal rating")
        self.assertEqual(austin["amps_line"], "1,825 A per wire")
        self.assertEqual(
            austin["reasons"], ["The calculated rating was outside the believable range"]
        )

    def test_late_variant_shows_normal_rating_only(self):
        late = self._austin()["late"]
        self.assertEqual(late["label"], "Data late")
        self.assertEqual(late["headline"], "Use normal rating")
        self.assertEqual(late["amps_line"], "1,825 A per wire")

    def test_no_internal_word_reaches_the_entry(self):
        austin = self._austin()
        for text in _strings(austin):
            for word in ("G4", "fallback", "dynamic", "static"):
                self.assertNotIn(word, text)


NOW = datetime(2026, 11, 26, 20, 5, tzinfo=timezone.utc)  # 2:05 PM CST
LAST_OK = datetime(2026, 11, 26, 19, 55, tzinfo=timezone.utc)  # 1:55 PM CST


def answer(rows, *, elapsed_s=0.0, db_ok=True, never_had_data=False):
    """A data layer result holding the given rows (one per city) without touching the cache."""
    return LatestRatings(
        rows_by_city={r["city"]: r for r in rows},
        elapsed_s=elapsed_s,
        db_ok=db_ok,
        last_success_utc=None if never_had_data else LAST_OK,
        never_had_data=never_had_data,
        timed_out=False,
    )


def austin(rows=None, **kwargs):
    return build_payload(answer(rows or [], **kwargs), now_utc=NOW)["cities"][0]


class PayloadStringTests(SimpleTestCase):
    """The browser script composes no wording: every string arrives in the payload (DATA-07)."""

    def test_age_line_for_a_fresh_row(self):
        self.assertEqual(austin([fx.ROW_WEATHER_BASED])["age_line"], "Updated 12 min ago")

    def test_age_line_moves_with_elapsed_time(self):
        self.assertEqual(
            austin([fx.ROW_WEATHER_BASED], elapsed_s=125)["age_line"], "Updated 14 min ago"
        )

    def test_age_line_for_a_late_row(self):
        late = fx.row(age_minutes=190, is_stale=True)
        self.assertEqual(austin([late])["age_line"], "Last updated 3 h 10 min ago")

    def test_age_line_for_no_row_and_for_a_missing_age(self):
        self.assertEqual(austin([])["age_line"], "No rating received yet")
        self.assertIsNone(austin([fx.ROW_AGE_NULL])["age_line"])

    def test_age_line_for_never_had_data_is_the_unavailable_sentence(self):
        entry = austin([], db_ok=False, never_had_data=True)
        self.assertEqual(
            entry["age_line"],
            "Can't show a rating for Austin right now. "
            "This page updates automatically when the rating is back.",
        )

    def test_age_text_is_fixed_text_only(self):
        self.assertIsNone(austin([fx.ROW_WEATHER_BASED])["age_text"])
        self.assertIsNone(austin([fx.ROW_LATE_91])["age_text"])
        self.assertEqual(austin([])["age_text"], "No rating received yet")

    def test_announce_for_each_state(self):
        for rows, kwargs, expected in (
            (
                [fx.ROW_WEATHER_BASED], {},
                "Austin, weather-based rating, 18% above normal, updated 12 minutes ago",
            ),
            (
                [fx.ROW_BELOW_NORMAL], {},
                "Austin, below normal, 18% below normal, updated 12 minutes ago",
            ),
            (
                [fx.ROW_SAME_AS_NORMAL], {},
                "Austin, weather-based rating, same as normal, updated 12 minutes ago",
            ),
            (
                [fx.ROW_FALLBACK_G4], {},
                "Austin, normal rating in use, at normal rating, updated 12 minutes ago",
            ),
            (
                [fx.row(age_minutes=190, is_stale=True)], {},
                "Austin, data late, use normal rating, last updated 3 hours 10 minutes ago",
            ),
            ([], {}, "Austin, data late, use normal rating, no rating received yet"),
            (
                [], {"db_ok": False, "never_had_data": True},
                "Austin, data unavailable, use normal rating",
            ),
            ([fx.ROW_AGE_NULL], {}, "Austin, data late, use normal rating"),
        ):
            with self.subTest(expected=expected):
                self.assertEqual(austin(rows, **kwargs)["announce"], expected)

    def test_late_announce_names_the_late_state_only(self):
        for rows in ([fx.ROW_WEATHER_BASED], [fx.ROW_LATE_91], []):
            self.assertEqual(
                austin(rows)["late"]["announce"], "Austin, data late, use normal rating"
            )

    def test_late_variant_carries_the_late_strings(self):
        late = austin([fx.ROW_WEATHER_BASED])["late"]
        self.assertEqual(late["state"], "data_late")
        self.assertEqual(late["role"], "caution")
        self.assertEqual(late["label"], "Data late")
        self.assertEqual(late["headline"], "Use normal rating")
        self.assertEqual(late["amps_line"], "1,825 A per wire")
        self.assertEqual(late["age_prefix"], "Last updated")

    def test_current_until_display(self):
        self.assertEqual(austin([fx.ROW_WEATHER_BASED])["current_until_display"], "2:30 PM CST")
        row = fx.row(valid_time="2026-11-11T20:00:00+00:00")
        self.assertEqual(austin([row])["current_until_display"], "3:30 PM CST")
        self.assertIsNone(austin([fx.ROW_LATE_91])["current_until_display"])
        self.assertIsNone(austin([])["current_until_display"])
        self.assertIsNone(austin([], db_ok=False, never_had_data=True)["current_until_display"])

    def test_provisional_flag(self):
        self.assertIs(austin([fx.ROW_PROVISIONAL])["is_provisional"], True)
        self.assertIs(austin([fx.ROW_WEATHER_BASED])["is_provisional"], False)

    def test_reasons_are_plain_lines(self):
        entry = austin([fx.ROW_FALLBACK_G4_G1])
        self.assertEqual(
            entry["reasons"],
            [
                "Weather sensor did not report in time",
                "The calculated rating was outside the believable range",
            ],
        )

    def test_late_entry_carries_no_weather_based_value(self):
        for rows in ([fx.ROW_LATE_91], [fx.ROW_STALE_FLAG_SMALL_AGE], [fx.ROW_STATUS_UNKNOWN]):
            entry = austin(rows)
            self.assertEqual(entry["state"], "data_late")
            self.assertEqual(entry["amps_line"], "1,825 A per wire")
            self.assertNotIn("2,150", json.dumps(entry))
            self.assertNotIn("18%", json.dumps(entry))


class PayloadDatabaseTests(SimpleTestCase):
    def test_database_block_and_generated_time(self):
        payload = build_payload(answer([fx.ROW_WEATHER_BASED]), now_utc=NOW)
        self.assertEqual(payload["generated_display"], "2:05 PM CST")
        self.assertEqual(
            payload["database"],
            {"reachable": True, "never_had_data": False, "last_success_display": "1:55 PM CST"},
        )

    def test_banner_none_when_reachable(self):
        payload = build_payload(answer([fx.ROW_WEATHER_BASED]), now_utc=NOW)
        self.assertIsNone(banner_for(payload))

    def test_banner_database_with_the_last_success_time(self):
        payload = build_payload(answer([fx.ROW_WEATHER_BASED], db_ok=False), now_utc=NOW)
        self.assertEqual(banner_for(payload), {"kind": "database", "time": "1:55 PM CST"})

    def test_banner_never_has_no_time(self):
        payload = build_payload(answer([], db_ok=False, never_had_data=True), now_utc=NOW)
        self.assertIsNone(payload["database"]["last_success_display"])
        self.assertEqual(banner_for(payload), {"kind": "never", "time": None})

    def test_banner_never_wins_over_a_failed_database(self):
        payload = {
            "database": {"reachable": False, "never_had_data": True, "last_success_display": None}
        }
        self.assertEqual(banner_for(payload), {"kind": "never", "time": None})

    def test_banner_without_any_time_is_never_rather_than_a_blank_time(self):
        payload = {
            "database": {"reachable": False, "never_had_data": False, "last_success_display": None}
        }
        self.assertEqual(banner_for(payload), {"kind": "never", "time": None})

    def test_generated_display_defaults_to_the_current_time(self):
        payload = build_payload(answer([]))
        self.assertRegex(payload["generated_display"], r"^\d{1,2}:\d{2} (AM|PM) C[SD]T$")


class PayloadBoundaryTests(SimpleTestCase):
    """DATA-06, DATA-07, DATA-08 at the payload level."""

    def test_always_four_entries_in_fixed_order(self):
        for rows in ([], [fx.row("MIDLAND")], fx.rows_three_cities(), fx.rows_all_four()):
            payload = build_payload(answer(rows), now_utc=NOW)
            self.assertEqual([c["key"] for c in payload["cities"]], [k for k, _ in CITIES])
            self.assertEqual(
                [c["name"] for c in payload["cities"]],
                ["Austin", "Corpus Christi", "Midland", "El Paso"],
            )

    def test_three_cities_show_the_fourth_as_late_with_a_dash(self):
        cities = build_payload(answer(fx.rows_three_cities()), now_utc=NOW)["cities"]
        self.assertEqual(
            [c["state"] for c in cities[:3]], ["weather_based", "below_normal", "weather_based"]
        )
        self.assertEqual(cities[3]["state"], "data_late")
        self.assertIsNone(cities[3]["amps_line"])
        self.assertEqual(cities[3]["age_text"], "No rating received yet")

    def test_zero_rows_show_four_late_cities(self):
        cities = build_payload(answer([]), now_utc=NOW)["cities"]
        self.assertEqual({c["state"] for c in cities}, {"data_late"})
        self.assertEqual({c["age_line"] for c in cities}, {"No rating received yet"})

    def test_a_row_for_an_unknown_city_is_ignored(self):
        with_extra = fx.rows_three_cities() + [fx.row("DALLAS", rating_amps=5000)]
        self.assertEqual(
            build_payload(answer(with_extra), now_utc=NOW),
            build_payload(answer(fx.rows_three_cities()), now_utc=NOW),
        )

    def test_each_entry_comes_from_its_own_row_alone(self):
        rows = [
            fx.row("AUSTIN", rating_amps=2150, static_rating_amps=1825),
            fx.row("CORPUS_CHRISTI", rating_amps=1500, static_rating_amps=1825),
            dict(fx.ROW_FALLBACK_G4, city="MIDLAND"),
            fx.row("EL_PASO", rating_amps=2000, static_rating_amps=2200),
        ]
        cities = build_payload(answer(rows), now_utc=NOW)["cities"]
        self.assertEqual(
            [c["headline"] for c in cities],
            ["+18% above normal", "18% below normal", "At normal rating", "9% below normal"],
        )
        self.assertEqual(
            [c["amps_line"] for c in cities],
            [
                "2,150 A per wire · normal 1,825 A",
                "1,500 A per wire · normal 1,825 A",
                "1,825 A per wire",
                "2,000 A per wire · normal 2,200 A",
            ],
        )

    def test_the_shared_four_city_fixture_matches_per_row_arithmetic(self):
        cities = build_payload(answer(fx.rows_all_four()), now_utc=NOW)["cities"]
        self.assertEqual(
            [c["headline"] for c in cities],
            ["+18% above normal", "18% below normal", "Same as normal", "+10% above normal"],
        )

    def test_unknown_columns_change_nothing(self):
        self.assertEqual(
            build_payload(answer([fx.ROW_EXTRA_COLUMN]), now_utc=NOW),
            build_payload(answer([fx.ROW_WEATHER_BASED]), now_utc=NOW),
        )

    def test_the_payload_holds_only_four_kinds_of_number_and_never_the_key(self):
        rows = fx.rows_all_four()[:2] + [dict(fx.ROW_FALLBACK_G4, city="MIDLAND")]
        payload = build_payload(answer(rows), now_utc=NOW)
        numbers = []

        def walk(value, name):
            if isinstance(value, bool):
                return
            if isinstance(value, (int, float)):
                numbers.append(name)
            elif isinstance(value, dict):
                for key, item in value.items():
                    walk(item, key)
            elif isinstance(value, list):
                for item in value:
                    walk(item, name)

        walk(payload, "payload")
        self.assertEqual(set(numbers), {"schema", "refresh_after_s", "age_s", "late_in_s"})
        self.assertNotIn(settings.SUPABASE_PUBLISHABLE_KEY, json.dumps(payload))


class PayloadThroughTheEndpointTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_an_extra_column_gives_the_same_json_through_the_endpoint(self):
        with mock.patch("dlrcore.supabase.fetch") as fetch:
            fetch.return_value = [dict(fx.ROW_WEATHER_BASED)]
            plain = self.client.get("/api/ratings/").json()
        cache.clear()
        with mock.patch("dlrcore.supabase.fetch") as fetch:
            fetch.return_value = [dict(fx.ROW_EXTRA_COLUMN)]
            extra = self.client.get("/api/ratings/").json()
        self.assertEqual(plain["cities"], extra["cities"])

    def test_a_failed_database_with_nothing_cached_gives_data_unavailable(self):
        with mock.patch("dlrcore.supabase.fetch") as fetch:
            fetch.side_effect = UpstreamError("timeout")
            payload = self.client.get("/api/ratings/").json()
        self.assertEqual({c["state"] for c in payload["cities"]}, {"data_unavailable"})
        self.assertEqual(banner_for(payload), {"kind": "never", "time": None})


class OverviewContractThroughTheEndpointTests(TestCase):
    """D-08, D-14, D-17: the headline split and the summary block reach the JSON (schema 1)."""

    def setUp(self):
        cache.clear()

    def _payload(self, rows):
        with mock.patch("dlrcore.supabase.fetch") as fetch:
            fetch.return_value = rows
            return self.client.get("/api/ratings/").json()

    def test_headline_split_for_each_state(self):
        cities = self._payload(fx.rows_all_states())["cities"]
        self.assertEqual(
            [(c["state"], c["headline_figure"], c["headline_words"]) for c in cities],
            [
                ("weather_based", "+18%", "above normal"),
                ("below_normal", "18%", "below normal"),
                ("normal_in_use", "At normal rating", None),
                ("data_late", "Use normal rating", None),
            ],
        )
        for city in cities:
            with self.subTest(city=city["key"]):
                self.assertEqual(city["late"]["headline_figure"], "Use normal rating")
                self.assertIsNone(city["late"]["headline_words"])

    def test_same_as_normal_is_word_only(self):
        rows = [fx.row("AUSTIN", rating_amps=1824)]
        austin = self._payload(rows)["cities"][0]
        self.assertEqual(austin["headline"], "Same as normal")
        self.assertEqual(austin["headline_figure"], "Same as normal")
        self.assertIsNone(austin["headline_words"])

    def test_the_summary_block_is_the_d17_order(self):
        summary = self._payload(fx.rows_all_states())["summary"]
        self.assertEqual(
            summary["count"],
            [
                {"state": "weather_based", "label": "weather-based"},
                {"state": "below_normal", "label": "below normal"},
                {"state": "normal_in_use", "label": "normal rating in use"},
                {"state": "data_late", "label": "data late"},
                {"state": "data_unavailable", "label": "data unavailable"},
            ],
        )
        self.assertEqual(
            summary["named"],
            [
                {"state": "data_late", "label": "Data late"},
                {"state": "below_normal", "label": "Below normal"},
            ],
        )

    def test_the_summary_block_carries_no_number(self):
        summary = self._payload(fx.rows_all_states())["summary"]
        self.assertNotRegex(json.dumps(summary), r"\d")

    def test_a_caller_that_changes_its_payload_cannot_change_the_next_one(self):
        first = build_unavailable_payload()
        first["summary"]["count"].clear()
        first["summary"]["named"][0]["label"] = "changed"
        again = build_unavailable_payload()
        self.assertEqual(len(again["summary"]["count"]), 5)
        self.assertEqual(again["summary"]["named"][0]["label"], "Data late")

    def test_the_unavailable_payload_carries_the_new_keys(self):
        payload = build_unavailable_payload()
        self.assertEqual(set(payload["summary"]), {"count", "named"})
        for entry in payload["cities"]:
            with self.subTest(city=entry["key"]):
                self.assertIn("headline_figure", entry)
                self.assertIn("headline_words", entry)
                self.assertIn("headline_figure", entry["late"])
                self.assertIn("headline_words", entry["late"])
