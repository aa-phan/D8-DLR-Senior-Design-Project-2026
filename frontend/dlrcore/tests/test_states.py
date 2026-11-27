"""The state function: ch. 5.2 order, the 90-minute boundary, reasons, malformed rows (STA-02/03)."""

from dataclasses import FrozenInstanceError
from datetime import datetime, timezone

from django.test import SimpleTestCase

from dlrcore.states import (
    LATE_AFTER_S,
    REASON_NOT_RECORDED,
    STATION_UNREACHABLE,
    UNKNOWN_CHECK,
    LateVariant,
    decide_state,
)
from dlrcore.tests import fixtures as fx

G1 = "Weather sensor did not report in time"
G4 = "The calculated rating was outside the believable range"
G6 = "An automatic check found the reading unusual, or could not run"
NO_ROW = "No rating received yet"


def state(row, elapsed_s=0, **kwargs):
    return decide_state("AUSTIN", row, elapsed_s, **kwargs)


class StateOrderTests(SimpleTestCase):
    def test_late_row_wins_over_fallback_status(self):
        row = dict(fx.ROW_LATE_91, status="fallback", fallback_gates=["G4"])
        self.assertEqual(state(row).code, "data_late")
        self.assertEqual(state(fx.ROW_LATE_91).code, "data_late")

    def test_fresh_fallback_is_normal_rating_in_use(self):
        result = state(fx.ROW_FALLBACK_G4)
        self.assertEqual(result.code, "normal_in_use")
        self.assertEqual(result.role, "neutral")
        self.assertEqual(result.label, "Normal rating in use")
        self.assertEqual(result.headline, "At normal rating")
        self.assertEqual(result.amps_line, "1,825 A per wire")

    def test_below_normal_is_caution_with_percentage_in_words(self):
        result = state(fx.ROW_BELOW_NORMAL)
        self.assertEqual(result.code, "below_normal")
        self.assertEqual(result.role, "caution")
        self.assertEqual(result.label, "Below normal")
        self.assertEqual(result.headline, "18% below normal")
        self.assertEqual(result.amps_line, "1,500 A per wire · normal 1,825 A")

    def test_one_amp_under_normal_is_weather_based_same_as_normal(self):
        result = state(fx.ROW_SAME_AS_NORMAL)
        self.assertEqual(result.code, "weather_based")
        self.assertEqual(result.role, "info")
        self.assertEqual(result.headline, "Same as normal")

    def test_above_normal_is_weather_based_with_sign(self):
        result = state(fx.ROW_WEATHER_BASED)
        self.assertEqual(result.code, "weather_based")
        self.assertEqual(result.label, "Weather-based rating")
        self.assertEqual(result.headline, "+18% above normal")
        self.assertEqual(result.amps_line, "2,150 A per wire · normal 1,825 A")

    def test_percentage_boundary_between_below_and_same(self):
        for rating, code, headline in (
            (990, "below_normal", "1% below normal"),
            (995, "below_normal", "1% below normal"),
            (996, "weather_based", "Same as normal"),
            (1000, "weather_based", "Same as normal"),
        ):
            with self.subTest(rating=rating):
                result = state(fx.row(rating_amps=rating, static_rating_amps=1000))
                self.assertEqual((result.code, result.headline), (code, headline))

    def test_percentage_rounding_ties_go_away_from_zero(self):
        for rating, headline in (
            (1185, "+19% above normal"),
            (1195, "+20% above normal"),
            (1186, "+19% above normal"),
        ):
            with self.subTest(rating=rating):
                result = state(fx.row(rating_amps=rating, static_rating_amps=1000))
                self.assertEqual(result.headline, headline)

    def test_amps_round_half_up(self):
        low = state(fx.row(rating_amps=2150.4))
        high = state(fx.row(rating_amps=2150.5))
        self.assertEqual(low.amps_line, "2,150 A per wire · normal 1,825 A")
        self.assertEqual(high.amps_line, "2,151 A per wire · normal 1,825 A")


