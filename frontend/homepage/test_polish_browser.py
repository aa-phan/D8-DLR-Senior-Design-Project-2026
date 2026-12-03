"""Phase 4 (UI polish): browser checks of the shared shell, from 04-UI-SPEC.md.

The toolbar header and the segmented navigation are measured in headless Chromium on all three
pages. Plans 04-02 and 04-03 add their own classes here. Run, from ``frontend/``, with::

    DLR_SCREENSHOT_DIR=../.planning/workstreams/software-dashboard/phases/04-ui-polish/04-screenshots \\
        .venv/bin/python manage.py test homepage.test_polish_browser --tag browser -v 2

Only the shared base class and ``shot`` are imported from the overview tests, never a class that
has tests of its own, because the runner would collect it again from this module.
"""

import logging

from django.core.cache import cache
from django.test import tag
from playwright.sync_api import expect

from dlrcore.supabase import UpstreamError
from dlrcore.tests.axe import axe_findings
from dlrcore.tests.fixtures import (
    CITY_KEYS,
    ROW_FALLBACK_G4,
    ROW_LATE_91,
    day_ahead_row,
    row,
    rows_all_states,
)
from dlrcore.tests.test_live_browser import LiveTestCase
from homepage.test_overview_browser import (
    CAUTION_BG,
    CARD_EDGE,
    INFO_BG,
    NEUTRAL_BG,
    WHITE,
    OverviewLiveTestCase,
    shot,
    worst_case_rows,
)

LOG = logging.getLogger(__name__)

PAGES = ("/", "/history/", "/forecast/")
SIZES = ((1366, 768), (1920, 1080))
HEADER_HEIGHT = 52
SEGMENT_HEIGHT = 28
RING = ["3px", "solid", "rgb(0, 102, 204)", "2px"]
OUTLINE = """() => { const s = getComputedStyle(document.activeElement);
                    return [s.outlineWidth, s.outlineStyle, s.outlineColor, s.outlineOffset]; }"""
NAV_STYLE = """el => { const s = getComputedStyle(el);
                      return {background: s.backgroundColor, line: s.textDecorationLine,
                              colour: s.textDecorationColor, thickness: s.textDecorationThickness,
                              weight: s.fontWeight, size: s.fontSize,
                              shadow: s.boxShadow !== 'none', current: el.getAttribute('aria-current')}; }"""


