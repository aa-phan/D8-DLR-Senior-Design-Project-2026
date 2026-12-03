"""Tests for "Tomorrow's outlook" (plan 02-05): the pure model and the rendered section.

The three detail reads are stubbed through the shared fakes (``_both_reads``), so no test reaches a
real read. Fixture times are fixed 2026 instants; nothing here depends on the wall clock.
"""

import html
import re
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase, override_settings

from citydetail import history as history_model
from citydetail import outlook
from citydetail.tests.fixtures import (
    ROW_POPULATED,
    _fake_day_ahead,
    _fake_history,
    _fake_newest,
    _fake_status,
    city_rating_row,
    history_rows,
    status_row,
    upcoming_row,
)
from citydetail.tests.test_endpoint import data_get
from citydetail.tests.test_view import _APPS, _both_reads, _card_rows
from dlrcore.supabase import UpstreamError

# Four Austin targets, 6 hours apart, nearest first: Dec 3, 6:00 AM CST onwards.
AUSTIN_TIMES = (
    "2026-12-03T12:00:00+00:00",
    "2026-12-03T18:00:00+00:00",
    "2026-12-04T00:00:00+00:00",
    "2026-12-04T06:00:00+00:00",
)

MISSING = '<span class="missing" title="No data">'


def austin_rows(**overrides):
    """Four Austin rows; the first predicts 1,862 A (2% above a 1,825 A normal rating)."""
    rows = []
    for index, time in enumerate(AUSTIN_TIMES):
        rows.append(
            upcoming_row(
                time,
                forecast_amps=1862 + index * 40,
                forecast_ci_lower_amps=1700 + index * 40,
                forecast_ci_upper_amps=2000 + index * 40,
                **overrides,
            )
        )
    return rows


def midland_rows():
    """Two Midland rows with values no Austin row carries."""
    return [
        upcoming_row(
            "2026-12-03T12:00:00+00:00",
            city="MIDLAND",
            forecast_amps=3777,
            forecast_ci_lower_amps=3555,
            forecast_ci_upper_amps=3999,
        ),
        upcoming_row(
            "2026-12-03T18:00:00+00:00",
            city="MIDLAND",
            forecast_amps=3888,
            forecast_ci_lower_amps=3666,
            forecast_ci_upper_amps=3111,
        ),
    ]


def outlook_rows(html):
    """Every ``<tr data-outlook-row ...>...</tr>`` in the html, as strings."""
    return re.findall(r"<tr data-outlook-row\b[^>]*>.*?</tr>", html, re.S)


