"""D-10 browser tests: the script against a live Django server in headless Chromium.

Run with ``manage.py test dlrcore.tests.test_live_browser --tag browser``. The fake clock is
installed before every ``goto`` (RESEARCH Pitfall 7). ``fast_forward`` fires each due timer at
most once and jumps the clock, so these tests assert state after a jump, never poll counts per
jump beyond what a step allows.
"""

from datetime import datetime, timedelta, timezone

from django.test import tag

from .browser import PlaywrightTestCase
from .fixtures import row

START = datetime(2026, 11, 26, 20, 0, tzinfo=timezone.utc)
AUSTIN = "AUSTIN"


@tag("browser")
class LateFlipOfflineTests(PlaywrightTestCase):
    def test_card_turns_late_offline(self):
        """FRESH-02 / D-10 case 1: a card 85 minutes old turns late with the network cut."""
        # age 85 min gives late_in_s 299 or 300: the server has held the row a few
        # milliseconds and late_in_s is floored, so the exact boundary second is never asserted.
        self.stub_fetch([row(age_minutes=85)])
        page = self.new_page()
        page.clock.install(time=START)
        page.goto(self.live_server_url + "/?category=Austin")
        self.assertTrue(page.evaluate("typeof window.DLRLive === 'object'"))
        self.assertEqual(self.panel_text(page, AUSTIN, "label"), "Weather-based rating")

        page.context.set_offline(True)
        page.clock.fast_forward("04:50")
        self.assertEqual(self.panel_text(page, AUSTIN, "label"), "Weather-based rating")

        page.clock.fast_forward("00:25")
        self.assertEqual(self.panel_text(page, AUSTIN, "label"), "Data late")
        self.assertEqual(self.panel_text(page, AUSTIN, "headline"), "Use normal rating")
        self.assertEqual(self.panel_text(page, AUSTIN, "amps"), "1,825 A per wire")
        self.assertTrue(
            self.panel_text(page, AUSTIN, "age").startswith("Last updated 1 h 30 min ago")
        )
        announcer = page.locator("[data-announce-city='AUSTIN']").text_content()
        self.assertEqual(
            announcer,
            "Austin, data late, use normal rating, last updated 1 hour 30 minutes ago",
        )
        # The old weather-based figure is nowhere in the panel (STA-02).
        self.assertNotIn("2,150", page.locator("[data-city='AUSTIN']").text_content())


@tag("browser")
class WrongClockTests(PlaywrightTestCase):
    """FRESH-02 / D-10 case 2: the desktop clock moves; no card changes."""

    def _run(self, shift):
        self.stub_fetch([row(age_minutes=85)])
        pages = [self.new_page(), self.new_page()]
        for page in pages:
            page.clock.install(time=START)
            page.goto(self.live_server_url + "/?category=Austin")
            page.context.set_offline(True)
        # set_system_time moves the desktop clock but not performance.now().
        pages[1].clock.set_system_time(START + shift)

        for page in pages:
            page.clock.fast_forward("00:15")
        first = [self.panel_text(p, AUSTIN, "label") for p in pages]
        ages = [self.panel_text(p, AUSTIN, "age") for p in pages]
        self.assertEqual(first, ["Weather-based rating"] * 2)
        self.assertEqual(ages[0], ages[1])

        for page in pages:
            page.clock.fast_forward("05:00")
        self.assertEqual(
            [self.panel_text(p, AUSTIN, "label") for p in pages], ["Data late"] * 2
        )
        late_ages = [self.panel_text(p, AUSTIN, "age") for p in pages]
        self.assertEqual(late_ages[0], late_ages[1])
        self.assertTrue(late_ages[0].startswith("Last updated 1 h 30 min ago"))

    def test_two_hours_ahead(self):
        self._run(timedelta(hours=2))

    def test_two_hours_behind(self):
        self._run(timedelta(hours=-2))
