"""Phase 4 (UI polish): browser checks of the shared shell, from 04-UI-SPEC.md.

The toolbar header and the segmented navigation are measured in headless Chromium on all three
pages. Plans 04-02 and 04-03 add their own classes here. Run, from ``frontend/``, with::

    DLR_SCREENSHOT_DIR=../.planning/workstreams/software-dashboard/phases/04-ui-polish/04-screenshots \\
        .venv/bin/python manage.py test homepage.test_polish_browser --tag browser -v 2

Only the shared base class and ``shot`` are imported from the overview tests, never a class that
has tests of its own, because the runner would collect it again from this module.
"""

import logging

from django.test import tag

from dlrcore.tests.fixtures import rows_all_states
from homepage.test_overview_browser import OverviewLiveTestCase, shot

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
