"""Views for the per-city detail page and its small refresh endpoint.

The page reuses the ``dlrcore`` foundation wholesale and edits none of it (D-01). The top-of-page
card comes from the shared payload entry (reused, never recomputed). The four detail sections
below are read once through ``dlrcore.datalayer.get_city_newest`` (D-01, D-02) -- Aaron's function,
stubbed in every test here until it lands; plan 03 gates the real wiring behind a checkpoint.

Every display string the page shows is composed server-side here; the browser script (plan 02)
only writes text and attributes.
"""

from datetime import timedelta

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from dlrcore import datalayer
from dlrcore.datalayer import get_latest_ratings
from dlrcore.formatting import (
    amps_display,
    central_datetime_display,
    central_time_display,
    parse_timestamp,
    whole_percent,
)
from dlrcore.payload import banner_for, build_payload, build_unavailable_payload
from dlrcore.states import key_for_slug

from .formatting import (
    fahrenheit_display,
    mph_display,
    utc_datetime_display,
    watts_display,
)

# --- Fixed DET-01 copy (the physics explanations never change and never claim this hour's
# effect on the rating). ---
_DRIVER_EXPLANATIONS = {
    "air_temp": "Hotter air lowers the rating.",
    "wind": "Wind across the wires cools them and raises the rating.",
    "solar": "Strong sun heats the wires and lowers the rating.",
}
_SOLAR_NOTE = "0 at night, highest around midday"

# DET-02 fixed lines.
_FORECAST_COLD_START = (
    "Next-hour forecast not available yet: the system is still collecting history."
)
_FORECAST_UNAVAILABLE = "Next-hour forecast not available this hour."
_FORECAST_SAFETY_NOTE = (
    "If the next hour's rating fails a safety check, the normal rating applies instead."
)

# Note slot copy (one note at a time; late first).
_NOTE_LATE = (
    "This rating is late. The details below are from the last update and may be out of date."
)
_NOTE_REFRESH_FAILED = (
    "Can't refresh these details right now. Showing the last update. "
    "This page updates automatically when they're back."
)
# When the details read never succeeded, or the card is Data unavailable / no row at all.
_SECTION_UNAVAILABLE = (
    "Details unavailable right now. This page updates automatically when they're back."
)

# The 19 Technical-details fields, grouped (DET-06, D-07). Each entry: (label, column, kind).
# kind: "text" (as stored), "datetime" (Central + UTC), "mw", "kv", "degrees", "min".
_TECHNICAL_GROUPS = (
    (
        "Weather source",
        None,
        (
            ("Weather station", "station_id", "text"),
            ("Weather reading time", "observation_time", "datetime"),
            ("Temperature source", "temp_source", "text"),
            ("Wind source", "wind_source", "text"),
            ("Sunlight source", "solar_source", "text"),
            ("Wind speed", "wind_speed_ms", "wind_speed"),
            ("Wind direction", "wind_direction_deg", "degrees"),
        ),
    ),
    (
        "Safety checks",
        None,
        (
            ("Raw alerts", "alerts", "text"),
            ("Anomaly detector method", "detector_signal", "text"),
        ),
    ),
    (
        "Megawatts",
        "per wire, at power factor 0.95; not the line's total capacity",
        (
            ("Rating", "rating_mw", "mw"),
            ("Normal rating", "static_rating_mw", "mw"),
            ("Line voltage", "line_voltage_kv", "kv"),
            ("Power factor", "power_factor", "text"),
        ),
    ),
    (
        "Forecast",
        None,
        (
            ("Forecast method", "forecast_method", "text"),
            ("Forecast horizon", "forecast_horizon_min", "min"),
        ),
    ),
    (
        "Provenance",
        None,
        (
            ("Settings version", "config_version", "text"),
            ("Run ID", "run_id", "text"),
            ("Software version", "pipeline_version", "text"),
            ("Computed at", "computed_at", "datetime"),
        ),
    ),
)


def _as_text(value):
    """A stored value as a display string, or None when missing (template shows the dash)."""
    if value is None:
        return None
    text = value
    if isinstance(value, (list, tuple)):
        text = ", ".join(str(item) for item in value)
    text = str(text)
    return text if text.strip() else None


def _datetime_both(value):
    """"Nov 27, 3:00 PM CST (Nov 27, 9:00 PM UTC)" from an ISO string, or None when unreadable."""
    parsed = parse_timestamp(value) if isinstance(value, str) else value
    if parsed is None:
        return None
    central = central_datetime_display(parsed)
    utc = utc_datetime_display(parsed)
    if central is None or utc is None:
        return None
    return f"{central} ({utc})"