class OutlookPageCase(SimpleTestCase):
    """Base: GET /city/austin/ with the card read and every detail read stubbed."""

    def setUp(self):
        cache.clear()

    def get(self, upcoming_by_city=None, *, detail_row=None, slug="austin", **envelope):
        day_ahead = _fake_day_ahead(
            upcoming_by_city if upcoming_by_city is not None else {"AUSTIN": austin_rows()},
            **envelope,
        )
        with _both_reads(detail_row=detail_row, day_ahead=day_ahead):
            response = self.client.get(f"/city/{slug}/")
        self.assertEqual(response.status_code, 200)
        return response.content.decode()

    @staticmethod
    def section(body):
        start = body.index('data-detail-section="outlook"')
        return body[start : body.index('data-detail-section="about"')]


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class OutlookTracerTests(OutlookPageCase):
    """The proven path: stubbed reads -> outlook model -> template -> page."""

    def test_four_austin_rows_are_four_table_rows_in_ascending_time(self):
        shuffled = list(reversed(austin_rows()))
        body = self.get({"AUSTIN": shuffled, "MIDLAND": midland_rows()})
        rows = outlook_rows(self.section(body))
        self.assertEqual(len(rows), 4)
        times = [re.search(r'data-time="([^"]*)"', row).group(1) for row in rows]
        self.assertEqual(times, list(AUSTIN_TIMES))
        self.assertIn("Dec 3, 6:00 AM CST", rows[0])
        self.assertIn("Dec 3, 12:00 PM CST", rows[1])

    def test_no_value_from_another_city_reaches_the_page(self):
        body = self.get({"AUSTIN": austin_rows(), "MIDLAND": midland_rows()})
        for text in ("3,777", "3,555", "3,999", "3,888", "3,666", "3,111"):
            with self.subTest(text=text):
                self.assertNotIn(text, body)

    def test_the_label_is_the_first_element_after_the_heading(self):
        section = self.section(self.get())
        heading_end = section.index("</h2>") + len("</h2>")
        after = section[heading_end:].lstrip()
        self.assertTrue(after.startswith('<p class="outlook-label"'), after[:80])
        self.assertIn(
            "Planning estimate, not validated. Does not affect the current rating.", after[:200]
        )

    def test_the_heading_and_columns(self):
        section = self.section(self.get())
        self.assertIn('<h2 id="outlook-heading">Tomorrow\'s outlook</h2>', section)
        for header in ("Time", "Predicted", "Range", "Compared with normal"):
            with self.subTest(header=header):
                self.assertIn(f">{header}</th>", section)

    def test_each_row_shows_predicted_range_and_percentage_against_the_newest_normal_rating(self):
        body = self.get(detail_row=city_rating_row(static_rating_amps=1825))
        first = outlook_rows(self.section(body))[0]
        self.assertIn("1,862 A", first)
        self.assertIn("Likely between 1,700 A and 2,000 A", first)
        self.assertIn("+2% above normal", first)

    def test_a_missing_band_value_shows_the_dash_in_range_never_a_partial_range(self):
        rows = austin_rows()
        rows[1] = {**rows[1], "forecast_ci_upper_amps": None}
        section = self.section(self.get({"AUSTIN": rows}))
        second = outlook_rows(section)[1]
        cells = re.findall(r"<td\b[^>]*>(.*?)</td>", second, re.S)
        self.assertEqual(len(cells), 4)
        self.assertIn(MISSING, cells[2])
        self.assertNotIn("Likely between", second)
        self.assertIn("1,902 A", cells[1])

    def test_the_section_sits_between_history_and_about(self):
        body = self.get()
        history = body.index('data-detail-section="history"')
        outlook_at = body.index('data-detail-section="outlook"')
        about = body.index('data-detail-section="about"')
        self.assertLess(history, outlook_at)
        self.assertLess(outlook_at, about)

    def test_the_section_carries_no_city_hook(self):
        self.assertNotIn("data-city", self.section(self.get()))

    def test_an_absent_reader_shows_the_unavailable_sentence(self):
        from types import SimpleNamespace
        from unittest import mock

        with _both_reads():
            with mock.patch("citydetail.views.datalayer", SimpleNamespace(
                get_city_newest=lambda key: None
            )):
                response = self.client.get("/city/austin/")
        section = self.section(response.content.decode())
        self.assertIn("Details unavailable right now.", section)
        self.assertNotIn("<table", section)


class BuildOutlookTests(SimpleTestCase):
    """The pure model: kept rows, the aged-lead rule, and the cell strings."""

    def test_rows_are_listed_in_time_order_with_finished_strings(self):
        rows = list(reversed(austin_rows()))
        model = outlook.build_outlook(rows, elapsed_s=1.0, normal_amps=1825)
        self.assertEqual([r["time"] for r in model["rows"]], list(AUSTIN_TIMES))
        first = model["rows"][0]
        self.assertEqual(first["time_text"], "Dec 3, 6:00 AM CST")
        self.assertEqual(first["predicted"], "1,862 A")
        self.assertEqual(first["range"], "Likely between 1,700 A and 2,000 A")
        self.assertEqual(first["compared"], "+2% above normal")

    def test_fixture_rows_with_fixed_past_times_are_kept(self):
        # No wall-clock filter: the fixtures' 2026 times are long past.
        model = outlook.build_outlook(austin_rows(), elapsed_s=0, normal_amps=1825)
        self.assertEqual(len(model["rows"]), 4)

    def test_only_a_row_whose_aged_lead_time_is_used_up_is_dropped(self):
        rows = [
            upcoming_row(AUSTIN_TIMES[0], lead_minutes=10),
            upcoming_row(AUSTIN_TIMES[1], lead_minutes=360),
        ]
        kept = outlook.build_outlook(rows, elapsed_s=599.0, normal_amps=1825)
        self.assertEqual(len(kept["rows"]), 2)
        at_the_edge = outlook.build_outlook(rows, elapsed_s=600.0, normal_amps=1825)
        self.assertEqual([r["time"] for r in at_the_edge["rows"]], [AUSTIN_TIMES[1]])
        past = outlook.build_outlook(rows, elapsed_s=601.0, normal_amps=1825)
        self.assertEqual([r["time"] for r in past["rows"]], [AUSTIN_TIMES[1]])

    def test_a_row_with_missing_or_unreadable_lead_minutes_is_kept(self):
        for lead in (None, "soon", True, float("nan"), float("inf"), 10**12):
            with self.subTest(lead=lead):
                model = outlook.build_outlook(
                    [upcoming_row(AUSTIN_TIMES[0], lead_minutes=lead)],
                    elapsed_s=10**6,
                    normal_amps=1825,
                )
                self.assertEqual(len(model["rows"]), 1)

    def test_a_missing_band_number_leaves_range_none(self):
        for column in ("forecast_amps", "forecast_ci_lower_amps", "forecast_ci_upper_amps"):
            with self.subTest(column=column):
                row = upcoming_row(AUSTIN_TIMES[0], **{column: None})
                model = outlook.build_outlook([row], elapsed_s=0, normal_amps=1825)
                self.assertIsNone(model["rows"][0]["range"])

    def test_a_missing_normal_rating_leaves_compared_none(self):
        for normal in (None, 0, "x", True):
            with self.subTest(normal=normal):
                model = outlook.build_outlook(
                    [upcoming_row(AUSTIN_TIMES[0])], elapsed_s=0, normal_amps=normal
                )
                self.assertIsNone(model["rows"][0]["compared"])
                self.assertEqual(model["rows"][0]["predicted"], "2,100 A")

    def test_below_and_same_as_normal_wording(self):
        rows = [
            upcoming_row(AUSTIN_TIMES[0], forecast_amps=1752),
            upcoming_row(AUSTIN_TIMES[1], forecast_amps=1825),
        ]
        model = outlook.build_outlook(rows, elapsed_s=0, normal_amps=1825)
        self.assertEqual(model["rows"][0]["compared"], "4% below normal")
        self.assertEqual(model["rows"][1]["compared"], "Same as normal")


