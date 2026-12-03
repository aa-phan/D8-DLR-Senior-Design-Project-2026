"""The retired History and Forecast URLs redirect to the detail page (plan 02-02, D-27).

``ProductionRedirectTests`` run under the real production URLconf ``frontend.urls``;
``TestVehicleTests`` run under the test runner's default URLconf, ``frontend.testing``, which
mounts the one-card page at ``/one-card/`` for the foundation's shared tests.
"""

from unittest import mock

from django.conf import settings
from django.core.cache import cache
from django.test import SimpleTestCase, override_settings
from django.urls import reverse

CITIES = (
    ("Austin", "austin"),
    ("Corpus Christi", "corpus-christi"),
    ("Midland", "midland"),
    ("El Paso", "el-paso"),
)


@override_settings(ROOT_URLCONF="frontend.urls")
class ProductionRedirectTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        patcher = mock.patch("dlrcore.supabase.fetch", return_value=[])
        self.fetch = patcher.start()
        self.addCleanup(patcher.stop)

    def _get(self, path, category=None):
        data = {} if category is None else {"category": category}
        return self.client.get(path, data)

    def test_history_redirects_every_display_name_to_its_own_city(self):
        for name, slug in CITIES:
            with self.subTest(name=name):
                response = self._get("/history/", name)
                self.assertEqual(response.status_code, 301)
                self.assertEqual(response["Location"], f"/city/{slug}/")

    def test_forecast_redirects_every_display_name_to_its_own_city(self):
        for name, slug in CITIES:
            with self.subTest(name=name):
                response = self._get("/forecast/", name)
                self.assertEqual(response.status_code, 301)
                self.assertEqual(response["Location"], f"/city/{slug}/")

    def test_forecast_el_paso_goes_to_the_el_paso_slug(self):
        response = self.client.get("/forecast/?category=El Paso")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "/city/el-paso/")

    def test_anything_else_goes_to_austin_and_never_echoes_the_request(self):
        junk = (
            None,
            "",
            "Atlantis",
            "austin",
            "AUSTIN",
            "El paso",
            " Austin",
            "Midland ",
            "<script>alert(1)</script>",
            "Austin<b>",
            "//evil.example/",
            "https://evil.example/",
            "..%2f..%2f",
        )
        for path in ("/history/", "/forecast/"):
            for value in junk:
                with self.subTest(path=path, value=value):
                    response = self._get(path, value)
                    self.assertEqual(response.status_code, 301)
                    location = response["Location"]
                    self.assertEqual(location, "/city/austin/")
                    for fragment in ("script", "evil", "Atlantis", "alert", "<", ">"):
                        self.assertNotIn(fragment, location)

    def test_a_repeated_category_is_judged_by_its_last_value_alone(self):
        response = self.client.get("/history/?category=Midland&category=Atlantis")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "/city/austin/")

    def test_the_redirects_are_not_cached(self):
        for path in ("/history/", "/forecast/"):
            with self.subTest(path=path):
                response = self._get(path, "Midland")
                self.assertIn("no-store", response["Cache-Control"])

    def test_the_redirects_make_no_database_read(self):
        for path in ("/history/", "/forecast/"):
            for value in (None, "Austin", "Atlantis"):
                self._get(path, value)
        self.assertEqual(self.fetch.call_count, 0)

    def test_the_route_names_still_reverse_so_the_nav_keeps_rendering(self):
        self.assertEqual(reverse("history"), "/history/")
        self.assertEqual(reverse("forecast"), "/forecast/")

    def test_the_one_card_page_is_not_served_in_production(self):
        response = self.client.get("/one-card/?category=Austin")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.fetch.call_count, 0)


class TestVehicleTests(SimpleTestCase):
    """No ROOT_URLCONF override: these see what every other test in the run sees."""

    def setUp(self):
        cache.clear()

    def test_the_test_runner_mounts_the_test_urlconf(self):
        self.assertEqual(settings.ROOT_URLCONF, "frontend.testing")

    def test_the_settings_module_names_the_runner(self):
        self.assertEqual(settings.TEST_RUNNER, "frontend.testing.OneCardTestRunner")

    def test_the_one_card_page_answers_200_with_the_old_template(self):
        with mock.patch("dlrcore.supabase.fetch", return_value=[]):
            response = self.client.get("/one-card/?category=Austin")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "history.html")

    def test_the_production_routes_are_still_served_by_the_test_urlconf(self):
        self.assertEqual(reverse("city", args=["austin"]), "/city/austin/")
        self.assertEqual(reverse("history"), "/history/")
        self.assertEqual(reverse("forecast"), "/forecast/")
        self.assertEqual(reverse("one_card"), "/one-card/")