def _mw(value):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return None
    return f"{value:.2f} MW"


def _kv(value):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return None
    return f"{int(value)} kV" if float(value).is_integer() else f"{value} kV"


def _degrees(value):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return None
    return f"{int(value)} degrees" if float(value).is_integer() else f"{value} degrees"


def _minutes(value):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return None
    return f"{int(value)} min" if float(value).is_integer() else f"{value} min"


def _wind_speed_both(value):
    """"5 m/s (11 mph)" for the Technical-details wind speed field, or None when missing."""
    mph = mph_display(value)
    if mph is None:
        return None
    ms = int(value) if float(value).is_integer() else value
    return f"{ms} m/s ({mph})"


def _technical_value(column, kind, row):
    value = row.get(column)
    if kind == "datetime":
        return _datetime_both(value)
    if kind == "mw":
        return _mw(value)
    if kind == "kv":
        return _kv(value)
    if kind == "degrees":
        return _degrees(value)
    if kind == "min":
        return _minutes(value)
    if kind == "wind_speed":
        return _wind_speed_both(value)
    return _as_text(value)


def _technical_groups(row):
    """The 19 fields grouped for the template; each value is a finished string or None (dash)."""
    groups = []
    for name, note, fields in _TECHNICAL_GROUPS:
        groups.append(
            {
                "name": name,
                "note": note,
                "fields": [
                    {
                        "label": label,
                        "column": column,
                        "value": _technical_value(column, kind, row),
                    }
                    for label, column, kind in fields
                ],
            }
        )
    return groups


def _drivers(row):
    """The three DET-01 driver rows, each with a finished value or None ("No weather reading")."""
    return [
        {
            "name": "Air temperature",
            "value": fahrenheit_display(row.get("air_temp_c")),
            "explanation": _DRIVER_EXPLANATIONS["air_temp"],
            "note": None,
        },
        {
            "name": "Wind across the line",
            "value": mph_display(row.get("wind_perp_ms")),
            "explanation": _DRIVER_EXPLANATIONS["wind"],
            "note": None,
        },
        {
            "name": "Sunlight strength",
            "value": watts_display(row.get("solar_radiation_wm2")),
            "explanation": _DRIVER_EXPLANATIONS["solar"],
            "note": _SOLAR_NOTE,
        },
    ]


def _forecast(row, *, late):
    """The DET-02 forecast block: the main line, the percentage line, and a flag for numbers.

    ok + not late -> "Next hour: ..."; ok + late -> "For <hour> CST: ..."; cold_start -> its line;
    failed/NULL/empty -> the unavailable line; partial ok (any band value missing) -> the
    unavailable line. No number or percentage for cold_start/failed/NULL/empty/partial.
    """
    status = row.get("forecast_status")
    note = _FORECAST_SAFETY_NOTE

    if status == "cold_start":
        return {"line": _FORECAST_COLD_START, "percent_line": None, "note": note}
    if status != "ok":
        return {"line": _FORECAST_UNAVAILABLE, "percent_line": None, "note": note}

    predicted = row.get("forecast_amps")
    low = row.get("forecast_ci_lower_amps")
    high = row.get("forecast_ci_upper_amps")
    predicted_s = amps_display(predicted)
    low_s = amps_display(low)
    high_s = amps_display(high)
    if predicted_s is None or low_s is None or high_s is None:
        # Partial ok: any of the three forecast numbers missing -> the failed line, no partial range.
        return {"line": _FORECAST_UNAVAILABLE, "percent_line": None, "note": note}

    range_text = f"likely between {low_s} and {high_s} (most likely {predicted_s})"
    if late:
        valid_time = parse_timestamp(row.get("valid_time"))
        horizon = row.get("forecast_horizon_min")
        hour = None
        if valid_time is not None and isinstance(horizon, (int, float)) and not isinstance(
            horizon, bool
        ):
            try:
                hour = central_time_display(valid_time + timedelta(minutes=horizon))
            except (OverflowError, ValueError):
                hour = None
        prefix = f"For {hour}: " if hour else "Next hour: "
        line = f"{prefix}{range_text}"
    else:
        line = f"Next hour: {range_text}"

    percent_line = _forecast_percent_line(low, predicted, high, row.get("static_rating_amps"))
    return {"line": line, "percent_line": percent_line, "note": note}


def _percent_phrase(percent):
    """"N% above normal", "N% below normal" or "same as normal" at 0% (plain-language, UI-06)."""
    if percent is None:
        return None
    if percent > 0:
        return f"{percent}% above normal"
    if percent < 0:
        return f"{abs(percent)}% below normal"
    return "same as normal"


