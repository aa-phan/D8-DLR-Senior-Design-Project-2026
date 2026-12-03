"""Permanent redirects from the retired History and Forecast pages to the detail page (D-27).

``/history/?category=<name>`` and ``/forecast/?category=<name>`` answer 301 with a Location of
``/city/<slug>/``. The city is the old ``category`` value only when it is exactly one of the four
display names; any other value, or none, goes to Austin (user decision 2026-12-03).

The target is built from a fixed name-to-key dictionary and ``slug_for_key``, so no request text
ever reaches the Location header, the context or a log line (T-02-04). The redirects make no
database read (T-02-07). Both carry the never_cache headers, so a later change of target is not
pinned in a browser's cache by the 301 (RESEARCH Pitfall 15, Assumption A10).
"""

from django.shortcuts import redirect
from django.views.decorators.cache import never_cache

from dlrcore.states import CITIES, key_for_slug, slug_for_key

# Display name -> city key. Only these four exact names are accepted from the query string.
_KEY_BY_NAME = {name: key for key, name in CITIES}
_DEFAULT_KEY = key_for_slug("austin")


def _redirect_to_city(request):
    """301 to the detail page of the city named by ``?category=``, Austin when it is not exact."""
    name = request.GET.get("category")
    key = _KEY_BY_NAME.get(name) if isinstance(name, str) else None
    return redirect("city", slug=slug_for_key(key or _DEFAULT_KEY), permanent=True)


@never_cache
def history_redirect(request):
    """The old History page URL: permanent redirect to the city's detail page."""
    return _redirect_to_city(request)


@never_cache
def forecast_redirect(request):
    """The old Forecast page URL: permanent redirect to the city's detail page."""
    return _redirect_to_city(request)
