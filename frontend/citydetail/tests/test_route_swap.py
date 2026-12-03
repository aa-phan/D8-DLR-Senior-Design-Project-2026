"""The project URLconf serves the detail app at ``/city/<slug>/`` (plan 01-03, Task 3).

Unlike the other detail tests, these use the real ``frontend.urls`` (no test URLconf and no
``INSTALLED_APPS`` override) so they prove the one-way route swap: the published URL name ``city``
now resolves to the detail page (200), not the old temporary redirect (302).
"""

from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase
from django.urls import resolve, reverse

from citydetail import views
from citydetail.tests.fixtures import ROW_POPULATED, _fake_newest
from citydetail.tests.test_view import _card_rows


class ProjectRouteSwapTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def test_the_city_name_still_reverses_to_the_slug_path(self):
        self.assertEqual(reverse("city", args=["austin"]), "/city/austin/")

    def test_the_city_path_resolves_to_the_detail_view(self):
        self.assertIs(resolve("/city/austin/").func, views.city_detail)

    def test_a_known_slug_serves_the_detail_page_not_a_redirect(self):
        with mock.patch("dlrcore.supabase.fetch", return_value=_card_rows()):
            with mock.patch(
                "dlrcore.datalayer.get_city_newest",
                create=True,
                return_value=_fake_newest(row=ROW_POPULATED),
            ):
                response = self.client.get(reverse("city", args=["austin"]))
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("Location", response.headers)
        self.assertEqual(response.content.decode().count("data-city="), 1)

    def test_an_unknown_slug_serves_200_with_no_card(self):
        response = self.client.get("/city/atlantis/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.decode().count("data-city="), 0)

    def test_the_data_endpoint_resolves_under_the_project_urlconf(self):
        self.assertIs(resolve("/city/austin/data/").func, views.city_detail_data)
