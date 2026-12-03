"""Cache, back-off, last-good copy, single-flight lock and ageing rules (DATA-02, DATA-05).

The monotonic clock, the UTC clock and the upstream fetch are patched; nothing here touches
the network or the real database.
"""

import inspect
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.cache import cache
from django.test import SimpleTestCase

from dlrcore import datalayer, supabase
from dlrcore.tests.fixtures import day_ahead_row, row

T0 = 5000.0
UTC0 = datetime(2026, 11, 26, 19, 0, 0, tzinfo=timezone.utc)

LATEST_COLUMNS = (
    "city,valid_time,rating_amps,static_rating_amps,status,fallback_gates,"
    "exhausted,age_minutes,is_stale,is_provisional"
)
DAY_AHEAD_COLUMNS = (
    "city,valid_time,forecast_amps,forecast_ci_lower_amps,forecast_ci_upper_amps,lead_minutes,"
    "band_source"
)


class Clock:
    def __init__(self, now):
        self.now = now

    def __call__(self):
        return self.now


class DataLayerCase(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.mono = Clock(T0)
        self.utc = Clock(UTC0)
        self.enterContext(mock.patch("dlrcore.datalayer._monotonic", self.mono))
        self.enterContext(mock.patch("dlrcore.datalayer._utcnow", self.utc))
        self.fetch = self.enterContext(mock.patch("dlrcore.supabase.fetch"))
        self.fetch.return_value = [row()]

    def at(self, seconds):
        """Set both server clocks to ``seconds`` after the start."""
        self.mono.now = T0 + seconds
        self.utc.now = UTC0 + timedelta(seconds=seconds)

    def latest(self):
        return datalayer.get_latest_ratings()

    def day_ahead(self):
        return datalayer.get_day_ahead_upcoming()


class TtlTests(DataLayerCase):
    """EDGE DATA-02 adjacency: 119 s old is reused, 120 s old makes exactly one request."""

    def test_answer_119_seconds_old_is_reused_without_a_request(self):
        self.at(0)
        self.latest()
        self.at(119)
        result = self.latest()
        self.assertEqual(self.fetch.call_count, 1)
        self.assertTrue(result.db_ok)

    def test_answer_120_seconds_old_makes_exactly_one_request(self):
        self.at(0)
        self.latest()
        self.at(120)
        self.latest()
        self.assertEqual(self.fetch.call_count, 2)
        self.latest()
        self.assertEqual(self.fetch.call_count, 2)

    def test_one_request_serves_all_four_cities(self):
        self.fetch.return_value = [row(city) for city in ("AUSTIN", "MIDLAND", "EL_PASO")]
        result = self.latest()
        self.assertEqual(self.fetch.call_count, 1)
        self.assertEqual(set(result.rows_by_city), {"AUSTIN", "MIDLAND", "EL_PASO"})

    def test_a_server_wall_clock_step_changes_neither_caching_nor_ages(self):
        self.at(0)
        first = self.latest()
        self.mono.now = T0 + 119
        self.utc.now = UTC0 + timedelta(days=1)  # wall clock jumps; monotonic does not
        second = self.latest()
        self.assertEqual(self.fetch.call_count, 1)
        self.assertEqual(second.elapsed_s, 119)
        self.assertEqual(second.last_success_utc, first.last_success_utc)
        self.utc.now = UTC0 - timedelta(days=1)  # and backwards
        self.mono.now = T0 + 120
        self.latest()
        self.assertEqual(self.fetch.call_count, 2)


class BackoffTests(DataLayerCase):
    """EDGE DATA-05 adjacency: after a failure at t, nothing before t+60 s, one request at t+60 s."""

    def test_no_request_before_60_seconds_one_request_at_60(self):
        self.fetch.side_effect = supabase.UpstreamError("connection")
        self.at(0)
        self.latest()
        self.assertEqual(self.fetch.call_count, 1)
        self.at(59)
        self.latest()
        self.assertEqual(self.fetch.call_count, 1)
        self.at(60)
        self.latest()
        self.assertEqual(self.fetch.call_count, 2)
        self.latest()
        self.assertEqual(self.fetch.call_count, 2)

    def test_failure_after_a_success_starts_the_backoff_at_the_failure(self):
        self.at(0)
        self.latest()
        self.fetch.side_effect = supabase.UpstreamError("http")
        self.at(130)
        self.latest()
        self.assertEqual(self.fetch.call_count, 2)
        self.at(189)
        self.latest()
        self.assertEqual(self.fetch.call_count, 2)
        self.at(190)
        self.latest()
        self.assertEqual(self.fetch.call_count, 3)

    def test_an_unexpected_exception_in_the_fetch_is_a_failed_read_and_never_raises(self):
        self.fetch.side_effect = RuntimeError("boom")
        self.at(0)
        result = self.latest()
        self.assertFalse(result.db_ok)
        self.assertTrue(result.never_had_data)
        self.latest()
        self.assertEqual(self.fetch.call_count, 1)

    def test_day_ahead_backoff_is_independent_of_the_latest_backoff(self):
        self.fetch.side_effect = supabase.UpstreamError("connection")
        self.at(0)
        self.latest()
        self.fetch.side_effect = None
        self.fetch.return_value = []
        result = self.day_ahead()
        self.assertEqual(self.fetch.call_count, 2)
        self.assertTrue(result.db_ok)


class LastGoodTests(DataLayerCase):
    def test_failure_after_success_returns_the_last_good_rows_aged_correctly(self):
        self.at(0)
        first = self.latest()
        self.fetch.side_effect = supabase.UpstreamError("timeout")
        self.at(130)
        result = self.latest()
        self.assertFalse(result.db_ok)
        self.assertFalse(result.never_had_data)
        self.assertEqual(result.rows_by_city, first.rows_by_city)
        self.assertEqual(result.last_success_utc, first.last_success_utc)
        self.assertEqual(result.last_success_utc, UTC0)
        self.assertEqual(result.elapsed_s, 130)

    def test_every_read_ages_the_copy(self):
        self.at(0)
        self.latest()
        self.fetch.side_effect = supabase.UpstreamError("timeout")
        self.at(130)
        self.latest()
        self.at(150)
        result = self.latest()
        self.assertEqual(self.fetch.call_count, 2)  # 150 s is inside the back-off from 130 s
        self.assertEqual(result.elapsed_s, 150)
        self.assertFalse(result.db_ok)

    def test_a_fresh_cached_answer_is_also_aged_on_every_read(self):
        self.at(0)
        self.latest()
        self.at(40)
        self.assertEqual(self.latest().elapsed_s, 40)
        self.at(95)
        self.assertEqual(self.latest().elapsed_s, 95)

    def test_recovery_replaces_the_last_good_copy(self):
        self.at(0)
        self.latest()
        self.fetch.side_effect = supabase.UpstreamError("http")
        self.at(130)
        self.latest()
        self.fetch.side_effect = None
        self.fetch.return_value = [row(rating_amps=1900)]
        self.at(190)
        result = self.latest()
        self.assertTrue(result.db_ok)
        self.assertEqual(result.rows_by_city["AUSTIN"]["rating_amps"], 1900)
        self.assertEqual(result.elapsed_s, 0)


class NeverHadDataTests(DataLayerCase):
    def test_connection_failure_with_nothing_cached(self):
        self.fetch.side_effect = supabase.UpstreamError("connection")
        result = self.latest()
        self.assertTrue(result.never_had_data)
        self.assertFalse(result.db_ok)
        self.assertFalse(result.timed_out)
        self.assertEqual(result.rows_by_city, {})
        self.assertEqual(result.elapsed_s, 0.0)
        self.assertIsNone(result.last_success_utc)

    def test_timeout_with_nothing_cached_is_reported_as_timed_out(self):
        self.fetch.side_effect = supabase.UpstreamError("timeout")
        result = self.latest()
        self.assertTrue(result.never_had_data)
        self.assertTrue(result.timed_out)

    def test_second_read_inside_the_backoff_makes_no_request(self):
        self.fetch.side_effect = supabase.UpstreamError("timeout")
        self.at(0)
        self.latest()
        self.at(10)
        result = self.latest()
        self.assertEqual(self.fetch.call_count, 1)
        self.assertTrue(result.never_had_data)
        self.assertFalse(result.db_ok)

    def test_never_returns_none_for_either_endpoint(self):
        self.fetch.side_effect = supabase.UpstreamError("connection")
        self.assertIsNotNone(self.latest())
        self.assertIsNotNone(self.day_ahead())


class SingleFlightTests(DataLayerCase):
    def run_threads(self, count, target):
        barrier = threading.Barrier(count)
        results = [None] * count

        def worker(index):
            barrier.wait(timeout=10)
            results[index] = target()

        threads = [threading.Thread(target=worker, args=(i,), daemon=True) for i in range(count)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=15)
        self.assertFalse(any(t.is_alive() for t in threads), "a reader is stuck: lock deadlock")
        return results

    def test_ten_simultaneous_readers_cause_one_upstream_request(self):
        def slow_fetch(table, params):
            time.sleep(0.2)
            return [row()]

        self.fetch.side_effect = slow_fetch
        results = self.run_threads(10, self.latest)
        self.assertEqual(self.fetch.call_count, 1)
        self.assertEqual(len({r.last_success_utc for r in results}), 1)
        self.assertEqual(len({repr(r.rows_by_city) for r in results}), 1)
        self.assertTrue(all(r.db_ok for r in results))

    def test_ten_simultaneous_day_ahead_readers_cause_one_upstream_request(self):
        def slow_fetch(table, params):
            time.sleep(0.2)
            return []

        self.fetch.side_effect = slow_fetch
        self.run_threads(10, self.day_ahead)
        self.assertEqual(self.fetch.call_count, 1)

    def test_ten_simultaneous_readers_of_a_failing_database_cause_one_request(self):
        def slow_failure(table, params):
            time.sleep(0.2)
            raise supabase.UpstreamError("connection")

        self.fetch.side_effect = slow_failure
        results = self.run_threads(10, self.latest)
        self.assertEqual(self.fetch.call_count, 1)
        self.assertTrue(all(r.never_had_data and not r.db_ok for r in results))

    def test_an_exception_in_the_fetch_releases_the_lock_and_records_the_backoff(self):
        self.fetch.side_effect = RuntimeError("boom")
        self.at(0)
        self.latest()
        self.latest()
        self.assertEqual(self.fetch.call_count, 1)  # back-off recorded
        self.fetch.side_effect = None
        self.fetch.return_value = [row()]
        self.at(60)
        results = self.run_threads(1, self.latest)  # a stuck lock would hang here and fail
        self.assertTrue(results[0].db_ok)
        self.assertEqual(self.fetch.call_count, 2)


class EmptyAnswerTests(DataLayerCase):
    """EDGE DATA-02 empty: [] is a successful read."""

    def test_empty_list_is_a_success_with_no_rows(self):
        self.fetch.return_value = []
        result = self.latest()
        self.assertTrue(result.db_ok)
        self.assertFalse(result.never_had_data)
        self.assertEqual(result.rows_by_city, {})

    def test_empty_list_replaces_an_earlier_non_empty_last_good(self):
        self.at(0)
        self.latest()
        self.fetch.return_value = []
        self.at(120)
        self.latest()
        self.fetch.side_effect = supabase.UpstreamError("http")
        self.at(240)
        result = self.latest()
        self.assertFalse(result.db_ok)
        self.assertEqual(result.rows_by_city, {})
        self.assertEqual(result.last_success_utc, UTC0 + timedelta(seconds=120))

    def test_a_failed_read_is_not_a_success(self):
        for kind in ("shape", "decode", "http", "connection", "timeout"):
            with self.subTest(kind=kind):
                cache.clear()
                self.fetch.side_effect = supabase.UpstreamError(kind)
                result = self.latest()
                self.assertFalse(result.db_ok)
                self.assertTrue(result.never_had_data)

    def test_rows_without_a_text_city_are_ignored(self):
        self.fetch.return_value = [{"city": None}, {"nothing": 1}, row("MIDLAND"), {"city": 7}]
        result = self.latest()
        self.assertEqual(list(result.rows_by_city), ["MIDLAND"])


class DuplicateCityTests(DataLayerCase):
    """EDGE DATA-02 ordering: later valid_time wins; a tie or unparsable time keeps the first."""

    def austin_after(self, rows):
        self.fetch.return_value = rows
        return self.latest().rows_by_city["AUSTIN"]

    def test_rows_in_any_order_use_the_later_valid_time(self):
        early = row(valid_time="2026-11-26T18:00:00+00:00", rating_amps=1111)
        late = row(valid_time="2026-11-26T19:00:00+00:00", rating_amps=2222)
        self.assertEqual(self.austin_after([early, late])["rating_amps"], 2222)
        cache.clear()
        self.assertEqual(self.austin_after([late, early])["rating_amps"], 2222)

    def test_equal_valid_time_keeps_the_first_row(self):
        first = row(rating_amps=1111)
        second = row(rating_amps=2222)
        self.assertEqual(self.austin_after([first, second])["rating_amps"], 1111)

    def test_trailing_z_is_read_as_utc(self):
        early = row(valid_time="2026-11-26T18:00:00+00:00", rating_amps=1111)
        late = row(valid_time="2026-11-26T19:00:00Z", rating_amps=2222)
        self.assertEqual(self.austin_after([early, late])["rating_amps"], 2222)

    def test_unparsable_time_keeps_the_first_row(self):
        first = row(valid_time="not a time", rating_amps=1111)
        second = row(valid_time="2026-11-26T19:00:00+00:00", rating_amps=2222)
        self.assertEqual(self.austin_after([first, second])["rating_amps"], 1111)

    def test_other_cities_are_unaffected(self):
        self.fetch.return_value = [row("AUSTIN"), row("MIDLAND", rating_amps=1500)]
        result = self.latest()
        self.assertEqual(result.rows_by_city["MIDLAND"]["rating_amps"], 1500)


class RequestShapeTests(DataLayerCase):
    def test_latest_request_is_exactly_the_ten_columns_ordered_by_city(self):
        self.assertEqual(datalayer.LATEST_SELECT, LATEST_COLUMNS)
        self.latest()
        self.fetch.assert_called_once_with(
            "latest_rating", {"select": LATEST_COLUMNS, "order": "city"}
        )

    def test_day_ahead_request_is_one_all_cities_read_in_time_order(self):
        self.assertEqual(datalayer.DAY_AHEAD_SELECT, DAY_AHEAD_COLUMNS)
        self.day_ahead()
        self.fetch.assert_called_once_with(
            "day_ahead_upcoming",
            {"select": DAY_AHEAD_COLUMNS, "order": "city.asc,valid_time.asc"},
        )

    def test_no_request_derived_value_can_reach_params_or_cache_keys(self):
        self.assertEqual(inspect.signature(datalayer.get_latest_ratings).parameters, {})
        self.assertEqual(inspect.signature(datalayer.get_day_ahead_upcoming).parameters, {})

    def test_cache_keys_are_fixed(self):
        self.latest()
        self.day_ahead()
        for key in (
            "dlr:latest:last_good",
            "dlr:dayahead:last_good",
        ):
            self.assertIsNotNone(cache.get(key), key)


class DayAheadTests(DataLayerCase):
    def test_rows_are_grouped_per_city_and_sorted_by_valid_time(self):
        self.fetch.return_value = [
            day_ahead_row("MIDLAND", "2026-11-27T00:00:00+00:00"),
            day_ahead_row("AUSTIN", "2026-11-27T06:00:00+00:00", forecast_amps=2300),
            day_ahead_row("AUSTIN", "2026-11-27T00:00:00+00:00", forecast_amps=2100),
            day_ahead_row("AUSTIN", "2026-11-26T20:00:00Z", forecast_amps=2000),
            {"city": None},
            "not a row",
        ]
        result = self.day_ahead()
        self.assertEqual(set(result.rows_by_city), {"AUSTIN", "MIDLAND"})
        austin = result.rows_by_city["AUSTIN"]
        self.assertIsInstance(austin, tuple)
        self.assertEqual([r["forecast_amps"] for r in austin], [2000, 2100, 2300])
        self.assertEqual(len(result.rows_by_city["MIDLAND"]), 1)
        self.assertTrue(result.db_ok)
        self.assertFalse(result.never_had_data)

    def test_day_ahead_has_its_own_ttl_and_cache(self):
        self.at(0)
        self.latest()
        self.day_ahead()
        self.assertEqual(self.fetch.call_count, 2)
        self.at(119)
        self.latest()
        self.day_ahead()
        self.assertEqual(self.fetch.call_count, 2)
        self.at(120)
        self.day_ahead()
        self.assertEqual(self.fetch.call_count, 3)

    def test_day_ahead_failure_keeps_the_last_good_rows(self):
        self.fetch.return_value = [day_ahead_row("AUSTIN", "2026-11-27T00:00:00+00:00")]
        self.at(0)
        self.day_ahead()
        self.fetch.side_effect = supabase.UpstreamError("http")
        self.at(130)
        result = self.day_ahead()
        self.assertFalse(result.db_ok)
        self.assertEqual(len(result.rows_by_city["AUSTIN"]), 1)
        self.assertEqual(result.elapsed_s, 130)

    def test_day_ahead_never_had_data(self):
        self.fetch.side_effect = supabase.UpstreamError("timeout")
        result = self.day_ahead()
        self.assertTrue(result.never_had_data)
        self.assertTrue(result.timed_out)
        self.assertEqual(result.rows_by_city, {})


class NoAssertFreshTests(SimpleTestCase):
    """DATA-05: the dashboard never calls the Data Science owner's alarm."""

    def test_no_application_file_names_the_rpc_call(self):
        base = Path(settings.BASE_DIR)
        needle = "assert" + "_fresh"
        scanned = 0
        for folder in ("dlrcore", "homepage"):
            for path in (base / folder).rglob("*"):
                if path.suffix not in {".py", ".html", ".js"} or not path.is_file():
                    continue
                parts = set(path.relative_to(base).parts)
                if "tests" in parts or path.name == "tests.py" or "__pycache__" in parts:
                    continue
                scanned += 1
                self.assertNotIn(needle, path.read_text(encoding="utf-8"), str(path))
        self.assertGreater(scanned, 5)
