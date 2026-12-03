"""UI-18 (DASHBOARD-REQUIREMENTS.md ch. 6.8) for the city detail page, and the proof that its five
reads run at the same time (plan 02-06, user decision 2026-12-03).

The page and the refresh endpoint each make five guarded reads: the card, the newest row, the
history, the upcoming day-ahead rows and the day-ahead status. Read one after another, a slow
database costs five waits; read together it costs about one. Two kinds of proof:

* every read helper is patched to sleep one second and return a valid answer, so serial reads would
  take at least five seconds and concurrent ones take about one (the elapsed time is the proof);
* a real HTTP server on 127.0.0.1 (``dlrcore.tests.slow_db``) answers slowly, with only SUPABASE_URL
  changed, so the production timeouts and the 3.5-second read deadline are what bound the page.
"""

import threading
import time
from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase

from citydetail import views
from citydetail.tests.fixtures import (
    ROW_POPULATED,
    _fake_day_ahead,
    _fake_history,
    _fake_newest,
    _fake_status,
)
from dlrcore.supabase import UpstreamError
from dlrcore.tests.fixtures import ROW_WEATHER_BASED
from dlrcore.tests.slow_db import use_slow_database

SLEEP_S = 1.0
# Five serial sleeps are 5 s; five concurrent ones, plus rendering, stay well under this.
CONCURRENT_LIMIT_S = 2.5


def _card_result():
    """The real card read's answer for a healthy database, built once outside any timing."""
    with mock.patch("dlrcore.supabase.fetch", return_value=[ROW_WEATHER_BASED]):
        cache.clear()
        return views._read_card("AUSTIN")


def _sleeping(result):
    """A read helper that waits SLEEP_S seconds and then returns ``result``."""

    def read(*args, **kwargs):
        time.sleep(SLEEP_S)
        return result

    return read