@tag("browser")
class ToolbarTests(OverviewLiveTestCase):
    """UI-01, UI-04, UI-11, UI-16, OVR-03: one 52 px toolbar row on every page, with a segmented
    Overview, History, Forecast control that marks the current page by more than colour."""

    def visit(self, path, width=1366, height=768):
        """Open one of the three pages with the database stubbed."""
        if not hasattr(self, "fetch"):
            self.stub_fetch(rows_all_states())
        if path == "/":
            return self.open(rows_all_states(), width=width, height=height)
        if path == "/history/":
            return self.load(city="Austin", width=width, height=height)
        page = self.new_page(width=width, height=height)
        page.goto(f"{self.live_server_url}{path}")
        return page

    def test_the_header_is_one_row_and_52px_tall_on_every_page(self):
        """UI-01, UI-04: the same one-row header height on all three pages at both desk sizes."""
        for width, height in SIZES:
            for path in PAGES:
                with self.subTest(path=path, size=f"{width}x{height}"):
                    page = self.visit(path, width, height)
                    header = page.locator("header.site-header").bounding_box()
                    title = page.locator("header.site-header h1").bounding_box()
                    nav = page.locator("nav.site-nav").bounding_box()
                    LOG.info("%s at %sx%s: header %s px tall", path, width, height, header["height"])
                    self.assertAlmostEqual(header["height"], HEADER_HEIGHT, delta=0.5)
                    for box in (title, nav):
                        self.assertGreaterEqual(box["y"], header["y"])
                        self.assertLessEqual(box["y"] + box["height"], header["y"] + header["height"])
                    self.assertLess(title["y"], nav["y"] + nav["height"])
                    self.assertLess(nav["y"], title["y"] + title["height"])
                    self.assertGreater(nav["x"], title["x"] + title["width"])

    def test_the_title_lines_up_with_the_first_card(self):
        """UI-01: the page title's left edge is the first card's left edge, at 32 px on a 1366 px
        window and at 240 px on a 1920 px one."""
        for (width, height), expected in zip(SIZES, (32, 240)):
            with self.subTest(size=f"{width}x{height}"):
                page = self.visit("/", width, height)
                title = page.locator("header.site-header h1").bounding_box()
                card = page.locator("section.city-card").first.bounding_box()
                LOG.info("%sx%s: title left %s, first card left %s", width, height, title["x"], card["x"])
                self.assertAlmostEqual(title["x"], card["x"], delta=0.5)
                self.assertAlmostEqual(title["x"], expected, delta=0.5)

    def test_every_nav_link_is_a_28px_segment(self):
        """E11 populated: three segments, each 28 px tall, on every page."""
        for path in PAGES:
            with self.subTest(path=path):
                page = self.visit(path)
                links = page.locator("nav.site-nav a")
                self.assertEqual(links.count(), 3)
                for index in range(3):
                    box = links.nth(index).bounding_box()
                    self.assertAlmostEqual(box["height"], SEGMENT_HEIGHT, delta=0.5)

    def test_the_current_page_is_the_raised_white_underlined_segment(self):
        """E11 populated, owner decision 3: the current link is the raised white segment, bold,
        with a 2 px system-blue underline and aria-current=page; the other two have no fill, no
        underline, no shadow and no aria-current. All three labels are 16 px."""
        for current, path in enumerate(PAGES):
            with self.subTest(path=path):
                page = self.visit(path)
                links = page.locator("nav.site-nav a")
                for index in range(3):
                    style = links.nth(index).evaluate(NAV_STYLE)
                    self.assertEqual(style["size"], "16px")
                    if index == current:
                        self.assertEqual(style["background"], "rgb(255, 255, 255)")
                        self.assertTrue(style["shadow"])
                        self.assertEqual(style["weight"], "700")
                        self.assertIn("underline", style["line"])
                        self.assertEqual(style["colour"], "rgb(0, 102, 204)")
                        self.assertEqual(style["thickness"], "2px")
                        self.assertEqual(style["current"], "page")
                    else:
                        self.assertEqual(style["background"], "rgba(0, 0, 0, 0)")
                        self.assertFalse(style["shadow"])
                        self.assertNotIn("underline", style["line"])
                        self.assertEqual(style["weight"], "500")
                        self.assertIsNone(style["current"])

    def test_the_underline_sits_inside_the_current_segment(self):
        """Owner decision 3: the underline is drawn, not clipped. Its bottom (the label's baseline
        plus the 4 px offset and the 2 px thickness) is inside the 28 px segment on every page.
        The baseline is read from a zero-size probe placed on it for the measurement only."""
        for path in PAGES:
            with self.subTest(path=path):
                page = self.visit(path)
                current = page.locator("nav.site-nav a[aria-current='page']")
                found = current.evaluate(
                    """el => { const probe = document.createElement('span');
                               probe.style.cssText = 'display:inline-block;width:0;height:0;vertical-align:baseline';
                               el.appendChild(probe);
                               const baseline = probe.getBoundingClientRect().top;
                               probe.remove();
                               const box = el.getBoundingClientRect();
                               return {baseline: baseline, top: box.top, bottom: box.bottom}; }"""
                )
                LOG.info("%s: underline bottom %.1f, segment bottom %.1f", path,
                         found["baseline"] + 6, found["bottom"])
                self.assertGreater(found["baseline"], found["top"])
                self.assertLessEqual(found["baseline"] + 4 + 2, found["bottom"])
                if path == "/":
                    shot(page, "nav-current-1366x768")

    def test_focus_on_the_nav_links_shows_the_system_blue_ring(self):
        """E16 focus: Tab reaches Overview, History, Forecast, each with a 3 px solid system-blue
        ring at a 2 px offset; screenshots of the first nav link and of the first card."""
        page = self.visit("/")
        reached = []
        for press in range(1, 4):
            page.keyboard.press("Tab")
            reached.append(page.evaluate("document.activeElement.getAttribute('href')"))
            self.assertEqual(page.evaluate(OUTLINE), RING, reached[-1])
            if press == 1:
                shot(page, "focus-nav-1366x768")
        self.assertEqual(reached, ["/", "/history/", "/forecast/"])
        page.keyboard.press("Tab")
        self.assertEqual(page.evaluate("document.activeElement.getAttribute('href')"), "/city/austin/")
        self.assertEqual(page.evaluate(OUTLINE), RING)
        shot(page, "focus-card-1366x768")

    def test_nav_wraps_under_the_title_at_320(self):
        """E11 overflow: at 320 px the title and the nav sit on separate rows and every nav link
        lies inside the window."""
        page = self.visit("/", 320, 568)
        title = page.locator("header.site-header h1").bounding_box()
        nav = page.locator("nav.site-nav").bounding_box()
        self.assertGreaterEqual(nav["y"], title["y"] + title["height"])
        links = page.locator("nav.site-nav a")
        for index in range(3):
            self.assertTrue(links.nth(index).is_visible())
            box = links.nth(index).bounding_box()
            self.assertGreaterEqual(box["x"], 0)
            self.assertLessEqual(box["x"] + box["width"], 320)
        shot(page, "nav-320x568")


