"""The detail page and endpoint when ``datalayer.get_city_newest`` is not shipped (plan 01-03).

Aaron's function is absent from every branch (Task 1 outcome "absent"), so the app is stub-backed
in tests only. The user-approved guard makes a missing function fall back to the existing D-03
"Details unavailable..." state instead of a 500. ``citydetail.views.datalayer`` is replaced by an
empty namespace so the test holds whether or not the real function has landed.
"""

from types import SimpleNamespace
from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase, override_settings

from citydetail.tests.test_view import _APPS, _card_rows

UNAVAILABLE = "Details unavailable right now. This page updates automatically when they're back."
# A value only a stubbed detail row could supply; it must never appear without the function.
STUB_ONLY_MARKERS = ("KAUS", "IEEE 738", "v3-powersystems-2026-11-02")


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class MissingNewestReaderTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def _get(self, path):
        with mock.patch("dlrcore.supabase.fetch", return_value=_card_rows()):
            with mock.patch("citydetail.views.datalayer", SimpleNamespace()):
                return self.client.get(path)

    def test_a_known_slug_page_returns_the_fallback_not_a_500(self):
        # The test client re-raises view exceptions, so a 200 also proves nothing was raised.
        response = self._get("/city/austin/")
        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        self.assertIn(UNAVAILABLE.replace("'", "&#x27;"), body)
        self.assertEqual(body.count("data-city="), 1)

    def test_the_fallback_page_carries_no_stub_data(self):
        body = self._get("/city/austin/").content.decode()
        for marker in STUB_ONLY_MARKERS:
            with self.subTest(marker=marker):
                self.assertNotIn(marker, body)

    def test_every_known_slug_falls_back(self):
        for slug in ("austin", "corpus-christi", "midland", "el-paso"):
            with self.subTest(slug=slug):
                cache.clear()
                response = self._get(f"/city/{slug}/")
                self.assertEqual(response.status_code, 200)
                self.assertIn(UNAVAILABLE.replace("'", "&#x27;"), response.content.decode())

    def test_the_data_endpoint_returns_the_unavailable_body_not_a_500(self):
        response = self._get("/city/austin/data/")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["schema"], 1)
        self.assertIs(body["available"], False)
        self.assertEqual(body["unavailable_text"], UNAVAILABLE)
        self.assertIsNone(body["valid_time"])
        for part in ("drivers", "forecast", "about", "technical"):
            self.assertIsNone(body[part])

    def test_an_unknown_slug_is_unchanged(self):
        response = self._get("/city/atlantis/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.decode().count("data-city="), 0)
