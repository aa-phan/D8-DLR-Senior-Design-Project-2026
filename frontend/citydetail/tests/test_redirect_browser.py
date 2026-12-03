"""Browser proof that an old History or Forecast bookmark lands on the city's detail page (D-27).

Run with ``manage.py test citydetail.tests.test_redirect_browser --tag browser``. Without Chromium
the base class skips the whole module with its install message (a skip is not a failure).

The live server uses the test runner's URLconf ``frontend.testing``, which holds every production
route (``/history/`` and ``/forecast/`` redirects, ``/city/<slug>/``) plus the test-only
``/one-card/``, so the redirects followed here are the production ones. The card read is stubbed
for all four cities and ``get_city_newest`` is patched the way ``test_detail_browser`` does it.
"""

from unittest import mock

from django.test import tag
from playwright.sync_api import expect

from citydetail.tests.fixtures import ROW_POPULATED, _fake_newest
from dlrcore.tests.browser import PlaywrightTestCase
from dlrcore.tests.fixtures import rows_all_four


@tag("browser")
class OldBookmarkBrowserTests(PlaywrightTestCase):
    """A real browser follows each old bookmark's 301 to the right detail page."""

    def setUp(self):
        super().setUp()
        self.stub_fetch(rows_all_four())
        patcher = mock.patch("dlrcore.datalayer.get_city_newest", create=True)
        newest = patcher.start()
        self.addCleanup(patcher.stop)
        newest.return_value = _fake_newest(row=ROW_POPULATED)

    def open(self, path, **viewport):
        page = self.new_page(**viewport)
        page.goto(f"{self.live_server_url}{path}")
        return page

    def assert_detail_of(self, page, slug, key):
        """The page ended on ``/city/<slug>/`` and shows that one city's card and the heading."""
        self.assertTrue(page.url.endswith(f"/city/{slug}/"), page.url)
        cards = page.locator("[data-city]")
        expect(cards).to_have_count(1)
        expect(cards.first).to_have_attribute("data-city", key)
        expect(page.locator("h1")).to_have_text("Rating details")

    def test_an_old_forecast_bookmark_for_midland_lands_on_the_midland_detail_page(self):
        page = self.open("/forecast/?category=Midland")
        self.assert_detail_of(page, "midland", "MIDLAND")

    def test_an_old_history_bookmark_for_el_paso_lands_on_the_el_paso_detail_page(self):
        page = self.open("/history/?category=El Paso")
        self.assert_detail_of(page, "el-paso", "EL_PASO")

    def test_an_unknown_city_name_lands_on_the_austin_detail_page(self):
        page = self.open("/history/?category=Atlantis")
        self.assert_detail_of(page, "austin", "AUSTIN")

    def test_the_nav_history_link_from_the_overview_lands_on_the_austin_detail_page(self):
        page = self.open("/")
        page.get_by_role("link", name="History", exact=True).click()
        page.wait_for_url("**/city/austin/")
        self.assert_detail_of(page, "austin", "AUSTIN")
