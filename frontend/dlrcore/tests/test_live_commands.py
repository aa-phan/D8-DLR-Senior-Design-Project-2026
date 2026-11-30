"""D-09 and D-12: the two commands that read the live dashboard (value_match, observe_refresh).

The tests drive each command through ``call_command`` with ``dlrcore.supabase.fetch`` patched, so
no database is read. The commands start their own in-process server and headless Chromium, so the
tests that use them carry the ``browser`` tag. Never run the commands through ``manage.py test``
for real data: the test runner replaces the database address and key with fakes.
"""

import contextlib
import re
import tempfile
import threading
import time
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

from . import liveserver
from .fixtures import CITY_KEYS, day_ahead_row, row, rows_all_four, rows_all_states
from .observation import (
    NO_WRITE_TIME,
    NOT_OBSERVED,
    OVER,
    WITHIN,
    CityChange,
    Tracker,
    format_observation,
    lag_rows,
    observation_exit,
)
from .valuematch import until_text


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


WRITE = datetime(2026, 11, 30, 15, 0, 30, tzinfo=timezone.utc)
OLD = "2026-11-30T14:00:00+00:00"
NEW = "2026-11-30T15:00:00+00:00"


def change(city="AUSTIN", server=90, page=160, written=WRITE):
    """A CityChange whose server and page times sit the given seconds after the write."""
    return CityChange(
        city,
        OLD,
        NEW,
        written,
        None if server is None else WRITE + timedelta(seconds=server),
        None if page is None else WRITE + timedelta(seconds=page),
    )


def four(**overrides):
    """Four changes in city order; ``overrides`` maps a city key to a replacement change."""
    return [overrides.get(key) or change(key) for key in CITY_KEYS]


class ObservationTests(SimpleTestCase):
    def test_lags_are_the_three_differences(self):
        (found,) = lag_rows([change()], 160)
        self.assertEqual(found.write_to_server_s, 90)
        self.assertEqual(found.server_to_page_s, 70)
        self.assertEqual(found.write_to_page_s, 160)

    def test_a_lag_equal_to_the_bar_is_within_it(self):
        self.assertEqual(lag_rows([change()], 160)[0].verdict, WITHIN)

    def test_one_second_more_than_the_bar_is_over_it(self):
        self.assertEqual(lag_rows([change()], 159)[0].verdict, OVER)

    def test_a_fraction_of_a_second_over_the_bar_is_over_it(self):
        late = CityChange(
            "AUSTIN", OLD, NEW, WRITE, WRITE + timedelta(seconds=90),
            WRITE + timedelta(seconds=160, milliseconds=200),
        )
        self.assertEqual(lag_rows([late], 160)[0].verdict, OVER)

    def test_a_city_with_no_page_time_is_not_observed(self):
        (found,) = lag_rows([change(page=None)], 300)
        self.assertEqual(found.verdict, NOT_OBSERVED)
        self.assertIsNone(found.write_to_page_s)

    def test_a_city_with_no_write_time_is_not_observed(self):
        (found,) = lag_rows([change(written=None)], 300)
        self.assertEqual(found.verdict, NO_WRITE_TIME)
        self.assertIsNone(found.write_to_server_s)
        self.assertEqual(found.server_to_page_s, 70)

    def test_exit_is_zero_when_all_four_are_within_the_bar(self):
        self.assertEqual(observation_exit(lag_rows(four(), 160)), 0)

    def test_exit_is_one_when_a_city_is_over_the_bar_and_none_is_unobserved(self):
        self.assertEqual(observation_exit(lag_rows(four(), 159)), 1)

    def test_exit_is_two_when_any_city_is_not_observed(self):
        rows = lag_rows(four(MIDLAND=change("MIDLAND", page=None)), 159)
        self.assertEqual(observation_exit(rows), 2)

    def test_nothing_observed_is_never_a_pass(self):
        self.assertEqual(observation_exit([]), 2)
        self.assertEqual(observation_exit(lag_rows([change()], 160)), 2)  # one city of four

    def test_report_lines(self):
        meta = {"bar_s": 160, "start_utc": WRITE, "end_utc": WRITE + timedelta(minutes=75)}
        text = format_observation(lag_rows(four(), 160), meta)
        self.assertIn("Bar: 160 s", text)
        self.assertIn("Window: 2026-11-30 15:00:30 to 2026-11-30 16:15:30 (UTC)", text)
        self.assertIn("Observed: 4 of 4", text)
        self.assertIn("Result: pass", text)
        self.assertEqual(text.count("| within bar |"), 4)
        over = format_observation(lag_rows(four(), 159), meta)
        self.assertIn("Result: over bar", over)
        gap = four(EL_PASO=change("EL_PASO", page=None))
        missing = format_observation(lag_rows(gap, 160), meta)
        self.assertIn("Observed: 3 of 4", missing)
        self.assertIn("Result: not observed", missing)