class LateBoundaryTests(SimpleTestCase):
    def test_late_after_is_ninety_minutes(self):
        self.assertEqual(LATE_AFTER_S, 5400)

    def test_fresh_rows_count_down_to_late(self):
        for age, elapsed, late_in in ((89, 0, 60), (89, 30, 30), (89, 59, 1)):
            with self.subTest(age=age, elapsed=elapsed):
                result = state(fx.row(age_minutes=age), elapsed)
                self.assertNotEqual(result.code, "data_late")
                self.assertEqual(result.late_in_s, late_in)

    def test_fresh_age_zero_has_the_full_budget(self):
        result = state(fx.row(age_minutes=0), 0)
        self.assertEqual(result.late_in_s, 5400)
        self.assertEqual(result.age_s, 0)

    def test_age_twelve_minutes(self):
        result = state(fx.row(age_minutes=12), 0)
        self.assertEqual(result.age_s, 720)
        self.assertEqual(result.late_in_s, 4680)

    def test_late_at_and_past_the_boundary(self):
        for age, elapsed in ((89, 59.5), (89, 60), (90, 0), (91, 0)):
            with self.subTest(age=age, elapsed=elapsed):
                result = state(fx.row(age_minutes=age), elapsed)
                self.assertEqual(result.code, "data_late")
                self.assertEqual(result.late_in_s, 0)

    def test_the_flag_alone_makes_a_small_age_late(self):
        result = state(fx.ROW_STALE_FLAG_SMALL_AGE)
        self.assertEqual(result.code, "data_late")
        self.assertEqual(result.late_in_s, 0)
        self.assertEqual(result.age_s, 600)

    def test_the_age_alone_makes_late_when_the_flag_is_false(self):
        self.assertEqual(state(fx.row(age_minutes=90, is_stale=False)).code, "data_late")

    def test_flag_null_or_missing_is_late(self):
        self.assertEqual(state(fx.ROW_STALE_NULL).code, "data_late")
        self.assertEqual(state(fx.without(fx.row(), "is_stale")).code, "data_late")

    def test_age_null_is_late_with_no_age(self):
        result = state(fx.ROW_AGE_NULL)
        self.assertEqual(result.code, "data_late")
        self.assertIsNone(result.age_s)
        self.assertEqual(result.late_in_s, 0)
        self.assertIsNone(result.age_text)  # the page shows the missing-value dash
        self.assertEqual(result.amps_line, "1,825 A per wire")

    def test_age_missing_or_not_a_number_is_late(self):
        for bad in ("12", True, float("nan"), float("inf"), [], {}):
            with self.subTest(bad=bad):
                result = state(fx.row(age_minutes=bad))
                self.assertEqual(result.code, "data_late")
                self.assertIsNone(result.age_s)
        self.assertEqual(state(fx.without(fx.row(), "age_minutes")).code, "data_late")

    def test_negative_age_is_treated_as_zero(self):
        result = state(fx.row(age_minutes=-5), 0)
        self.assertEqual(result.age_s, 0)
        self.assertEqual(result.late_in_s, 5400)

    def test_elapsed_time_moves_age_forward(self):
        result = state(fx.row(age_minutes=12), 125.9)
        self.assertEqual(result.age_s, 845)

    def test_late_row_age_keeps_counting(self):
        result = state(fx.row(age_minutes=190, is_stale=True), 60)
        self.assertEqual(result.age_s, 190 * 60 + 60)


