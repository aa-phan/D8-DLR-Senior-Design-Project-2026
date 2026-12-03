"""UI-18 (DASHBOARD-REQUIREMENTS.md ch. 6.8): a page shows its values or an explicit state
within 5 seconds, proved against a slow local database.

Every test here talks to a real HTTP server on 127.0.0.1 (``slow_db.SlowDatabase``). The
page tests change only SUPABASE_URL, so they run on the production timeouts.
"""

import json
import threading
import time

from django.conf import settings
from django.core.cache import cache
from django.db import connections
from django.test import Client, SimpleTestCase, TestCase, override_settings

from homepage.tests import banners_in_slot, panel_of, parse, slot

from .browser import one_card_path
from .fixtures import CITY_KEYS, rows_all_four
from .slow_db import use_slow_database

NEVER_SENTENCE = "Can't reach the rating database. No ratings have been received yet."


class _TimedPageCase(TestCase):
    def setUp(self):
        cache.clear()

    def get_timed(self, url):
        started = time.monotonic()
        response = self.client.get(url)
        return response, time.monotonic() - started

    def assert_loading(self, response):
        panel = panel_of(parse(response.content.decode()))
        self.assertEqual(panel.get("data-state"), "loading")
        self.assertEqual(slot(panel, "label").text(), "Loading")

    def overview_cards(self, response):
        return parse(response.content.decode()).find_all("section", class_="city-card")

    def assert_overview_loading(self, response):
        """The overview shows four cards, each in the Loading state with the label Loading."""
        cards = self.overview_cards(response)
        self.assertEqual([card.get("data-city") for card in cards], list(CITY_KEYS))
        for card in cards:
            self.assertEqual(card.get("data-state"), "loading", card.get("data-city"))
            self.assertEqual(slot(card, "label").text(), "Loading", card.get("data-city"))


class UI18PageTimeTests(_TimedPageCase):
    """UI-18: with production settings, a page answers in under 5 s whatever the database does."""

    def test_ui_18_one_card_page_answers_within_5_s_while_the_database_trickles_its_body(self):
        server = use_slow_database(self, "trickle_body")

        response, elapsed = self.get_timed(one_card_path("Austin"))

        self.assertEqual(response.status_code, 200)
        self.assertLess(elapsed, 5.0)
        self.assertLess(elapsed, settings.SUPABASE_DEADLINE_S + 1.0)
        self.assert_loading(response)
        self.assertEqual(server.requests_seen, 1)

    def test_ui_18_one_card_page_answers_within_5_s_when_the_database_says_nothing_for_7_s(self):
        use_slow_database(self, "silent", hold_s=7.0)

        response, elapsed = self.get_timed(one_card_path("Austin"))

        self.assertEqual(response.status_code, 200)
        self.assertLess(elapsed, 5.0)
        self.assert_loading(response)

    def test_ui_18_overview_answers_within_5_s_while_the_database_trickles_its_body(self):
        server = use_slow_database(self, "trickle_body")

        response, elapsed = self.get_timed("/")

        self.assertEqual(response.status_code, 200)
        self.assertLess(elapsed, 5.0)
        self.assertLess(elapsed, settings.SUPABASE_DEADLINE_S + 1.0)
        self.assert_overview_loading(response)
        self.assertEqual(server.requests_seen, 1)

    def test_ui_18_overview_answers_within_5_s_when_the_database_says_nothing_for_7_s(self):
        use_slow_database(self, "silent", hold_s=7.0)

        response, elapsed = self.get_timed("/")

        self.assertEqual(response.status_code, 200)
        self.assertLess(elapsed, 5.0)
        self.assertLess(elapsed, settings.SUPABASE_DEADLINE_S + 1.0)
        self.assert_overview_loading(response)

    def test_ui_18_one_card_page_answers_within_5_s_while_the_database_trickles_its_headers(self):
        use_slow_database(self, "trickle_headers")

        response, elapsed = self.get_timed(one_card_path("Austin"))

        self.assertEqual(response.status_code, 200)
        self.assertLess(elapsed, 5.0)
        self.assert_loading(response)

    def test_ui_18_ratings_endpoint_answers_within_5_s_while_the_database_trickles(self):
        use_slow_database(self, "trickle_body")

        response, elapsed = self.get_timed("/api/ratings/")

        self.assertEqual(response.status_code, 200)
        self.assertLess(elapsed, 5.0)
        payload = response.json()
        self.assertTrue(payload["database"]["never_had_data"])
        self.assertEqual([c["key"] for c in payload["cities"]], list(CITY_KEYS))
        self.assertEqual({c["state"] for c in payload["cities"]}, {"data_unavailable"})

    def test_ui_18_forecast_page_answers_within_5_s_while_the_database_trickles(self):
        use_slow_database(self, "trickle_body")

        response, elapsed = self.get_timed("/forecast/?category=Austin")

        self.assertEqual(response.status_code, 200)
        self.assertLess(elapsed, 5.0)
        (banner,) = banners_in_slot(parse(response.content.decode()))
        self.assertEqual(banner.get("data-banner"), "never")
        self.assertEqual(banner.text(), NEVER_SENTENCE)


