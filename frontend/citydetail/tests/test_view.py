"""Server-render tests for the detail page at ``/city/<slug>/`` (plan 01-01).

The app is not yet in the project's ``INSTALLED_APPS`` or ``frontend/frontend/urls.py`` (plan 03
wires both). These tests mount the app's own ``urls.py`` through a test URLconf and add
``citydetail`` to ``INSTALLED_APPS`` so ``APP_DIRS`` finds the templates. The single detail read
``dlrcore.datalayer.get_city_newest`` is Aaron's function (D-01); the tracer does not call it yet.
"""

from django.test import SimpleTestCase, override_settings

# citydetail must be installed for APP_DIRS template discovery; it reaches INSTALLED_APPS for real
# in plan 03. The project's apps are listed so the override is additive, not a replacement.
_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "dlrcore",
    "homepage",
    "citydetail",
]


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class DetailTracerTests(SimpleTestCase):
    """The one proven path: url -> view -> template -> 200 for a known and an unknown slug."""

    def test_known_slug_returns_200(self):
        response = self.client.get("/city/austin/")
        self.assertEqual(response.status_code, 200)

    def test_all_four_known_slugs_return_200(self):
        for slug in ("austin", "corpus-christi", "midland", "el-paso"):
            with self.subTest(slug=slug):
                self.assertEqual(self.client.get(f"/city/{slug}/").status_code, 200)

    def test_unknown_slug_returns_200_with_the_empty_state_and_no_card(self):
        response = self.client.get("/city/atlantis/")
        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        self.assertIn("Choose a city", body)
        self.assertNotIn("data-city", body)

    def test_the_detail_page_extends_the_shared_shell(self):
        response = self.client.get("/city/atlantis/")
        self.assertTemplateUsed(response, "citydetail/detail.html")
        self.assertTemplateUsed(response, "dlrcore/base.html")
        body = response.content.decode()
        self.assertTrue(body.startswith("<!DOCTYPE html>"))
        self.assertIn("<title>City details - Line ratings</title>", body)
        self.assertEqual(response.content.decode().count("<h1>Rating details</h1>"), 1)

    def test_the_data_endpoint_route_resolves(self):
        response = self.client.get("/city/austin/data/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"schema": 1})