# --- Task 2: states, notice, time line, caption, footer, and the separate surface (UI-10) ---

ISSUED_SIX_AM = "2026-12-02T12:00:00+00:00"  # 6:00 AM CST on Dec 2
CSS = Path(__file__).resolve().parents[1] / "static" / "citydetail" / "detail.css"
UNAVAILABLE = "Details unavailable right now. This page updates automatically when they're back."
LATE = "Outlook delayed. Some expected values have not arrived yet."
FAILED = (
    "Outlook as of 6:00 AM CST. Can't refresh right now. "
    "This page updates automatically when it's back."
)


def slot(section, name, tag="p"):
    """The one ``<tag>`` element carrying ``data-detail-slot="name"`` (inner html kept)."""
    found = re.findall(rf'<{tag}\b[^>]*data-detail-slot="{name}"[^>]*>.*?</{tag}>', section, re.S)
    if len(found) != 1:
        raise AssertionError(f"expected one {name} slot, found {len(found)}")
    return found[0]


def opening(block):
    return block.split(">", 1)[0]


def text_of(block):
    return html.unescape(re.sub(r"<[^>]+>", "", block)).strip()


def note_open_tag(notice):
    return re.search(r'<p class="note"[^>]*>', notice).group(0)


def body_region(section):
    """The inner markup of ``[data-outlook-body]`` (the region the refresh swaps)."""
    start = section.index("data-outlook-body")
    start = section.index(">", start) + 1
    return section[start : section.rindex("</section>")]