class TrackerTests(SimpleTestCase):
    """The change detection the command relies on, without a browser."""

    def times(self, valid_time):
        return {key: valid_time for key in CITY_KEYS}

    def test_the_first_read_is_the_baseline_and_a_newer_one_is_the_change(self):
        tracker = Tracker()
        self.assertEqual(tracker.note_read(WRITE, self.times(OLD)), [])
        self.assertEqual(tracker.note_read(WRITE, self.times(OLD)), [])
        self.assertEqual(tracker.note_read(WRITE, self.times(NEW)), list(CITY_KEYS))
        self.assertEqual(tracker.changes()[0].old_valid_time, OLD)
        self.assertEqual(tracker.changes()[0].new_valid_time, NEW)

    def test_an_older_valid_time_is_not_a_change(self):
        tracker = Tracker()
        tracker.note_read(WRITE, self.times(NEW))
        self.assertEqual(tracker.note_read(WRITE, self.times(OLD)), [])
        self.assertFalse(tracker.changed)

    def test_the_page_shows_the_change_only_when_until_matches_and_the_card_is_not_late(self):
        tracker = Tracker()
        tracker.note_read(WRITE, self.times(OLD))
        tracker.note_read(WRITE, self.times(NEW))
        shown = until_text(NEW)
        stale = {key: ("weather_based", until_text(OLD)) for key in CITY_KEYS}
        self.assertEqual(tracker.note_page(WRITE, stale, until_text), [])
        late = {key: ("data_late", shown) for key in CITY_KEYS}
        self.assertEqual(tracker.note_page(WRITE, late, until_text), [])
        fresh = {key: ("weather_based", shown) for key in CITY_KEYS}
        self.assertEqual(tracker.note_page(WRITE, fresh, until_text), list(CITY_KEYS))
        self.assertTrue(tracker.everything_seen())

    def test_computed_at_is_matched_by_city_and_valid_time(self):
        tracker = Tracker()
        tracker.note_read(WRITE, {"AUSTIN": OLD})
        tracker.note_read(WRITE, {"AUSTIN": NEW})
        self.assertTrue(tracker.wants_computed_at())
        tracker.note_computed([
            {"city": "AUSTIN", "valid_time": OLD, "computed_at": "2026-11-30T14:00:20+00:00"},
        ])
        self.assertTrue(tracker.wants_computed_at())
        tracker.note_computed([
            {"city": "AUSTIN", "valid_time": NEW, "computed_at": "2026-11-30T15:00:30Z"},
        ])
        self.assertFalse(tracker.wants_computed_at())
        self.assertEqual(tracker.changes()[0].computed_at, WRITE)


class ObserveCommandTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def test_a_zero_bar_is_refused(self):
        with self.assertRaises(CommandError):
            call_command("observe_refresh", "--bar-s", "0", stdout=StringIO())

    def test_a_zero_window_is_refused(self):
        with self.assertRaises(CommandError):
            call_command(
                "observe_refresh", "--bar-s", "300", "--window-s", "0", stdout=StringIO()
            )

    def test_the_bar_is_required(self):
        with self.assertRaises(CommandError):
            call_command("observe_refresh", stdout=StringIO())

    @tag("browser")
    def test_a_window_with_no_new_row_is_not_observed(self):
        out = StringIO()
        with mock.patch("dlrcore.supabase.fetch", side_effect=answering(rows_all_four(), [])):
            with self.assertRaises(CommandError) as caught:
                call_command(
                    "observe_refresh", "--bar-s", "300", "--window-s", "3", stdout=out
                )
        text = out.getvalue()
        self.assertEqual(caught.exception.returncode, 2)
        self.assertRegex(text, r"\[\d\d:\d\d:\d\d UTC\] server read latest_rating")
        self.assertIn("Result: not observed", text)
        self.assertIn("Observed: 0 of 4", text)
        for secret in (settings.SUPABASE_URL, settings.SUPABASE_PUBLISHABLE_KEY):
            self.assertTrue(secret)
            self.assertNotIn(secret, text)

    @tag("browser")
    def test_a_new_row_is_followed_from_the_server_to_the_page(self):
        """A new valid time appears after the first read; the page picks it up at its next poll
        (no sooner than 60 s), and the command reports every city within a generous bar."""
        started = time.monotonic()
        written = datetime.now(timezone.utc) - timedelta(seconds=30)
        new_time = (written + timedelta(minutes=1)).isoformat()
        old_time = (written - timedelta(hours=1)).isoformat()

        def fetch(table, params=None):
            if params and "computed_at" in params.get("select", ""):
                return [
                    {"city": key, "valid_time": new_time, "computed_at": written.isoformat()}
                    for key in CITY_KEYS
                ]
            moment = new_time if time.monotonic() - started > 10 else old_time
            return [row(key, valid_time=moment) for key in CITY_KEYS]

        out = StringIO()
        with (
            # The page never polls faster than every 60 s, so this test takes about a minute.
            self.settings(DLR_CACHE_TTL_S=0, DLR_REFRESH_S=60),
            mock.patch("dlrcore.supabase.fetch", side_effect=fetch),
            mock.patch("dlrcore.management.commands.observe_refresh.POLL_S", 1),
        ):
            call_command("observe_refresh", "--bar-s", "600", "--window-s", "100", stdout=out)
        text = out.getvalue()
        self.assertIn("server has a new valid time for AUSTIN", text)
        self.assertIn("page shows the new valid time for AUSTIN", text)
        self.assertIn("read computed_at", text)
        self.assertIn("Observed: 4 of 4", text)
        self.assertIn("Result: pass", text)


