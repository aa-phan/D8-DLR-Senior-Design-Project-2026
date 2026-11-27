"""Display formatting: Central Time, age phrases, amps, percentages (UI-06, UI-07, UI-SPEC)."""

import json
import re
from datetime import datetime, timezone
from pathlib import Path

from django.test import SimpleTestCase

from dlrcore import formatting
from dlrcore.formatting import (
    age_phrase,
    age_words,
    amps_display,
    central_datetime_display,
    central_time_display,
    headline_for_percent,
    lead_phrase,
    parse_timestamp,
    whole_percent,
)

VECTORS = json.loads(
    (Path(__file__).with_name("age_phrase_vectors.json")).read_text(encoding="utf-8")
)


def utc(text):
    return datetime.fromisoformat(text)


class CentralTimeTests(SimpleTestCase):
    def test_winter_is_cst(self):
        self.assertEqual(central_time_display(utc("2026-11-11T20:00:00+00:00")), "2:00 PM CST")

    def test_summer_is_cdt(self):
        self.assertEqual(central_time_display(utc("2026-07-15T20:00:00+00:00")), "3:00 PM CDT")

    def test_just_after_midnight_is_twelve_am(self):
        self.assertEqual(central_time_display(utc("2026-11-26T06:05:00+00:00")), "12:05 AM CST")

    def test_noon_is_twelve_pm(self):
        self.assertEqual(central_time_display(utc("2026-11-26T18:00:00+00:00")), "12:00 PM CST")

    def test_a_naive_datetime_is_treated_as_utc(self):
        self.assertEqual(central_time_display(datetime(2026, 11, 11, 20, 0)), "2:00 PM CST")

    def test_current_until_is_ninety_minutes_after_valid_time(self):
        from datetime import timedelta

        valid = utc("2026-11-11T20:00:00+00:00")
        self.assertEqual(central_time_display(valid + timedelta(minutes=90)), "3:30 PM CST")

    def test_a_date_with_a_time_and_no_leading_zero_on_the_day(self):
        self.assertEqual(
            central_datetime_display(utc("2026-11-27T21:00:00+00:00")), "Nov 27, 3:00 PM CST"
        )
        self.assertEqual(
            central_datetime_display(utc("2026-07-04T15:07:00+00:00")), "Jul 4, 10:07 AM CDT"
        )

    def test_every_month_has_its_three_letter_name(self):
        names = [
            central_datetime_display(datetime(2026, month, 15, 18, 0, tzinfo=timezone.utc))[:3]
            for month in range(1, 13)
        ]
        self.assertEqual(
            names,
            ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        )

    def test_the_date_follows_central_time_not_utc(self):
        self.assertEqual(
            central_datetime_display(utc("2026-11-28T03:30:00+00:00")), "Nov 27, 9:30 PM CST"
        )

    def test_source_uses_no_windows_unsafe_strftime_directive(self):
        source = Path(formatting.__file__).read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"%-", source))
        self.assertIsNone(re.search(r"%p", source))
        self.assertNotIn("strftime", source)


class ParseTimestampTests(SimpleTestCase):
    def test_accepts_offset_z_and_fractional_seconds(self):
        expected = datetime(2026, 11, 11, 20, 0, tzinfo=timezone.utc)
        self.assertEqual(parse_timestamp("2026-11-11T20:00:00+00:00"), expected)
        self.assertEqual(parse_timestamp("2026-11-11T20:00:00Z"), expected)
        self.assertEqual(
            parse_timestamp("2026-11-11T20:00:00.250000+00:00"),
            datetime(2026, 11, 11, 20, 0, 0, 250000, tzinfo=timezone.utc),
        )

    def test_other_offsets_are_kept_as_the_same_instant(self):
        parsed = parse_timestamp("2026-11-11T14:00:00-06:00")
        self.assertEqual(parsed, datetime(2026, 11, 11, 20, 0, tzinfo=timezone.utc))

    def test_a_missing_offset_means_utc(self):
        self.assertEqual(
            parse_timestamp("2026-11-11T20:00:00"),
            datetime(2026, 11, 11, 20, 0, tzinfo=timezone.utc),
        )

    def test_anything_else_is_none(self):
        for bad in (None, "", "not a time", 5, 1.5, [], {}, b"2026-11-11T20:00:00Z"):
            with self.subTest(bad=bad):
                self.assertIsNone(parse_timestamp(bad))