class OutlookStatePageCase(SimpleTestCase):
    """GET /city/<slug>/ with every read stubbed and a choice of card, day-ahead and status."""

    def setUp(self):
        cache.clear()

    def get(
        self,
        rows_by_city=None,
        *,
        status=None,
        day_ahead=None,
        newest=None,
        card_error=None,
        history=None,
        slug="austin",
        **day_ahead_envelope,
    ):
        cache.clear()
        fetch = (
            {"side_effect": UpstreamError(card_error)}
            if card_error
            else {"return_value": _card_rows()}
        )
        if day_ahead is None:
            day_ahead = _fake_day_ahead(
                rows_by_city if rows_by_city is not None else {"AUSTIN": austin_rows()},
                **day_ahead_envelope,
            )
        with ExitStack() as stack:
            stack.enter_context(mock.patch("dlrcore.supabase.fetch", **fetch))
            for name, result in (
                ("get_city_newest", newest or _fake_newest(row=ROW_POPULATED)),
                ("get_city_history", history or _fake_history()),
                ("get_day_ahead_upcoming", day_ahead),
                ("get_day_ahead_status", status or _fake_status()),
            ):
                stack.enter_context(
                    mock.patch(f"dlrcore.datalayer.{name}", create=True, return_value=result)
                )
            response = self.client.get(f"/city/{slug}/")
        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        start = body.index('data-detail-section="outlook"')
        return body[start : body.index('data-detail-section="about"')]


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class NoticeAndTimeLineTests(OutlookStatePageCase):
    def test_late_status_row_shows_the_clock_icon_and_words_above_the_rows(self):
        status = _fake_status({"AUSTIN": status_row(is_late=True)})
        section = self.get(status=status)
        notice = slot(section, "outlook-notice", "div")
        self.assertIn('role="status"', opening(notice))
        self.assertIn('aria-live="polite"', opening(notice))
        self.assertIn('data-icon="clock"', notice)
        self.assertEqual(text_of(slot(notice, "outlook-notice-text", "span")), LATE)
        self.assertNotIn(" hidden", note_open_tag(notice))
        self.assertLess(section.index(LATE), section.index("<table"))
        self.assertEqual(len(outlook_rows(section)), 4)

    def test_not_late_or_no_status_row_leaves_the_notice_slot_present_and_empty(self):
        cases = {
            "not late": _fake_status({"AUSTIN": status_row(is_late=False)}),
            "no status row": _fake_status({}),
            "other city late": _fake_status({"MIDLAND": status_row(is_late=True)}),
        }
        for label, status in cases.items():
            with self.subTest(label):
                section = self.get(status=status)
                notice = slot(section, "outlook-notice", "div")
                self.assertIn(" hidden", note_open_tag(notice))
                self.assertEqual(text_of(slot(notice, "outlook-notice-text", "span")), "")
                self.assertNotIn("Outlook delayed", section)

    def test_the_time_line_is_the_newest_issue_time(self):
        status = _fake_status({"AUSTIN": status_row(newest_issued_at=ISSUED_SIX_AM)})
        section = self.get(status=status)
        self.assertEqual(text_of(slot(section, "outlook-time")), "Issued 6:00 AM CST")

    def test_no_status_row_leaves_the_time_line_present_and_empty(self):
        section = self.get(status=_fake_status({}))
        line = slot(section, "outlook-time")
        self.assertEqual(text_of(line), "")
        self.assertNotIn(" hidden", opening(line))

    def test_a_failed_outlook_read_after_success_keeps_the_rows_and_says_so(self):
        status = _fake_status({"AUSTIN": status_row(newest_issued_at=ISSUED_SIX_AM)})
        section = self.get(status=status, db_ok=False)
        self.assertEqual(text_of(slot(section, "outlook-time")), FAILED)
        self.assertEqual(len(outlook_rows(section)), 4)
        self.assertIn("Planning estimate, not validated.", section)

    def test_a_failed_status_read_after_success_says_the_same(self):
        status = _fake_status({"AUSTIN": status_row(newest_issued_at=ISSUED_SIX_AM)}, db_ok=False)
        section = self.get(status=status)
        self.assertEqual(text_of(slot(section, "outlook-time")), FAILED)
        self.assertEqual(len(outlook_rows(section)), 4)

    def test_with_no_issue_time_the_failure_line_uses_the_last_successful_read(self):
        last = datetime(2026, 12, 3, 15, 30, tzinfo=timezone.utc)
        section = self.get(status=_fake_status({}), db_ok=False, last_success_utc=last)
        self.assertEqual(
            text_of(slot(section, "outlook-time")),
            "Outlook as of 9:30 AM CST. Can't refresh right now. "
            "This page updates automatically when it's back.",
        )


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class BodyStateTests(OutlookStatePageCase):
    def test_zero_rows_for_the_city_says_so_and_keeps_heading_and_label(self):
        section = self.get({"MIDLAND": midland_rows()})
        self.assertIn("No outlook available right now.", body_region(section))
        self.assertNotIn("<table", section)
        self.assertIn("Tomorrow's outlook</h2>", section)
        label = slot(section, "outlook-label")
        self.assertNotIn(" hidden", opening(label))
        self.assertIn("Planning estimate, not validated.", label)
        for text in ("3,777", "3,888"):
            self.assertNotIn(text, section)

    def test_never_succeeded_replaces_label_notice_and_table_with_the_sentence(self):
        section = self.get(None, never_had_data=True, db_ok=False)
        self.assertIn(UNAVAILABLE, html.unescape(body_region(section)))
        self.assertNotIn("<table", section)
        self.assertIn("Tomorrow's outlook</h2>", section)
        self.assertIn(" hidden", opening(slot(section, "outlook-label")))
        self.assertIn(" hidden", note_open_tag(slot(section, "outlook-notice", "div")))
        self.assertEqual(text_of(slot(section, "outlook-time")), "")

    def test_loading_shows_one_placeholder_block_no_digits_and_aria_busy(self):
        section = self.get(card_error="timeout")
        region = body_region(section)
        self.assertEqual(region.count("placeholder-bar"), 1)
        self.assertIn('aria-busy="true"', region)
        self.assertNotRegex(region, r"\d")
        self.assertNotIn("<table", section)
        self.assertNotIn(" hidden", opening(slot(section, "outlook-label")))
        self.assertIn("Planning estimate, not validated.", section)

    def test_one_row_and_four_rows_use_the_same_markup(self):
        def skeleton(rows):
            section = self.get({"AUSTIN": rows})
            table = re.search(r"<table.*?</table>", section, re.S).group(0)
            return re.sub(r">[^<]*<", "><", re.sub(r'="[^"]*"', "", table))

        four = skeleton(austin_rows())
        one = skeleton(austin_rows()[:1])
        row = re.search(r"<tr data-outlook-row.*?</tr>", one, re.S).group(0)
        self.assertEqual(four.count(row), 4)
        self.assertEqual(one.count(row), 1)
        self.assertEqual(one.replace(row, ""), four.replace(row, ""))

    def test_the_caption_names_the_zone_and_el_paso_adds_the_mountain_time_sentence(self):
        austin = self.get()
        caption = text_of(slot(austin, "outlook-caption"))
        self.assertEqual(
            caption,
            "Predicted amps per wire for each upcoming 6-hour target. "
            "Times in Central Time (CST).",
        )
        rows = [{**row, "city": "EL_PASO"} for row in austin_rows()]
        el_paso = self.get({"EL_PASO": rows}, slug="el-paso")
        self.assertEqual(
            text_of(slot(el_paso, "outlook-caption")),
            caption
            + " El Paso is on Mountain Time; this page uses Central Time so cities can be compared.",
        )

    def test_the_footer_names_the_normal_rating(self):
        section = self.get()
        self.assertEqual(
            text_of(slot(section, "outlook-footer")),
            "Compared with the current normal rating, 1,825 A per wire.",
        )

    def test_an_unknown_normal_rating_omits_the_footer_and_dashes_every_compared_cell(self):
        newest = _fake_newest(row=city_rating_row(static_rating_amps=None))
        section = self.get(newest=newest)
        self.assertNotIn("outlook-footer", section)
        self.assertNotIn("Compared with the current normal rating", section)
        for row in outlook_rows(section):
            cells = re.findall(r"<td\b[^>]*>(.*?)</td>", row, re.S)
            self.assertIn(MISSING, cells[3])
            self.assertIn(" A", cells[1])  # predicted amps still shown


