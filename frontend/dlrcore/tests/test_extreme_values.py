"""Gap truth 8 (01-VERIFICATION.md, WR-03): extreme numbers and timestamps in one row never take a page down (SW-NF1)."""

from datetime import datetime, timedelta, timezone
from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase, TestCase

from dlrcore import states as states_module
from dlrcore.datalayer import LatestRatings
from dlrcore.formatting import (
    age_phrase,
    age_words,
    amps_display,
    central_datetime_display,
    central_time_display,
    lead_phrase,
    whole_percent,
)
from dlrcore.payload import build_payload
from dlrcore.states import decide_state
from dlrcore.tests import fixtures as fx
from dlrcore.tests.browser import ONE_CARD_URL
from homepage.tests import outlook_cells, panel_of, parse, slot

BAD_CITY = "MIDLAND"

EXTREME_NUMBERS = (1e29, 1e300, 1e308, -1e308, 10**400)
EXTREME_TIMES = (
    "9999-12-31T23:59:59Z",
    "9999-12-31T23:59:59-12:00",
    "0001-01-01T00:00:00Z",
)
FIELDS = ("rating_amps", "static_rating_amps", "age_minutes")
FIVE_STATES = {"data_late", "data_unavailable", "normal_in_use", "below_normal", "weather_based"}

# The state MIDLAND shows under status ok when each field is extreme.
EXPECTED_MIDLAND_STATE = {
    "rating_amps": "data_late",
    "static_rating_amps": "data_unavailable",
    "age_minutes": "data_late",
}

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
                    response = self.client.get(ONE_CARD_URL, {"category": display})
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


def midland_state(**overrides):
    return decide_state(BAD_CITY, fx.row(BAD_CITY, **overrides), 0.0)


def display_strings(state):
    """Every string the screen can show for a state."""
    late = state.late
    strings = [
        state.label,
        state.headline,
        state.amps_line,
        state.age_prefix,
        state.age_text,
        *state.reasons,
        late.label,
        late.headline,
        late.amps_line,
        late.age_prefix,
    ]
    return [text for text in strings if text is not None]


def extreme_cases():
    """Every (row overrides, expected MIDLAND state) pair under status ok."""
    cases = [
        ({field: value}, EXPECTED_MIDLAND_STATE[field])
        for field in FIELDS
        for value in EXTREME_NUMBERS
    ]
    cases += [({"valid_time": value}, "weather_based") for value in EXTREME_TIMES]
    return cases


class FormattingExtremeTests(SimpleTestCase):
    def test_amps_display_gives_the_dash_for_an_extreme_number(self):
        for value in (*EXTREME_NUMBERS, 1e9, -1e9):
            with self.subTest(value=value):
                self.assertIsNone(amps_display(value))

    def test_amps_display_still_formats_just_below_the_limit(self):
        self.assertEqual(amps_display(999999999), "999,999,999 A")

    def test_whole_percent_is_none_for_an_unusable_or_absurd_input(self):
        for rating, normal in ((1e8, 1e-300), (10**400, 1825), (2150, 10**400), (2150, 0)):
            with self.subTest(rating=rating, normal=normal):
                self.assertIsNone(whole_percent(rating, normal))

    def test_whole_percent_still_rounds_an_ordinary_value(self):
        self.assertEqual(whole_percent(2150, 1825), 18)

    def test_phrases_are_none_for_a_huge_int_or_an_infinity(self):
        for function in (age_phrase, age_words, lead_phrase):
            for value in (10**400, float("inf")):
                with self.subTest(function=function.__name__, value=value):
                    self.assertIsNone(function(value))

    def test_central_time_is_none_when_it_cannot_be_shown(self):
        for function in (central_time_display, central_datetime_display):
            for moment in (
                datetime(1, 1, 1, tzinfo=timezone.utc),
                datetime(9999, 12, 31, 23, 59, 59, tzinfo=timezone(timedelta(hours=-12))),
            ):
                with self.subTest(function=function.__name__, moment=moment):
                    self.assertIsNone(function(moment))

    def test_central_time_still_shows_an_ordinary_time(self):
        moment = datetime(2026, 11, 11, 20, 0, tzinfo=timezone.utc)
        self.assertEqual(central_time_display(moment), "2:00 PM CST")
        self.assertEqual(central_datetime_display(moment), "Nov 11, 2:00 PM CST")


