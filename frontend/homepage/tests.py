from unittest import mock

from django.core.cache import cache
from django.test import TestCase

from dlrcore.tests.fixtures import ROW_WEATHER_BASED


class HomePageTest(TestCase):
    def test_uses_home_template(self):
        response = self.client.get("/")
        self.assertTemplateUsed(response, "home.html")


class HomeTracerTests(TestCase):
    """One city's panel is filled by Django from the shared payload inside the shared shell."""

    def setUp(self):
        cache.clear()

    def test_austin_panel_renders_inside_the_shared_shell(self):
        with mock.patch("dlrcore.supabase.fetch", return_value=[ROW_WEATHER_BASED]):
            response = self.client.get("/?category=Austin")

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "home.html")
        self.assertTemplateUsed(response, "dlrcore/base.html")
        body = response.content.decode()
        self.assertTrue(body.startswith("<!DOCTYPE html>"))
        self.assertIn('<html lang="en">', body)
        self.assertIn("<title>Line ratings</title>", body)
        self.assertIn('data-city="AUSTIN"', body)
        self.assertIn("Weather-based rating", body)
        self.assertIn("+18% above normal", body)
        self.assertIn("2,150 A per wire · normal 1,825 A", body)
        self.assertIn("Updated 12 min ago", body)
        self.assertNotIn("Dynamic Line Rating", body)

    def test_five_page_views_make_one_database_request(self):
        with mock.patch("dlrcore.supabase.fetch", return_value=[ROW_WEATHER_BASED]) as fetch:
            for _ in range(5):
                self.assertEqual(self.client.get("/?category=Austin").status_code, 200)
        self.assertEqual(fetch.call_count, 1)