class CaptionAndFooterTests(SimpleTestCase):
    def test_caption_abbreviation_follows_the_rows(self):
        winter = [upcoming_row("2026-12-03T12:00:00+00:00")]
        summer = [upcoming_row("2026-07-01T12:00:00+00:00")]
        across = [
            upcoming_row("2026-11-01T05:00:00+00:00"),  # 12:00 AM CDT
            upcoming_row("2026-11-01T18:00:00+00:00"),  # 12:00 PM CST
        ]
        self.assertIn("(CST).", outlook.caption(winter, city_key="AUSTIN"))
        self.assertIn("(CDT).", outlook.caption(summer, city_key="AUSTIN"))
        self.assertIn("(CST and CDT).", outlook.caption(across, city_key="AUSTIN"))
        self.assertIn("(CST).", outlook.caption([], city_key="AUSTIN"))

    def test_only_el_paso_gets_the_mountain_time_sentence(self):
        rows = [upcoming_row("2026-12-03T12:00:00+00:00")]
        self.assertNotIn("Mountain", outlook.caption(rows, city_key="MIDLAND"))
        self.assertIn("Mountain Time", outlook.caption(rows, city_key="EL_PASO"))

    def test_the_el_paso_sentence_matches_the_history_caption(self):
        self.assertEqual(outlook._EL_PASO_SENTENCE, history_model._EL_PASO_SENTENCE)

    def test_footer_text_and_unknown_normal_rating(self):
        self.assertEqual(
            outlook.footer(1825), "Compared with the current normal rating, 1,825 A per wire."
        )
        for normal in (None, 0, "x", True, float("nan")):
            with self.subTest(normal=normal):
                self.assertIsNone(outlook.footer(normal))


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class SeparateSurfaceTests(SimpleTestCase):
    """UI-10: the outlook is visibly and structurally separate from the history chart."""

    def setUp(self):
        cache.clear()

    def page(self):
        day_ahead = _fake_day_ahead({"AUSTIN": austin_rows()})
        history = _fake_history(history_rows(24))
        with _both_reads(history=history, day_ahead=day_ahead):
            return self.client.get("/city/austin/").content.decode()

    def test_no_outlook_value_or_label_appears_inside_the_history_section(self):
        body = self.page()
        start = body.index('data-detail-section="history"')
        history_html = body[start : body.index('class="detail-section outlook-section"')]
        self.assertIn("<svg", history_html)  # the chart is really there
        for text in (
            "1,862 A",
            "1,902 A",
            "Likely between",
            "Planning estimate",
            "Tomorrow",
            "outlook",
        ):
            with self.subTest(text=text):
                self.assertNotIn(text, history_html)

    def test_the_outlook_section_draws_nothing_but_the_clock_icon(self):
        body = self.page()
        start = body.index('data-detail-section="outlook"')
        section = body[start : body.index('data-detail-section="about"')]
        self.assertEqual(section.count("<svg"), 1)
        self.assertIn('<svg data-icon="clock"', section)
        self.assertNotIn("<canvas", section)
        self.assertNotIn("<img", section)

    def test_the_outlook_is_dashed_on_the_page_colour_and_the_history_solid_on_white(self):
        css = CSS.read_text(encoding="utf-8")
        rule = re.search(r"\.outlook-section\s*\{([^}]*)\}", css).group(1)
        self.assertRegex(rule, r"border:\s*1px dashed var\(--color-border\)")
        self.assertRegex(rule, r"background:\s*var\(--color-page\)")
        shared = re.search(r"\n\.detail-section\s*\{([^}]*)\}", css).group(1)
        self.assertRegex(shared, r"border:\s*1px solid var\(--color-border\)")
        self.assertRegex(shared, r"background:\s*var\(--color-surface\)")
        self.assertIsNone(re.search(r"\.history[^{]*\{[^}]*dashed", css))

    def test_the_slots_keep_their_height_and_the_table_has_no_stripes_or_motion(self):
        css = CSS.read_text(encoding="utf-8")
        slot_rule = re.search(r"\.outlook-notice-slot\s*\{([^}]*)\}", css).group(1)
        self.assertIn("min-height: var(--space-2xl)", slot_rule)
        time_rule = re.search(r"\.outlook-time\s*\{([^}]*)\}", css).group(1)
        self.assertIn("min-height: var(--space-lg)", time_rule)
        table_rules = " ".join(re.findall(r"\.outlook-table[^{]*\{[^}]*\}", css))
        self.assertIn("var(--color-divider)", table_rules)
        self.assertNotIn("nth-child", table_rules)
        self.assertNotIn("transition", css)
        self.assertNotIn("animation", css)