class _TimedCase(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def get_timed(self, url):
        started = time.monotonic()
        response = self.client.get(url)
        return response, time.monotonic() - started

    def patch_every_read_to_sleep(self):
        reads = {
            "_read_card": _card_result(),
            "_read_newest": _fake_newest(row=ROW_POPULATED),
            "_read_history": _fake_history(),
            "_read_upcoming": _fake_day_ahead(),
            "_read_status": _fake_status(),
        }
        for name, result in reads.items():
            patcher = mock.patch(f"citydetail.views.{name}", side_effect=_sleeping(result))
            patcher.start()
            self.addCleanup(patcher.stop)


class FiveReadsRunTogetherTests(_TimedCase):
    """Serial reads would take 5 s; the helper makes them take about 1 s."""

    def test_the_page_answers_in_about_one_read_when_each_read_takes_a_second(self):
        self.patch_every_read_to_sleep()

        response, elapsed = self.get_timed("/city/austin/")

        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(elapsed, SLEEP_S)
        self.assertLess(elapsed, CONCURRENT_LIMIT_S)

    def test_the_endpoint_answers_in_about_one_read_when_each_read_takes_a_second(self):
        self.patch_every_read_to_sleep()

        response, elapsed = self.get_timed("/city/austin/data/")

        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(elapsed, SLEEP_S)
        self.assertLess(elapsed, CONCURRENT_LIMIT_S)
        self.assertEqual(response.json()["schema"], 1)

    def test_detail_reads_runs_the_five_helpers_once_each_and_returns_their_results(self):
        card = _card_result()
        newest = _fake_newest(row=ROW_POPULATED)
        history = _fake_history()
        upcoming = _fake_day_ahead()
        status = _fake_status()
        with mock.patch("citydetail.views._read_card", return_value=card) as read_card, mock.patch(
            "citydetail.views._read_newest", return_value=newest
        ) as read_newest, mock.patch(
            "citydetail.views._read_history", return_value=history
        ) as read_history, mock.patch(
            "citydetail.views._read_upcoming", return_value=upcoming
        ) as read_upcoming, mock.patch(
            "citydetail.views._read_status", return_value=status
        ) as read_status:
            reads = views._detail_reads("AUSTIN")

        read_card.assert_called_once_with("AUSTIN")
        read_newest.assert_called_once_with("AUSTIN")
        read_history.assert_called_once_with("AUSTIN")
        read_upcoming.assert_called_once_with()
        read_status.assert_called_once_with()
        payload, entry, loading = card
        self.assertIs(reads.payload, payload)
        self.assertIs(reads.entry, entry)
        self.assertIs(reads.loading, loading)
        self.assertIs(reads.newest, newest)
        self.assertIs(reads.history, history)
        self.assertIs(reads.upcoming, upcoming)
        self.assertIs(reads.status, status)

    def test_the_helper_leaves_no_thread_behind(self):
        before = threading.active_count()
        with mock.patch("citydetail.views._read_card", return_value=_card_result()), mock.patch(
            "citydetail.views._read_newest", return_value=None
        ), mock.patch("citydetail.views._read_history", return_value=None), mock.patch(
            "citydetail.views._read_upcoming", return_value=None
        ), mock.patch("citydetail.views._read_status", return_value=None):
            views._detail_reads("AUSTIN")
        self.assertEqual(threading.active_count(), before)

    def test_a_read_that_raises_still_propagates_as_it_did_when_serial(self):
        with mock.patch("citydetail.views._read_card", return_value=_card_result()), mock.patch(
            "citydetail.views._read_newest", side_effect=RuntimeError("boom")
        ), mock.patch("citydetail.views._read_history", return_value=None), mock.patch(
            "citydetail.views._read_upcoming", return_value=None
        ), mock.patch("citydetail.views._read_status", return_value=None):
            with self.assertRaises(RuntimeError):
                views._detail_reads("AUSTIN")


class UnknownSlugStartsNothingTests(_TimedCase):
    def test_an_unknown_slug_makes_no_read_and_starts_no_thread(self):
        before = threading.active_count()
        with mock.patch("citydetail.views.ThreadPoolExecutor") as pool, mock.patch(
            "citydetail.views._detail_reads"
        ) as reads, mock.patch("dlrcore.supabase.fetch") as fetch:
            page = self.client.get("/city/atlantis/")
            data = self.client.get("/city/atlantis/data/")

        self.assertEqual(page.status_code, 200)
        self.assertEqual(data.status_code, 200)
        pool.assert_not_called()
        reads.assert_not_called()
        fetch.assert_not_called()
        self.assertEqual(threading.active_count(), before)


class DetailPageUI18Tests(_TimedCase):
    """UI-18: with production settings the detail page answers inside 5 s whatever the database does."""

    def test_the_page_answers_within_5_s_while_the_database_trickles_its_body(self):
        use_slow_database(self, "trickle_body")

        response, elapsed = self.get_timed("/city/austin/")

        self.assertEqual(response.status_code, 200)
        self.assertLess(elapsed, 5.0)

    def test_the_page_answers_within_5_s_when_the_database_says_nothing_for_7_s(self):
        use_slow_database(self, "silent", hold_s=7.0)

        response, elapsed = self.get_timed("/city/austin/")

        self.assertEqual(response.status_code, 200)
        self.assertLess(elapsed, 5.0)

    def test_the_endpoint_answers_within_5_s_while_the_database_trickles_its_body(self):
        use_slow_database(self, "trickle_body")

        response, elapsed = self.get_timed("/city/austin/data/")

        self.assertEqual(response.status_code, 200)
        self.assertLess(elapsed, 5.0)  # UI-18 allows 10 s for a refresh; 5 s is the page's limit

    def test_a_failed_database_still_answers_fast_and_in_a_known_state(self):
        # A refused connection on every read: the page shows its unavailable states, not an error.
        with mock.patch("dlrcore.supabase.fetch", side_effect=UpstreamError("connection")):
            response, elapsed = self.get_timed("/city/austin/")
        self.assertEqual(response.status_code, 200)
        self.assertLess(elapsed, 5.0)
