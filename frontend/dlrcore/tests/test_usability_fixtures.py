"""D-06, D-07, UI-03: usability fixtures, their payload-derived keys and the DEBUG-only runner.

Run with ``manage.py test dlrcore.tests.test_usability_fixtures`` (the browser tests carry the
``browser`` tag).
"""

import re
from datetime import datetime, timedelta, timezone
from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, override_settings, tag

from dlrcore.datalayer import LatestRatings
from dlrcore.payload import build_payload

from .usability_fixtures import (
    QUESTIONS_A,
    SATISFACTION_QUESTION,
    answer_key,
    base_rows,
    fixture_rows,
)

NOW = datetime(2026, 12, 1, 15, 0, tzinfo=timezone.utc)


def states_of(name, now=NOW):
    """city display name -> state code, from the payload the dashboard builds for the fixture."""
    rows = fixture_rows(name, now, now)
    result = LatestRatings(
        rows_by_city={item["city"]: item for item in rows},
        elapsed_s=0.0,
        db_ok=True,
        last_success_utc=now,
        never_had_data=False,
        timed_out=False,
    )
    payload = build_payload(result, now_utc=now)
    return {entry["name"]: entry["state"] for entry in payload["cities"]}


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
        self.assertEqual(SATISFACTION_QUESTION, "How easy was it to understand the dashboard?")


class SessionGuardTests(SimpleTestCase):
    @override_settings(DEBUG=False)
    def test_refuses_without_debug(self):
        with self.assertRaises(CommandError) as caught:
            call_command(
                "usability_session", "--fixture", "a", "--headless", "--no-wait", stdout=StringIO()
            )
        self.assertIn("DJANGO_DEBUG", str(caught.exception))


@tag("browser")
class SessionBrowserTests(SimpleTestCase):
    @override_settings(DEBUG=True)
    def test_fixture_a_is_shown_for_five_seconds_then_hidden(self):
        out = StringIO()
        call_command(
            "usability_session",
            "--fixture",
            "a",
            "--headless",
            "--no-wait",
            "--browser",
            "chromium",
            stdout=out,
        )
        text = out.getvalue()
        found = re.search(r"Exposure: (\d+\.\d\d) s", text)
        self.assertIsNotNone(found, text)
        seconds = float(found.group(1))
        self.assertGreaterEqual(seconds, 5.0)
        self.assertLess(seconds, 5.5)
        self.assertIn("Screen hidden", text)
