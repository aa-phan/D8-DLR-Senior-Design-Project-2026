"""Unit tests for the history chart model (``citydetail.history``), plan 02-01 Task 3.

No HTML, no Django request: the model is pure Python, so every UI-09 rule, the Central Time ticks
and the tooltip placement are checked in milliseconds. Fixtures come from
``citydetail.tests.fixtures`` (the UI-09 "Done when" window, a backfill run, a single row and the
2026-11-01 clock-change window).
"""

import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from django.test import SimpleTestCase

from citydetail import history
from citydetail.tests.fixtures import (
    CLOCK_CHANGE_NEWEST,
    HISTORY_BACKFILL_ROWS,
    HISTORY_CLOCK_CHANGE_ROWS,
    HISTORY_SINGLE_ROW,
    HISTORY_UI09_ROWS,
    NEWEST_HOUR,
    UI09_BELOW_SLOT,
    UI09_CHANGE_SLOT,
    UI09_FALLBACK_SLOT,
    history_row,
    history_rows,
)

COORDINATE = re.compile(r"^-?\d+(\.\d{1,2})?$")
STEP_24 = 776 / 23  # width of one hour slot in the 24-hour window
STEP_7D = 776 / 167


def build(rows, key="AUSTIN", name="Austin"):
    return history.build_history(rows, city_key=key, city_name=name)


def window(rows, which="24h", **kwargs):
    model = build(rows, **kwargs)
    return next(w for w in model["windows"] if w["key"] == which)


def slot_time(slot, hours=24, newest=NEWEST_HOUR):
    """The valid_time string of hour slot ``slot`` (0 = oldest) in a window ending at ``newest``."""
    end = datetime.fromisoformat(newest)
    return (end - timedelta(hours=hours - 1 - slot)).isoformat()


def slot_x(slot, hours=24):
    return 64 + slot * 776 / (hours - 1)


def with_slots(rows, **by_slot):
    """A copy of ``rows`` with ``slot_N={...overrides}`` applied to the row at index N."""
    out = [dict(row) for row in rows]
    for name, overrides in by_slot.items():
        out[int(name.split("_")[1])].update(overrides)
    return out


