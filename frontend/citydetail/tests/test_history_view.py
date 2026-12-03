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
        return body[start : body.index('data-detail-section="about"')]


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
