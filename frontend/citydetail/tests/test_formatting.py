"""Unit tests for the detail-only formatting primitives (plan 01-01, Task 2).

Vectors come from the UI-SPEC: 30 degC -> "86 degF", 5 m/s -> "11 mph", 612 -> "612 W/m2", and
the Technical-details UTC datetime "Nov 27, 9:00 PM UTC". Rounding is ROUND_HALF_UP; a None/invalid
input returns None so the template shows the dash, never "0".
"""

from datetime import datetime, timezone

from django.test import SimpleTestCase

from citydetail.formatting import (
    fahrenheit_display,
    mph_display,
    utc_datetime_display,
    watts_display,
)


class FahrenheitDisplayTests(SimpleTestCase):
    def test_ui_spec_vector(self):
        self.assertEqual(fahrenheit_display(30), "86 °F")

    def test_freezing_point(self):
        self.assertEqual(fahrenheit_display(0), "32 °F")

    def test_rounds_half_up_away_from_zero(self):
        # 37.5 degC -> 99.5 degF -> 100 (half up, away from zero).
        self.assertEqual(fahrenheit_display(37.5), "100 °F")

    def test_none_returns_none(self):
        self.assertIsNone(fahrenheit_display(None))

    def test_non_number_returns_none(self):
        self.assertIsNone(fahrenheit_display("warm"))
        self.assertIsNone(fahrenheit_display(True))


class MphDisplayTests(SimpleTestCase):
    def test_ui_spec_vector(self):
        # 5 m/s = 11.18 mph -> 11.
        self.assertEqual(mph_display(5), "11 mph")

    def test_zero(self):
        self.assertEqual(mph_display(0), "0 mph")

    def test_rounds_half_up(self):
        # 2.012 m/s ~= 4.5 mph -> 5 (half up).
        self.assertEqual(mph_display(2.012), "5 mph")

    def test_none_returns_none(self):
        self.assertIsNone(mph_display(None))


class WattsDisplayTests(SimpleTestCase):
    def test_ui_spec_vector(self):
        self.assertEqual(watts_display(612), "612 W/m²")

    def test_thousands_separator(self):
        self.assertEqual(watts_display(1234), "1,234 W/m²")

    def test_none_returns_none(self):
        self.assertIsNone(watts_display(None))


class UtcDatetimeDisplayTests(SimpleTestCase):
    def test_ui_spec_vector(self):
        dt = datetime(2026, 11, 27, 21, 0, tzinfo=timezone.utc)
        self.assertEqual(utc_datetime_display(dt), "Nov 27, 9:00 PM UTC")

    def test_am_and_no_leading_zero_on_the_day(self):
        dt = datetime(2026, 11, 3, 9, 5, tzinfo=timezone.utc)
        self.assertEqual(utc_datetime_display(dt), "Nov 3, 9:05 AM UTC")

    def test_midnight_is_twelve_am(self):
        dt = datetime(2026, 11, 27, 0, 0, tzinfo=timezone.utc)
        self.assertEqual(utc_datetime_display(dt), "Nov 27, 12:00 AM UTC")

    def test_naive_datetime_is_taken_as_utc(self):
        self.assertEqual(
            utc_datetime_display(datetime(2026, 11, 27, 21, 0)), "Nov 27, 9:00 PM UTC"
        )

    def test_none_returns_none(self):
        self.assertIsNone(utc_datetime_display(None))