CARD_BOXES = """(keys) => keys.map(k => { const r = document.querySelector(`[data-city='${k}']`).getBoundingClientRect();
                                       return {top: r.top, left: r.left, bottom: r.bottom}; })"""
CARD_BUDGET = 752


@tag("browser")
class OverviewFitTests(OverviewLiveTestCase):
    """UI-01, OVR-01, E12: the rounded, 24 px padded cards still sit in one row with every bottom
    at or under 752 px on a 1366 by 768 window, in the tallest content the overview can show."""

    def assert_fits(self, page, name):
        boxes = page.evaluate(CARD_BOXES, list(CITY_KEYS))
        self.assertEqual(self.card_order(page), list(CITY_KEYS))
        self.assertEqual({round(box["top"], 1) for box in boxes}, {round(boxes[0]["top"], 1)})
        lefts = [box["left"] for box in boxes]
        self.assertEqual(lefts, sorted(lefts))
        self.assertEqual(len(set(lefts)), 4)
        largest = max(box["bottom"] for box in boxes)
        LOG.info("%s at 1366x768: largest card bottom %.2f px of %s", name, largest, CARD_BUDGET)
        self.assertLessEqual(largest, CARD_BUDGET)

    def test_all_states_fit_inside_752px(self):
        page = self.open(rows_all_states(), width=1366, height=768)
        self.assert_fits(page, "all states")

    def test_the_worst_case_fits_inside_752px(self):
        page = self.open(worst_case_rows(), width=1366, height=768)
        self.assert_fits(page, "worst case")

    def test_never_had_data_fits_inside_752px(self):
        page, _ = self.open_loading(lambda route: route.abort())
        expect(page.locator("[data-city='AUSTIN'] [data-slot='label']")).to_have_text(
            "Data unavailable"
        )
        self.assert_fits(page, "never had data")

    def test_the_card_has_14px_corners_24px_padding_an_edge_and_a_shadow(self):
        page = self.open(rows_all_states(), width=1366, height=768)
        style = page.locator("a.city-link").first.evaluate(
            """el => { const s = getComputedStyle(el);
                       return [s.borderTopLeftRadius, s.paddingTop, s.borderTopWidth,
                               s.borderTopColor, s.boxShadow !== 'none']; }"""
        )
        self.assertEqual(style, ["14px", "24px", "1px", CARD_EDGE[0], True])


TEXT_STYLE = """el => { const s = getComputedStyle(el);
                       return {size: s.fontSize, weight: s.fontWeight, height: el.getBoundingClientRect().height}; }"""
PADDING_TOP = """() => [getComputedStyle(document.querySelector('a.city-link')).paddingTop,
                      getComputedStyle(document.querySelector('main')).paddingTop]"""