class DecideStateExtremeTests(SimpleTestCase):
    def test_every_extreme_number_decides_without_raising(self):
        for field in FIELDS:
            for value in EXTREME_NUMBERS:
                for status in ("ok", "fallback"):
                    with self.subTest(field=field, value=value, status=status):
                        state = midland_state(**{field: value, "status": status})
                        self.assertIn(state.code, FIVE_STATES)
                        for text in display_strings(state):
                            for bad in ("e+", "inf", "None"):
                                self.assertNotIn(bad, text)

    def test_extreme_rating_is_data_late_with_the_normal_rating(self):
        for value in EXTREME_NUMBERS:
            with self.subTest(value=value):
                state = midland_state(rating_amps=value)
                self.assertEqual(state.code, "data_late")
                self.assertEqual(state.headline, "Use normal rating")
                self.assertEqual(state.amps_line, "1,825 A per wire")

    def test_extreme_normal_rating_is_data_unavailable_when_ok(self):
        for value in EXTREME_NUMBERS:
            with self.subTest(value=value):
                state = midland_state(static_rating_amps=value)
                self.assertEqual(state.code, "data_unavailable")
                self.assertIsNone(state.amps_line)

    def test_extreme_normal_rating_is_normal_in_use_when_fallback(self):
        for value in EXTREME_NUMBERS:
            with self.subTest(value=value):
                state = midland_state(static_rating_amps=value, status="fallback")
                self.assertEqual(state.code, "normal_in_use")
                self.assertIsNone(state.amps_line)

    def test_extreme_age_is_data_late_with_no_age(self):
        for value in EXTREME_NUMBERS:
            with self.subTest(value=value):
                state = midland_state(age_minutes=value)
                self.assertEqual(state.code, "data_late")
                self.assertIsNone(state.age_s)
                self.assertEqual(state.late_in_s, 0)

    def test_a_tiny_normal_rating_decides_without_raising(self):
        state = midland_state(static_rating_amps=1e-300)
        self.assertEqual(state.code, "data_late")

    def test_an_extreme_time_keeps_the_state_and_drops_the_until_time(self):
        for value in EXTREME_TIMES:
            with self.subTest(value=value):
                state = midland_state(valid_time=value)
                self.assertEqual(state.code, "weather_based")
                if value.startswith("9999"):
                    self.assertIsNone(state.current_until_utc)

    def test_the_payload_has_no_until_display_for_an_extreme_time(self):
        for value in EXTREME_TIMES:
            with self.subTest(value=value):
                result = LatestRatings(
                    rows_by_city={BAD_CITY: fx.row(BAD_CITY, valid_time=value)},
                    elapsed_s=0.0,
                    db_ok=True,
                    last_success_utc=datetime(2026, 11, 26, 19, 0, tzinfo=timezone.utc),
                    never_had_data=False,
                    timed_out=False,
                )
                entry = entries_by_key(build_payload(result))[BAD_CITY]
                self.assertEqual(entry["state"], "weather_based")
                self.assertIsNone(entry["current_until_display"])

    def test_ordinary_values_behave_as_before(self):
        self.assertEqual(midland_state(age_minutes=-1).code, "weather_based")
        self.assertEqual(midland_state(age_minutes=-1).age_s, 0)
        self.assertEqual(midland_state(rating_amps=1824).headline, "Same as normal")


def midland_outlook(valid_time, **overrides):
    """A MIDLAND day-ahead row valid at ``valid_time``."""
    return fx.day_ahead_row(BAD_CITY, valid_time, **overrides)


ORDINARY_MIDLAND = midland_outlook("2026-11-27T14:00:00+00:00", lead_minutes=120)


