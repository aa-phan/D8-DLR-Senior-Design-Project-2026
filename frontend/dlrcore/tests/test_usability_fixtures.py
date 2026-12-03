"""D-06, D-07, UI-03: usability fixtures, their payload-derived keys and the DEBUG-only runner.

Run with ``manage.py test dlrcore.tests.test_usability_fixtures`` (the browser tests carry the
``browser`` tag). With ``DLR_SCREENSHOT_DIR`` set, the screenshot tests save the four fixture
pictures the domain reviewer's packet needs (UI-19).
"""

import re
from datetime import datetime, timedelta, timezone
from io import StringIO
from pathlib import Path

from django.conf import settings
from django.core.cache import cache
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, override_settings, tag
from playwright.sync_api import expect

from dlrcore.datalayer import LatestRatings
from dlrcore.payload import build_payload
from homepage.test_overview_browser import shot

from .test_live_browser import START, LiveTestCase
from .usability_fixtures import (
    QUESTIONS_A,
    SATISFACTION_QUESTION,
    SATISFACTION_SCALE,
    TASKS_B,
    answer_key,
    base_rows,
    fixture_rows,
)

NOW = datetime(2026, 12, 1, 15, 0, tzinfo=timezone.utc)
FRONTEND = Path(settings.BASE_DIR).resolve()
SESSION_ARGS = ("--headless", "--no-wait", "--browser", "chromium")


def payload_for(name, now, launch):
    """The payload the dashboard builds for the fixture's rows as the database answers at ``now``."""
    rows = fixture_rows(name, now, launch)
    result = LatestRatings(
        rows_by_city={item["city"]: item for item in rows},
        elapsed_s=0.0,
        db_ok=True,
        last_success_utc=now,
        never_had_data=False,
        timed_out=False,
    )
    return build_payload(result, now_utc=now)


def states_of(name, now=NOW, launch=NOW):
    """City display name -> state code, read from the payload."""
    return {entry["name"]: entry["state"] for entry in payload_for(name, now, launch)["cities"]}