@tag("browser")
class SummaryBannerTests(OverviewLiveTestCase):
    """OVR-02, UI-01, UI-04, UI-14, E13, E14: the 22 px count line, the 48 px banner that moves
    nothing, the capsule badge and the large-monitor padding tier."""

    def show_database_banner(self, width, height=768):
        page = self.open(rows_all_states(), width=width, height=height)
        before = self.boxes(page)
        self.ttl_zero()
        self.fetch.side_effect = UpstreamError("connection")
        self.poll(page)
        expect(self.banners(page)).to_have_count(1)
        return page, before

    def test_the_count_line_is_22px_bold_and_one_28px_line(self):
        page = self.open(rows_all_states(), width=1366, height=768)
        style = page.locator("[data-slot='summary-count']").evaluate(TEXT_STYLE)
        self.assertEqual((style["size"], style["weight"]), ("22px", "700"))
        self.assertAlmostEqual(style["height"], 28, delta=0.5)
        named = page.locator("[data-slot='summary-named']").evaluate(TEXT_STYLE)
        self.assertEqual((named["size"], named["weight"]), ("16px", "400"))
        self.assertAlmostEqual(named["height"], 24, delta=0.5)
        self.assertEqual(self.summary(page)[0].count("·"), 3)  # four states listed

    def test_the_database_banner_is_48px_one_line_and_moves_no_card(self):
        for width in (1366, 1024):
            with self.subTest(width=width):
                page, before = self.show_database_banner(width)
                banner = self.banners(page).first
                box = banner.bounding_box()
                LOG.info("banner at %s px wide: %s px tall", width, box["height"])
                self.assertAlmostEqual(box["height"], 48, delta=0.5)
                text = banner.locator("p").bounding_box()
                self.assertAlmostEqual(text["height"], 24, delta=0.5)  # one 24 px line
                time_style = banner.locator("[data-slot='banner-time']").evaluate(TEXT_STYLE)
                self.assertEqual(time_style["weight"], "600")
                self.assertEqual(self.boxes(page), before)

    def test_the_badge_is_a_borderless_16px_capsule(self):
        page = self.open(rows_all_states(), width=1366, height=768)
        style = page.locator("p.state-badge").first.evaluate(
            """el => { const s = getComputedStyle(el);
                       return [s.borderTopLeftRadius, s.borderTopWidth, s.fontSize]; }"""
        )
        self.assertEqual(style, ["999px", "0px", "16px"])

    def test_the_padding_steps_up_on_a_large_monitor(self):
        page = self.open(rows_all_states(), width=1920, height=1080)
        self.assertEqual(page.evaluate(PADDING_TOP), ["32px", "24px"])
        page, _ = self.show_database_banner(1920, 1080)
        shot(page, "overview-banner-1920x1080")
        page = self.open(rows_all_states(), width=1366, height=768)
        self.assertEqual(page.evaluate(PADDING_TOP), ["24px", "16px"])


PANEL = "section.city-panel"
PANEL_STYLE = """el => { const s = getComputedStyle(el);
                        return [s.borderTopColor, s.borderTopWidth, s.borderTopLeftRadius]; }"""
PANEL_BADGE = "el => getComputedStyle(el.querySelector('p.state-badge')).backgroundColor"