# --- Task 3: the Day-ahead group of Technical details (22 fields), on the page and the endpoint ---

DAY_AHEAD_COLUMNS = ("band_source", "issued_at", "missing_targets")
TARGET_A = "2026-12-03T12:00:00+00:00"  # Dec 3, 6:00 AM CST
TARGET_B = "2026-12-03T18:00:00+00:00"  # Dec 3, 12:00 PM CST
TARGET_C = "2026-12-04T00:00:00+00:00"  # Dec 3, 6:00 PM CST
TARGET_A_TEXT = "Dec 3, 6:00 AM CST (Dec 3, 12:00 PM UTC)"
TARGET_B_TEXT = "Dec 3, 12:00 PM CST (Dec 3, 6:00 PM UTC)"
TARGET_C_TEXT = "Dec 3, 6:00 PM CST (Dec 4, 12:00 AM UTC)"
ISSUED_TEXT = "Dec 2, 12:03 AM CST (Dec 2, 6:03 AM UTC)"  # status_row() default newest_issued_at


def technical_row(body, column):
    found = re.findall(
        rf'<div class="technical-row"[^>]*data-detail-column="{column}">.*?</div>', body, re.S
    )
    if len(found) != 1:
        raise AssertionError(f"expected one technical row for {column}, found {len(found)}")
    return found[0]


def value_html(body, column):
    return re.search(r"<dd[^>]*>(.*?)</dd>", technical_row(body, column), re.S).group(1)


def value_text(body, column):
    """The displayed value, or None when the row shows the dash with its hidden words."""
    inner = value_html(body, column)
    if 'class="missing"' in inner:
        assert "No data" in inner
        return None
    return text_of(inner)


