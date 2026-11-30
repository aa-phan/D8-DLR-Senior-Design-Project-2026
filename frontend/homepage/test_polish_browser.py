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
    row,
    rows_all_states,
)
from dlrcore.tests.test_live_browser import LiveTestCase
from homepage.test_overview_browser import (
    CAUTION_EDGE,
    INFO_EDGE,
    NEUTRAL_EDGE,
    OverviewLiveTestCase,
    shot,
    worst_case_rows,
)

LOG = logging.getLogger(__name__)

PAGES = ("/", "/history/", "/forecast/")
SIZES = ((1366, 768), (1920, 1080))
HEADER_HEIGHT = 57
SEGMENT_HEIGHT = 32
RING = ["3px", "solid", "rgb(0, 102, 204)", "2px"]
OUTLINE = """() => { const s = getComputedStyle(document.activeElement);
                    return [s.outlineWidth, s.outlineStyle, s.outlineColor, s.outlineOffset]; }"""
NAV_STYLE = """el => { const s = getComputedStyle(el);
                      return {background: s.backgroundColor, line: s.textDecorationLine,
                              colour: s.textDecorationColor, current: el.getAttribute('aria-current')}; }"""


@tag("browser")
class ToolbarTests(OverviewLiveTestCase):
    """UI-01, UI-04, UI-11, UI-16, OVR-03: one 57 px toolbar row on every page, with a segmented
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

    def test_the_header_is_one_row_and_57px_tall_on_every_page(self):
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

    def test_every_nav_link_is_a_32px_segment(self):
        """E11 populated: three segments, each 32 px tall, on every page."""
        for path in PAGES:
            with self.subTest(path=path):
                page = self.visit(path)
                links = page.locator("nav.site-nav a")
                self.assertEqual(links.count(), 3)
                for index in range(3):
                    box = links.nth(index).bounding_box()
                    self.assertAlmostEqual(box["height"], SEGMENT_HEIGHT, delta=0.5)

    def test_the_current_page_is_the_white_underlined_segment(self):
        """E11 populated: the current link has a white fill, a system-blue underline and
        aria-current=page; the other two have no fill and no aria-current."""
        for current, path in enumerate(PAGES):
            with self.subTest(path=path):
                page = self.visit(path)
                links = page.locator("nav.site-nav a")
                for index in range(3):
                    style = links.nth(index).evaluate(NAV_STYLE)
                    if index == current:
                        self.assertEqual(style["background"], "rgb(255, 255, 255)")
                        self.assertIn("underline", style["line"])
                        self.assertEqual(style["colour"], "rgb(0, 102, 204)")
                        self.assertEqual(style["current"], "page")
                    else:
                        self.assertEqual(style["background"], "rgba(0, 0, 0, 0)")
                        self.assertIsNone(style["current"])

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

    def test_the_card_has_12px_corners_and_24px_padding(self):
        page = self.open(rows_all_states(), width=1366, height=768)
        style = page.locator("a.city-link").first.evaluate(
            "el => { const s = getComputedStyle(el); return [s.borderTopLeftRadius, s.paddingTop]; }"
        )
        self.assertEqual(style, ["12px", "24px"])


TEXT_STYLE = """el => { const s = getComputedStyle(el);
                       return {size: s.fontSize, weight: s.fontWeight, height: el.getBoundingClientRect().height}; }"""
PADDING_TOP = """() => [getComputedStyle(document.querySelector('a.city-link')).paddingTop,
                      getComputedStyle(document.querySelector('main')).paddingTop]"""


@tag("browser")
class SummaryBannerTests(OverviewLiveTestCase):
    """OVR-02, UI-01, UI-04, UI-14, E13, E14: the 20 px count line, the 48 px banner that moves
    nothing, the 8 px badge corners and the large-monitor padding tier."""

    def show_database_banner(self, width, height=768):
        page = self.open(rows_all_states(), width=width, height=height)
        before = self.boxes(page)
        self.ttl_zero()
        self.fetch.side_effect = UpstreamError("connection")
        self.poll(page)
        expect(self.banners(page)).to_have_count(1)
        return page, before

    def test_the_count_line_is_20px_semibold_and_one_24px_line(self):
        page = self.open(rows_all_states(), width=1366, height=768)
        style = page.locator("[data-slot='summary-count']").evaluate(TEXT_STYLE)
        self.assertEqual((style["size"], style["weight"]), ("20px", "600"))
        self.assertAlmostEqual(style["height"], 24, delta=0.5)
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

    def test_the_badge_has_8px_corners(self):
        page = self.open(rows_all_states(), width=1366, height=768)
        radius = page.locator("p.state-badge").first.evaluate(
            "el => getComputedStyle(el).borderTopLeftRadius"
        )
        self.assertEqual(radius, "8px")

    def test_the_padding_steps_up_on_a_large_monitor(self):
        page = self.open(rows_all_states(), width=1920, height=1080)
        self.assertEqual(page.evaluate(PADDING_TOP), ["32px", "32px"])
        page, _ = self.show_database_banner(1920, 1080)
        shot(page, "overview-banner-1920x1080")
        page = self.open(rows_all_states(), width=1366, height=768)
        self.assertEqual(page.evaluate(PADDING_TOP), ["24px", "24px"])


PANEL = "section.city-panel"
PANEL_STYLE = """el => { const s = getComputedStyle(el);
                        return [s.borderTopColor, s.borderTopWidth, s.borderTopLeftRadius]; }"""


@tag("browser")
class HistoryShellTests(LiveTestCase):
    """UI-05, UI-13, UI-14, UI-16, E15: the History city panel is a 12 px card with a 4 px band in
    its role's edge colour, the database banner moves nothing, and axe finds nothing to report."""

    def history(self, rows, width=1366, height=768):
        cache.clear()
        self.stub_fetch(rows)
        return self.load(city="Austin", width=width, height=height)

    def band(self, page):
        return page.locator(PANEL).evaluate(PANEL_STYLE)

    def panel_box(self, page):
        return page.locator(PANEL).bounding_box()

    def test_the_panel_is_a_rounded_card_with_an_info_band_and_a_banner_moves_nothing(self):
        for width, height in SIZES:
            with self.subTest(size=f"{width}x{height}"):
                page = self.history([row()], width, height)
                self.assertEqual(self.band(page), [INFO_EDGE, "4px", "12px"])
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

    def test_the_band_follows_the_role_of_the_state(self):
        for rows, expected, role in (
            ([ROW_LATE_91], CAUTION_EDGE, "caution"),
            ([ROW_FALLBACK_G4], NEUTRAL_EDGE, "neutral"),
        ):
            with self.subTest(role=role):
                page = self.history(rows)
                self.assertEqual(page.locator(PANEL).get_attribute("data-role"), role)
                self.assertEqual(self.band(page)[0], expected)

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