@tag("browser")
class HistoryShellTests(LiveTestCase):
    """UI-05, UI-13, UI-14, UI-16, E15: the History city panel is a 14 px card with the 1 px edge
    in every role, its role shown by the state capsule; the database banner moves nothing, and
    axe finds nothing to report."""

    def history(self, rows, width=1366, height=768):
        cache.clear()
        self.stub_fetch(rows)
        return self.load(city="Austin", width=width, height=height)

    def band(self, page):
        return page.locator(PANEL).evaluate(PANEL_STYLE)

    def panel_box(self, page):
        return page.locator(PANEL).bounding_box()

    def test_the_panel_is_a_rounded_card_with_an_info_capsule_and_a_banner_moves_nothing(self):
        for width, height in SIZES:
            with self.subTest(size=f"{width}x{height}"):
                page = self.history([row()], width, height)
                self.assertEqual(self.band(page), [CARD_EDGE[0], "1px", "14px"])
                self.assertEqual(page.locator(PANEL).evaluate(PANEL_BADGE), INFO_BG)
                header = page.locator("header.site-header").bounding_box()
                self.assertAlmostEqual(header["height"], HEADER_HEIGHT, delta=0.5)
                shot(page, f"history-{width}x{height}")
                before = self.panel_box(page)
                self.ttl_zero()
                self.fetch.side_effect = UpstreamError("connection")
                self.poll(page)
                expect(self.banners(page)).to_have_count(1)
                self.assertEqual(self.banners(page).first.get_attribute("data-banner"), "database")
                self.assertEqual(self.panel_box(page), before)
                shot(page, f"history-banner-{width}x{height}")

    def test_the_capsule_follows_the_role_and_the_edge_does_not(self):
        for rows, expected, role in (
            ([ROW_LATE_91], CAUTION_BG, "caution"),
            ([ROW_FALLBACK_G4], NEUTRAL_BG, "neutral"),
        ):
            with self.subTest(role=role):
                page = self.history(rows)
                self.assertEqual(page.locator(PANEL).get_attribute("data-role"), role)
                self.assertEqual(page.locator(PANEL).evaluate(PANEL_BADGE), expected)
                self.assertEqual(self.band(page), [CARD_EDGE[0], "1px", "14px"])

    def scan(self, page, name):
        findings = axe_findings(page)
        self.assertGreater(findings["passes"], 0, "axe did not run")
        self.assertEqual(
            findings["violations"],
            [],
            f"axe violations in {name}: "
            + "; ".join(
                f"{v['id']} ({v['impact']}) {v['targets']}" for v in findings["violations"]
            ),
        )

    def test_axe_finds_nothing_on_history_with_a_city_and_with_the_banner(self):
        page = self.history([row()])
        self.scan(page, "History with a city")
        self.ttl_zero()
        self.fetch.side_effect = UpstreamError("connection")
        self.poll(page)
        expect(self.banners(page)).to_have_count(1)
        self.scan(page, "History with the database banner")


WRAP = ".table-wrap"
WRAP_STYLE = """el => { const s = getComputedStyle(el);
                       return {width: el.getBoundingClientRect().width, radius: s.borderTopLeftRadius,
                               overflow: s.overflowX, scroll: el.scrollWidth, client: el.clientWidth,
                               tableRight: el.querySelector('table').getBoundingClientRect().right,
                               wrapRight: el.getBoundingClientRect().right}; }"""
EMPTY_STYLE = """el => { const s = getComputedStyle(el);
                        return [s.borderTopWidth, s.borderTopLeftRadius, s.paddingTop, s.backgroundColor]; }"""
CONTROL_STYLE = """el => { const s = getComputedStyle(el);
                         return {background: s.backgroundColor, colour: s.color, height: s.height,
                                 width: el.getBoundingClientRect().width, radius: s.borderTopLeftRadius}; }"""
PAGE_SCROLL = "() => [document.documentElement.scrollWidth, document.documentElement.clientWidth]"
WIDTHS = (768, 1024, 1280, 1366, 1920)


def forecast_rows():
    """The four rows the Forecast page shows, as the day-ahead read returns them."""
    return [
        day_ahead_row("AUSTIN", f"2026-11-27T2{h}:00:00+00:00", lead_minutes=60 * (h + 1))
        for h in range(4)
    ]


class ForecastPageMixin:
    """Open the Forecast page for a city, or with no city, in a fresh browser context."""

    def forecast(self, rows, city="Austin", width=1366, height=768):
        cache.clear()
        self.stub_fetch(rows)
        page = self.new_page(width=width, height=height)
        suffix = f"?category={city}" if city else ""
        page.goto(f"{self.live_server_url}/forecast/{suffix}")
        return page

    def database_banner_on_reload(self, page):
        """Reload with the database failing: the cached rows stay under the database banner."""
        self.ttl_zero()
        self.fetch.side_effect = UpstreamError("connection")
        page.goto(page.url)
        expect(self.banners(page)).to_have_count(1)
        self.assertEqual(self.banners(page).first.get_attribute("data-banner"), "database")


