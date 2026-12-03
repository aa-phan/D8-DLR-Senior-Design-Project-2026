"""Server-render tests for the Rating history section (plan 02-04).

The window choice (D-17), every UI-09 mark, the tooltips, the legend, the table and every edge
state are asserted on the rendered page with the three reads stubbed through the shared fakes.
"""

import re

from django.core.cache import cache
from django.test import SimpleTestCase, override_settings

from citydetail import history as history_model
from citydetail.tests.fixtures import _fake_history, history_rows
from citydetail.tests.test_view import _APPS, _both_reads


def opening(block):
    """The opening tag of an element block."""
    return block.split(">", 1)[0]


def blocks(body, tag, marker, window=None):
    """Every ``<tag>...</tag>`` whose opening tag carries ``marker`` (and the window, if given)."""
    found = []
    for match in re.finditer(rf"<{tag}\b[^>]*>.*?</{tag}>", body, re.S):
        block = match.group(0)
        head = opening(block)
        if marker not in head:
            continue
        if window is not None and f'data-history-window="{window}"' not in head:
            continue
        found.append(block)
    return found


def one(body, tag, marker, window=None):
    found = blocks(body, tag, marker, window)
    if len(found) != 1:
        raise AssertionError(f"expected one <{tag}> {marker} {window}, found {len(found)}")
    return found[0]


class HistoryPageCase(SimpleTestCase):
    """Base: GET /city/austin/ with the card read and the three detail reads stubbed."""

    def setUp(self):
        cache.clear()

    def get(self, rows=None, query="", **envelope):
        history = _fake_history(rows if rows is not None else history_rows(24), **envelope)
        with _both_reads(history=history):
            response = self.client.get(f"/city/austin/{query}")
        self.assertEqual(response.status_code, 200)
        return response.content.decode()

    @staticmethod
    def section(body):
        start = body.index('data-detail-section="history"')
        return body[start : body.index('class="detail-section outlook-section"')]


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class WindowChoiceTests(HistoryPageCase):
    """D-17, T-02-10: ?window= selects a block set by comparison only and is never printed."""

    def assert_selected(self, body, window):
        other = "24h" if window == "7d" else "7d"
        history_html = self.section(body)
        for tag, marker in (
            ("svg", "data-history-window"),
            ("p", "data-detail-slot=\"history-gaps\""),
            ("p", "data-detail-slot=\"history-caption\""),
            ("table", "data-history-table"),
        ):
            with self.subTest(tag=tag, marker=marker):
                self.assertNotIn(" hidden", opening(one(history_html, tag, marker, window)))
                self.assertIn(" hidden", opening(one(history_html, tag, marker, other)))
        links = {
            key: opening(one(history_html, "a", f'data-window-link="{key}"'))
            for key in ("24h", "7d")
        }
        self.assertIn('aria-current="true"', links[window])
        self.assertNotIn("aria-current", links[other])

    def test_the_7d_window_selects_the_seven_day_blocks(self):
        body = self.get(history_rows(30), "?window=7d")
        self.assert_selected(body, "7d")

    def test_no_window_parameter_selects_24_hours(self):
        self.assert_selected(self.get(history_rows(30)), "24h")

    def test_the_24h_window_selects_24_hours(self):
        self.assert_selected(self.get(history_rows(30), "?window=24h"), "24h")

    def test_an_unknown_window_selects_24_hours_and_is_never_printed(self):
        for query, raw, expected in (
            ("?window=30d", "30d", "24h"),
            ("?window=", None, "24h"),
            ("?window=24H", "24H", "24h"),
            # QueryDict.get takes the last value, so the second of two parameters decides.
            ("?window=24h&window=7d", None, "7d"),
            ("?window=7d&window=junk", "junk", "24h"),
            ("?window=%3Cscript%3Ealert(1)%3C/script%3E", "alert(1)", "24h"),
            ("?window=%22%20onmouseover%3D%22x", "onmouseover", "24h"),
        ):
            with self.subTest(query=query):
                body = self.get(history_rows(30), query)
                if raw is not None:
                    self.assertNotIn(raw, body)
                self.assertNotIn("<script>alert", body)
                self.assert_selected(body, expected)

    def test_the_two_links_are_fixed_literals(self):
        for query in ("", "?window=7d", "?window=junk"):
            with self.subTest(query=query):
                history_html = self.section(self.get(history_rows(30), query))
                hrefs = re.findall(r'<a href="([^"]*)" data-window-link', history_html)
                self.assertEqual(hrefs, ["?window=24h", "?window=7d"])

    def test_the_seven_day_table_has_one_row_per_windowed_reading(self):
        rows = history_rows(30)
        body = self.get(rows, "?window=7d")
        table = one(self.section(body), "table", "data-history-table", "7d")
        count = len(re.findall(r"data-history-row", table))
        self.assertEqual(count, len(history_model.window_rows(rows, 168)))
        self.assertEqual(count, 30)

    def test_the_group_carries_its_label_and_hook(self):
        history_html = self.section(self.get(history_rows(24)))
        heads = re.findall(r"<div[^>]*data-history-switch[^>]*>", history_html)
        self.assertEqual(len(heads), 1)
        head = heads[0]
        self.assertIn('role="group"', head)
        self.assertIn('aria-label="History window"', head)
        self.assertIn("Last 24 hours</a>", history_html)
        self.assertIn("Last 7 days</a>", history_html)