class FakeServerThread:
    """Stands in for Django's LiveServerThread: never opens a socket, ready or not as told."""

    ready = True

    def __init__(self, *args, **kwargs):
        self.is_ready = threading.Event()
        if self.ready:
            self.is_ready.set()
        self.error = None
        self.port = 1
        self.daemon = False

    def start(self):
        pass

    def terminate(self):
        pass


class SilentServerThread(FakeServerThread):
    ready = False

    def terminate(self):
        raise AssertionError("a server that never became ready must not be waited for")


class FailingPlaywright:
    """``sync_playwright()`` whose Chromium cannot be launched (a missing binary or a sandbox error)."""

    def __init__(self):
        self.chromium = mock.Mock()
        self.chromium.launch.side_effect = RuntimeError("Executable doesn't exist at /private/path")

    def start(self):
        return self

    def stop(self):
        pass


class LiveCommandStartupTests(SimpleTestCase):
    """WR-05: no browser is started. A server that does not come up and a Chromium that does not
    launch each stop the command with their own message, never the "Playwright is not installed" one."""

    COMMANDS = (
        ("value_match", ()),
        ("observe_refresh", ("--bar-s", "300", "--window-s", "3")),
        ("usability_session", ("--fixture", "a", "--browser", "chromium", "--headless", "--no-wait")),
    )

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        patcher = mock.patch(
            "dlrcore.supabase.fetch", side_effect=answering(rows_all_states(), day_ahead_rows())
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_command(self, name, args, *, server, playwright=None):
        module = f"dlrcore.management.commands.{name}"
        patches = [
            mock.patch(f"{module}.LiveServerThread", server),
            mock.patch("dlrcore.tests.liveserver.SERVER_WAIT_S", 0),
            self.settings(DEBUG=True),
        ]
        if playwright is not None:
            patches.append(mock.patch("playwright.sync_api.sync_playwright", return_value=playwright))
        with contextlib.ExitStack() as stack:
            for patch in patches:
                stack.enter_context(patch)
            with self.assertRaises(CommandError) as caught:
                call_command(name, *args, stdout=StringIO())
        return str(caught.exception)

    def test_a_server_that_does_not_start_is_reported_as_such(self):
        for name, args in self.COMMANDS:
            with self.subTest(command=name):
                message = self.run_command(name, args, server=SilentServerThread)
                self.assertEqual(message, liveserver.NO_SERVER)
                self.assertNotIn("not installed", message)

    def test_a_browser_that_cannot_launch_is_not_reported_as_a_missing_playwright(self):
        for name, args in self.COMMANDS:
            with self.subTest(command=name):
                message = self.run_command(
                    name, args, server=FakeServerThread, playwright=FailingPlaywright()
                )
                self.assertEqual(message, liveserver.NO_CHROMIUM)
                self.assertNotIn("not installed", message)
                self.assertNotIn("/private/path", message)

    def test_a_missing_playwright_package_keeps_its_own_message(self):
        for name, args in self.COMMANDS:
            with self.subTest(command=name), mock.patch.dict("sys.modules", {"playwright.sync_api": None}):
                message = self.run_command(name, args, server=FakeServerThread)
                self.assertIn("Playwright is not installed", message)
