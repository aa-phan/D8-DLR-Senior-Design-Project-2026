"""UI-18 (DASHBOARD-REQUIREMENTS.md ch. 6.8): a page shows its values or an explicit state
within 5 seconds, proved against a slow local database.

Every test here talks to a real HTTP server on 127.0.0.1 (``slow_db.SlowDatabase``). The
page tests change only SUPABASE_URL, so they run on the production timeouts.
"""

import time

from django.conf import settings
from django.core.cache import cache
from django.test import TestCase

from homepage.tests import panel_of, parse, slot

from .slow_db import use_slow_database


class UI18PageTimeTests(TestCase):
    """UI-18: with production settings, a page answers in under 5 s whatever the database does."""

    def setUp(self):
        cache.clear()

    def get_timed(self, url):
        started = time.monotonic()
        response = self.client.get(url)
        return response, time.monotonic() - started

    def test_ui_18_home_page_answers_within_5_s_while_the_database_trickles_its_body(self):
        server = use_slow_database(self, "trickle_body")

        response, elapsed = self.get_timed("/?category=Austin")

        self.assertEqual(response.status_code, 200)
        self.assertLess(elapsed, 5.0)
        self.assertLess(elapsed, settings.SUPABASE_DEADLINE_S + 1.0)
        panel = panel_of(parse(response.content.decode()))
        self.assertEqual(panel.get("data-state"), "loading")
        self.assertEqual(slot(panel, "label").text(), "Loading")
        self.assertEqual(server.requests_seen, 1)