def forecast_rows(*midland_rows):
    """One ordinary row each for AUSTIN, CORPUS_CHRISTI and EL_PASO, plus the given MIDLAND rows."""
    others = [
        fx.day_ahead_row(key, "2026-11-27T21:00:00+00:00", lead_minutes=390)
        for key in ("AUSTIN", "CORPUS_CHRISTI", "EL_PASO")
    ]
    return [*others, *midland_rows]


class ForecastExtremeTests(TestCase):
    def setUp(self):
        cache.clear()

    def get(self, display, rows):
        cache.clear()
        with mock.patch("dlrcore.supabase.fetch", return_value=rows):
            response = self.client.get("/forecast/", {"category": display})
        self.assertEqual(response.status_code, 200, display)
        return parse(response.content.decode())

    def check_other_cities(self, rows):
        for display in ("Austin", "Corpus Christi", "El Paso"):
            with self.subTest(city=display):
                cells = outlook_cells(self.get(display, rows))
                self.assertEqual(len(cells), 1)
                self.assertEqual(cells[0][1].text(), "2,000 A")

    def assert_no_garbage(self, root):
        text = root.one("main").text()
        for bad in ("e+", "inf", "None"):
            self.assertNotIn(bad, text)

    def test_an_extreme_forecast_amount_shows_the_dash(self):
        for value in (1e29, 1e300, 1e308, 10**400):
            with self.subTest(value=value):
                bad = midland_outlook(
                    "2026-11-27T16:00:00+00:00",
                    forecast_amps=value,
                    low=value,
                    high=value,
                )
                rows = forecast_rows(ORDINARY_MIDLAND, bad)
                root = self.get("Midland", rows)
                cells = outlook_cells(root)
                self.assertEqual(len(cells), 2)
                for cell in cells[1][1:4]:
                    self.assertEqual(cell.one(class_="missing").get("title"), "No data")
                self.assertEqual(cells[0][1].text(), "2,000 A")
                self.assert_no_garbage(root)
                self.check_other_cities(rows)

    def test_a_row_with_an_unusable_lead_time_is_dropped(self):
        for value in (1e308, 10**400):
            with self.subTest(value=value):
                bad = midland_outlook("2026-11-27T17:00:00+00:00", lead_minutes=value)
                rows = forecast_rows(ORDINARY_MIDLAND, bad)
                root = self.get("Midland", rows)
                cells = outlook_cells(root)
                self.assertEqual([c[4].text() for c in cells], ["in 2 h"])
                self.assert_no_garbage(root)
                self.check_other_cities(rows)

    def test_an_extreme_valid_time_shows_the_dash_when_it_cannot_be_shown(self):
        # 9999-12-31T23:59:59Z is still 5:59 PM Central on Dec 31, so only the other two overflow.
        shown = {
            "9999-12-31T23:59:59Z": 0,
            "9999-12-31T23:59:59-12:00": 1,
            "0001-01-01T00:00:00Z": 1,
        }
        for value in EXTREME_TIMES:
            with self.subTest(value=value):
                bad = midland_outlook(value, lead_minutes=180)
                rows = forecast_rows(ORDINARY_MIDLAND, bad)
                root = self.get("Midland", rows)
                cells = outlook_cells(root)
                self.assertEqual(len(cells), 2)
                dashes = [c[0].find_all(class_="missing") for c in cells]
                self.assertEqual(sum(len(found) for found in dashes), shown[value])
                for found in dashes:
                    for node in found:
                        self.assertEqual(node.get("title"), "No data")
                self.assert_no_garbage(root)
                self.check_other_cities(rows)

    def test_an_unexpected_failure_drops_that_row_only(self):
        poisoned = datetime(2026, 11, 27, 15, tzinfo=timezone.utc)
        real = central_datetime_display

        def wrapper(moment):
            if moment == poisoned:
                raise RuntimeError("boom 2000 2026-11-27")
            return real(moment)

        rows = forecast_rows(
            ORDINARY_MIDLAND,
            midland_outlook("2026-11-27T15:00:00+00:00", lead_minutes=150),
            midland_outlook("2026-11-27T16:00:00+00:00", lead_minutes=180),
        )
        with mock.patch("homepage.views.central_datetime_display", side_effect=wrapper):
            with self.assertLogs("homepage.views", "WARNING") as logs:
                root = self.get("Midland", rows)
        self.assertEqual([c[4].text() for c in outlook_cells(root)], ["in 2 h", "in 3 h"])
        self.assertEqual(len(logs.records), 1)
        message = logs.records[0].getMessage()
        self.assertIn("RuntimeError", message)
        self.assertNotIn("2000", message)
        self.assertNotIn("2026", message)


