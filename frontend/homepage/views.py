from django.shortcuts import render, redirect
from django.http import HttpResponse
from django.views.decorators.cache import never_cache
from .supabase_utils import fetch_from_supabase
from django.utils.dateparse import parse_datetime
import requests
import time
from decimal import Decimal, ROUND_DOWN

from dlrcore.datalayer import get_latest_ratings
from dlrcore.payload import banner_for, build_payload
from dlrcore.states import CITIES as CITY_PAIRS

CITIES = ["Austin", "Corpus Christi", "Midland", "El Paso"]

DYNAMIC_LABEL = "using Dynamic Line Ratings"
STATIC_LABEL = "reverted to Static Line Ratings"

# Display name -> city key. Only these four exact names are accepted from the query string.
_KEY_BY_NAME = {name: key for key, name in CITY_PAIRS}
CITY_NAMES = [name for _, name in CITY_PAIRS]

def get_rating_row(city):
        try:
            rows = fetch_from_supabase(
                  "latest_rating",
                  {
                        "city": f"eq.{city}",
                        "select": "city,rating_amps,static_rating_amps,is_stale,is_provisional,age_minutes",
                        "limit": 1
                  },
            )
        except requests.RequestException:
            return None
        return rows[0] if rows else None

def get_upcoming_day(city):
    try:
          rows = fetch_from_supabase(
               "day_ahead_upcoming",
               {
                    "city": f"eq.{city}",
                    "select": "city,valid_time,forecast_amps,forecast_ci_lower_amps,forecast_ci_upper_amps,label,lead_minutes",
                    "limit": 4,
                    "order": "valid_time.asc"
               },
          )
    except requests.RequestException:
        return None
    return rows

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
    if not loading:
        context["payload"] = payload
        context["banner"] = banner_for(payload)
    return render(request, template, context)


@never_cache
def home_page(request):
    return _city_page(request, "home.html", "home", "Line ratings")

@never_cache
def history(request):
    return _city_page(request, "history.html", "history", "Rating history")

def forecast(request):
    city = request.GET.get('category')
    selected_city = city

    if city not in CITIES:
        return render(request, "forecast.html", {
            "rows": [],
            "selected_city": None
        })
    
    city = city.replace(" ", "_")
    city = city.upper()
    rows = get_upcoming_day(city)

    print(type(rows), rows)

    for r in rows:
        r["valid_time"] = parse_datetime(r["valid_time"])


    return render(request, "forecast.html", {
        "rows": rows,
        "selected_city": selected_city
    })