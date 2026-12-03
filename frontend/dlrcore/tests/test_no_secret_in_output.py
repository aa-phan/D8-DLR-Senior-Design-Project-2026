"""SW-NF6, threat T-01-16: the publishable key and the upstream host reach no browser.

Under the test runner the key is the fake TEST-KEY-NOT-REAL and the host is
supabase.invalid (settings force both). Neither string may appear in the body or in any
header name or value of a page, the JSON endpoint, a 404 or 405 response, or in any static
file the application serves.
"""

from pathlib import Path
from unittest import mock
from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.staticfiles import finders
from django.core.cache import cache
from django.test import SimpleTestCase, TestCase

from dlrcore.supabase import UpstreamError
from dlrcore.tests.fixtures import ROW_WEATHER_BASED, rows_all_four
from dlrcore.tests.test_wording import every_page_response

KEY = "TEST-KEY-NOT-REAL"
HOST = "supabase.invalid"


def leaks_in(response):
    """Where, if anywhere, the key or the host shows in a response."""
    found = []
    body = response.content.decode("utf-8", "replace")
    pieces = {"body": body}
    for name, value in response.headers.items():
        pieces[f"header {name}"] = f"{name}: {value}"
    for cookie in response.cookies.values():
        pieces[f"cookie {cookie.key}"] = cookie.output()
    for where, text in pieces.items():
        for secret in (KEY, HOST):
            if secret in text:
                found.append(f"{secret} in {where}")
    return found


class TestRunnerValuesTests(SimpleTestCase):
    def test_the_strings_searched_for_are_the_ones_the_app_really_holds(self):
        self.assertEqual(settings.SUPABASE_PUBLISHABLE_KEY, KEY)
        self.assertEqual(urlsplit(settings.SUPABASE_URL).hostname, HOST)

    def test_the_search_finds_a_leak_when_there_is_one(self):
        class Fake:
            content = f"<p>{KEY}</p>".encode()
            headers = {"X-Test": f"https://{HOST}/rest"}
            cookies = {}

        self.assertEqual(len(leaks_in(Fake())), 2)


class NoSecretInResponsesTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_no_page_in_any_state_carries_the_key_or_the_host(self):
        seen = 0
        for label, response in every_page_response(self.client):
            with self.subTest(page=label):
                self.assertEqual(leaks_in(response), [])
            seen += 1
        self.assertGreater(seen, 30)

    def test_the_redirects_carry_neither_the_key_nor_the_host(self):
        # /city/<slug>/ is the detail page now (not a redirect); every_page_response covers it.
        for url in ("/?category=Austin",):
            cache.clear()
            with mock.patch("dlrcore.supabase.fetch", return_value=rows_all_four()):
                response = self.client.get(url)
            with self.subTest(url=url):
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response.headers["Location"])
                self.assertEqual(leaks_in(response), [])

    def test_the_json_endpoint_healthy_and_failing(self):
        with mock.patch("dlrcore.supabase.fetch", return_value=rows_all_four()):
            healthy = self.client.get("/api/ratings/")
        cache.clear()
        with mock.patch("dlrcore.supabase.fetch", side_effect=UpstreamError("connection")):
            failing = self.client.get("/api/ratings/")
        for label, response in (("healthy", healthy), ("failing", failing)):
            with self.subTest(endpoint=label):
                self.assertEqual(response.status_code, 200)
                self.assertEqual(leaks_in(response), [])

    def test_a_wrong_method_on_the_json_endpoint(self):
        with mock.patch("dlrcore.supabase.fetch", return_value=[ROW_WEATHER_BASED]):
            response = self.client.post("/api/ratings/")
        self.assertEqual(response.status_code, 405)
        self.assertEqual(leaks_in(response), [])

    def test_a_missing_path(self):
        with mock.patch("dlrcore.supabase.fetch", side_effect=UpstreamError("connection")):
            response = self.client.get("/no-such-page/")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(leaks_in(response), [])


class NoSecretInStaticFilesTests(SimpleTestCase):
    """Every static file of the dlrcore and homepage apps, read from disk as served."""

    def _app_static_files(self):
        base = Path(settings.BASE_DIR).resolve()
        found = {}
        for finder in finders.get_finders():
            for path, storage in finder.list([]):
                root = Path(storage.location).resolve()
                if root == base or base in root.parents:
                    found[path] = Path(storage.path(path))
        return found

    def test_no_served_static_file_carries_the_key_or_the_host(self):
        files = self._app_static_files()
        self.assertIn("css/style.css", files)
        for name, path in sorted(files.items()):
            with self.subTest(static=name):
                content = path.read_bytes()
                self.assertNotIn(KEY.encode(), content)
                self.assertNotIn(HOST.encode(), content)