class UsabilityFixtureTests(SimpleTestCase):
    def test_fixture_a_has_each_state_once(self):
        self.assertEqual(
            sorted(states_of("a").values()),
            ["below_normal", "data_late", "normal_in_use", "weather_based"],
        )

    def test_answer_key_a(self):
        self.assertEqual(
            answer_key("a", NOW),
            {"normal": {"Midland"}, "late": {"El Paso"}, "above": {"Austin"}},
        )

    def test_question_wording_is_d_07(self):
        self.assertEqual(
            QUESTIONS_A,
            (
                "Which cities are on the normal rating?",
                "Which cities are late?",
                "Which cities are above normal?",
            ),
        )
        self.assertEqual(
            TASKS_B,
            (
                "Which city should you not trust right now?",
                "Which city has the most extra capacity?",
                "Open El Paso's details and come back.",
            ),
        )
        self.assertEqual(SATISFACTION_QUESTION, "How easy was it to understand the dashboard?")
        self.assertEqual(SATISFACTION_SCALE, "1 means very hard, 5 means very easy")

    def test_fixture_a_is_one_city_per_state_as_written(self):
        by_city = {item["city"]: item for item in base_rows("a")}
        self.assertTrue(by_city["AUSTIN"]["is_provisional"])
        self.assertEqual(by_city["CORPUS_CHRISTI"]["rating_amps"], 1500)
        self.assertEqual(by_city["MIDLAND"]["status"], "fallback")
        self.assertEqual(by_city["EL_PASO"]["age_minutes"], 91)

    def test_fixture_b_rows_as_written(self):
        by_city = {item["city"]: item for item in base_rows("b")}
        self.assertEqual(by_city["AUSTIN"]["age_minutes"], 91)
        self.assertTrue(by_city["AUSTIN"]["is_stale"])
        self.assertEqual(by_city["CORPUS_CHRISTI"]["rating_amps"], 2150)
        self.assertEqual(by_city["CORPUS_CHRISTI"]["static_rating_amps"], 1825)
        self.assertEqual(by_city["MIDLAND"]["rating_amps"], 1500)
        self.assertEqual(by_city["EL_PASO"]["status"], "fallback")
        self.assertEqual(by_city["EL_PASO"]["fallback_gates"], ["G4"])
        self.assertFalse(any(item["is_provisional"] for item in base_rows("b")))

    def test_fixture_b_has_each_state_once(self):
        self.assertEqual(
            sorted(states_of("b").values()),
            ["below_normal", "data_late", "normal_in_use", "weather_based"],
        )

    def test_no_city_is_in_the_same_state_in_a_and_b(self):
        a, b = states_of("a"), states_of("b")
        self.assertEqual(set(a), set(b))
        self.assertEqual([city for city in a if a[city] == b[city]], [])

    def test_answer_key_b(self):
        self.assertEqual(
            answer_key("b", NOW),
            {"not_trust": {"Austin"}, "most_capacity": {"Corpus Christi"}, "details": "El Paso"},
        )

    def test_most_capacity_city_also_has_the_largest_amps_on_screen(self):
        # The "most extra capacity" answer must not depend on which number a tester reads: the
        # city with the largest percent above normal is also the one with the largest amps shown.
        shown = {}
        for entry in payload_for("b", NOW, NOW)["cities"]:
            found = re.search(r"([\d,]+) A", entry["amps_line"] or "")
            if found and entry["state"] != "data_late":
                shown[entry["name"]] = int(found.group(1).replace(",", ""))
        self.assertEqual(max(shown, key=shown.get), "Corpus Christi")
        self.assertEqual(list(shown.values()).count(max(shown.values())), 1)

    def test_a_tie_for_most_capacity_is_refused(self):
        from unittest import mock

        tied = base_rows("b")
        for item in tied:
            if item["city"] == "MIDLAND":
                item["rating_amps"] = 2150
        with mock.patch("dlrcore.tests.usability_fixtures.base_rows", return_value=tied):
            with self.assertRaises(ValueError):
                answer_key("b", NOW)

    def test_states_hold_thirty_minutes_into_a_session(self):
        later = NOW + timedelta(minutes=30)
        for name in ("a", "b"):
            self.assertEqual(states_of(name, later, NOW), states_of(name, NOW, NOW), name)
        fresh = [
            item["age_minutes"]
            for item in fixture_rows("a", later, NOW)
            if item["city"] in ("CORPUS_CHRISTI", "MIDLAND", "AUSTIN")
        ]
        self.assertEqual(fresh, [42, 42, 42])

    def test_fresh_row_turns_late_at_seventy_nine_minutes(self):
        later = NOW + timedelta(minutes=79)
        self.assertEqual(states_of("b", later, NOW)["Corpus Christi"], "data_late")
        self.assertEqual(states_of("a", later, NOW)["Austin"], "data_late")

    def test_valid_time_is_launch_minus_age_and_ages_only_count_up(self):
        launch = NOW
        for name in ("a", "b"):
            before = {r["city"]: r for r in fixture_rows(name, launch, launch)}
            after = {r["city"]: r for r in fixture_rows(name, launch + timedelta(minutes=5), launch)}
            for city, item in before.items():
                age = base_age(name, city)
                self.assertEqual(
                    item["valid_time"], (launch - timedelta(minutes=age)).isoformat()
                )
                self.assertEqual(after[city]["valid_time"], item["valid_time"])
                self.assertEqual(after[city]["age_minutes"], item["age_minutes"] + 5)

    def test_every_tester_sees_the_same_numbers(self):
        later = NOW + timedelta(hours=3)
        strip = lambda rows: [  # noqa: E731
            {k: v for k, v in item.items() if k not in ("valid_time", "age_minutes")}
            for item in rows
        ]
        for name in ("a", "b"):
            self.assertEqual(strip(fixture_rows(name, NOW, NOW)), strip(fixture_rows(name, later, NOW)))


def base_age(name, city):
    return {item["city"]: item["age_minutes"] for item in base_rows(name)}[city]