class AgePhraseTests(SimpleTestCase):
    def test_there_are_twelve_shared_vectors(self):
        self.assertEqual(len(VECTORS), 12)

    def test_short_phrase_matches_every_vector(self):
        for vector in VECTORS:
            with self.subTest(minutes=vector["minutes"]):
                self.assertEqual(age_phrase(vector["minutes"]), vector["short"])

    def test_spoken_phrase_matches_every_vector(self):
        for vector in VECTORS:
            with self.subTest(minutes=vector["minutes"]):
                self.assertEqual(age_words(vector["minutes"]), vector["words"])

    def test_missing_or_unusable_minutes_give_none(self):
        for bad in (None, "12", True, float("nan"), float("inf"), [], {}):
            with self.subTest(bad=bad):
                self.assertIsNone(age_phrase(bad))
                self.assertIsNone(age_words(bad))

    def test_a_negative_number_is_treated_as_zero(self):
        self.assertEqual(age_phrase(-5), "just now")
        self.assertEqual(age_words(-5), "just now")

    def test_fractions_round_down(self):
        self.assertEqual(age_phrase(12.9), "12 min ago")
        self.assertEqual(age_words(59.99), "59 minutes ago")

    def test_a_day_or_more_drops_the_minutes(self):
        self.assertEqual(age_phrase(1441), "1 d ago")
        self.assertEqual(age_phrase(2 * 1440 + 3 * 60 + 59), "2 d 3 h ago")
        self.assertEqual(age_words(2 * 1440 + 3 * 60 + 59), "2 days 3 hours ago")


class LeadPhraseTests(SimpleTestCase):
    def test_lead_phrases(self):
        for seconds, expected in (
            (2700, "in 45 min"),
            (23400, "in 6 h 30 min"),
            (21600, "in 6 h"),
            (93600, "in 1 d 2 h"),
            (30, "in under 1 min"),
            (60, "in 1 min"),
            (0, "in under 1 min"),
            (-30, "in under 1 min"),
        ):
            with self.subTest(seconds=seconds):
                self.assertEqual(lead_phrase(seconds), expected)

    def test_missing_seconds_give_none(self):
        for bad in (None, "30", True, float("nan")):
            self.assertIsNone(lead_phrase(bad))


class AmpsAndPercentTests(SimpleTestCase):
    def test_amps_round_half_up_with_a_thousands_separator(self):
        for value, expected in (
            (2150.4, "2,150 A"),
            (2150.5, "2,151 A"),
            (999.5, "1,000 A"),
            (1825, "1,825 A"),
            (0, "0 A"),
        ):
            with self.subTest(value=value):
                self.assertEqual(amps_display(value), expected)

    def test_amps_that_are_not_numbers_give_none(self):
        for bad in (None, "abc", "2150", float("nan"), float("inf"), True, [], {}):
            with self.subTest(bad=bad):
                self.assertIsNone(amps_display(bad))

    def test_whole_percent_ties_go_away_from_zero(self):
        self.assertEqual(whole_percent(1185, 1000), 19)
        self.assertEqual(whole_percent(1195, 1000), 20)
        self.assertEqual(whole_percent(995, 1000), -1)
        self.assertEqual(whole_percent(1186, 1000), 19)
        self.assertEqual(whole_percent(996, 1000), 0)
        self.assertEqual(whole_percent(2150, 1825), 18)
        self.assertEqual(whole_percent(1500, 1825), -18)

    def test_headlines(self):
        self.assertEqual(headline_for_percent(whole_percent(1186, 1000)), "+19% above normal")
        self.assertEqual(headline_for_percent(whole_percent(996, 1000)), "Same as normal")
        self.assertEqual(headline_for_percent(whole_percent(995, 1000)), "1% below normal")
        self.assertEqual(headline_for_percent(whole_percent(1500, 1825)), "18% below normal")
        self.assertEqual(headline_for_percent(0), "Same as normal")
        self.assertEqual(headline_for_percent(1), "+1% above normal")
        self.assertEqual(headline_for_percent(-1), "1% below normal")