class LateTextTests(SimpleTestCase):
    def test_late_text_shows_the_normal_rating_only(self):
        result = state(fx.ROW_LATE_91)
        self.assertEqual(result.label, "Data late")
        self.assertEqual(result.headline, "Use normal rating")
        self.assertEqual(result.amps_line, "1,825 A per wire")
        self.assertEqual(result.age_prefix, "Last updated")
        self.assertEqual(result.role, "caution")
        self.assertEqual(result.reasons, ())

    def test_no_weather_based_value_in_any_late_entry(self):
        for row in (
            fx.ROW_LATE_91,
            fx.ROW_STALE_FLAG_SMALL_AGE,
            fx.ROW_STALE_NULL,
            fx.ROW_AGE_NULL,
            fx.ROW_STATUS_UNKNOWN,
            fx.ROW_STATUS_MISSING,
            fx.ROW_OK_NO_RATING,
        ):
            result = state(row)
            for text in (result.headline, result.amps_line, result.late.headline,
                         result.late.amps_line):
                for figure in ("2,150", "2150", "18%"):
                    self.assertNotIn(figure, text or "")

    def test_no_row_is_data_late_with_a_dash_for_amps(self):
        result = state(None)
        self.assertEqual(result.code, "data_late")
        self.assertIsNone(result.amps_line)
        self.assertEqual(result.age_text, NO_ROW)
        self.assertEqual(result.late_in_s, 0)
        self.assertIsNone(result.age_s)

    def test_never_had_data_is_data_unavailable(self):
        result = state(None, never_had_data=True)
        self.assertEqual(result.code, "data_unavailable")
        self.assertEqual(result.label, "Data unavailable")
        self.assertEqual(result.headline, "Use normal rating")
        self.assertIsNone(result.amps_line)
        self.assertEqual(
            result.age_text,
            "Can't show a rating for Austin right now. "
            "This page updates automatically when the rating is back.",
        )

    def test_late_variant_for_a_fresh_state_is_data_late(self):
        expected = LateVariant(
            "data_late", "caution", "Data late", "Use normal rating",
            "1,825 A per wire", "Last updated",
        )
        for row in (fx.ROW_WEATHER_BASED, fx.ROW_BELOW_NORMAL, fx.ROW_FALLBACK_G4):
            with self.subTest(row=row["status"], rating=row["rating_amps"]):
                self.assertEqual(state(row).late, expected)

    def test_late_variant_without_a_known_normal_rating_has_no_amps(self):
        result = state(fx.ROW_FALLBACK_NO_STATIC)
        self.assertIsNone(result.late.amps_line)
        self.assertEqual(result.late.label, "Data late")

    def test_late_variant_of_late_and_unavailable_states_is_their_own_text(self):
        late = state(fx.ROW_LATE_91)
        self.assertEqual(late.late.label, late.label)
        self.assertEqual(late.late.amps_line, late.amps_line)
        unavailable = state(None, never_had_data=True)
        self.assertEqual(unavailable.late.code, "data_unavailable")
        self.assertEqual(unavailable.late.label, unavailable.label)

    def test_fresh_states_have_a_current_until_time_and_late_ones_do_not(self):
        fresh = state(fx.ROW_WEATHER_BASED)
        self.assertEqual(
            fresh.current_until_utc, datetime(2026, 11, 26, 20, 30, tzinfo=timezone.utc)
        )
        self.assertIsNone(state(fx.ROW_LATE_91).current_until_utc)
        self.assertIsNone(state(None).current_until_utc)
        self.assertIsNone(state(None, never_had_data=True).current_until_utc)

    def test_unreadable_valid_time_leaves_no_current_until(self):
        for bad in (None, "", "not a time", 5):
            with self.subTest(bad=bad):
                self.assertIsNone(state(fx.row(valid_time=bad)).current_until_utc)


