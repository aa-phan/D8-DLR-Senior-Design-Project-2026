"""Shared base for the Playwright browser tests (both workstreams use it).

A live Django server runs in a thread of the test process, so ``mock.patch`` applied in the
test thread is visible to the page's requests. Chromium runs headless.

Without the async-unsafe flag set below, every live-server test errors with
``SynchronousOnlyOperation`` in the test case's per-test flush (RESEARCH Pattern 7), because
Playwright's sync API runs an event loop in the test thread. The dashboard uses no ORM, so the
flag only silences the check for the runner's own flush.
"""

import os

os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")

import unittest  # noqa: E402
from unittest import mock  # noqa: E402

from django.contrib.staticfiles.testing import StaticLiveServerTestCase  # noqa: E402
from django.core.cache import cache  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover - depends on the machine
    sync_playwright = None

NOT_INSTALLED = (
    "Chromium for Playwright is not installed; "
    "run .venv/bin/python -m playwright install chromium"
)


# The page that renders one city's ``_city_panel.html`` for tests. The overview replaces Home at
# the root (D-05), so tests must not reach a single city through the root path. The detail page
# replaced History for users (D-27), so the one-card page is now a test-only route, mounted by
# the test URLconf frontend/testing.py (enabled for every run by TEST_RUNNER).
ONE_CARD_URL = "/one-card/"


def one_card_path(city):
    """The one-card page for a city display name, built the way the old Home URLs were."""
    return f"{ONE_CARD_URL}?category={city}"


class PlaywrightTestCase(StaticLiveServerTestCase):
    """A live server plus one headless Chromium shared by the tests of a class."""

    @classmethod
    def setUpClass(cls):
        if sync_playwright is None:
            raise unittest.SkipTest(NOT_INSTALLED)
        cls._playwright = sync_playwright().start()
        try:
            cls._browser = cls._playwright.chromium.launch(headless=True)
        except Exception:
            cls._playwright.stop()
            raise unittest.SkipTest(NOT_INSTALLED) from None
        try:
            super().setUpClass()
        except BaseException:
            cls._browser.close()
            cls._playwright.stop()
            raise

    @classmethod
    def tearDownClass(cls):
        cls._browser.close()
        cls._playwright.stop()
        super().tearDownClass()

    def setUp(self):
        super().setUp()
        cache.clear()
        self._contexts = []
        self.addCleanup(self._close_contexts)

    def _close_contexts(self):
        for context in self._contexts:
            context.close()
        self._contexts = []

    def new_page(self, width=1366, height=768):
        """A page in a fresh context: service workers blocked, the given viewport."""
        context = self._browser.new_context(
            service_workers="block", viewport={"width": width, "height": height}
        )
        self._contexts.append(context)
        return context.new_page()

    def stub_fetch(self, rows=None, error=None):
        """Replace the database read for the rest of the test; returns the mock.

        Change ``.return_value`` or ``.side_effect`` on the result to change later answers.
        """
        patcher = mock.patch("dlrcore.supabase.fetch")
        stub = patcher.start()
        self.addCleanup(patcher.stop)
        self.fetch = stub
        if error is not None:
            stub.side_effect = error
        else:
            stub.return_value = rows if rows is not None else []
        return stub

    def panel_text(self, page, city_key, slot):
        """The text of one data-slot inside one city's panel."""
        selector = f"[data-city='{city_key}'] [data-slot='{slot}']"
        return (page.locator(selector).first.text_content() or "").strip()