def _forecast_percent_line(low, predicted, high, normal):
    """"That is 4% below normal to 7% above normal (most likely 2% above normal)." or None."""
    low_p = _percent_phrase(whole_percent(low, normal))
    high_p = _percent_phrase(whole_percent(high, normal))
    mid_p = _percent_phrase(whole_percent(predicted, normal))
    if low_p is None or high_p is None or mid_p is None:
        return None
    return f"That is {low_p} to {high_p} (most likely {mid_p})."


def _reason_lines(entry):
    """The payload entry's reason lines (already plain, in check order), as a list."""
    reasons = entry.get("reasons") if isinstance(entry, dict) else None
    return list(reasons) if isinstance(reasons, list) else []


def _sections(row, entry, *, late, details_failed, never_succeeded):
    """Build the four-section context of finished display strings.

    ``late`` is the card's late/unavailable flag; ``details_failed`` means only this read failed
    with last good values kept; ``never_succeeded`` means the details read never succeeded (or the
    card is unavailable / there is no row) -- then the section bodies show the plain notice.
    """
    time_source = row.get("valid_time") if isinstance(row, dict) else None
    details_time = central_time_display(parse_timestamp(time_source)) if time_source else None
    time_label = "Details as of" if (late or details_failed) else "Details for"

    note = None
    if late:
        note = _NOTE_LATE
    elif details_failed:
        note = _NOTE_REFRESH_FAILED

    normal_in_use = isinstance(entry, dict) and entry.get("state") == "normal_in_use"

    context = {
        "note": note,
        "unavailable": never_succeeded,
        "unavailable_text": _SECTION_UNAVAILABLE,
        "details_time": details_time,
        "time_label": time_label,
        "normal_in_use": normal_in_use,
        "reasons": _reason_lines(entry) if normal_in_use else [],
    }
    if never_succeeded or not isinstance(row, dict):
        context.update(drivers=None, forecast=None, rating_basis=None, technical=None)
        return context

    context.update(
        drivers=_drivers(row),
        forecast=_forecast(row, late=late),
        rating_basis=_as_text(row.get("rating_basis")),
        technical=_technical_groups(row),
    )
    return context


def _card_is_late(entry):
    """True when the shared card is in a late / unavailable state (D-08)."""
    if not isinstance(entry, dict):
        return True
    return entry.get("state") in ("data_late", "data_unavailable")


@never_cache
def city_detail(request, slug):
    """``/city/<slug>/``: the detail page for one city, or the no-card page for an unknown slug.

    An unknown slug returns HTTP 200 with the page shell and no card (empty state), never a 404
    (D-11). The internal city key never appears in an address or on screen.
    """
    context = {"page_title": "Rating details", "nav": "", "city": None}
    key = key_for_slug(slug)
    if key is None:
        return render(request, "citydetail/detail.html", context)

    # Top-of-page card: the shared payload entry, reused and never recomputed (D-02), exactly as
    # homepage/views.py builds it.
    result = get_latest_ratings()
    payload = build_payload(result)
    loading = result.never_had_data and result.timed_out
    entry = next((e for e in payload["cities"] if e["key"] == key), None)
    context.update(
        city=entry,
        live=True,
        loading=loading,
        panel_cities=[key],
        generated_display=payload["generated_display"],
        refresh_after_s=settings.DLR_REFRESH_S,
    )
    if loading:
        context["unavailable_payload"] = payload
    else:
        context["payload"] = payload
        context["banner"] = banner_for(payload)
        context["unavailable_payload"] = build_unavailable_payload()

    # The four detail sections: one read through the shared data layer (D-01, D-02). banner_for
    # reads only the card read, so it will NOT fire for a detail-only failure (D-03); the note slot
    # carries that case.
    newest = datalayer.get_city_newest(key)
    row = getattr(newest, "row", None)
    details_failed = (not getattr(newest, "db_ok", True)) and not getattr(
        newest, "never_had_data", False
    )
    never_succeeded = getattr(newest, "never_had_data", False) or row is None
    late = _card_is_late(entry) or loading

    context["sections"] = _sections(
        row,
        entry,
        late=late,
        details_failed=details_failed,
        never_succeeded=never_succeeded,
    )
    return render(request, "citydetail/detail.html", context)


@never_cache
@require_GET
def city_detail_data(request, slug):
    """``/city/<slug>/data/``: the detail refresh endpoint (schema 1).

    Stubbed here so the route resolves; plan 02 fills the body with finished display strings.
    """
    return JsonResponse({"schema": 1})
