"""D-09 and D-12: the two commands that read the live dashboard (value_match, observe_refresh).

The tests drive each command through ``call_command`` with ``dlrcore.supabase.fetch`` patched, so
no database is read. The commands start their own in-process server and headless Chromium, so the
tests that use them carry the ``browser`` tag. Never run the commands through ``manage.py test``
for real data: the test runner replaces the database address and key with fakes.
"""

import re
import tempfile
from datetime import datetime, timedelta, timezone
from io import StringIO
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.cache import cache
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, tag

from dlrcore import states
from dlrcore.supabase import UpstreamError

from .fixtures import day_ahead_row, rows_all_states


def answering(latest, day_ahead):
    """A ``supabase.fetch`` replacement that answers by table name, like the real database."""

    def fetch(table, params=None):
        if table == "latest_rating":
            return list(latest)
        if table == "day_ahead_upcoming":
            return list(day_ahead)
        raise AssertionError(f"unexpected table {table}")

    return fetch


def day_ahead_rows():
    """Upcoming day-ahead rows for two cities, timed from the real clock the command runs under."""
    now = datetime.now(timezone.utc)
    rows = []
    for city in ("AUSTIN", "MIDLAND"):
        for number, lead in enumerate((45, 105)):
            moment = (now + timedelta(minutes=lead)).isoformat()
            rows.append(
                day_ahead_row(city, moment, 2000 + 10 * number, lead_minutes=lead)
            )
    return rows


def run_value_match(*args):
    """Run the command; returns (text, CommandError or None)."""
    out = StringIO()
    try:
        call_command("value_match", *args, stdout=out)
    except CommandError as error:
        return out.getvalue(), error
    return out.getvalue(), None


@tag("browser")
class ValueMatchCommandTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def serve(self, latest=None, day_ahead=None):
        patcher = mock.patch(
            "dlrcore.supabase.fetch",
            side_effect=answering(
                rows_all_states() if latest is None else latest,
                day_ahead_rows() if day_ahead is None else day_ahead,
            ),
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_fixture_rows_give_zero_mismatches(self):
        self.serve()
        text, error = run_value_match()
        self.assertIsNone(error, text)
        self.assertIn("Source: live", text)
        self.assertIn("Mismatches: 0", text)
        self.assertIn("Unclaimed: 0", text)
        fields = re.search(r"Fields checked: (\d+)", text)
        self.assertIsNotNone(fields, text)
        self.assertGreater(int(fields.group(1)), 0)

    def test_a_wrong_display_is_reported(self):
        """The command must fail when the dashboard shows a value one amp off."""
        self.serve()
        original = states.amps_display

        def one_amp_higher(value):
            shown = original(value)
            if shown is None:
                return None
            return f"{int(shown.replace(',', '').split()[0]) + 1:,} A"

        with mock.patch("dlrcore.states.amps_display", one_amp_higher):
            text, error = run_value_match()
        self.assertIsNotNone(error, text)
        self.assertEqual(error.returncode, 1)
        self.assertIn("MISMATCH", text)

    def test_a_failed_read_is_no_observation(self):
        with mock.patch("dlrcore.supabase.fetch", side_effect=UpstreamError("connection")):
            text, error = run_value_match()
        self.assertIsNotNone(error, text)
        self.assertEqual(error.returncode, 2)
        self.assertIn("Result: no observation", text)
        self.assertIn("PENDING-HUMAN", text)
        self.assertIn("Reason: latest_rating read failed (connection)", text)
        self.assertNotIn("Mismatches: 0", text)

    def test_an_empty_read_is_no_observation(self):
        self.serve(latest=[])
        text, error = run_value_match()
        self.assertIsNotNone(error, text)
        self.assertEqual(error.returncode, 2)
        self.assertIn("Result: no observation", text)
        self.assertNotIn("Mismatches: 0", text)

    def test_output_carries_no_address_or_key(self):
        self.serve()
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "report.md"
            text, error = run_value_match("--out", str(target))
            self.assertIsNone(error, text)
            written = target.read_text(encoding="utf-8")
        self.assertIn("Source: live", written)
        for secret in (settings.SUPABASE_URL, settings.SUPABASE_PUBLISHABLE_KEY):
            self.assertTrue(secret)
            self.assertNotIn(secret, text)
            self.assertNotIn(secret, written)