@tag("browser")
class ForecastShellTests(ForecastPageMixin, LiveTestCase):
    """UI-06, UI-07, UI-08, UI-14, UI-15, E15: the Forecast table in its rounded container, and the
    boxed empty states, at both desk sizes."""

    def test_the_table_sits_in_a_rounded_container_at_most_960px_wide(self):
        for width, height in SIZES:
            with self.subTest(size=f"{width}x{height}"):
                page = self.forecast(forecast_rows(), width=width, height=height)
                expect(page.locator(".data-table tbody tr")).to_have_count(4)
                style = page.locator(WRAP).evaluate(WRAP_STYLE)
                LOG.info("%sx%s: container %.1f px wide", width, height, style["width"])
                self.assertLessEqual(style["width"], 960)
                self.assertEqual(style["radius"], "14px")
                self.assertEqual(style["overflow"], "hidden")
                self.assertLessEqual(style["scroll"], style["client"])
                shot(page, f"forecast-{width}x{height}")

    def test_the_empty_states_are_white_cards_with_14px_corners_and_24px_padding(self):
        for width, height in SIZES:
            with self.subTest(size=f"{width}x{height}"):
                page = self.forecast([], city="", width=width, height=height)
                box = page.locator("section.empty-state")
                self.assertEqual(box.evaluate(EMPTY_STYLE), ["1px", "14px", "24px", WHITE])
                self.assertEqual(box.locator("h2").text_content(), "Choose a city")
                shot(page, f"forecast-empty-{width}x{height}")
                page = self.load(city="Austin", width=width, height=height)
                page.goto(f"{self.live_server_url}/history/")
                box = page.locator("section.empty-state")
                self.assertEqual(box.evaluate(EMPTY_STYLE), ["1px", "14px", "24px", WHITE])
                shot(page, f"history-empty-{width}x{height}")

    def test_the_no_outlook_state_is_the_same_box(self):
        page = self.forecast([])
        box = page.locator("section.empty-state")
        self.assertEqual(box.evaluate(EMPTY_STYLE), ["1px", "14px", "24px", WHITE])
        self.assertEqual(
            box.text_content().strip(), "No day-ahead outlook is available for Austin right now."
        )

    def test_the_database_banner_keeps_the_four_rows_under_it(self):
        for width, height in SIZES:
            with self.subTest(size=f"{width}x{height}"):
                page = self.forecast(forecast_rows(), width=width, height=height)
                expect(page.locator(".data-table tbody tr")).to_have_count(4)
                self.database_banner_on_reload(page)
                expect(page.locator(".data-table tbody tr")).to_have_count(4)
                banner = self.banners(page).first.bounding_box()
                table = page.locator(WRAP).bounding_box()
                self.assertLessEqual(banner["y"] + banner["height"], table["y"])
                shot(page, f"forecast-banner-{width}x{height}")

    def test_only_the_caption_and_column_headers_are_below_16px(self):
        """Owner decision 1: on the Forecast page the caption is 14 px and the column headers
        13 px; the cells, the notes, the form and the heading are 16 px or more."""
        page = self.forecast(forecast_rows())
        expect(page.locator(".data-table tbody tr")).to_have_count(4)
        sizes = page.evaluate(
            """() => [...document.querySelectorAll('main *, header *')]
                 .filter(el => el.getClientRects().length > 0
                               && [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())
                               && !el.closest('.sr-only'))
                 .map(el => ({tag: el.tagName, size: parseFloat(getComputedStyle(el).fontSize),
                              text: el.textContent.trim().slice(0, 40)}))"""
        )
        small = {"CAPTION": 14, "TH": 13}
        seen = set()
        for item in sizes:
            with self.subTest(tag=item["tag"], text=item["text"]):
                if item["tag"] in small:
                    seen.add(item["tag"])
                    self.assertEqual(item["size"], small[item["tag"]])
                else:
                    self.assertGreaterEqual(item["size"], 16)
        self.assertEqual(seen, set(small))