from citydetail.tests.fixtures import (  # noqa: E402
    HISTORY_BACKFILL_ROWS,
    HISTORY_SINGLE_ROW,
    HISTORY_UI09_ROWS,
)

NO_RATING_MESSAGE = "No rating for 2 hours in this window."


def points_of(svg):
    """The text of each point group in a chart svg (everything up to the next point group)."""
    return ["<g data-point" + chunk for chunk in svg.split("<g data-point")[1:]]


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class ChartMarkTests(HistoryPageCase):
    """UI-09: every mark is drawn from the model, with the markup the stylesheet and script use."""

    def chart(self, rows, window="24h", query=""):
        body = self.get(rows, query)
        return self.section(body), one(self.section(body), "svg", "data-history-window", window)

    def test_the_ui09_done_when_window_draws_every_feature(self):
        section, svg = self.chart(HISTORY_UI09_ROWS)
        rating_paths = re.findall(r'<path d="[^"]*" data-role="(\w+)"', svg)
        self.assertGreaterEqual(len(rating_paths), 2)
        self.assertIn("caution", rating_paths)
        self.assertEqual(len(re.findall(r"<rect[^>]*data-shading", svg)), 1)
        self.assertRegex(svg, r'<circle[^>]*data-dot[^>]*data-kind="below"[^>]*data-role="caution"')
        self.assertEqual(len(re.findall(r'<line[^>]*data-marker="settings"', svg)), 1)
        self.assertEqual(svg.count(">Settings changed</text>"), 1)
        gaps = one(section, "p", 'data-detail-slot="history-gaps"', "24h")
        self.assertIn(NO_RATING_MESSAGE, gaps)

    def test_a_backfill_run_draws_the_archive_strip_and_its_label(self):
        _, svg = self.chart(HISTORY_BACKFILL_ROWS)
        self.assertEqual(len(re.findall(r"<rect[^>]*data-archive", svg)), 1)
        self.assertEqual(len(re.findall(r"<text[^>]*chart-label-archive[^>]*>Archive</text>", svg)), 1)

    def test_a_window_without_backfill_draws_no_archive_strip(self):
        _, svg = self.chart(history_rows(24))
        self.assertNotIn("data-archive", svg)
        self.assertNotIn(">Archive</text>", svg)

    def test_the_dashed_normal_line_carries_its_two_line_label(self):
        _, svg = self.chart(history_rows(24))
        self.assertGreaterEqual(len(re.findall(r"<path[^>]*data-normal-line", svg)), 1)
        self.assertEqual(svg.count(">Normal</text>"), 1)
        self.assertEqual(svg.count(">rating</text>"), 1)

    def test_every_point_is_a_group_with_hit_ring_dot_and_tooltip(self):
        _, svg = self.chart(HISTORY_UI09_ROWS)
        groups = points_of(svg)
        self.assertEqual(len(groups), 22)
        for group in groups:
            with self.subTest(group=group[:80]):
                head = opening(group)
                self.assertIn('tabindex="0"', head)
                self.assertRegex(
                    head,
                    r'aria-label="[^"]+: [\d,]+ A, [^"]+, '
                    r'(Weather-based rating|Below normal|Normal rating in use)"',
                )
                self.assertIn('data-time="', head)
                self.assertIn('data-state="', head)
                self.assertRegex(group, r'<rect[^>]*class="point-hit"[^>]*fill="transparent"')
                self.assertIn('class="point-cross"', group)
                self.assertIn('class="point-ring"', group)
                self.assertIn('class="point-dot"', group)
                self.assertIn('<g data-tip aria-hidden="true"', group)
                has_note = "Settings changed this hour" in group or ">Archive<" in group
                self.assertEqual(group.count("<text"), 5 if has_note else 4)
        self.assertTrue(any("Settings changed this hour" in group for group in groups))

    def test_no_svg_in_the_section_has_a_title_or_an_id(self):
        section, _ = self.chart(HISTORY_UI09_ROWS)
        for svg in re.findall(r"<svg\b.*?</svg>", section, re.S):
            self.assertNotIn("<title", svg)
            self.assertNotIn(" id=", svg)

    def test_the_chart_is_a_labelled_group(self):
        _, svg = self.chart(history_rows(24))
        head = opening(svg)
        self.assertIn('role="group"', head)
        self.assertIn(
            'aria-label="Rating history chart for Austin, last 24 hours. Use the left and right '
            'arrow keys to move between hours, or open Show as table."',
            head,
        )

    def test_axis_ticks_and_labels_sit_on_the_two_baselines(self):
        _, svg = self.chart(history_rows(24))
        row_one = re.findall(r'<text[^>]*class="tick-label"[^>]*y="280"', svg)
        row_two = re.findall(r'<text[^>]*class="tick-label"[^>]*y="304"', svg)
        self.assertGreaterEqual(len(row_one), 4)
        self.assertGreaterEqual(len(row_two), 1)
        self.assertRegex(svg, r'<text[^>]*class="axis-label"[^>]*x="56"')

    def test_the_legend_lists_four_keys_in_order_with_hidden_swatches(self):
        section, _ = self.chart(history_rows(24))
        legend = one(section, "div", "data-history-legend")
        texts = re.findall(r'<span class="legend-text">([^<]*)</span>', legend)
        self.assertEqual(
            texts,
            ["Weather-based rating", "Below normal", "Normal rating in use", "Normal rating"],
        )
        swatches = re.findall(r"<svg\b[^>]*>", legend)
        self.assertEqual(len(swatches), 4)
        for swatch in swatches:
            self.assertIn('aria-hidden="true"', swatch)

    def test_one_row_draws_one_dot_and_no_rating_line(self):
        _, svg = self.chart(HISTORY_SINGLE_ROW)
        self.assertEqual(len(re.findall(r"<circle[^>]*data-dot", svg)), 1)
        self.assertRegex(svg, r'<circle[^>]*data-dot[^>]*data-kind="isolated"')
        self.assertNotRegex(svg, r'<path d="[^"]*" data-role=')
        self.assertEqual(svg.count("data-point"), 1)

    def test_a_168_row_window_draws_168_points(self):
        _, svg = self.chart(history_rows(168), "7d", "?window=7d")
        self.assertEqual(svg.count("data-point"), 168)

    def test_a_short_seven_day_window_draws_what_exists_and_counts_the_gaps(self):
        section, svg = self.chart(history_rows(30), "7d", "?window=7d")
        self.assertEqual(svg.count("data-point"), 30)
        gaps = one(section, "p", 'data-detail-slot="history-gaps"', "7d")
        self.assertIn("No rating for 138 hours in this window.", gaps)


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class HistoryTableTests(HistoryPageCase):
    """DET-03: the table lists exactly the window's rows, newest first, with the chart's facts."""

    def table(self, rows, window="24h", query=""):
        body = self.get(rows, query)
        return self.section(body), one(self.section(body), "table", "data-history-table", window)

    def test_caption_headers_and_wrapper(self):
        section, table = self.table(history_rows(24))
        self.assertIn(
            "<caption>Rating history, newest first. Times in Central Time.</caption>", table
        )
        self.assertEqual(
            re.findall(r'<th scope="col"[^>]*>([^<]*)</th>', table),
            ["Time", "Rating", "Compared with normal", "State"],
        )
        wrappers = re.findall(r'<div[^>]*aria-label="Rating history table"[^>]*>', section)
        self.assertEqual(len(wrappers), 1)
        self.assertIn('tabindex="0"', wrappers[0])
        self.assertIn('role="region"', wrappers[0])

    def test_a_row_has_time_rating_percentage_and_state(self):
        _, table = self.table(history_rows(24, rating_amps=2150))
        row = re.findall(r"<tr data-history-row.*?</tr>", table, re.S)[0]
        self.assertIn("2,150 A", row)
        self.assertIn("above normal", row)
        self.assertIn("Weather-based rating", row)
        self.assertEqual(row.count('class="numeric"'), 2)

    def test_a_row_without_a_rating_shows_the_dash_and_has_no_chart_point(self):
        rows = history_rows(24)
        rows[10] = {**rows[10], "rating_amps": None}
        section, table = self.table(rows)
        cells = re.findall(r"<tr data-history-row.*?</tr>", table, re.S)
        self.assertEqual(len(cells), 24)
        missing = [cell for cell in cells if 'class="missing"' in cell]
        self.assertEqual(len(missing), 1)
        self.assertGreaterEqual(missing[0].count('class="missing" title="No data"'), 2)
        self.assertIn('<span class="sr-only">No data</span>', missing[0])
        svg = one(section, "svg", "data-history-window", "24h")
        self.assertEqual(svg.count("data-point"), 23)

    def test_the_state_cell_carries_the_second_line(self):
        _, table = self.table(HISTORY_UI09_ROWS)
        self.assertIn('<span class="state-extra">Settings changed this hour</span>', table)
        _, table = self.table(HISTORY_BACKFILL_ROWS)
        self.assertIn('<span class="state-extra">Archive</span>', table)

    def test_one_24_and_168_rows_use_the_same_markup(self):
        shapes = set()
        for count, window, query in ((1, "24h", ""), (24, "24h", ""), (168, "7d", "?window=7d")):
            with self.subTest(count=count):
                _, table = self.table(history_rows(count), window, query)
                self.assertEqual(table.count("data-history-row"), count)
                head = re.sub(r"<tbody>.*</tbody>", "", table, flags=re.S)
                shapes.add(re.sub(r' data-history-window="\w+"| hidden', "", head))
        self.assertEqual(len(shapes), 1)


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class HistoryEscapingTests(HistoryPageCase):
    """T-02-11: autoescape only; database text is compared, never printed raw."""

    def test_script_like_text_columns_reach_the_page_nowhere_unescaped(self):
        payload = '<img src=x onerror="alert(1)">'
        rows = history_rows(
            6,
            status=payload,
            origin=payload,
            config_fingerprint=payload,
            forecast_model_sha256=payload,
        )
        body = self.get(rows)
        self.assertNotIn(payload, body)
        self.assertNotIn('onerror="alert', body)

    def test_no_history_template_uses_the_safe_filter(self):
        from pathlib import Path

        folder = Path(__file__).resolve().parent.parent / "templates" / "citydetail"
        for name in (
            "_history.html",
            "_history_body.html",
            "_history_tables.html",
            "_history_chart.html",
        ):
            with self.subTest(template=name):
                source = (folder / name).read_text(encoding="utf-8")
                self.assertNotIn("|safe", source)
                self.assertNotIn("autoescape off", source)
                self.assertNotIn("<title", source)


