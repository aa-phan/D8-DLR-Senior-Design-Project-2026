"""Test-only URLconf so the detail app's routes resolve before the shared urls.py edit lands.

Plan 03 adds ``path("city/", include("citydetail.urls"))`` to ``frontend/frontend/urls.py`` and
``citydetail`` to ``INSTALLED_APPS``. Until then the view tests mount the app's own urls.py at
``city/`` here and use ``@override_settings(ROOT_URLCONF="citydetail.tests.urls")`` plus
``INSTALLED_APPS`` including ``citydetail`` (so APP_DIRS finds the templates).

The shared shell (``dlrcore/base.html``) reverses ``home``, ``history``, ``forecast`` and
``ratings_json`` in its nav. Those routes live in the real ``frontend/frontend/urls.py`` and are
included here (with the project's own ``city`` route excluded, so this file's ``city``/``city``
from the detail app is the one that resolves) via plain stub names, so the shell renders without
pulling the project's ``city_redirect`` into the test.
"""

from django.http import HttpResponse
from django.urls import include, path

from dlrcore.views import ratings_json


def _stub(request, *args, **kwargs):  # pragma: no cover - only reversed, never fetched in these tests
    return HttpResponse("")


urlpatterns = [
    path("", _stub, name="home"),
    path("history/", _stub, name="history"),
    path("forecast/", _stub, name="forecast"),
    path("api/ratings/", ratings_json, name="ratings_json"),
    path("city/", include("citydetail.urls")),
]