class SessionGuardTests(SimpleTestCase):
    @override_settings(DEBUG=False)
    def test_refuses_without_debug(self):
        with self.assertRaises(CommandError) as caught:
            call_command("usability_session", "--fixture", "a", *SESSION_ARGS, stdout=StringIO())
        self.assertIn("DJANGO_DEBUG", str(caught.exception))

    @override_settings(DEBUG=False)
    def test_refuses_fixture_b_without_debug_too(self):
        with self.assertRaises(CommandError):
            call_command("usability_session", "--fixture", "b", *SESSION_ARGS, stdout=StringIO())

    def test_unknown_fixture_is_refused(self):
        with self.assertRaises(CommandError):
            call_command("usability_session", "--fixture", "c", *SESSION_ARGS, stdout=StringIO())

    def test_an_unknown_viewport_is_refused(self):
        with self.assertRaises(CommandError):
            call_command(
                "usability_session", "--fixture", "a", "--viewport", "800x600", *SESSION_ARGS,
                stdout=StringIO(),
            )

    def test_the_fixtures_have_no_route_view_template_or_setting(self):
        # Pitfall 4: nothing a deployed process loads may mention the fixtures.
        from frontend import urls

        routes = " ".join(
            f"{pattern.pattern} {getattr(pattern, 'name', '')} "
            f"{getattr(getattr(pattern, 'callback', None), '__module__', '')}"
            f" {getattr(getattr(pattern, 'callback', None), '__name__', '')}"
            for pattern in urls.urlpatterns
        ).lower()
        self.assertNotIn("usability", routes)
        self.assertNotIn("fixture", routes)

        for folder in ("dlrcore/templates", "homepage/templates"):
            for path in sorted((FRONTEND / folder).rglob("*")):
                if path.is_file():
                    text = path.read_text(encoding="utf-8", errors="ignore").lower()
                    self.assertNotIn("usability", text, path.name)
                    self.assertNotIn("fixture", text, path.name)

        for line in (FRONTEND / "frontend" / "settings.py").read_text(encoding="utf-8").splitlines():
            self.assertNotIn("usability", line.lower())
            self.assertNotIn("fixture", line.lower())

    def test_the_server_binds_to_loopback_only(self):
        source = (FRONTEND / "dlrcore" / "management" / "commands" / "usability_session.py")
        self.assertIn('HOST = "127.0.0.1"', source.read_text(encoding="utf-8"))
        self.assertNotIn("0.0.0.0", source.read_text(encoding="utf-8"))


@tag("browser")
class SessionBrowserTests(SimpleTestCase):
    @override_settings(DEBUG=True)
    def test_fixture_a_is_shown_for_five_seconds_then_hidden(self):
        out = StringIO()
        call_command("usability_session", "--fixture", "a", *SESSION_ARGS, stdout=out)
        text = out.getvalue()
        found = re.search(r"Exposure: (\d+\.\d\d) s", text)
        self.assertIsNotNone(found, text)
        seconds = float(found.group(1))
        self.assertGreaterEqual(seconds, 5.0)
        self.assertLess(seconds, 5.5)
        self.assertIn("Screen hidden", text)
        self.assertIn("Browser: chromium", text)

    @override_settings(DEBUG=True)
    def test_fixture_b_stays_on_screen_and_returns(self):
        out = StringIO()
        call_command("usability_session", "--fixture", "b", *SESSION_ARGS, stdout=out)
        self.assertIn("Fixture B on screen", out.getvalue())

    @override_settings(DEBUG=True)
    def test_the_small_viewport_is_accepted(self):
        out = StringIO()
        call_command(
            "usability_session", "--fixture", "b", "--viewport", "1366x768", *SESSION_ARGS,
            stdout=out,
        )
        self.assertIn("Fixture B on screen", out.getvalue())


@tag("browser")
class FixtureScreenshotTests(LiveTestCase):
    """The four pictures for the domain reviewer's packet (UI-19) and the report."""

    def test_fixtures_a_and_b_at_both_viewports(self):
        for name in ("a", "b"):
            for width, height in ((1920, 1080), (1366, 768)):
                with self.subTest(fixture=name, viewport=f"{width}x{height}"):
                    cache.clear()
                    self.stub_fetch()
                    self.fetch.side_effect = (
                        lambda table, params=None, name=name: fixture_rows(name, START, START)
                        if table == "latest_rating"
                        else []
                    )
                    page = self.new_page(width=width, height=height)
                    page.clock.install(time=START)
                    page.goto(f"{self.live_server_url}/")
                    cards = page.locator("[data-city]")
                    expect(cards).to_have_count(4)
                    for index in range(4):
                        expect(cards.nth(index)).to_be_visible()
                    shot(page, f"fixture-{name}-{width}x{height}")