class ReasonTests(SimpleTestCase):
    def reasons(self, row):
        return state(row).reasons

    def test_one_known_code_gives_one_line(self):
        self.assertEqual(self.reasons(fx.ROW_FALLBACK_G4), (G4,))

    def test_exhausted_is_the_only_line(self):
        self.assertEqual(self.reasons(fx.ROW_FALLBACK_EXHAUSTED), (STATION_UNREACHABLE,))
        self.assertEqual(
            self.reasons(fx.ROW_FALLBACK_EXHAUSTED_G4), (STATION_UNREACHABLE,)
        )
        self.assertEqual(
            self.reasons(dict(fx.ROW_FALLBACK_EMPTY, exhausted=True)), (STATION_UNREACHABLE,)
        )

    def test_check_order_wins_over_array_order(self):
        self.assertEqual(self.reasons(fx.ROW_FALLBACK_G4_G1), (G1, G4))

    def test_a_repeated_code_gives_one_line(self):
        self.assertEqual(self.reasons(dict(fx.ROW_FALLBACK_G4, fallback_gates=["G4", "G4"])), (G4,))

    def test_unrecognised_codes_collapse_into_one_line(self):
        for gates in (["G9"], ["G5"], ["G9", "G7"], ["g4"], [None], [["G4"]], [4]):
            with self.subTest(gates=gates):
                self.assertEqual(
                    self.reasons(dict(fx.ROW_FALLBACK_G4, fallback_gates=gates)),
                    (UNKNOWN_CHECK,),
                )
        self.assertEqual(self.reasons(fx.ROW_FALLBACK_UNKNOWN), (UNKNOWN_CHECK,))
        self.assertEqual(self.reasons(fx.ROW_FALLBACK_G5), (UNKNOWN_CHECK,))

    def test_unknown_line_comes_last(self):
        row = dict(fx.ROW_FALLBACK_G4, fallback_gates=["G9", "G4"])
        self.assertEqual(self.reasons(row), (G4, UNKNOWN_CHECK))
        row = dict(fx.ROW_FALLBACK_G4, fallback_gates=["G6", "G9", "G1"])
        self.assertEqual(self.reasons(row), (G1, G6, UNKNOWN_CHECK))

    def test_empty_null_and_missing_give_reason_not_recorded(self):
        self.assertEqual(self.reasons(fx.ROW_FALLBACK_EMPTY), (REASON_NOT_RECORDED,))
        self.assertEqual(self.reasons(fx.ROW_FALLBACK_NULL_GATES), (REASON_NOT_RECORDED,))
        self.assertEqual(
            self.reasons(fx.without(fx.ROW_FALLBACK_G4, "fallback_gates")),
            (REASON_NOT_RECORDED,),
        )
        self.assertEqual(
            self.reasons(dict(fx.ROW_FALLBACK_G4, fallback_gates="G4")), (REASON_NOT_RECORDED,)
        )

    def test_exhausted_must_be_exactly_true(self):
        row = dict(fx.ROW_FALLBACK_G4, exhausted="yes")
        self.assertEqual(self.reasons(row), (G4,))

    def test_every_other_state_has_no_reasons(self):
        for row in (
            fx.ROW_WEATHER_BASED, fx.ROW_BELOW_NORMAL, fx.ROW_LATE_91, fx.ROW_STATUS_UNKNOWN,
            fx.ROW_OK_NO_STATIC, dict(fx.ROW_LATE_91, status="fallback", fallback_gates=["G4"]),
        ):
            self.assertEqual(state(row).reasons, ())
        self.assertEqual(state(None).reasons, ())
        self.assertEqual(state(None, never_had_data=True).reasons, ())

    def test_no_code_appears_in_any_display_string(self):
        row = dict(fx.ROW_FALLBACK_G4, fallback_gates=["G1", "G4", "G6", "G9"])
        result = state(row)
        text = " ".join(str(v) for v in (*result.reasons, result.headline, result.label))
        for code in ("G1", "G4", "G6", "G9", "EXHAUSTED"):
            self.assertNotIn(code, text)


