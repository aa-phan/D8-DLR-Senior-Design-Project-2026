from unittest import mock

from django.core.cache import cache
from django.test import TestCase

from dlrcore.datalayer import LATEST_SELECT
from dlrcore.states import CITIES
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
            {"schema", "refresh_after_s", "generated_display", "database", "cities"},
        )
        self.assertEqual(
            set(payload["database"]), {"reachable", "never_had_data", "last_success_display"}
        )
        self.assertEqual(
            set(payload["cities"][0]),
            {
                "key", "name", "state", "role", "label", "headline", "amps_line", "reasons",
                "age_prefix", "age_s", "age_text", "age_line", "late_in_s",
                "current_until_display", "is_provisional", "announce", "late",
            },
        )
        self.assertEqual(
            set(payload["cities"][0]["late"]),
            {"state", "role", "label", "headline", "amps_line", "age_prefix", "announce"},
        )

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
