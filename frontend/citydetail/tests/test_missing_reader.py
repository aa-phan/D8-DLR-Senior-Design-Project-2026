"""The detail page and endpoint when ``datalayer.get_city_newest`` is not shipped (plan 01-03).

Aaron's function is absent from every branch (Task 1 outcome "absent"), so the app is stub-backed
in tests only. The user-approved guard makes a missing function fall back to the existing D-03
"Details unavailable..." state instead of a 500. ``citydetail.views.datalayer`` is replaced by an
empty namespace so the test holds whether or not the real function has landed.
"""

import html
import re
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


# --- Plan 02-06: the history and outlook sections with no reader at all. -----------------------

HISTORY_AND_OUTLOOK_MARKERS = ("data-history-row", "data-outlook-row", "<svg class=\"history-chart\"")


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class MissingHistoryAndOutlookReaderTests(SimpleTestCase):
    """With an empty datalayer namespace none of the four detail readers exists: both new sections
    say they are unavailable, the endpoint's blocks hold no data, and nothing raises."""

    def setUp(self):
        cache.clear()

    def _get(self, path):
        with mock.patch("dlrcore.supabase.fetch", return_value=_card_rows()):
            with mock.patch("citydetail.views.datalayer", SimpleNamespace()):
                return self.client.get(path)

    def test_the_page_sections_show_the_unavailable_sentence_and_no_data(self):
        from citydetail.outlook import UNAVAILABLE_TEXT

        response = self._get("/city/austin/")
        self.assertEqual(response.status_code, 200)
        page = response.content.decode()
        history = page[page.index('data-detail-section="history"') :]
        history = history[: history.index('class="detail-section outlook-section"')]
        outlook = page[page.index('data-detail-section="outlook"') :]
        outlook = outlook[: outlook.index("</section>")]
        self.assertIn(UNAVAILABLE.replace("'", "&#x27;"), history)
        self.assertIn(UNAVAILABLE_TEXT.replace("'", "&#x27;"), outlook)
        for marker in HISTORY_AND_OUTLOOK_MARKERS:
            with self.subTest(marker=marker):
                self.assertNotIn(marker, history + outlook)

    def test_the_endpoint_blocks_carry_no_data_and_the_unavailable_markup(self):
        from citydetail.outlook import UNAVAILABLE_TEXT

        response = self._get("/city/austin/data/")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        # The change value is the state alone: every data part after it is empty.
        for name, state in (("history", "unavailable"), ("outlook", "unavailable")):
            with self.subTest(block=name):
                parts = body[name]["change"].split("|")
                self.assertEqual(parts[0], state)
                self.assertEqual([p for p in parts[1:] if p], [])
                self.assertIsNone(body[name]["time_line"])
        self.assertIn(UNAVAILABLE, html.unescape(body["history"]["fragments"]["body"]))
        self.assertEqual(body["history"]["fragments"]["tables"], "")
        self.assertIs(body["history"]["switch_hidden"], True)
        self.assertIs(body["history"]["tables_hidden"], True)
        self.assertEqual(body["history"]["captions"], {"24h": None, "7d": None})
        self.assertIn(UNAVAILABLE_TEXT, html.unescape(body["outlook"]["fragments"]["body"]))
        self.assertIs(body["outlook"]["label_hidden"], True)
        self.assertIsNone(body["outlook"]["notice"])

    def test_the_page_and_the_endpoint_stamp_the_same_values(self):
        page = self._get("/city/austin/").content.decode()
        body = self._get("/city/austin/data/").json()
        for name in ("history", "outlook"):
            with self.subTest(block=name):
                stamped = re.search(rf'data-{name}-change="([^"]*)"', page).group(1)
                self.assertEqual(html.unescape(stamped), body[name]["change"])

    def test_every_known_slug_answers_both_blocks_without_raising(self):
        for slug in ("austin", "corpus-christi", "midland", "el-paso"):
            with self.subTest(slug=slug):
                cache.clear()
                body = self._get(f"/city/{slug}/data/").json()
                self.assertEqual(set(body["history"]), {
                    "change", "time_line", "captions", "switch_hidden", "tables_hidden", "fragments",
                })
                self.assertEqual(body["outlook"]["change"].split("|")[0], "unavailable")