class ApiMatrixExtremeTests(TestCase):
    def test_every_extreme_value_leaves_the_api_at_200(self):
        for overrides, expected in extreme_cases():
            with self.subTest(overrides=overrides):
                cache.clear()
                with mock.patch(
                    "dlrcore.supabase.fetch", return_value=rows_with_bad_midland(**overrides)
                ):
                    response = self.client.get("/api/ratings/")
                self.assertEqual(response.status_code, 200)
                entries = entries_by_key(response.json())
                self.assertEqual(entries[BAD_CITY]["state"], expected)
                for key, (state, headline) in OTHERS.items():
                    self.assertEqual(entries[key]["state"], state)
                    self.assertEqual(entries[key]["headline"], headline)


class HomeMatrixExtremeTests(TestCase):
    def test_every_extreme_value_leaves_every_city_page_at_200(self):
        for overrides, expected in extreme_cases():
            for key, display in DISPLAY_NAMES.items():
                with self.subTest(overrides=overrides, city=key):
                    cache.clear()
                    with mock.patch(
                        "dlrcore.supabase.fetch",
                        return_value=rows_with_bad_midland(**overrides),
                    ):
                        response = self.client.get(ONE_CARD_URL, {"category": display})
                    self.assertEqual(response.status_code, 200)
                    panel = panel_of(parse(response.content.decode()))
                    if key == BAD_CITY:
                        self.assertEqual(panel.get("data-state"), expected)
                    else:
                        state, headline = OTHERS[key]
                        self.assertEqual(panel.get("data-state"), state)
                        self.assertEqual(slot(panel, "headline").text(), headline)


def card_headline(card):
    """The headline the way a visitor reads it: the figure, then a space and the words if shown."""
    figure = slot(card, "headline-figure").text()
    words = slot(card, "headline-words").text()
    return f"{figure} {words}" if words else figure


class OverviewExtremeTests(TestCase):
    """SW-NF1, OVR-01, OVR-02, UI-08: no extreme value in one city's row breaks the overview."""

    def test_every_extreme_value_leaves_the_overview_at_200_with_four_cards(self):
        for overrides, expected in extreme_cases():
            with self.subTest(overrides=overrides):
                cache.clear()
                with mock.patch(
                    "dlrcore.supabase.fetch", return_value=rows_with_bad_midland(**overrides)
                ):
                    response = self.client.get("/")
                self.assertEqual(response.status_code, 200)
                root = parse(response.content.decode())
                cards = root.find_all("section", class_="city-card")
                self.assertEqual(len(cards), 4)
                by_key = {card.get("data-city"): card for card in cards}
                self.assertEqual(set(by_key), set(DISPLAY_NAMES))

                self.assertEqual(by_key[BAD_CITY].get("data-state"), expected)
                for key, (state, headline) in OTHERS.items():
                    self.assertEqual(by_key[key].get("data-state"), state, key)
                    self.assertEqual(card_headline(by_key[key]), headline, key)

                for key, card in by_key.items():
                    text = card.text()
                    self.assertNotRegex(text, r"\bNone\b", key)
                    amps = slot(card, "amps")
                    if amps.hidden():
                        # A missing value shows the dash, never 0 (UI-08).
                        self.assertFalse(slot(card, "amps-missing").hidden(), key)
                    else:
                        self.assertNotRegex(amps.text(), r"^0(\.0+)?( |$)", key)
                        self.assertTrue(amps.text(), key)

                # The count line, read as the numbers before each label, adds up to four cities.
                count_line = slot(root, "summary-count").text()
                parts = [part.strip() for part in count_line.split("·")]
                numbers = [int(part.split(" ", 1)[0]) for part in parts if part]
                self.assertEqual(sum(numbers), 4, count_line)
