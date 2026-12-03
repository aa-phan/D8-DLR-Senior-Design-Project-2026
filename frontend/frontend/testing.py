"""The test-only URLconf and test runner that keep the one-card page as a test vehicle.

The one-card page (``homepage.views.history`` rendering ``history.html``) is the foundation's
test vehicle: roughly 120 shared test references drive one city's card through it. The detail
page replaced History for users (D-27), and production ``/history/`` now redirects there. By the
owner's decision of 2026-12-03 (a recorded deviation from D-27, which said the old views would
be removed) the page is kept, but it is mounted only here, at ``/one-card/``, followed by every
route of ``frontend.urls``.

``OneCardTestRunner`` (settings ``TEST_RUNNER``) points ``ROOT_URLCONF`` at this module for the
whole test run. Production keeps ``ROOT_URLCONF = "frontend.urls"``, so ``/one-card/`` is a 404
there (T-02-05). The module name does not start with ``test`` so test discovery does not import
it as a test module.
"""

from django.test import override_settings
from django.test.runner import DiscoverRunner
from django.urls import path

from frontend.urls import urlpatterns as production_urlpatterns
from homepage import views

urlpatterns = [
    path("one-card/", views.history, name="one_card"),
    *production_urlpatterns,
]


class OneCardTestRunner(DiscoverRunner):
    """Runs the suite with ``ROOT_URLCONF = "frontend.testing"`` so ``/one-card/`` resolves."""

    def setup_test_environment(self, **kwargs):
        super().setup_test_environment(**kwargs)
        self._one_card_urlconf = override_settings(ROOT_URLCONF="frontend.testing")
        self._one_card_urlconf.enable()

    def teardown_test_environment(self, **kwargs):
        self._one_card_urlconf.disable()
        super().teardown_test_environment(**kwargs)
