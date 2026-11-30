"""Views for the per-city detail page and its small refresh endpoint.

The page reuses the ``dlrcore`` foundation wholesale and edits none of it (D-01). The single
read for the four detail sections goes only through ``dlrcore.datalayer.get_city_newest`` (D-01,
D-02), which is Aaron's function; it is stubbed in every test here until it lands, and plan 03
gates the real wiring behind a checkpoint.

Task 1 (tracer): the one proven path is url -> view -> template -> HTTP 200 for a known and an
unknown slug. The known-slug body is a card-less stub; the shared card and the four sections are
added in Task 3.
"""

from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from dlrcore.states import key_for_slug


@never_cache
def city_detail(request, slug):
    """``/city/<slug>/``: the detail page for one city, or the no-card page for an unknown slug.

    An unknown slug returns HTTP 200 with the page shell and no card (empty state), never a 404
    (D-11). The internal city key never appears in an address or on screen.
    """
    context = {"page_title": "Rating details", "nav": "", "city": None}
    key = key_for_slug(slug)
    if key is None:
        # Unknown slug: the page without a card, answered 200 (D-11).
        return render(request, "citydetail/detail.html", context)

    # Task 3 fills the shared card and the four sections for a known key. The tracer renders the
    # shell with the card-less context so the one end-to-end path is proven first.
    return render(request, "citydetail/detail.html", context)


@never_cache
@require_GET
def city_detail_data(request, slug):
    """``/city/<slug>/data/``: the detail refresh endpoint (schema 1).

    Stubbed here so the route resolves; plan 02 fills the body with finished display strings.
    """
    return JsonResponse({"schema": 1})
