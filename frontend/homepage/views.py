import logging
import math

from urllib.parse import urlencode

from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache

from dlrcore.datalayer import get_day_ahead_upcoming, get_latest_ratings
from dlrcore.formatting import (
    MAGNITUDE_LIMIT,
    amps_display,
    central_datetime_display,
    central_time_display,
    lead_phrase,
    parse_timestamp,
)
from dlrcore.payload import banner_for, build_payload, build_unavailable_payload, summary_lines
from dlrcore.states import CITIES as CITY_PAIRS
from dlrcore.states import key_for_slug, slug_for_key

logger = logging.getLogger(__name__)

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
def city_redirect(request, slug):
    """``/city/<slug>/`` for the four slugs goes to that city's History page (D-01).

    A temporary redirect (302): dashboard-detail takes this route over later. An unknown slug
    goes to the overview, never to an error page (T-02-08). It reads nothing from the data layer
    and builds its target only from the city list, never from request text (T-02-06).
    """
    key = key_for_slug(slug)
    if key is None:
        return redirect("home")
    display_name = dict(CITY_PAIRS)[key]
    return redirect(reverse("history") + "?" + urlencode({"category": display_name}))


@never_cache
def history(request):
    return _city_page(request, "history.html", "history", "Rating history")


# The day-ahead page shows at most this many rows (UI-SPEC E6).
FORECAST_ROW_LIMIT = 4


def _outlook_rows(rows, elapsed_s):
    """Display rows for one city's day-ahead outlook.

    A row's lead time is aged by the seconds the server has held the answer; a row whose
    lead time is missing, unreadable, absurd (at or beyond MAGNITUDE_LIMIT) or used up is
    dropped, and the first four remain. A row that fails unexpectedly is dropped on its own,
    with one warning that names the exception type and no row value (SW-NF1).
    The database rounds ``lead_minutes`` up, so the aged remainder is rounded up to whole
    minutes too: a millisecond of holding time must not turn "6 h 30 min" into "6 h 29 min".
    """
    shown = []
    for row in rows:
        lead_minutes = row.get("lead_minutes")
        if isinstance(lead_minutes, bool) or not isinstance(lead_minutes, (int, float)):
            continue
        # The chained comparison also rejects NaN and both infinities, and is exact for a huge int.
        if not -MAGNITUDE_LIMIT < lead_minutes < MAGNITUDE_LIMIT:
            continue
        try:
            lead_s = lead_minutes * 60 - elapsed_s
            if lead_s <= 0:
                continue
            valid_time = parse_timestamp(row.get("valid_time"))
            display_row = {
                "time": central_datetime_display(valid_time) if valid_time else None,
                "predicted": amps_display(row.get("forecast_amps")),
                "low": amps_display(row.get("forecast_ci_lower_amps")),
                "high": amps_display(row.get("forecast_ci_upper_amps")),
                "from_now": lead_phrase(math.ceil(lead_s / 60) * 60),
            }
        except Exception as error:  # one row must never take the page down
            logger.warning(
                "homepage: unexpected %s formatting a forecast row", type(error).__name__
            )
            continue
        shown.append(display_row)
        if len(shown) == FORECAST_ROW_LIMIT:
            break
    return shown


@never_cache
def forecast(request):
    """The day-ahead outlook for one city from the shared, cached all-cities read.

    The page renders complete and does not refresh in place. A failed read is a normal
    state with its own copy, never an error page (defects V9, X3).
    """
    name = request.GET.get("category")
    context = {
        "nav": "forecast",
        "city_names": CITY_NAMES,
        "selected_name": "",
        "live": False,
    }
    key = _KEY_BY_NAME.get(name) if isinstance(name, str) else None
    if key is None:
        return render(request, "forecast.html", context)

    result = get_day_ahead_upcoming()
    loaded_at = (
        central_time_display(result.last_success_utc) if result.last_success_utc else None
    )
    if result.never_had_data:
        banner = {"kind": "never", "time": None}
    elif not result.db_ok:
        banner = {"kind": "database", "time": loaded_at}
    else:
        banner = None
    context.update(
        selected_name=name,
        rows=_outlook_rows(result.rows_by_city.get(key, ()), result.elapsed_s),
        loaded_at=loaded_at,
        load_failed=result.never_had_data,
        banner=banner,
    )
    return render(request, "forecast.html", context)
