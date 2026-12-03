"""``get_city_history`` and ``get_day_ahead_status``: the detail page's Phase 2 reads (D-24, D-25).

Same harness as ``test_datalayer``: the clocks and the upstream fetch are patched, so nothing here
touches the network or the real database.
"""

from dlrcore import datalayer, supabase
from dlrcore.tests.test_datalayer import DataLayerCase


def hist_row(city="AUSTIN", hour=0):
    return {"city": city, "valid_time": f"2026-11-26T{hour:02d}:00:00+00:00", "rating_amps": 2000}


NEWEST_FIRST = [hist_row(hour=h) for h in (3, 2, 1)]

STATUS_ROWS = [
    {"city": "AUSTIN", "is_late": False, "upcoming_count": 4},
    {"city": "MIDLAND", "is_late": True, "upcoming_count": 0},
]


class CityHistoryRequestTests(DataLayerCase):
    def setUp(self):
        super().setUp()
        self.fetch.return_value = NEWEST_FIRST

    def test_request_shape_has_no_time_filter(self):
        datalayer.get_city_history("AUSTIN", 168)
        self.fetch.assert_called_once_with(
            "city_rating",
            {
                "select": datalayer.CITY_HISTORY_SELECT,
                "city": "eq.AUSTIN",
                "order": "valid_time.desc",
                "limit": "168",
            },
        )

    def test_select_is_city_plus_the_eight_history_columns(self):
        self.assertEqual(
            datalayer.CITY_HISTORY_SELECT,
            "city,valid_time,rating_amps,static_rating_amps,status,config_fingerprint,"
            "forecast_model_sha256,anomaly_model_sha256,origin",
        )

    def test_rows_come_back_oldest_first(self):
        result = datalayer.get_city_history("AUSTIN", 168)
        self.assertIsInstance(result, datalayer.CityHistory)
        self.assertEqual([r["valid_time"][11:13] for r in result.rows], ["01", "02", "03"])
        self.assertIsInstance(result.rows, tuple)
        self.assertTrue(result.db_ok)
        self.assertFalse(result.never_had_data)

    def test_rows_for_another_city_are_dropped(self):
        self.fetch.return_value = [hist_row(), hist_row("MIDLAND", 5)]
        rows = datalayer.get_city_history("AUSTIN", 168).rows
        self.assertEqual([r["city"] for r in rows], ["AUSTIN"])

    def test_every_hours_value_reads_the_same_168_rows_from_one_cache(self):
        for hours in (24, 168, 0, -5, "24", None, 10**9):
            datalayer.get_city_history("AUSTIN", hours)
        self.fetch.assert_called_once()
        self.assertEqual(self.fetch.call_args.args[1]["limit"], "168")

    def test_no_rows_is_a_success_with_empty_rows(self):
        self.fetch.return_value = []
        result = datalayer.get_city_history("AUSTIN", 168)
        self.assertEqual(result.rows, ())
        self.assertTrue(result.db_ok)
        self.assertFalse(result.never_had_data)


class CityHistoryCacheTests(DataLayerCase):
    def setUp(self):
        super().setUp()
        self.fetch.return_value = NEWEST_FIRST

    def test_reused_for_119_seconds_then_one_request(self):
        datalayer.get_city_history("AUSTIN", 168)
        self.at(119)
        datalayer.get_city_history("AUSTIN", 24)
        self.assertEqual(self.fetch.call_count, 1)
        self.at(120)
        datalayer.get_city_history("AUSTIN", 168)
        self.assertEqual(self.fetch.call_count, 2)

    def test_each_city_has_its_own_cache_separate_from_newest(self):
        datalayer.get_city_history("AUSTIN", 168)
        datalayer.get_city_history("MIDLAND", 168)
        datalayer.get_city_newest("AUSTIN")
        self.assertEqual(self.fetch.call_count, 3)

    def test_backoff_keeps_last_good_rows(self):
        datalayer.get_city_history("AUSTIN", 168)
        self.at(120)
        self.fetch.side_effect = supabase.UpstreamError("connection")
        failed = datalayer.get_city_history("AUSTIN", 168)
        self.assertFalse(failed.db_ok)
        self.assertEqual(len(failed.rows), 3)
        self.at(179)
        datalayer.get_city_history("AUSTIN", 168)
        self.assertEqual(self.fetch.call_count, 2)

    def test_timeout_with_nothing_cached(self):
        self.fetch.side_effect = supabase.UpstreamError("timeout")
        result = datalayer.get_city_history("AUSTIN", 168)
        self.assertEqual(result.rows, ())
        self.assertTrue(result.never_had_data)
        self.assertTrue(result.timed_out)

    def test_unexpected_exception_never_raises(self):
        self.fetch.side_effect = RuntimeError("boom")
        self.assertFalse(datalayer.get_city_history("AUSTIN", 168).db_ok)


class CityHistoryInputTests(DataLayerCase):
    def test_unknown_or_junk_keys_make_no_request(self):
        for junk in ("NOWHERE", "austin", "", None, 7, "latest", "AUSTIN&x=1"):
            result = datalayer.get_city_history(junk, 168)
            self.assertIsInstance(result, datalayer.CityHistory)
            self.assertEqual(result.rows, ())
            self.assertTrue(result.never_had_data)
        self.fetch.assert_not_called()

    def test_one_lock_per_city_is_registered(self):
        for key in ("AUSTIN", "CORPUS_CHRISTI", "MIDLAND", "EL_PASO"):
            self.assertIn(f"history:{key}", datalayer._locks)


class DayAheadStatusTests(DataLayerCase):
    def setUp(self):
        super().setUp()
        self.fetch.return_value = STATUS_ROWS

    def test_request_shape(self):
        datalayer.get_day_ahead_status()
        self.fetch.assert_called_once_with(
            "day_ahead_status",
            {
                "select": "city,checked_at,next_target_time,upcoming_count,newest_issued_at,"
                "missing_targets,is_late",
                "order": "city",
            },
        )

    def test_rows_by_city_and_envelope(self):
        result = datalayer.get_day_ahead_status()
        self.assertIsInstance(result, datalayer.DayAheadStatus)
        self.assertEqual(set(result.rows_by_city), {"AUSTIN", "MIDLAND"})
        self.assertTrue(result.rows_by_city["MIDLAND"]["is_late"])
        self.assertTrue(result.db_ok)

    def test_cached_for_119_seconds_and_independent_of_day_ahead(self):
        datalayer.get_day_ahead_status()
        self.at(119)
        datalayer.get_day_ahead_status()
        self.assertEqual(self.fetch.call_count, 1)
        datalayer.get_day_ahead_upcoming()
        self.assertEqual(self.fetch.call_count, 2)

    def test_failure_with_nothing_cached(self):
        self.fetch.side_effect = supabase.UpstreamError("timeout")
        result = datalayer.get_day_ahead_status()
        self.assertEqual(result.rows_by_city, {})
        self.assertTrue(result.never_had_data)
        self.assertTrue(result.timed_out)

    def test_junk_rows_are_skipped(self):
        self.fetch.return_value = [None, {"city": 7}, {"no": "city"}, STATUS_ROWS[0]]
        self.assertEqual(set(datalayer.get_day_ahead_status().rows_by_city), {"AUSTIN"})

    def test_lock_registered(self):
        self.assertIn("daystatus", datalayer._locks)
