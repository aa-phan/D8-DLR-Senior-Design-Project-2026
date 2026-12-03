"""``get_city_newest``: the detail view's one read (DATA-03, DATA-05).

Same harness as ``test_datalayer``: the clocks and the upstream fetch are patched, so nothing here
touches the network or the real database.
"""

from django.test import SimpleTestCase

from dlrcore import datalayer, supabase
from dlrcore.tests.test_datalayer import DataLayerCase

AUSTIN_ROW = {"city": "AUSTIN", "valid_time": "2026-11-26T18:00:00+00:00", "rating_basis": "x"}


class CityNewestRequestTests(DataLayerCase):
    def setUp(self):
        super().setUp()
        self.fetch.return_value = [AUSTIN_ROW]

    def test_request_shape(self):
        datalayer.get_city_newest("AUSTIN")
        self.fetch.assert_called_once_with(
            "city_rating",
            {
                "select": datalayer.CITY_NEWEST_SELECT,
                "city": "eq.AUSTIN",
                "order": "valid_time.desc",
                "limit": "1",
            },
        )

    def test_select_is_the_32_detail_columns(self):
        columns = datalayer.CITY_NEWEST_SELECT.split(",")
        self.assertEqual(len(columns), 32)
        self.assertEqual(len(set(columns)), 32)
        for needed in ("air_temp_c", "forecast_status", "rating_basis", "computed_at", "alerts"):
            self.assertIn(needed, columns)

    def test_returns_the_row_and_the_envelope(self):
        result = datalayer.get_city_newest("AUSTIN")
        self.assertIsInstance(result, datalayer.CityNewest)
        self.assertEqual(result.row, AUSTIN_ROW)
        self.assertTrue(result.db_ok)
        self.assertFalse(result.never_had_data)
        self.assertFalse(result.timed_out)
        self.assertEqual(result.elapsed_s, 0.0)

    def test_a_row_for_another_city_is_never_returned(self):
        self.fetch.return_value = [dict(AUSTIN_ROW, city="MIDLAND")]
        self.assertIsNone(datalayer.get_city_newest("AUSTIN").row)

    def test_no_row_is_a_success_with_row_none(self):
        self.fetch.return_value = []
        result = datalayer.get_city_newest("AUSTIN")
        self.assertIsNone(result.row)
        self.assertTrue(result.db_ok)
        self.assertFalse(result.never_had_data)


class CityNewestCacheTests(DataLayerCase):
    def setUp(self):
        super().setUp()
        self.fetch.return_value = [AUSTIN_ROW]

    def test_reused_for_119_seconds_then_one_request(self):
        datalayer.get_city_newest("AUSTIN")
        self.at(119)
        datalayer.get_city_newest("AUSTIN")
        self.assertEqual(self.fetch.call_count, 1)
        self.at(120)
        datalayer.get_city_newest("AUSTIN")
        self.assertEqual(self.fetch.call_count, 2)

    def test_each_city_has_its_own_cache(self):
        datalayer.get_city_newest("AUSTIN")
        datalayer.get_city_newest("MIDLAND")
        self.assertEqual(self.fetch.call_count, 2)

    def test_independent_of_the_latest_read(self):
        datalayer.get_latest_ratings()
        datalayer.get_city_newest("AUSTIN")
        self.assertEqual(self.fetch.call_count, 2)

    def test_backoff_60_seconds_after_a_failure_and_last_good_kept(self):
        datalayer.get_city_newest("AUSTIN")
        self.at(120)
        self.fetch.side_effect = supabase.UpstreamError("connection")
        failed = datalayer.get_city_newest("AUSTIN")
        self.assertFalse(failed.db_ok)
        self.assertEqual(failed.row, AUSTIN_ROW)
        self.assertFalse(failed.never_had_data)
        self.at(179)
        datalayer.get_city_newest("AUSTIN")
        self.assertEqual(self.fetch.call_count, 2)
        self.at(180)
        datalayer.get_city_newest("AUSTIN")
        self.assertEqual(self.fetch.call_count, 3)

    def test_timeout_with_nothing_cached(self):
        self.fetch.side_effect = supabase.UpstreamError("timeout")
        result = datalayer.get_city_newest("AUSTIN")
        self.assertIsNone(result.row)
        self.assertTrue(result.never_had_data)
        self.assertTrue(result.timed_out)

    def test_unexpected_exception_never_raises(self):
        self.fetch.side_effect = RuntimeError("boom")
        result = datalayer.get_city_newest("AUSTIN")
        self.assertIsNotNone(result)
        self.assertFalse(result.db_ok)


class CityNewestInputTests(DataLayerCase):
    def test_unknown_or_junk_keys_make_no_request(self):
        for junk in ("NOWHERE", "austin", "", None, 7, "latest", "AUSTIN&x=1"):
            result = datalayer.get_city_newest(junk)
            self.assertIsInstance(result, datalayer.CityNewest)
            self.assertIsNone(result.row)
            self.assertTrue(result.never_had_data)
        self.fetch.assert_not_called()

    def test_one_lock_per_city_is_registered(self):
        for key in ("AUSTIN", "CORPUS_CHRISTI", "MIDLAND", "EL_PASO"):
            self.assertIn(f"newest:{key}", datalayer._locks)
