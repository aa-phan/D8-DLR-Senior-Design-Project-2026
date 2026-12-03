"""SW-NF6 / T-01-03, re-run against the detail app: the publishable key and the upstream host
reach no browser.

Under the test runner the key is the fake TEST-KEY-NOT-REAL and the host is supabase.invalid
(settings force both). Neither string may appear in the body or in any header or cookie of the
detail page in any state, of its data endpoint, or in the detail stylesheet. The detail app never
touches the key or the host itself; the shared data layer holds them server-side.
"""

from pathlib import Path

from django.conf import settings
from django.core.cache import cache
from django.test import SimpleTestCase, override_settings

from citydetail.tests.fixtures import ROW_POPULATED, _fake_newest
from citydetail.tests.test_endpoint import data_get
from citydetail.tests.test_view import _APPS
from citydetail.tests.test_wording import (
    NEW_SECTION_STATES,
    detail_get,
    detail_responses,
    new_section_states,
)
from dlrcore.tests.test_no_secret_in_output import HOST, KEY, leaks_in

APP_DIR = Path(__file__).resolve().parents[1]  # frontend/citydetail


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class DetailNoSecretTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def test_the_strings_searched_for_are_the_ones_the_app_really_holds(self):
        self.assertEqual(settings.SUPABASE_PUBLISHABLE_KEY, KEY)
        self.assertIn(HOST, settings.SUPABASE_URL)

    def test_the_search_finds_a_leak_when_there_is_one(self):
        class Fake:
            content = f"<p>{KEY}</p>".encode()
            headers = {"X-Test": f"https://{HOST}/rest"}
            cookies = {}

        self.assertEqual(len(leaks_in(Fake())), 2)

    def test_no_detail_page_in_any_state_carries_the_key_or_the_host(self):
        seen = 0
        for label, response in detail_responses(self.client):
            with self.subTest(page=label):
                self.assertEqual(response.status_code, 200)
                self.assertEqual(leaks_in(response), [])
            seen += 1
        self.assertGreater(seen, 20)

    def test_the_data_endpoint_carries_neither_the_key_nor_the_host(self):
        for slug in ("austin", "atlantis"):
            response = data_get(self.client, slug=slug)
            with self.subTest(slug=slug):
                self.assertEqual(response.status_code, 200)
                self.assertEqual(leaks_in(response), [])

    def test_no_history_or_outlook_state_leaks_on_the_page_or_in_the_endpoint(self):
        # Every new state, the page and the endpoint body (the fragments are inside the body).
        seen = 0
        for label, kwargs in new_section_states():
            with self.subTest(state=label):
                page = detail_get(self.client, **kwargs)
                self.assertEqual(page.status_code, 200)
                self.assertEqual(leaks_in(page), [])
                data = data_get(self.client, **kwargs)
                self.assertEqual(data.status_code, 200)
                self.assertEqual(leaks_in(data), [])
                # The fragments are in the body, so the search above covers them; say so by
                # checking that this body really carries them.
                if kwargs.get("slug", "austin") == "austin" and "card_error" not in kwargs:
                    fragments = data.json()["history"]["fragments"]
                    self.assertTrue(fragments["body"])
            seen += 1
        self.assertEqual(seen, len(NEW_SECTION_STATES))

    def test_a_key_or_host_inside_a_fragment_would_be_found(self):
        class Fake:
            content = f'{{"history": {{"fragments": {{"body": "<p>{KEY}</p>"}}}}}}'.encode()
            headers = {}
            cookies = {}

        self.assertEqual(len(leaks_in(Fake())), 1)

    def test_a_wrong_method_on_the_data_endpoint(self):
        response = data_get(self.client, method="post")
        self.assertEqual(response.status_code, 405)
        self.assertEqual(leaks_in(response), [])

    def test_the_page_after_a_failed_card_read_still_leaks_nothing(self):
        response = detail_get(
            self.client, card_error="connection", newest=_fake_newest(row=ROW_POPULATED)
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(leaks_in(response), [])


class DetailStaticFilesTests(SimpleTestCase):
    """Every static file the detail app ships, read from disk as served."""

    def test_the_detail_stylesheet_is_found(self):
        self.assertTrue((APP_DIR / "static" / "citydetail" / "detail.css").is_file())

    def test_no_detail_static_file_carries_the_key_or_the_host(self):
        files = sorted(path for path in (APP_DIR / "static").rglob("*") if path.is_file())
        self.assertTrue(files)
        for path in files:
            with self.subTest(static=path.name):
                content = path.read_bytes()
                self.assertNotIn(KEY.encode(), content)
                self.assertNotIn(HOST.encode(), content)

    def test_no_detail_source_file_names_the_key_or_imports_requests(self):
        # The app never reads the key or host and never builds its own HTTP client (D-01).
        for path in sorted(APP_DIR.glob("*.py")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(source=path.name):
                self.assertNotIn("SUPABASE_PUBLISHABLE_KEY", source)
                self.assertNotIn("SUPABASE_URL", source)
                self.assertNotIn("import requests", source)