class MalformedRowTests(SimpleTestCase):
    def test_unknown_or_missing_status_is_data_late_with_normal_amps(self):
        for row in (fx.ROW_STATUS_UNKNOWN, fx.ROW_STATUS_MISSING):
            result = state(row)
            self.assertEqual(result.code, "data_late")
            self.assertEqual(result.amps_line, "1,825 A per wire")
            self.assertEqual(result.late_in_s, 0)

    def test_ok_without_a_rating_is_data_late_with_normal_amps(self):
        result = state(fx.ROW_OK_NO_RATING)
        self.assertEqual(result.code, "data_late")
        self.assertEqual(result.amps_line, "1,825 A per wire")
        self.assertEqual(result.late_in_s, 0)

    def test_ok_without_a_usable_normal_rating_is_data_unavailable(self):
        for row in (fx.ROW_OK_NO_STATIC, fx.ROW_OK_ZERO_STATIC):
            result = state(row)
            self.assertEqual(result.code, "data_unavailable")
            self.assertIsNone(result.amps_line)
            self.assertEqual(result.headline, "Use normal rating")
            self.assertEqual(result.late_in_s, 0)
            self.assertIsNone(result.current_until_utc)

    def test_negative_normal_rating_is_not_usable(self):
        self.assertEqual(state(fx.row(static_rating_amps=-5)).code, "data_unavailable")

    def test_fallback_without_a_normal_rating_still_shows_normal_in_use(self):
        result = state(fx.ROW_FALLBACK_NO_STATIC)
        self.assertEqual(result.code, "normal_in_use")
        self.assertIsNone(result.amps_line)

    def test_amps_that_are_not_numbers_are_missing(self):
        result = state(fx.row(rating_amps="2150"))
        self.assertEqual(result.code, "data_late")
        self.assertEqual(state(fx.row(static_rating_amps="1825")).code, "data_unavailable")
        self.assertEqual(state(fx.row(rating_amps=True)).code, "data_late")

    def test_a_row_that_is_not_a_dict_never_raises(self):
        for bad in ("row", 5, [], ()):
            with self.subTest(bad=bad):
                self.assertEqual(state(bad).code, "data_late")

    def test_an_empty_dict_never_raises(self):
        result = state({})
        self.assertEqual(result.code, "data_late")
        self.assertIsNone(result.amps_line)

    def test_every_status_and_flag_combination_decides(self):
        for status in ("ok", "fallback", "mystery", None, 5, ["ok"]):
            for stale in (True, False, None, "false", 0):
                for age in (None, 0, 89, 91, "x"):
                    with self.subTest(status=status, stale=stale, age=age):
                        row = fx.row(status=status, is_stale=stale, age_minutes=age)
                        self.assertIn(
                            state(row, 30).code,
                            {"data_late", "data_unavailable", "normal_in_use",
                             "below_normal", "weather_based"},
                        )


class ColumnAndPurityTests(SimpleTestCase):
    def test_unknown_columns_change_nothing(self):
        self.assertEqual(state(fx.ROW_EXTRA_COLUMN), state(fx.ROW_WEATHER_BASED))

    def test_provisional_is_true_only_for_true(self):
        self.assertIs(state(fx.ROW_PROVISIONAL).is_provisional, True)
        self.assertIs(state(fx.ROW_WEATHER_BASED).is_provisional, False)
        self.assertIs(state(fx.row(is_provisional=1)).is_provisional, False)
        self.assertIs(state(fx.row(is_provisional=None)).is_provisional, False)
        self.assertIs(state(fx.without(fx.row(), "is_provisional")).is_provisional, False)

    def test_same_input_twice_gives_equal_values(self):
        row = dict(fx.ROW_FALLBACK_G4_G1)
        self.assertEqual(state(row, 12.5), state(row, 12.5))
        self.assertEqual(row, fx.ROW_FALLBACK_G4_G1)  # the input is not changed

    def test_city_state_is_immutable(self):
        result = state(fx.ROW_WEATHER_BASED)
        with self.assertRaises(FrozenInstanceError):
            result.headline = "changed"
        with self.assertRaises(FrozenInstanceError):
            result.late.headline = "changed"

    def test_city_name_comes_from_the_fixed_list(self):
        self.assertEqual(decide_state("CORPUS_CHRISTI", None, 0).name, "Corpus Christi")
        self.assertEqual(decide_state("EL_PASO", None, 0).name, "El Paso")