def strings_in(value):
    """Every string anywhere inside a model (keys excluded)."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings_in(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from strings_in(item)


class ConstantsTests(SimpleTestCase):
    def test_read_hours_and_windows(self):
        self.assertEqual(history.READ_HOURS, 168)
        self.assertEqual(
            history.WINDOWS, (("24h", 24, "Last 24 hours"), ("7d", 168, "Last 7 days"))
        )

    def test_the_module_uses_no_locale_dependent_date_formatting_and_no_django(self):
        source = (Path(history.__file__)).read_text(encoding="utf-8")
        self.assertNotIn("strftime", source)
        self.assertNotIn("from django", source)
        self.assertNotIn("import django", source)
        self.assertNotIn("|date", source)


class WindowRowsTests(SimpleTestCase):
    def test_thirty_hourly_rows_give_the_newest_24_for_the_24_hour_window(self):
        rows = history_rows(30)
        self.assertEqual(history.window_rows(rows, 24), rows[-24:])

    def test_two_hundred_rows_give_168_for_the_7_day_window(self):
        rows = history_rows(200)
        self.assertEqual(history.window_rows(rows, 168), rows[-168:])

    def test_a_row_with_an_unreadable_time_is_dropped(self):
        rows = history_rows(3) + [history_row("not a time"), history_row(None)]
        self.assertEqual(history.window_rows(rows, 24), rows[:3])
        model = build(rows)
        self.assertEqual(len(model["windows"][0]["table_rows"]), 3)

    def test_a_repeated_instant_is_kept_once_and_the_first_row_wins(self):
        first = history_row(NEWEST_HOUR, rating_amps=2000)
        second = history_row("2026-12-02T20:00:00Z", rating_amps=2100)
        kept = history.window_rows([first, second], 24)
        self.assertEqual(kept, [first])

    def test_rows_are_returned_oldest_first_whatever_the_input_order(self):
        rows = history_rows(5)
        shuffled = [rows[3], rows[0], rows[4], rows[2], rows[1]]
        self.assertEqual(history.sorted_rows(shuffled), rows)

    def test_the_window_ends_at_the_newest_row_not_at_the_wall_clock(self):
        # Fixed 2026 rows are years in the past or future of the test run; the cut is the same.
        old = history_rows(30, newest="2001-01-01T00:00:00+00:00")
        self.assertEqual(history.window_rows(old, 24), old[-24:])

    def test_no_rows_give_an_empty_window_and_an_empty_model(self):
        self.assertEqual(history.window_rows([], 24), [])
        model = build([])
        self.assertFalse(model["has_rows"])
        self.assertEqual(model["windows"], [])

    def test_the_model_reports_the_newest_row_as_an_opaque_string_and_central_text(self):
        model = build(history_rows(24))
        self.assertTrue(model["has_rows"])
        self.assertEqual(model["newest_valid_time"], NEWEST_HOUR)
        self.assertEqual(model["newest_text"], "2:00 PM CST")
        self.assertEqual([w["key"] for w in model["windows"]], ["24h", "7d"])


class InterfaceTests(SimpleTestCase):
    KEYS = {
        "key", "hours", "label", "chart_label", "caption", "gaps_text", "points", "segments",
        "normal_segments", "normal_label", "shading", "markers", "archive", "archive_label",
        "gridlines", "ticks", "dots", "table_rows",
    }

    def test_every_window_carries_the_documented_keys(self):
        for w in build(HISTORY_UI09_ROWS)["windows"]:
            with self.subTest(window=w["key"]):
                self.assertTrue(self.KEYS <= set(w), self.KEYS - set(w))

    def test_chart_label_names_the_city_and_the_window(self):
        w = window(history_rows(24))
        self.assertEqual(
            w["chart_label"],
            "Rating history chart for Austin, last 24 hours. Use the left and right arrow keys "
            "to move between hours, or open Show as table.",
        )
        self.assertIn("last 7 days", window(history_rows(24), "7d")["chart_label"])

    def test_point_hit_and_tip_keys(self):
        point = window(history_rows(24))["points"][0]
        self.assertTrue({"time", "state", "x", "y", "label", "hit", "tip"} <= set(point))
        self.assertTrue({"x", "width"} <= set(point["hit"]))
        self.assertTrue({"x", "y", "width", "height", "lines"} <= set(point["tip"]))


class GapTests(SimpleTestCase):
    def test_a_two_hour_gap_is_counted_in_words(self):
        w = window(HISTORY_UI09_ROWS)
        self.assertEqual(w["gaps_text"], "No rating for 2 hours in this window.")

    def test_a_one_hour_gap_uses_the_singular(self):
        rows = history_rows(24)
        del rows[5]
        self.assertEqual(window(rows)["gaps_text"], "No rating for 1 hour in this window.")

    def test_no_gap_gives_an_empty_line(self):
        self.assertEqual(window(history_rows(24))["gaps_text"], "")

    def test_a_row_with_no_rating_is_a_table_row_and_a_gap_but_not_a_point(self):
        rows = with_slots(history_rows(24), slot_5={"rating_amps": None})
        w = window(rows)
        self.assertEqual(len(w["points"]), 23)
        self.assertEqual(len(w["table_rows"]), 24)
        self.assertEqual(w["gaps_text"], "No rating for 1 hour in this window.")
        row = next(r for r in w["table_rows"] if r["time"] == slot_time(5))
        self.assertIsNone(row["rating"])
        self.assertIsNone(row["compared"])
        self.assertNotIn(slot_time(5), [p["time"] for p in w["points"]])

    def test_segments_never_join_across_a_gap(self):
        rows = history_rows(24)
        del rows[10]
        w = window(rows)
        self.assertEqual(len(w["segments"]), 2)
        self.assertEqual(len(w["normal_segments"]), 2)

    def test_a_short_history_counts_the_empty_slots_before_it(self):
        w = window(history_rows(24), "7d")
        self.assertEqual(len(w["points"]), 24)
        self.assertEqual(w["gaps_text"], "No rating for 144 hours in this window.")


class HourStateTests(SimpleTestCase):
    def test_hour_state_follows_the_cards_own_rule(self):
        cases = (
            (history_row(NEWEST_HOUR, rating_amps=2100), "weather_based"),
            (history_row(NEWEST_HOUR, rating_amps=1806), "below_normal"),
            (history_row(NEWEST_HOUR, rating_amps=1825), "weather_based"),
            (history_row(NEWEST_HOUR, rating_amps=1818), "weather_based"),
            (history_row(NEWEST_HOUR, status="fallback", rating_amps=1825), "normal_in_use"),
            (history_row(NEWEST_HOUR, static_rating_amps=None), None),
            (history_row(NEWEST_HOUR, status="mystery"), None),
            (history_row(NEWEST_HOUR, rating_amps=None), None),
        )
        for row, expected in cases:
            with self.subTest(row=row):
                self.assertEqual(history.hour_state("AUSTIN", row), expected)

    def test_a_fallback_hour_is_neutral_with_a_shading_run(self):
        rows = with_slots(history_rows(5), slot_2={"status": "fallback", "rating_amps": 1825})
        w = window(rows)
        self.assertEqual(w["points"][2]["state"], "normal_in_use")
        self.assertEqual([s["role"] for s in w["segments"]], ["info", "neutral", "info"])
        self.assertEqual(len(w["shading"]), 1)
        shade = w["shading"][0]
        x2 = slot_x(21)  # row 2 of 5 sits at hour slot 21 of the 24-hour window
        self.assertAlmostEqual(float(shade["x"]), x2 - STEP_24 / 2, delta=0.02)
        self.assertAlmostEqual(float(shade["width"]), STEP_24, delta=0.03)
        self.assertEqual(shade["y"], "24")
        self.assertEqual(shade["height"], "216")

    def test_consecutive_fallback_hours_share_one_shading_run(self):
        rows = with_slots(
            history_rows(6),
            slot_1={"status": "fallback", "rating_amps": 1825},
            slot_2={"status": "fallback", "rating_amps": 1825},
        )
        w = window(rows)
        self.assertEqual(len(w["shading"]), 1)
        self.assertAlmostEqual(float(w["shading"][0]["width"]), 2 * STEP_24, delta=0.05)

    def test_a_below_normal_hour_takes_the_caution_role_and_an_8px_dot(self):
        rows = with_slots(history_rows(5), slot_2={"rating_amps": 1806})
        w = window(rows)
        self.assertEqual(w["points"][2]["state"], "below_normal")
        self.assertEqual([s["role"] for s in w["segments"]], ["info", "caution", "info"])
        below = [d for d in w["dots"] if d["kind"] == "below"]
        self.assertEqual(len(below), 1)
        self.assertEqual(below[0]["role"], "caution")
        self.assertEqual(below[0]["x"], w["points"][2]["x"])

    def test_a_weather_based_hour_just_under_normal_stays_info(self):
        rows = with_slots(history_rows(3), slot_1={"rating_amps": 1818})
        w = window(rows)
        self.assertEqual(w["points"][1]["state"], "weather_based")
        self.assertEqual([s["role"] for s in w["segments"]], ["info"])

    def test_each_segment_takes_the_role_of_the_later_point(self):
        rows = with_slots(history_rows(3), slot_1={"rating_amps": 1806})
        w = window(rows)
        # Point 0 is info, point 1 below normal, point 2 info again.
        self.assertEqual([s["role"] for s in w["segments"]], ["caution", "info"])

    def test_an_hour_the_card_rule_cannot_place_is_neutral_unshaded_and_says_no_data(self):
        rows = with_slots(history_rows(3), slot_1={"status": "mystery"})
        w = window(rows)
        point = w["points"][1]
        self.assertEqual(point["state"], "")
        self.assertEqual(w["shading"], [])
        self.assertEqual([s["role"] for s in w["segments"]], ["neutral", "info"])
        self.assertTrue(point["label"].endswith("No data"))
        row = next(r for r in w["table_rows"] if r["time"] == point["time"])
        self.assertIsNone(row["state_text"])
        self.assertEqual(point["tip"]["lines"][3]["text"], "No data")
        self.assertTrue(point["tip"]["lines"][3]["missing"])

    def test_state_texts_are_the_cards_labels(self):
        rows = with_slots(
            history_rows(4),
            slot_1={"rating_amps": 1806},
            slot_2={"status": "fallback", "rating_amps": 1825},
        )
        texts = {r["time"]: r["state_text"] for r in window(rows)["table_rows"]}
        self.assertEqual(
            [texts[row["valid_time"]] for row in rows],
            ["Weather-based rating", "Below normal", "Normal rating in use", "Weather-based rating"],
        )


class MarkerTests(SimpleTestCase):
    def marker_times(self, rows, which="24h"):
        return [m["time"] for m in window(rows, which)["markers"]]

    def test_a_configuration_change_marks_its_hour(self):
        self.assertEqual(
            self.marker_times(HISTORY_UI09_ROWS), [slot_time(UI09_CHANGE_SLOT)]
        )

    def test_the_marker_x_is_the_rows_hour_slot(self):
        marker = window(HISTORY_UI09_ROWS)["markers"][0]
        self.assertAlmostEqual(float(marker["x"]), slot_x(UI09_CHANGE_SLOT), delta=0.02)

    def test_a_transient_null_hash_neither_marks_nor_resets(self):
        rows = with_slots(
            history_rows(6),
            slot_2={"forecast_model_sha256": None},
            slot_3={"anomaly_model_sha256": None},
        )
        self.assertEqual(self.marker_times(rows), [])

    def test_a_hash_change_after_a_null_compares_with_the_last_known_value(self):
        rows = with_slots(
            history_rows(6),
            slot_2={"forecast_model_sha256": None},
            slot_3={"forecast_model_sha256": "fc-2"},
            slot_4={"forecast_model_sha256": "fc-2"},
            slot_5={"forecast_model_sha256": "fc-2"},
        )
        self.assertEqual(self.marker_times(rows), [rows[3]["valid_time"]])

    def test_an_anomaly_model_change_marks_the_hour(self):
        rows = with_slots(
            history_rows(6),
            slot_4={"anomaly_model_sha256": "an-2"},
            slot_5={"anomaly_model_sha256": "an-2"},
        )
        self.assertEqual(self.marker_times(rows), [rows[4]["valid_time"]])

    def test_the_first_point_of_the_24_hour_window_is_compared_with_the_row_before_it(self):
        rows = history_rows(30)
        for row in rows[6:]:
            row["config_fingerprint"] = "cfg-b"
        w = window(rows)
        self.assertEqual([m["time"] for m in w["markers"]], [rows[6]["valid_time"]])
        self.assertEqual(w["markers"][0]["x"], "64")

    def test_a_change_just_before_the_window_draws_no_marker_in_it(self):
        rows = history_rows(30)
        for row in rows[5:]:
            row["config_fingerprint"] = "cfg-b"
        self.assertEqual(self.marker_times(rows), [])
        # The 7-day window holds all 30 rows, so it keeps the marker.
        self.assertEqual(self.marker_times(rows, "7d"), [rows[5]["valid_time"]])

    def test_labels_sit_8px_right_of_the_line(self):
        rows = history_rows(24)
        for row in rows[3:]:
            row["config_fingerprint"] = "cfg-b"
        marker = window(rows)["markers"][0]
        self.assertTrue(marker["labelled"])
        self.assertEqual(marker["anchor"], "start")
        self.assertAlmostEqual(float(marker["label_x"]), slot_x(3) + 8, delta=0.02)

    def test_a_marker_near_the_right_edge_has_its_label_flipped_left(self):
        rows = history_rows(24)
        for row in rows[22:]:
            row["config_fingerprint"] = "cfg-b"
        marker = window(rows)["markers"][0]
        self.assertTrue(marker["labelled"])
        self.assertEqual(marker["anchor"], "end")
        self.assertAlmostEqual(float(marker["label_x"]), slot_x(22) - 8, delta=0.02)

    def test_two_markers_whose_labels_would_overlap_leave_the_later_one_unlabelled(self):
        rows = history_rows(24)
        for row in rows[3:]:
            row["config_fingerprint"] = "cfg-b"
        for row in rows[4:]:
            row["config_fingerprint"] = "cfg-c"
        markers = window(rows)["markers"]
        self.assertEqual([m["labelled"] for m in markers], [True, False])

    def test_two_markers_far_apart_are_both_labelled(self):
        rows = history_rows(24)
        for row in rows[3:]:
            row["config_fingerprint"] = "cfg-b"
        for row in rows[12:]:
            row["config_fingerprint"] = "cfg-c"
        markers = window(rows)["markers"]
        self.assertEqual([m["labelled"] for m in markers], [True, True])


class ArchiveTests(SimpleTestCase):
    def test_backfill_rows_make_one_archive_run_with_one_label(self):
        w = window(HISTORY_BACKFILL_ROWS)
        self.assertEqual(len(w["archive"]), 1)
        run = w["archive"][0]
        first_slot = 24 - len(HISTORY_BACKFILL_ROWS)
        self.assertAlmostEqual(float(run["x"]), slot_x(first_slot) - STEP_24 / 2, delta=0.02)
        self.assertAlmostEqual(float(run["width"]), 3 * STEP_24, delta=0.05)
        self.assertEqual(run["y"], "240")
        self.assertEqual(run["height"], "24")
        self.assertIsNotNone(w["archive_label"])
        self.assertEqual(w["archive_label"]["text"], "Archive")

    def test_two_separate_backfill_runs_carry_a_single_label_at_the_leftmost(self):
        rows = with_slots(
            history_rows(24),
            slot_2={"origin": "backfill"},
            slot_3={"origin": "backfill"},
            slot_9={"origin": "backfill"},
        )
        w = window(rows)
        self.assertEqual(len(w["archive"]), 2)
        self.assertEqual(float(w["archive_label"]["x"]), float(w["archive"][0]["x"]) + 8)

    def test_no_backfill_gives_an_empty_list_and_no_label(self):
        w = window(history_rows(24))
        self.assertEqual(w["archive"], [])
        self.assertIsNone(w["archive_label"])

    def test_archive_rows_say_so_in_the_table_and_the_tooltip(self):
        w = window(HISTORY_BACKFILL_ROWS)
        newest_first = w["table_rows"]
        self.assertEqual(newest_first[-1]["extra"], "Archive")
        self.assertIsNone(newest_first[0]["extra"])
        tip = w["points"][0]["tip"]
        self.assertEqual(tip["lines"][4], {"text": "Archive", "kind": "note", "missing": False})


class AxisTests(SimpleTestCase):
    def test_nice_axis_cases(self):
        self.assertEqual(history.nice_axis([1825, 2400]), (1600, 2600, 200, 6))
        self.assertEqual(history.nice_axis([1825, 1825]), (1750, 1900, 50, 4))
        self.assertEqual(history.nice_axis([900, 3100]), (0, 4000, 1000, 5))

    def test_gridlines_are_plain_numbers_with_a_thousands_separator(self):
        rows = with_slots(
            history_rows(24), slot_0={"rating_amps": 1825}, slot_23={"rating_amps": 2400}
        )
        grid = window(rows)["gridlines"]
        self.assertEqual(
            [g["label"] for g in grid], ["1,600", "1,800", "2,000", "2,200", "2,400", "2,600"]
        )
        self.assertEqual(grid[0]["y"], "240")
        self.assertEqual(grid[-1]["y"], "24")
        for g in grid:
            self.assertNotIn("A", g["label"])
            self.assertRegex(g["y"], COORDINATE)

    def test_the_normal_rating_is_inside_the_domain(self):
        rows = history_rows(24, rating_amps=2000, static_rating_amps=900)
        labels = [int(g["label"].replace(",", "")) for g in window(rows)["gridlines"]]
        self.assertLessEqual(min(labels), 900)
        self.assertGreaterEqual(max(labels), 2000)

    def test_each_window_has_its_own_scale(self):
        rows = history_rows(168, rating_amps=1000)
        for row in rows[-24:]:
            row["rating_amps"] = 2000
        model = build(rows)
        short, long = model["windows"]
        self.assertNotEqual(
            [g["label"] for g in short["gridlines"]], [g["label"] for g in long["gridlines"]]
        )

    def test_points_sit_at_the_slot_x_and_inside_the_plot_height(self):
        w = window(history_rows(24))
        self.assertEqual(w["points"][0]["x"], "64")
        self.assertEqual(w["points"][-1]["x"], "840")
        for point in w["points"]:
            self.assertTrue(24 <= float(point["y"]) <= 240)

    def test_the_7_day_window_places_24_rows_at_the_right_hand_end(self):
        w = window(history_rows(24), "7d")
        self.assertEqual(w["points"][-1]["x"], "840")
        self.assertAlmostEqual(float(w["points"][0]["x"]), slot_x(144, 168), delta=0.02)


class TickTests(SimpleTestCase):
    def test_24_hour_ticks_sit_on_local_hours_divisible_by_three(self):
        w = window(history_rows(24))
        self.assertEqual(
            [t["row1"] for t in w["ticks"]],
            ["3 PM", "6 PM", "9 PM", "12 AM", "3 AM", "6 AM", "9 AM", "12 PM"],
        )
        self.assertEqual(
            [t["row2"] for t in w["ticks"]],
            ["Dec 1", "", "", "Dec 2", "", "", "", ""],
        )

    def test_tick_positions_follow_the_instant(self):
        w = window(history_rows(24))
        for tick, slot in zip(w["ticks"], (0, 3, 6, 9, 12, 15, 18, 21)):
            self.assertAlmostEqual(float(tick["x"]), slot_x(slot), delta=0.02)

    def test_a_tick_label_crossing_the_plot_edge_is_anchored_to_the_edge(self):
        w = window(history_rows(24))
        first = w["ticks"][0]
        self.assertEqual(first["anchor"], "start")
        self.assertEqual(first["label_x"], "64")
        self.assertEqual(w["ticks"][1]["anchor"], "middle")
        self.assertEqual(w["ticks"][1]["label_x"], w["ticks"][1]["x"])
        # Newest at 12 AM Central: the last tick lands on the right edge.
        edge = window(history_rows(24, newest="2026-12-02T06:00:00+00:00"))
        self.assertEqual(edge["ticks"][-1]["anchor"], "end")
        self.assertEqual(edge["ticks"][-1]["label_x"], "840")

    def test_7_day_ticks_are_the_local_midnights_with_date_and_weekday(self):
        w = window(history_rows(168), "7d")
        self.assertIn(len(w["ticks"]), (7, 8))
        self.assertEqual([t["row1"] for t in w["ticks"]][-1], "Dec 2")
        self.assertEqual([t["row2"] for t in w["ticks"]][-1], "Wed")
        self.assertEqual(
            [t["row2"] for t in w["ticks"]],
            ["Thu", "Fri", "Sat", "Sun", "Mon", "Tue", "Wed"],
        )

    def test_the_clock_change_window_has_two_midnights_25_hours_apart(self):
        w = window(HISTORY_CLOCK_CHANGE_ROWS, "7d")
        by_label = {t["row1"]: float(t["x"]) for t in w["ticks"]}
        self.assertIn("Nov 1", by_label)
        self.assertIn("Nov 2", by_label)
        self.assertAlmostEqual(by_label["Nov 2"] - by_label["Nov 1"], 25 * STEP_7D, delta=0.05)
        self.assertAlmostEqual(by_label["Nov 1"] - by_label["Oct 31"], 24 * STEP_7D, delta=0.05)

    def test_the_clock_change_caption_names_both_abbreviations(self):
        w = window(HISTORY_CLOCK_CHANGE_ROWS, "7d")
        self.assertEqual(
            w["caption"],
            "Amps per wire, one point per hour. Times in Central Time (CST and CDT).",
        )

    def test_a_window_wholly_after_the_clock_change_says_cst(self):
        w = window(HISTORY_CLOCK_CHANGE_ROWS, "24h")
        self.assertIn("(CST).", w["caption"])
        self.assertEqual(datetime.fromisoformat(CLOCK_CHANGE_NEWEST).tzinfo, timezone.utc)

    def test_a_summer_window_says_cdt(self):
        w = window(history_rows(24, newest="2026-07-02T20:00:00+00:00"))
        self.assertIn("(CDT).", w["caption"])


class CaptionTests(SimpleTestCase):
    def test_every_city_gets_the_central_time_caption(self):
        self.assertEqual(
            window(history_rows(24))["caption"],
            "Amps per wire, one point per hour. Times in Central Time (CST).",
        )

    def test_el_paso_adds_the_mountain_time_sentence(self):
        w = window(history_rows(24), key="EL_PASO", name="El Paso")
        self.assertEqual(
            w["caption"],
            "Amps per wire, one point per hour. Times in Central Time (CST). El Paso is on "
            "Mountain Time; this page uses Central Time so cities can be compared.",
        )


class TooltipTests(SimpleTestCase):
    def test_the_point_label_states_time_amps_percentage_and_state(self):
        point = window(history_rows(24))["points"][-1]
        self.assertEqual(
            point["label"], "2:00 PM CST: 2,150 A, +18% above normal, Weather-based rating"
        )

    def test_a_missing_normal_rating_gives_no_data_in_place_of_the_percentage(self):
        rows = with_slots(history_rows(3), slot_2={"static_rating_amps": None})
        point = window(rows)["points"][-1]
        self.assertTrue(point["label"].startswith("2:00 PM CST: 2,150 A, No data"))
        self.assertNotIn("%", point["label"])
        row = window(rows)["table_rows"][0]
        self.assertEqual(row["rating"], "2,150 A")
        self.assertIsNone(row["compared"])

    def test_the_tooltip_lines_are_in_the_documented_order(self):
        tip = window(history_rows(24))["points"][-1]["tip"]
        self.assertEqual(
            [(line["text"], line["kind"]) for line in tip["lines"]],
            [
                ("2:00 PM CST", "label"),
                ("2,150 A", "label"),
                ("+18% above normal", "body"),
                ("Weather-based rating", "body"),
            ],
        )
        self.assertEqual((tip["width"], tip["height"]), ("200", "112"))

    def test_a_settings_change_adds_a_fifth_line_and_the_taller_box(self):
        w = window(HISTORY_UI09_ROWS)
        tip = next(p for p in w["points"] if p["time"] == slot_time(UI09_CHANGE_SLOT))["tip"]
        self.assertEqual(
            tip["lines"][4],
            {"text": "Settings changed this hour", "kind": "note", "missing": False},
        )
        self.assertEqual(tip["height"], "136")

    def test_a_settings_change_on_an_archive_hour_joins_both_on_one_line(self):
        rows = with_slots(
            history_rows(24),
            slot_5={"origin": "backfill", "config_fingerprint": "cfg-b"},
        )
        for row in rows[5:]:
            row["config_fingerprint"] = "cfg-b"
        tip = window(rows)["points"][5]["tip"]
        self.assertEqual(tip["lines"][4]["text"], "Settings changed this hour · Archive")
        table = next(r for r in window(rows)["table_rows"] if r["time"] == slot_time(5))
        self.assertEqual(table["extra"], "Settings changed this hour · Archive")

    def _ranged_rows(self):
        """Axis (1600, 2600): a high point at slot 23 (y 67.2), one in the 120-144 band at slot
        12 (y about 130), everything else low."""
        rows = history_rows(24, rating_amps=1825)
        rows[23]["rating_amps"] = 2400
        rows[12]["rating_amps"] = 2109
        return rows

    def test_a_high_point_flips_its_tooltip_below_with_8px_between(self):
        w = window(self._ranged_rows())
        point = w["points"][23]
        self.assertAlmostEqual(float(point["y"]), 67.2, delta=0.02)
        self.assertAlmostEqual(float(point["tip"]["y"]), float(point["y"]) + 8, delta=0.02)

    def test_a_low_point_puts_its_tooltip_8px_above(self):
        w = window(self._ranged_rows())
        point = w["points"][3]
        self.assertAlmostEqual(
            float(point["tip"]["y"]), float(point["y"]) - 8 - 112, delta=0.02
        )

    def test_the_fifth_line_needs_144px_of_room_above(self):
        rows = self._ranged_rows()
        base = window(rows)["points"][12]
        self.assertGreaterEqual(float(base["y"]), 120)
        self.assertLess(float(base["y"]), 144)
        self.assertAlmostEqual(float(base["tip"]["y"]), float(base["y"]) - 8 - 112, delta=0.02)
        rows[12]["origin"] = "backfill"
        taller = window(rows)["points"][12]
        self.assertEqual(taller["tip"]["height"], "136")
        self.assertAlmostEqual(float(taller["tip"]["y"]), float(taller["y"]) + 8, delta=0.02)

    def test_the_tooltip_sits_8px_right_of_the_point_and_flips_left_near_the_edge(self):
        w = window(history_rows(24))
        first, last = w["points"][0], w["points"][-1]
        self.assertAlmostEqual(float(first["tip"]["x"]), float(first["x"]) + 8, delta=0.02)
        self.assertAlmostEqual(float(last["tip"]["x"]), float(last["x"]) - 8 - 200, delta=0.02)
        for point in w["points"]:
            self.assertLessEqual(float(point["tip"]["x"]) + 200, 904.02)

    def test_hit_areas_tile_the_plot_with_no_gap(self):
        hits = window(history_rows(24))["points"]
        edge = 64.0
        for point in hits:
            self.assertAlmostEqual(float(point["hit"]["x"]), edge, delta=0.05)
            edge = float(point["hit"]["x"]) + float(point["hit"]["width"])
        self.assertAlmostEqual(edge, 840, delta=0.05)
        self.assertAlmostEqual(float(hits[0]["hit"]["width"]), STEP_24 / 2, delta=0.03)
        self.assertAlmostEqual(float(hits[5]["hit"]["width"]), STEP_24, delta=0.03)


class MarkTests(SimpleTestCase):
    def test_one_row_draws_an_isolated_dot_and_no_segment(self):
        w = window(HISTORY_SINGLE_ROW)
        self.assertEqual(len(w["points"]), 1)
        self.assertEqual(w["segments"], [])
        self.assertEqual([d["kind"] for d in w["dots"]], ["isolated"])
        self.assertEqual(w["dots"][0]["role"], "info")

    def test_the_newest_point_carries_the_end_dot(self):
        w = window(history_rows(24))
        ends = [d for d in w["dots"] if d["kind"] == "end"]
        self.assertEqual(len(ends), 1)
        self.assertEqual((ends[0]["x"], ends[0]["y"]), (w["points"][-1]["x"], w["points"][-1]["y"]))
        self.assertEqual(ends[0]["role"], "info")

    def test_a_lone_row_between_gaps_is_an_isolated_dot(self):
        rows = history_rows(24)
        for index in (9, 11):
            rows[index]["rating_amps"] = None
        w = window(rows)
        isolated = [d for d in w["dots"] if d["kind"] == "isolated"]
        self.assertEqual([d["x"] for d in isolated], [w["points"][9]["x"]])
        self.assertEqual(len(w["segments"]), 2)

    def test_the_dashed_normal_line_is_labelled_at_its_right_end(self):
        w = window(history_rows(24))
        self.assertEqual(len(w["normal_segments"]), 1)
        label = w["normal_label"]
        self.assertEqual(label["x"], "848")
        self.assertEqual([line["text"] for line in label["lines"]], ["Normal", "rating"])

    def test_no_normal_rating_means_no_dashed_line_and_no_label(self):
        w = window(history_rows(24, static_rating_amps=None))
        self.assertEqual(w["normal_segments"], [])
        self.assertIsNone(w["normal_label"])

    def test_the_normal_line_follows_a_change_of_the_normal_rating(self):
        rows = history_rows(24)
        for row in rows[12:]:
            row["static_rating_amps"] = 1900
        w = window(rows)
        numbers = re.findall(r"-?\d+(?:\.\d+)?", w["normal_segments"][0]["d"])
        ys = {numbers[i] for i in range(1, len(numbers), 2)}
        self.assertEqual(len(ys), 2)

    def test_the_ui09_done_when_window_draws_every_feature(self):
        w = window(HISTORY_UI09_ROWS)
        self.assertEqual(len(w["points"]), 22)
        self.assertEqual(w["gaps_text"], "No rating for 2 hours in this window.")
        self.assertEqual(len(w["markers"]), 1)
        self.assertEqual(len(w["shading"]), 1)
        self.assertEqual(w["points"][UI09_FALLBACK_SLOT - 2]["state"], "normal_in_use")
        self.assertEqual(w["points"][UI09_BELOW_SLOT - 2]["state"], "below_normal")
        self.assertTrue(any(d["kind"] == "below" for d in w["dots"]))
        self.assertGreaterEqual(len(w["segments"]), 3)

    def test_table_rows_are_newest_first_and_one_per_row(self):
        rows = history_rows(24)
        table = window(rows)["table_rows"]
        self.assertEqual([r["time"] for r in table], [r["valid_time"] for r in reversed(rows)])
        self.assertEqual(table[0]["time_text"], "2:00 PM CST")
        self.assertEqual(table[0]["rating"], "2,150 A")
        self.assertEqual(table[0]["compared"], "+18% above normal")
        self.assertEqual(table[0]["state_text"], "Weather-based rating")
        self.assertIsNone(table[0]["extra"])

    def test_the_settings_changed_row_carries_the_second_line(self):
        table = window(HISTORY_UI09_ROWS)["table_rows"]
        row = next(r for r in table if r["time"] == slot_time(UI09_CHANGE_SLOT))
        self.assertEqual(row["extra"], "Settings changed this hour")


class StringTests(SimpleTestCase):
    FIXTURES = (
        HISTORY_UI09_ROWS,
        HISTORY_BACKFILL_ROWS,
        HISTORY_SINGLE_ROW,
        HISTORY_CLOCK_CHANGE_ROWS,
    )

    def all_models(self):
        for rows in self.FIXTURES:
            yield build(rows)
        yield build(with_slots(history_rows(24), slot_3={"static_rating_amps": None}))
        yield build(with_slots(history_rows(24), slot_3={"status": "mystery"}))
        yield build(with_slots(history_rows(24), slot_3={"rating_amps": None}))

    def test_no_string_in_the_model_contains_the_word_none(self):
        for model in self.all_models():
            for text in strings_in(model):
                self.assertNotIn("None", text)

    def test_every_coordinate_is_a_fixed_precision_string(self):
        for model in self.all_models():
            for w in model["windows"]:
                for point in w["points"]:
                    for value in (point["x"], point["y"], point["hit"]["x"], point["hit"]["width"]):
                        self.assertRegex(value, COORDINATE)
                    for name in ("x", "y", "width", "height"):
                        self.assertRegex(point["tip"][name], COORDINATE)
                for group in ("dots", "markers", "ticks", "shading", "archive", "gridlines"):
                    for item in w[group]:
                        for name, value in item.items():
                            if name in ("x", "y", "width", "height", "label_x"):
                                self.assertRegex(value, COORDINATE, (group, name))
                for item in w["segments"] + w["normal_segments"]:
                    numbers = re.findall(r"[-0-9.]+", item["d"])
                    self.assertTrue(numbers)
                    for number in numbers:
                        self.assertRegex(number, COORDINATE)