# --- Task 3: edge states, time lines (D-03, D-08, D-09; UI-SPEC "Rating history") ---

from contextlib import ExitStack  # noqa: E402
from unittest import mock  # noqa: E402

from citydetail.tests.fixtures import (  # noqa: E402
    ROW_POPULATED,
    _fake_day_ahead,
    _fake_newest,
    _fake_status,
    city_rating_row,
    upcoming_row,
)
from citydetail.tests.test_view import _card_rows  # noqa: E402
from dlrcore.supabase import UpstreamError  # noqa: E402

_ABSENT = object()
UNAVAILABLE = (
    "Details unavailable right now. This page updates automatically when they&#x27;re back."
)
FAILED_SUFFIX = " Can&#x27;t refresh right now. This page updates automatically when it&#x27;s back."
EL_PASO_SENTENCE = " El Paso is on Mountain Time; this page uses Central Time so cities can be compared."


def region(section, start, end):
    return section[section.index(start) : section.index(end)]


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class HistoryStateTests(SimpleTestCase):
    """Every state of the section: body notice, time line, switch and disclosure."""

    def setUp(self):
        cache.clear()

    def get(
        self,
        history=_ABSENT,
        *,
        card_overrides=None,
        card_error=None,
        slug="austin",
        newest=None,
        day_ahead=None,
    ):
        cache.clear()  # one call per read state; the data layer caches between calls
        fetch = (
            {"side_effect": UpstreamError(card_error)}
            if card_error
            else {"return_value": _card_rows(**(card_overrides or {}))}
        )
        with ExitStack() as stack:
            stack.enter_context(mock.patch("dlrcore.supabase.fetch", **fetch))
            stack.enter_context(
                mock.patch(
                    "dlrcore.datalayer.get_city_newest",
                    create=True,
                    return_value=newest if newest is not None else _fake_newest(row=ROW_POPULATED),
                )
            )
            # An absent reader is a None attribute, which the view treats as not shipped.
            if history is _ABSENT:
                stack.enter_context(
                    mock.patch("dlrcore.datalayer.get_city_history", None, create=True)
                )
            else:
                stack.enter_context(
                    mock.patch(
                        "dlrcore.datalayer.get_city_history", create=True, return_value=history
                    )
                )
            stack.enter_context(
                mock.patch(
                    "dlrcore.datalayer.get_day_ahead_upcoming",
                    create=True,
                    return_value=day_ahead if day_ahead is not None else _fake_day_ahead(),
                )
            )
            stack.enter_context(
                mock.patch(
                    "dlrcore.datalayer.get_day_ahead_status", create=True, return_value=_fake_status()
                )
            )
            response = self.client.get(f"/city/{slug}/")
        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        start = body.index('data-detail-section="history"')
        return body[start : body.index('class="detail-section outlook-section"')]

    def body_region(self, section):
        return region(section, "data-history-body", '<details class="chart-table"')

    def switch_open_tag(self, section):
        return re.findall(r"<div[^>]*data-history-switch[^>]*>", section)[0]

    def disclosure_open_tag(self, section):
        return re.findall(r'<details class="chart-table"[^>]*>', section)[0]

    def time_slot(self, section):
        return re.findall(r'<p[^>]*data-detail-slot="history-time"[^>]*>[^<]*</p>', section)[0]

    # --- E1 / E2 / E3 loading ---

    def test_loading_shows_one_placeholder_block_and_no_digits_or_chart(self):
        section = self.get(_fake_history(history_rows(24)), card_error="timeout")
        body = self.body_region(section)
        self.assertEqual(body.count("placeholder-bar"), 1)
        self.assertIn('aria-busy="true"', body)
        self.assertNotRegex(body, r"\d")
        self.assertNotIn("<svg", section)
        self.assertNotIn("data-point", section)
        self.assertIn(" hidden", self.switch_open_tag(section))
        self.assertIn(" hidden", self.disclosure_open_tag(section))
        self.assertIn(" hidden", self.time_slot(section).split(">", 1)[0])

    # --- never succeeded, absent reader, card Data unavailable ---

    def test_an_absent_reader_never_succeeded_and_a_dead_card_show_the_unavailable_sentence(self):
        cases = {
            "absent": self.get(),
            "never succeeded": self.get(_fake_history((), db_ok=False, never_had_data=True)),
            "card unavailable": self.get(_fake_history(history_rows(24)), card_error="connection"),
        }
        for label, section in cases.items():
            with self.subTest(label):
                self.assertIn(UNAVAILABLE, self.body_region(section))
                self.assertNotIn("<svg", section)
                self.assertIn(" hidden", self.switch_open_tag(section))
                self.assertIn(" hidden", self.disclosure_open_tag(section))
                self.assertIn(" hidden", self.time_slot(section).split(">", 1)[0])
                self.assertNotIn("<table", section)

    # --- no rows at all ---

    def test_a_successful_read_with_no_rows_names_the_city_and_draws_no_axes(self):
        section = self.get(_fake_history(()))
        self.assertIn(
            "There are no details to show yet because no rating has been received for Austin.",
            self.body_region(section),
        )
        self.assertNotIn("<svg", section)
        self.assertNotIn("gridline", section)
        self.assertIn(" hidden", self.switch_open_tag(section))
        self.assertIn(" hidden", self.disclosure_open_tag(section))
        self.assertNotIn("<table", section)

    def test_the_empty_sentence_names_the_city_of_the_page(self):
        section = self.get(_fake_history(()), slug="corpus-christi")
        self.assertIn("received for Corpus Christi.", section)

    # --- time lines ---

    def test_a_normal_card_reads_up_to_the_newest_point(self):
        section = self.get(_fake_history(history_rows(24)))
        slot = self.time_slot(section)
        self.assertIn(">Up to 2:00 PM CST</p>", slot)
        self.assertNotIn(" hidden", slot.split(">", 1)[0])

    def test_a_late_card_keeps_the_chart_and_reads_history_as_of(self):
        rows = history_rows(24)
        section = self.get(
            _fake_history(rows), card_overrides={"age_minutes": 91, "is_stale": True}
        )
        self.assertIn(">History as of 2:00 PM CST</p>", self.time_slot(section))
        svg = one(section, "svg", "data-history-window", "24h")
        times = re.findall(r'data-point data-time="([^"]+)"', svg)
        self.assertEqual(times[-1], rows[-1]["valid_time"])
        self.assertEqual(len(times), 24)

    def test_a_failed_refresh_after_a_success_keeps_the_chart_and_says_so(self):
        section = self.get(_fake_history(history_rows(24), db_ok=False))
        self.assertIn(f">History as of 2:00 PM CST.{FAILED_SUFFIX}</p>", self.time_slot(section))
        self.assertEqual(one(section, "svg", "data-history-window", "24h").count("data-point"), 24)
        self.assertEqual(len(re.findall(r"data-history-row", section)), 48)
        self.assertNotIn(" hidden", self.disclosure_open_tag(section))

    def test_the_failed_refresh_sentence_wins_over_late(self):
        section = self.get(
            _fake_history(history_rows(24), db_ok=False),
            card_overrides={"age_minutes": 91, "is_stale": True},
        )
        slot = self.time_slot(section)
        self.assertIn(f">History as of 2:00 PM CST.{FAILED_SUFFIX}</p>", slot)

    # --- captions ---

    def test_el_paso_captions_carry_the_mountain_time_sentence(self):
        section = self.get(_fake_history(history_rows(24)), slug="el-paso")
        captions = re.findall(
            r'<p[^>]*data-detail-slot="history-caption"[^>]*>([^<]*)</p>', section
        )
        self.assertEqual(len(captions), 2)
        for caption in captions:
            self.assertTrue(caption.endswith(EL_PASO_SENTENCE), caption)

    def test_other_cities_carry_no_mountain_time_sentence(self):
        section = self.get(_fake_history(history_rows(24)))
        self.assertNotIn("Mountain Time", section)
        self.assertIn("Amps per wire, one point per hour. Times in Central Time (CST).", section)

    # --- D-19 / UI-10: no forecast value inside the history section ---

    def test_no_forecast_or_day_ahead_value_appears_inside_the_history_section(self):
        newest = _fake_newest(
            row=city_rating_row(
                forecast_amps=2345, forecast_ci_lower_amps=2111, forecast_ci_upper_amps=2999
            )
        )
        day_ahead = _fake_day_ahead(
            {"AUSTIN": (upcoming_row("2026-12-03T00:00:00+00:00", forecast_amps=3777),)}
        )
        section = self.get(_fake_history(history_rows(24)), newest=newest, day_ahead=day_ahead)
        for text in ("2,345", "2,111", "2,999", "3,777", "Next hour", "outlook", "Outlook"):
            with self.subTest(text=text):
                self.assertNotIn(text, section)

    # --- structure ---

    def test_the_section_hooks_the_refresh_and_script_depend_on_exist(self):
        section = self.get(_fake_history(history_rows(24)))
        for hook in (
            'data-detail-section="history"',
            "data-history-body",
            "data-history-tables",
            "data-history-switch",
            "data-history-table",
            'data-detail-slot="history-time"',
            'data-detail-slot="history-caption"',
            'data-detail-slot="history-gaps"',
        ):
            with self.subTest(hook=hook):
                self.assertIn(hook, section)
        self.assertNotIn(" hidden", self.disclosure_open_tag(section))
        self.assertNotIn(" hidden", self.switch_open_tag(section))
        self.assertNotIn(" open", self.disclosure_open_tag(section))
