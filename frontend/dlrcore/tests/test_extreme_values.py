"""Gap truth 8 (01-VERIFICATION.md, WR-03): extreme numbers and timestamps in one row never take a page down (SW-NF1)."""

from datetime import datetime, timezone
from unittest import mock

from django.core.cache import cache
from django.test import TestCase

from dlrcore import states as states_module
from dlrcore.datalayer import LatestRatings
from dlrcore.payload import build_payload
from dlrcore.tests import fixtures as fx
from homepage.tests import panel_of, parse, slot

BAD_CITY = "MIDLAND"

# What the other three cities show while MIDLAND's row is poisoned.
OTHERS = {
    "AUSTIN": ("weather_based", "+18% above normal"),
    "CORPUS_CHRISTI": ("below_normal", "18% below normal"),
    "EL_PASO": ("weather_based", "+10% above normal"),
}
DISPLAY_NAMES = {
    "AUSTIN": "Austin",
    "CORPUS_CHRISTI": "Corpus Christi",
    "MIDLAND": "Midland",
    "EL_PASO": "El Paso",
}


def rows_with_bad_midland(**overrides):
    """The four fresh rows with MIDLAND's row replaced (rating_amps 1825 unless overridden)."""
    rows = [r for r in fx.rows_all_four() if r["city"] != BAD_CITY]
    rows.append(fx.row(BAD_CITY, **overrides))
    return rows


def entries_by_key(payload):
    return {entry["key"]: entry for entry in payload["cities"]}


class ApiExtremeTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_rating_1e29_in_one_row(self):
        with mock.patch(
            "dlrcore.supabase.fetch", return_value=rows_with_bad_midland(rating_amps=1e29)
        ):
            response = self.client.get("/api/ratings/")
        self.assertEqual(response.status_code, 200)
        entries = entries_by_key(response.json())

        midland = entries[BAD_CITY]
        self.assertEqual(midland["state"], "data_late")
        self.assertEqual(midland["headline"], "Use normal rating")
        self.assertEqual(midland["amps_line"], "1,825 A per wire")
        for key, (state, headline) in OTHERS.items():
            self.assertEqual(entries[key]["state"], state, key)
            self.assertEqual(entries[key]["headline"], headline, key)


class HomePageExtremeTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_rating_1e29_in_one_row(self):
        for key, display in DISPLAY_NAMES.items():
            with self.subTest(city=key):
                cache.clear()
                with mock.patch(
                    "dlrcore.supabase.fetch",
                    return_value=rows_with_bad_midland(rating_amps=1e29),
                ):
                    response = self.client.get("/", {"category": display})
                self.assertEqual(response.status_code, 200)
                panel = panel_of(parse(response.content.decode()))
                if key == BAD_CITY:
                    self.assertEqual(panel.get("data-state"), "data_late")
                else:
                    state, headline = OTHERS[key]
                    self.assertEqual(panel.get("data-state"), state)
                    self.assertEqual(slot(panel, "headline").text(), headline)


class PayloadContainmentTests(TestCase):
    def test_one_city_raising_leaves_the_other_three_entries_unchanged(self):
        result = LatestRatings(
            rows_by_city={r["city"]: r for r in fx.rows_all_four()},
            db_ok=True,
            never_had_data=False,
            last_success_utc=datetime(2026, 11, 26, 19, 0, tzinfo=timezone.utc),
            elapsed_s=0.0,
            timed_out=False,
        )
        now = datetime(2026, 11, 26, 19, 5, tzinfo=timezone.utc)
        plain = entries_by_key(build_payload(result, now_utc=now))

        real = states_module.decide_state

        def wrapper(key, row, elapsed_s, **kwargs):
            if key == BAD_CITY and isinstance(row, dict) and row:
                raise ArithmeticError("boom 1825 2150")
            return real(key, row, elapsed_s, **kwargs)

        with mock.patch("dlrcore.payload.decide_state", side_effect=wrapper):
            with self.assertLogs("dlrcore.payload", "WARNING") as logs:
                broken = entries_by_key(build_payload(result, now_utc=now))

        for key in OTHERS:
            self.assertEqual(broken[key], plain[key], key)
        self.assertEqual(broken[BAD_CITY]["state"], "data_late")
        self.assertEqual(broken[BAD_CITY]["age_text"], "No rating received yet")
        self.assertEqual(len(logs.records), 1)
        message = logs.records[0].getMessage()
        self.assertIn("ArithmeticError", message)
        self.assertIn(BAD_CITY, message)
        self.assertNotIn("1825", message)
        self.assertNotIn("2150", message)