@tag("browser")
class ForecastNoClipTests(ForecastPageMixin, LiveTestCase):
    """UI-08, T-04-05: with the widest content the formatter can produce, no Forecast cell is
    clipped at any viewport width from 768 to 1920."""

    def widest_rows(self):
        rows = forecast_rows()
        rows[1] = day_ahead_row(
            "AUSTIN",
            "2026-11-27T18:00:00+00:00",
            forecast_amps=999_999_999,
            low=999_999_999,
            high=999_999_999,
            lead_minutes=1439,
        )
        return rows

    def test_nothing_is_clipped_from_768_to_1920(self):
        page = self.forecast(self.widest_rows(), width=768)
        expect(page.locator(".data-table tbody tr")).to_have_count(4)
        # The page lists rows by time, so the 12:00 PM row comes first; find it by its label.
        widest = page.locator(".data-table tbody tr", has_text="12:00 PM CST").locator("td")
        self.assertEqual(widest.nth(0).text_content().strip(), "Nov 27, 12:00 PM CST")
        for index in (1, 2, 3):
            self.assertEqual(widest.nth(index).text_content().strip(), "999,999,999 A")
        for width in WIDTHS:
            with self.subTest(width=width):
                page.set_viewport_size({"width": width, "height": 768})
                page.wait_for_timeout(100)
                style = page.locator(WRAP).evaluate(WRAP_STYLE)
                LOG.info(
                    "%s px wide: container scrollWidth %s, clientWidth %s",
                    width,
                    style["scroll"],
                    style["client"],
                )
                self.assertLessEqual(style["scroll"], style["client"])
                self.assertLessEqual(style["tableRight"], style["wrapRight"] + 0.5)
                scroll, client = page.evaluate(PAGE_SCROLL)
                self.assertLessEqual(scroll, client)
                self.assertEqual(style["overflow"], "hidden")


@tag("browser")
class ShellControlTests(ForecastPageMixin, LiveTestCase):
    """UI-05, UI-16, E16: the 32 px popup select and the system-blue button with the blue focus ring,
    and axe on the Forecast and empty History variants."""

    def pages(self):
        yield "/history/", self.load(city="Austin")
        yield "/forecast/", self.forecast(forecast_rows())

    def test_the_button_is_system_blue_and_the_select_is_208px_wide(self):
        self.stub_fetch([row()])
        for path, page in self.pages():
            with self.subTest(path=path):
                button = page.locator("button.button-primary")
                style = button.evaluate(CONTROL_STYLE)
                self.assertEqual(style["background"], "rgb(0, 102, 204)")
                self.assertEqual(style["colour"], WHITE)
                self.assertEqual((style["height"], style["radius"]), ("32px", "7px"))
                button.hover()
                self.assertEqual(button.evaluate(CONTROL_STYLE)["background"], "rgb(0, 88, 176)")
                select = page.locator("select#city-select").evaluate(CONTROL_STYLE)
                self.assertEqual((select["height"], select["radius"]), ("32px", "7px"))
                self.assertGreaterEqual(select["width"], 208)

    def test_tab_reaches_the_select_then_the_button_with_the_blue_ring(self):
        self.stub_fetch([row()])
        for path, page in self.pages():
            with self.subTest(path=path):
                reached = []
                for press in range(1, 6):
                    page.keyboard.press("Tab")
                    reached.append(page.evaluate("document.activeElement.tagName"))
                    if press > 3:
                        self.assertEqual(page.evaluate(OUTLINE), RING, f"press {press}")
                        if path == "/history/":
                            name = "select" if press == 4 else "button"
                            shot(page, f"focus-{name}-1366x768")
                self.assertEqual(reached, ["A", "A", "A", "SELECT", "BUTTON"])

    def scan(self, page, name):
        findings = axe_findings(page)
        self.assertGreater(findings["passes"], 0, "axe did not run")
        self.assertEqual(
            findings["violations"],
            [],
            f"axe violations in {name}: "
            + "; ".join(
                f"{v['id']} ({v['impact']}) {v['targets']}" for v in findings["violations"]
            ),
        )

    def test_axe_finds_nothing_on_forecast_or_the_empty_history(self):
        page = self.forecast(forecast_rows())
        self.scan(page, "Forecast with rows")
        self.database_banner_on_reload(page)
        self.scan(page, "Forecast with the database banner")
        page = self.forecast([], city="")
        self.scan(page, "Forecast empty")
        page = self.load(city="Austin")
        page.goto(f"{self.live_server_url}/history/")
        self.scan(page, "History empty")