class UI18PageDeadlineTests(_TimedPageCase):
    """UI-18: with only the deadline shortened to 1 s, a page adds no wait of its own.

    Each page must answer in under 2 s, so what the pages wait on is the one deadline.
    """

    def setUp(self):
        super().setUp()
        override = override_settings(SUPABASE_DEADLINE_S=1.0)
        override.enable()
        self.addCleanup(override.disable)

    def test_ui_18_history_page_is_bounded_by_the_deadline(self):
        use_slow_database(self, "trickle_body")

        response, elapsed = self.get_timed("/history/?category=Austin")

        self.assertEqual(response.status_code, 200)
        self.assertLess(elapsed, 2.0)
        self.assert_loading(response)

    def test_ui_18_cached_values_show_under_the_database_banner_while_the_database_trickles(self):
        server = use_slow_database(self, "ok", body=json.dumps(rows_all_four()).encode())
        first, _ = self.get_timed(one_card_path("Austin"))
        self.assertEqual(first.status_code, 200)
        self.assertEqual(banners_in_slot(parse(first.content.decode())), [])
        server.mode = "trickle_body"

        with self.settings(DLR_CACHE_TTL_S=0):
            response, elapsed = self.get_timed(one_card_path("Austin"))

        self.assertEqual(response.status_code, 200)
        self.assertLess(elapsed, 2.0)
        body = response.content.decode()
        self.assertIn("Weather-based rating", body)
        (banner,) = banners_in_slot(parse(body))
        self.assertEqual(banner.get("data-banner"), "database")

    def test_ui_18_overview_shows_cached_cards_under_the_database_banner_while_the_database_trickles(
        self,
    ):
        server = use_slow_database(self, "ok", body=json.dumps(rows_all_four()).encode())
        first, _ = self.get_timed("/")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(banners_in_slot(parse(first.content.decode())), [])
        fresh_states = [card.get("data-state") for card in self.overview_cards(first)]
        self.assertNotIn("loading", fresh_states)
        server.mode = "trickle_body"

        with self.settings(DLR_CACHE_TTL_S=0):
            response, elapsed = self.get_timed("/")

        self.assertEqual(response.status_code, 200)
        self.assertLess(elapsed, 2.0)
        root = parse(response.content.decode())
        cards = root.find_all("section", class_="city-card")
        self.assertEqual([card.get("data-city") for card in cards], list(CITY_KEYS))
        self.assertEqual([card.get("data-state") for card in cards], fresh_states)
        (banner,) = banners_in_slot(root)
        self.assertEqual(banner.get("data-banner"), "database")

    def test_ui_18_redirects_answer_without_a_database_read(self):
        server = use_slow_database(self, "trickle_body")

        # The one redirect left is the old overview query URL. /city/<slug>/ is the detail page
        # now; an unknown slug is its empty page and, like the redirect, reads nothing.
        for url, status in (("/?category=Austin", 302), ("/city/atlantis/", 200)):
            with self.subTest(url=url):
                response, elapsed = self.get_timed(url)

                self.assertEqual(response.status_code, status)
                self.assertLess(elapsed, 1.0)
        self.assertEqual(server.requests_seen, 0)

    def test_ui_18_two_viewers_during_one_slow_read_both_answer_in_time(self):
        server = use_slow_database(self, "trickle_body")
        results = []

        def view(url):
            try:
                started = time.monotonic()
                response = Client().get(url)
                results.append((response.status_code, time.monotonic() - started))
            finally:
                connections.close_all()

        threads = [
            threading.Thread(target=view, args=(url,))
            for url in (one_card_path("Austin"), one_card_path("Midland"))
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(10)

        self.assertEqual(len(results), 2)
        for status, elapsed in results:
            self.assertEqual(status, 200)
            self.assertLess(elapsed, 2.0)
        self.assertEqual(server.requests_seen, 1)

    def test_ui_18_a_read_inside_the_back_off_answers_at_once(self):
        server = use_slow_database(self, "trickle_body")
        first, _ = self.get_timed(one_card_path("Austin"))
        self.assert_loading(first)

        response, elapsed = self.get_timed(one_card_path("Austin"))

        self.assertEqual(response.status_code, 200)
        self.assertLess(elapsed, 1.0)
        root = parse(response.content.decode())
        self.assertEqual(slot(panel_of(root), "label").text(), "Data unavailable")
        (banner,) = banners_in_slot(root)
        self.assertEqual(banner.get("data-banner"), "never")
        self.assertEqual(server.requests_seen, 1)


class UI18ConfigurationTests(SimpleTestCase):
    """UI-18: the production numbers leave a margin inside 5 s and nest each wait in the deadline."""

    def test_ui_18_deadline_leaves_a_margin_inside_5_s(self):
        self.assertLessEqual(settings.SUPABASE_DEADLINE_S, 4.0)

    def test_ui_18_each_wait_fits_inside_the_deadline(self):
        self.assertLessEqual(max(settings.SUPABASE_TIMEOUT), settings.SUPABASE_DEADLINE_S)
