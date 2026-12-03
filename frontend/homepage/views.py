from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache

from dlrcore.datalayer import get_latest_ratings
from dlrcore.payload import banner_for, build_payload, build_unavailable_payload, summary_lines
from dlrcore.states import CITIES as CITY_PAIRS
from dlrcore.states import slug_for_key

# LBL-01 and D-10: the one place the label on every overview card is written (U+00B7 between the
# two parts). Open question Q1 is with the Data Science owner; if the answer is no, only this
# constant's use changes, to the expandable rating_basis text of ch. 5.5.
ESTIMATE_LABEL = "Model estimate · not a verified line limit"

# Display name -> city key. Only these four exact names are accepted from the query string.
_KEY_BY_NAME = {name: key for key, name in CITY_PAIRS}
CITY_NAMES = [name for _, name in CITY_PAIRS]


def _city_page(request, template, nav, page_title):
    """Render a one-city page from the shared payload (D-02). Never raises for bad input.

    The category value is checked against the four display names; anything else is the empty
    state and reads nothing from the data layer (T-01-14).
    """
    name = request.GET.get("category")
    context = {
        "page_title": page_title,
        "nav": nav,
        "city_names": CITY_NAMES,
        "selected_name": "",
        "city": None,
    }
    key = _KEY_BY_NAME.get(name) if isinstance(name, str) else None
    if key is None:
        return render(request, template, context)

    result = get_latest_ratings()
    payload = build_payload(result)
    # Nothing cached and the first answer itself timed out: render the Loading shell with no
    # payload, so the script fetches at once (UI-13). A fast failure goes to Data unavailable.
    loading = result.never_had_data and result.timed_out
    context.update(
        selected_name=name,
        city=next(entry for entry in payload["cities"] if entry["key"] == key),
        live=True,
        loading=loading,
        panel_cities=[key],
        generated_display=payload["generated_display"],
    )
    if loading:
        # Every city is data_unavailable here (a never-had-data read); the script shows it if
        # its first fetch fails (WR-04).
        context["unavailable_payload"] = payload
    else:
        context["payload"] = payload
        context["banner"] = banner_for(payload)
        # The fallback for a payload the script rejects and a fetch that then fails (WR-02).
        context["unavailable_payload"] = build_unavailable_payload()
    return render(request, template, context)


@never_cache
def overview(request):
    """The overview at ``/``: four city cards in the fixed order, each one link (D-01, D-05).

    The old one-city query URL (``/?category=<name>``) redirects to the city's detail URL when
    the category is exactly one of the four display names; anything else renders the overview.
    The redirect target comes from the slug map by dictionary lookup, never from request text
    (T-02-06). No request text enters the context (T-02-07).
    """
    name = request.GET.get("category")
    key = _KEY_BY_NAME.get(name) if isinstance(name, str) else None
    if key is not None:
        return redirect("city", slug=slug_for_key(key))

    result = get_latest_ratings()
    payload = build_payload(result)
    # Nothing cached and the first answer itself timed out: render the Loading shell with no
    # payload, so the script fetches at once (UI-13). A fast failure goes to Data unavailable.
    loading = result.never_had_data and result.timed_out
    context = {
        "page_title": "Line ratings",
        "nav": "home",
        "live": True,
        "loading": loading,
        "panel_cities": [city_key for city_key, _ in CITY_PAIRS],
        "generated_display": payload["generated_display"],
        "estimate_label": ESTIMATE_LABEL,
        "cards": [
            {
                "city": entry,
                "href": reverse("city", args=[slug_for_key(entry["key"])]),
            }
            for entry in payload["cities"]
        ],
    }
    if loading:
        context["unavailable_payload"] = payload
    else:
        context["payload"] = payload
        context["banner"] = banner_for(payload)
        context["unavailable_payload"] = build_unavailable_payload()
        # First render of the summary: counts and names only (D-12, D-13, OVR-02).
        context["summary_count"], context["summary_named"] = summary_lines(
            payload["summary"], [(entry["name"], entry["state"]) for entry in payload["cities"]]
        )
    return render(request, "overview.html", context)


@never_cache
def history(request):
    """The foundation's one-card page: the shared test vehicle for one city's panel.

    Production ``/history/`` no longer reaches this view: it redirects to the detail page
    (``citydetail.redirects``, D-27). The page is kept, deliberately, as a test vehicle and is
    mounted only by ``frontend/testing.py`` at ``/one-card/`` (a recorded deviation from D-27's
    "views removed", user decision 2026-12-03).
    """
    return _city_page(request, "history.html", "history", "Rating history")