class DayAheadPageCase(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def get(self, rows=None, status_rows=None, *, day_ahead=None, status=None):
        if day_ahead is None:
            day_ahead = _fake_day_ahead({"AUSTIN": austin_rows()} if rows is None else rows)
        if status is None:
            status = _fake_status({"AUSTIN": status_row()} if status_rows is None else status_rows)
        with _both_reads(detail_row=None, day_ahead=day_ahead, status=status):
            response = self.client.get("/city/austin/")
        self.assertEqual(response.status_code, 200)
        return response.content.decode()


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class DayAheadGroupTests(DayAheadPageCase):
    def test_22_fields_with_the_day_ahead_group_between_forecast_and_provenance(self):
        body = self.get()
        technical = body[body.index('data-detail-section="technical"') :]
        self.assertEqual(technical.count('data-detail-slot="technical-field"'), 22)
        names = re.findall(r'<p class="technical-group-name">([^<]*)</p>', technical)
        self.assertEqual(
            names,
            ["Weather source", "Safety checks", "Megawatts", "Forecast", "Day-ahead", "Provenance"],
        )
        columns = re.findall(r'data-detail-column="([^"]*)"', technical)
        start = columns.index("forecast_horizon_min") + 1
        self.assertEqual(columns[start : start + 3], list(DAY_AHEAD_COLUMNS))
        self.assertEqual(columns[start + 3], "config_version")
        for column in DAY_AHEAD_COLUMNS:
            self.assertIn(f"({column})", technical)

    def test_band_source_lists_each_distinct_value_in_row_order(self):
        rows = [
            upcoming_row(TARGET_A, band_source="test-split"),
            upcoming_row(TARGET_B, band_source="test-split"),
            upcoming_row(TARGET_C, band_source="other-split"),
        ]
        body = self.get({"AUSTIN": rows})
        self.assertEqual(value_text(body, "band_source"), "test-split, other-split")

    def test_one_band_source_and_none(self):
        self.assertEqual(value_text(self.get(), "band_source"), "test-split")
        rows = [upcoming_row(TARGET_A, band_source=None)]
        self.assertIsNone(value_text(self.get({"AUSTIN": rows}), "band_source"))
        self.assertIsNone(value_text(self.get({}), "band_source"))

    def test_issued_at_is_the_status_rows_newest_issue_time_in_both_zones(self):
        body = self.get()
        self.assertEqual(value_text(body, "issued_at"), ISSUED_TEXT)

    def test_a_missing_issue_time_shows_the_dash(self):
        for label, status_rows in (
            ("no status row", {}),
            ("null", {"AUSTIN": status_row(newest_issued_at=None)}),
            ("unreadable", {"AUSTIN": status_row(newest_issued_at="soon")}),
        ):
            with self.subTest(label):
                self.assertIsNone(value_text(self.get(status_rows=status_rows), "issued_at"))

    def test_missing_targets_zero_one_and_several(self):
        cases = {
            "zero": ([], "None"),
            "one": ([TARGET_A], TARGET_A_TEXT),
            "several": ([TARGET_A, TARGET_B, TARGET_C], "; ".join(
                (TARGET_A_TEXT, TARGET_B_TEXT, TARGET_C_TEXT)
            )),
        }
        for label, (targets, expected) in cases.items():
            with self.subTest(label):
                body = self.get(status_rows={"AUSTIN": status_row(missing_targets=targets)})
                self.assertEqual(value_text(body, "missing_targets"), expected)

    def test_none_is_a_real_value_but_an_absent_status_row_is_missing(self):
        body = self.get(status_rows={"AUSTIN": status_row(missing_targets=[])})
        self.assertNotIn('class="missing"', value_html(body, "missing_targets"))
        self.assertIsNone(value_text(self.get(status_rows={}), "missing_targets"))
        null = self.get(status_rows={"AUSTIN": status_row(missing_targets=None)})
        self.assertIsNone(value_text(null, "missing_targets"))

    def test_an_unreadable_target_is_shown_as_stored_not_dropped(self):
        body = self.get(
            status_rows={"AUSTIN": status_row(missing_targets=[TARGET_A, "not a time"])}
        )
        self.assertEqual(value_text(body, "missing_targets"), f"{TARGET_A_TEXT}; not a time")

    def test_reads_that_never_succeeded_show_the_dash_in_all_three(self):
        body = self.get(
            day_ahead=_fake_day_ahead({}, never_had_data=True, db_ok=False),
            status=_fake_status({}, never_had_data=True, db_ok=False),
        )
        for column in DAY_AHEAD_COLUMNS:
            with self.subTest(column=column):
                self.assertIsNone(value_text(body, column))

    def test_absent_readers_show_the_dash_in_all_three(self):
        with _both_reads():
            with mock.patch("citydetail.views._read_upcoming", return_value=None):
                with mock.patch("citydetail.views._read_status", return_value=None):
                    body = self.client.get("/city/austin/").content.decode()
        for column in DAY_AHEAD_COLUMNS:
            with self.subTest(column=column):
                self.assertIsNone(value_text(body, column))

    def test_a_failed_refresh_keeps_the_last_good_values_and_adds_no_note(self):
        body = self.get(
            day_ahead=_fake_day_ahead({"AUSTIN": austin_rows()}, db_ok=False),
            status=_fake_status(
                {"AUSTIN": status_row(missing_targets=[TARGET_A])}, db_ok=False
            ),
        )
        self.assertEqual(value_text(body, "band_source"), "test-split")
        self.assertEqual(value_text(body, "issued_at"), ISSUED_TEXT)
        self.assertEqual(value_text(body, "missing_targets"), TARGET_A_TEXT)
        group = body[body.index("Day-ahead</p>") :]
        group = group[: group.index("Provenance</p>")]
        self.assertNotIn("technical-group-note", group)

    def test_only_this_citys_values_appear(self):
        other = [upcoming_row(TARGET_A, city="MIDLAND", band_source="midland-split")]
        body = self.get(
            {"AUSTIN": austin_rows(), "MIDLAND": other},
            {
                "AUSTIN": status_row(),
                "MIDLAND": status_row(
                    city="MIDLAND",
                    newest_issued_at="2026-12-02T09:09:00+00:00",
                    missing_targets=[TARGET_C],
                ),
            },
        )
        technical = body[body.index('data-detail-section="technical"') :]
        for text in ("midland-split", "3:09 AM", "9:09 AM"):
            with self.subTest(text=text):
                self.assertNotIn(text, technical)

    def test_script_like_database_text_is_escaped(self):
        body = self.get(
            {"AUSTIN": [upcoming_row(TARGET_A, band_source="<script>alert(1)</script>")]},
            {"AUSTIN": status_row(missing_targets=["<img src=x onerror=alert(2)>"])},
        )
        technical = body[body.index('data-detail-section="technical"') :]
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", technical)
        self.assertIn("&lt;img src=x onerror=alert(2)&gt;", technical)
        self.assertNotIn("<script>alert", technical)
        self.assertNotIn("<img src=x", technical)

    def test_long_time_lists_wrap_inside_the_column(self):
        css = CSS.read_text(encoding="utf-8")
        rule = re.search(r"\.technical-row dd\s*\{([^}]*)\}", css).group(1)
        self.assertIn("overflow-wrap: anywhere", rule)


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class DayAheadEndpointTests(DayAheadPageCase):
    def endpoint(self, upcoming, status):
        return data_get(self.client, upcoming=upcoming, status=status).json()

    def test_the_endpoint_carries_22_fields_and_the_same_strings_as_the_page(self):
        rows = [
            upcoming_row(TARGET_A, band_source="test-split"),
            upcoming_row(TARGET_B, band_source="other-split"),
        ]
        status = status_row(missing_targets=[TARGET_A, TARGET_B])
        body = self.get({"AUSTIN": rows}, {"AUSTIN": status})
        answer = self.endpoint(
            _fake_day_ahead({"AUSTIN": rows}), _fake_status({"AUSTIN": status})
        )
        fields = [f for group in answer["technical"] for f in group["fields"]]
        self.assertEqual(len(fields), 22)
        groups = [group["name"] for group in answer["technical"]]
        self.assertEqual(groups.index("Day-ahead"), groups.index("Forecast") + 1)
        self.assertEqual(groups.index("Provenance"), groups.index("Day-ahead") + 1)
        by_column = {field["column"]: field for field in fields}
        for column in DAY_AHEAD_COLUMNS:
            with self.subTest(column=column):
                self.assertEqual(by_column[column]["column_label"], f"({column})")
                self.assertEqual(by_column[column]["value"], value_text(body, column))
        self.assertEqual(by_column["band_source"]["value"], "test-split, other-split")
        self.assertEqual(by_column["missing_targets"]["value"], f"{TARGET_A_TEXT}; {TARGET_B_TEXT}")

    def test_missing_values_are_null_and_an_empty_list_is_none(self):
        answer = self.endpoint(
            _fake_day_ahead({}), _fake_status({"AUSTIN": status_row(missing_targets=[])})
        )
        by_column = {f["column"]: f for g in answer["technical"] for f in g["fields"]}
        self.assertIsNone(by_column["band_source"]["value"])
        self.assertEqual(by_column["issued_at"]["value"], ISSUED_TEXT)
        self.assertEqual(by_column["missing_targets"]["value"], "None")

    def test_the_endpoint_reads_with_both_readers_absent_without_raising(self):
        with mock.patch("citydetail.views._read_upcoming", return_value=None):
            with mock.patch("citydetail.views._read_status", return_value=None):
                answer = data_get(self.client).json()
        by_column = {f["column"]: f for g in answer["technical"] for f in g["fields"]}
        for column in DAY_AHEAD_COLUMNS:
            self.assertIsNone(by_column[column]["value"])
