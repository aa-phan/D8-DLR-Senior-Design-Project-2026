"""Views for the per-city detail page and its small refresh endpoint.

The page reuses the ``dlrcore`` foundation wholesale and edits none of it (D-01). The top-of-page
card comes from the shared payload entry (reused, never recomputed). The four detail sections
below are read once through ``dlrcore.datalayer.get_city_newest`` (D-01, D-02) -- Aaron's function,
stubbed in every test here until it lands; plan 03 gates the real wiring behind a checkpoint.

Every display string the page shows is composed server-side here; the browser script (plan 02)
only writes text and attributes.
"""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from types import SimpleNamespace

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.template.loader import render_to_string
from django.urls import reverse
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
from dlrcore.states import CITIES, key_for_slug, slug_for_key

from . import history, outlook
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

# Rating history time lines and the no-rows sentence (UI-SPEC Copywriting "Rating history").
_HISTORY_TIME_UP_TO = "Up to {time}"
_HISTORY_TIME_AS_OF = "History as of {time}"
_HISTORY_REFRESH_FAILED = (
    ". Can't refresh right now. This page updates automatically when it's back."
)
_HISTORY_EMPTY = (
    "There are no details to show yet because no rating has been received for {city}."
)

# The 19 city_rating fields of Technical details, grouped (DET-06, D-07). Each entry:
# (label, column, kind). kind: "text" (as stored), "datetime" (Central + UTC), "mw", "kv",
# "degrees", "min". The Day-ahead group (3 more fields, 22 in all) comes from the day-ahead reads,
# not from the newest row, so ``_day_ahead_group`` builds it and ``_technical_groups`` splices it
# in between "Forecast" and "Provenance".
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


_DAY_AHEAD_FIELDS = (
    ("Band source", "band_source"),
    ("Issued at", "issued_at"),
    ("Missing targets", "missing_targets"),
)


def _band_sources(rows):
    """The distinct ``band_source`` values among the city's upcoming rows, in row order, joined by
    ", "; None when there are none."""
    seen = []
    for row in rows:
        text = _as_text(row.get("band_source")) if isinstance(row, dict) else None
        if text is not None and text not in seen:
            seen.append(text)
    return ", ".join(seen) if seen else None


def _time_both(value):
    """A stored time as "Dec 3, 6:00 AM CST (Dec 3, 12:00 PM UTC)", else None (never raises)."""
    return _datetime_both(value) if isinstance(value, str) else None


def _missing_targets(status_row):
    """Each missing target as Central plus UTC, joined by "; ". An empty list is the real value
    "None"; an absent status row, or no list at all, is missing (None, shown as the dash). A target
    that cannot be read as a time is shown as stored rather than dropped."""
    if not isinstance(status_row, dict):
        return None
    targets = status_row.get("missing_targets")
    if isinstance(targets, str):
        return _as_text(targets)
    if not isinstance(targets, (list, tuple)):
        return None
    shown = [_time_both(target) or _as_text(target) for target in targets]
    shown = [text for text in shown if text is not None]
    return "; ".join(shown) if shown else "None"


def _day_ahead_group(upcoming_rows, status_row, *, never_succeeded):
    """The Day-ahead group of Technical details (D-07), in the shape ``_technical_groups`` makes.

    The three fields come from two reads: Band source from the city's upcoming rows, Issued at and
    Missing targets from its status row. Reads that never succeeded (``never_succeeded``) show the
    dash in all three; after a failed refresh the envelopes keep their last good rows, so the
    values stay and no note is added (the owner's E6 answer, 02-01 Task 1).
    """
    if never_succeeded:
        upcoming_rows, status_row = (), None
    values = {
        "band_source": _band_sources(upcoming_rows),
        "issued_at": _time_both(status_row.get("newest_issued_at"))
        if isinstance(status_row, dict)
        else None,
        "missing_targets": _missing_targets(status_row),
    }
    return {
        "name": "Day-ahead",
        "note": None,
        "fields": [
            {"label": label, "column": column, "value": values[column]}
            for label, column in _DAY_AHEAD_FIELDS
        ],
    }


def _day_ahead_inputs(upcoming, status, key):
    """One city's upcoming rows and status row, and whether neither read ever succeeded."""
    rows = getattr(upcoming, "rows_by_city", {}).get(key, ()) if upcoming is not None else ()
    status_row = getattr(status, "rows_by_city", {}).get(key) if status is not None else None
    never_succeeded = all(
        result is None or getattr(result, "never_had_data", False)
        for result in (upcoming, status)
    )
    return rows, status_row, never_succeeded


def _technical_groups(row, day_ahead=None):
    """The 22 fields grouped for the template (the 19 row fields plus the Day-ahead group between
    "Forecast" and "Provenance"); each value is a finished string or None (dash)."""
    groups = []
    for name, note, fields in _TECHNICAL_GROUPS:
        if name == "Provenance" and day_ahead is not None:
            groups.append(day_ahead)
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


def _sections(row, entry, *, late, details_failed, never_succeeded, day_ahead=None):
    """Build the four-section context of finished display strings.

    ``late`` is the card's late/unavailable flag; ``details_failed`` means only this read failed
    with last good values kept; ``never_succeeded`` means the details read never succeeded (or the
    card is unavailable / there is no row) -- then the section bodies show the plain notice.
    ``day_ahead`` is the finished Day-ahead group of Technical details (``_day_ahead_group``).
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
        technical=_technical_groups(row, day_ahead),
    )
    return context


def _card_is_late(entry):
    """True when the shared card is in a late / unavailable state (D-08)."""
    if not isinstance(entry, dict):
        return True
    return entry.get("state") in ("data_late", "data_unavailable")


_MIN_REFRESH_S = 60
_NO_WEATHER = "No weather reading"
_MISSING = {"mark": "—", "label": "No data"}


def _refresh_after_s():
    """Seconds between polls: a whole number from settings, never below 60 (D-05)."""
    try:
        seconds = int(settings.DLR_REFRESH_S)
    except (TypeError, ValueError):
        seconds = _MIN_REFRESH_S
    return max(_MIN_REFRESH_S, seconds)


def _read_card(key):
    """The shared card read for one city: (payload, entry, loading), reused and never recomputed.

    Built exactly as ``homepage/views.py`` builds it (D-02). Both the page and the refresh
    endpoint call this, so they decide the card state (and so the note and labels) identically.
    """
    result = get_latest_ratings()
    payload = build_payload(result)
    loading = result.never_had_data and result.timed_out
    entry = next((e for e in payload["cities"] if e["key"] == key), None)
    return payload, entry, loading


def _compose_sections(entry, newest, *, loading, upcoming=None, status=None, key=None):
    """The four sections of finished display strings from one detail read (D-01, D-02), with the
    Day-ahead group of Technical details built from the two day-ahead reads (``None`` while a
    reader is absent).

    The ONE composer shared by the page and the refresh endpoint, so both emit identical text.
    banner_for reads only the card read, so it will NOT fire for a detail-only failure (D-03);
    the note slot carries that case.
    """
    row = getattr(newest, "row", None)
    details_failed = (not getattr(newest, "db_ok", True)) and not getattr(
        newest, "never_had_data", False
    )
    never_succeeded = getattr(newest, "never_had_data", False) or row is None
    late = _card_is_late(entry) or loading
    if key is None and isinstance(entry, dict):
        key = entry.get("key")
    day_ahead_rows, status_row, no_day_ahead = _day_ahead_inputs(upcoming, status, key)
    return _sections(
        row,
        entry,
        late=late,
        details_failed=details_failed,
        never_succeeded=never_succeeded,
        day_ahead=_day_ahead_group(day_ahead_rows, status_row, never_succeeded=no_day_ahead),
    )


def _read_newest(key):
    """The one detail read: ``datalayer.get_city_newest(key)`` (D-01).

    The function exists on the data layer. The ``getattr`` guard is a safety net that keeps a
    missing function from breaking the page or the endpoint, and it stays as one (Phase 1 pattern).
    None makes ``_compose_sections`` treat the read as never succeeded, so the sections show the
    D-03 "Details unavailable..." fallback. Only a missing function is guarded; an error raised
    by a real function still surfaces.
    """
    reader = getattr(datalayer, "get_city_newest", None)
    if reader is None:
        return None
    return reader(key)


def _read_history(key):
    """The history read: ``datalayer.get_city_history(key, 168)`` (D-01, D-24).

    The same safety net as ``_read_newest``: the ``getattr`` guard only keeps a missing function
    from breaking the page. Aaron's function, never a second cache. The view always asks for
    ``history.READ_HOURS`` (168) hours so one read serves both windows (the real read ignores the
    value and reads 168 rows). None means the read never succeeded, so the section shows the
    "Details unavailable..." fallback.
    """
    reader = getattr(datalayer, "get_city_history", None)
    if reader is None:
        return None
    return reader(key, history.READ_HOURS)


def _read_upcoming():
    """The day-ahead outlook read: ``datalayer.get_day_ahead_upcoming()`` (DATA-04, D-24).

    The same safety net as ``_read_newest``: the ``getattr`` guard only keeps a missing function
    from breaking the page. The shared data layer's function, never a second cache. None means the
    read never succeeded.
    """
    reader = getattr(datalayer, "get_day_ahead_upcoming", None)
    if reader is None:
        return None
    return reader()


def _read_status():
    """The day-ahead status read: ``datalayer.get_day_ahead_status()`` (D-24).

    The ``getattr`` guard is a safety net, like ``_read_upcoming``'s: it keeps a missing function
    from breaking the page. None means the read never succeeded.
    """
    reader = getattr(datalayer, "get_day_ahead_status", None)
    if reader is None:
        return None
    return reader()


def _detail_reads(key):
    """The five reads of the page and the endpoint, run at the same time (UI-18, user decision
    2026-12-03): the card, the newest row, the history, the upcoming day-ahead rows and the status.

    Each read bounds itself by ``SUPABASE_DEADLINE_S`` and never raises (the shared data layer's
    contract), so the pool needs no timeout of its own, and a read that does raise propagates
    exactly as it did when the reads were serial. The helpers are called through the module's
    globals so tests can patch them. The pool is a context manager, so its threads are gone before
    this returns; it holds at most five workers per request (T-02-16). Rendering stays in the
    request thread.
    """
    with ThreadPoolExecutor(max_workers=5) as pool:
        card = pool.submit(_read_card, key)
        newest = pool.submit(_read_newest, key)
        history_read = pool.submit(_read_history, key)
        upcoming = pool.submit(_read_upcoming)
        status = pool.submit(_read_status)
        payload, entry, loading = card.result()
        return SimpleNamespace(
            payload=payload,
            entry=entry,
            loading=loading,
            newest=newest.result(),
            history=history_read.result(),
            upcoming=upcoming.result(),
            status=status.result(),
        )


def _envelope_of(result):
    """A read's envelope fields as a plain dict for the pure outlook module, or None if absent."""
    if result is None:
        return None
    return {
        "db_ok": getattr(result, "db_ok", True),
        "never_had_data": getattr(result, "never_had_data", False),
        "elapsed_s": getattr(result, "elapsed_s", 0.0),
        "last_success_utc": getattr(result, "last_success_utc", None),
    }


def _opaque(value):
    """A stored value as an opaque string for a change value (only ever compared); "" when missing."""
    return "" if value is None else str(value)


def history_change(composed):
    """The history section's opaque change value (D-26): its state, the newest ``valid_time`` and
    the finished time line, joined with "|" (a missing part is an empty string). The script only
    compares it with the one the page was rendered from; it is never a key or a parameter."""
    model = composed.get("model")
    newest = model.get("newest_valid_time") if isinstance(model, dict) else None
    return "|".join((_opaque(composed.get("state")), _opaque(newest), _opaque(composed.get("time_line"))))


def outlook_change(composed):
    """The outlook section's opaque change value (D-26): its state, the newest issue time,
    ``is_late``, the number of upcoming rows shown, the first row's ``valid_time`` and the finished
    time line, joined with "|". The row count and first row's time are part of it so a row that
    leaves ``day_ahead_upcoming`` as its target passes still changes it."""
    model = composed.get("model")
    shown = model.get("rows") if isinstance(model, dict) else None
    shown = shown if isinstance(shown, list) else []
    first = shown[0].get("time") if shown else None
    return "|".join(
        (
            _opaque(composed.get("state")),
            _opaque(composed.get("issued_at")),
            "late" if composed.get("is_late") else "",
            str(len(shown)) if shown else "",
            _opaque(first),
            _opaque(composed.get("time_line")),
        )
    )


def _compose_outlook(upcoming, status, newest, *, loading, key, city_name):
    """The outlook section's context from the two day-ahead reads and the newest row (DET-04).

    Only gathers inputs; every decision is ``outlook.compose_section``'s. One city only: rows come
    from ``rows_by_city.get(key)`` and the status row for the same key (DATA-06). The percentages
    compare against the newest ``city_rating`` row's normal rating (D-22). The result also carries
    ``issued_at``, ``is_late`` and ``change`` (``outlook_change``) for the refresh poller.
    """
    rows = getattr(upcoming, "rows_by_city", {}).get(key, ()) if upcoming is not None else ()
    status_row = getattr(status, "rows_by_city", {}).get(key) if status is not None else None
    newest_row = getattr(newest, "row", None)
    normal_amps = newest_row.get("static_rating_amps") if isinstance(newest_row, dict) else None
    context = outlook.compose_section(
        rows=rows,
        status_row=status_row,
        upcoming=_envelope_of(upcoming),
        status=_envelope_of(status),
        normal_amps=normal_amps,
        loading=loading,
        city_key=key,
        city_name=city_name,
    )
    issued = status_row.get("newest_issued_at") if isinstance(status_row, dict) else None
    context["issued_at"] = issued if isinstance(issued, str) else None
    context["is_late"] = isinstance(status_row, dict) and status_row.get("is_late") is True
    context["change"] = outlook_change(context)
    return context


_WINDOW_KEYS = ("24h", "7d")
_DEFAULT_WINDOW = "24h"


def _selected_window(request):
    """The window the page opens on: the ``?window=`` value only when it is exactly one of the two
    keys, otherwise the 24-hour default (D-17, ASVS V5). The raw value is only compared, never
    stored in the context or printed (T-02-10)."""
    value = request.GET.get("window")
    if isinstance(value, str) and value in _WINDOW_KEYS:
        return value
    return _DEFAULT_WINDOW


def _compose_history(entry, result, *, loading=False, selected_window=_DEFAULT_WINDOW):
    """The history section's context plus its opaque ``change`` value (``history_change``), shared
    by the page and the refresh endpoint so both stamp the same string for the same reads."""
    context = _history_context(entry, result, loading=loading, selected_window=selected_window)
    context["change"] = history_change(context)
    return context


def _history_context(entry, result, *, loading=False, selected_window=_DEFAULT_WINDOW):
    """The history section's context (UI-SPEC "Rating history", D-03, D-08, D-09).

    Returns ``state`` ("loading", "unavailable", "empty" or "chart"), ``time_line`` (a finished
    string or None), ``notice`` (the sentence the body shows in the unavailable and empty states),
    ``model`` (the pure chart model, or the empty one), ``captions`` (key -> caption, chart only),
    ``switch_hidden``, ``tables_hidden`` and ``selected_window``. ``selected_window`` is a
    whitelisted key (``_selected_window``), so templates compare it and never print request text.

    Loading is the card's loading shell. Unavailable is a read that never succeeded (None result
    or ``never_had_data``) or a Data unavailable card. A failed refresh after a success keeps the
    last good rows and says so in the time line; that sentence wins over Data late.
    """
    context = {
        "state": "chart",
        "time_line": None,
        "notice": None,
        "model": None,
        "captions": None,
        "switch_hidden": True,
        "tables_hidden": True,
        "selected_window": selected_window,
    }
    if loading:
        context["state"] = "loading"
        return context

    never_succeeded = result is None or getattr(result, "never_had_data", False)
    card_unavailable = (not isinstance(entry, dict)) or entry.get("state") == "data_unavailable"
    if never_succeeded or card_unavailable:
        context.update(state="unavailable", notice=_SECTION_UNAVAILABLE)
        return context

    model = history.build_history(
        getattr(result, "rows", ()),
        city_key=entry.get("key"),
        city_name=entry.get("name"),
    )
    context["model"] = model
    if not model["has_rows"]:
        city = entry.get("name") or "this city"
        context.update(state="empty", notice=_HISTORY_EMPTY.format(city=city))
        return context

    newest = model["newest_text"]
    if not getattr(result, "db_ok", True):
        time_line = _HISTORY_TIME_AS_OF.format(time=newest) + _HISTORY_REFRESH_FAILED
    elif _card_is_late(entry):
        time_line = _HISTORY_TIME_AS_OF.format(time=newest)
    else:
        time_line = _HISTORY_TIME_UP_TO.format(time=newest)
    context.update(
        time_line=time_line,
        captions={window["key"]: window["caption"] for window in model["windows"]},
        switch_hidden=False,
        tables_hidden=False,
    )
    return context


def _city_links(current_key):
    """The city selector: one link per city in the fixed order, the shown city marked current.

    Built from the fixed city list and the slug table, so no request text reaches an address.
    """
    return [
        {
            "name": name,
            "href": reverse("city", args=[slug_for_key(key)]),
            "current": key == current_key,
        }
        for key, name in CITIES
    ]


@never_cache
def city_detail(request, slug):
    """``/city/<slug>/``: the detail page for one city, or the no-card page for an unknown slug.

    An unknown slug returns HTTP 200 with the page shell and no card (empty state), never a 404
    (D-11). The internal city key never appears in an address or on screen.
    """
    key = key_for_slug(slug)
    context = {
        "page_title": "Rating details",
        "nav": "",
        "city": None,
        "city_links": _city_links(key),
    }
    if key is None:
        return render(request, "citydetail/detail.html", context)

    reads = _detail_reads(key)
    payload, entry, loading = reads.payload, reads.entry, reads.loading
    context.update(
        city=entry,
        live=True,
        loading=loading,
        panel_cities=[key],
        generated_display=payload["generated_display"],
        refresh_after_s=settings.DLR_REFRESH_S,
        detail_data_url=reverse("city_data", args=[slug]),
    )
    if loading:
        context["unavailable_payload"] = payload
    else:
        context["payload"] = payload
        context["banner"] = banner_for(payload)
        context["unavailable_payload"] = build_unavailable_payload()

    newest, upcoming, status = reads.newest, reads.upcoming, reads.status
    context["sections"] = _compose_sections(
        entry, newest, loading=loading, upcoming=upcoming, status=status, key=key
    )
    context["history"] = _compose_history(
        entry,
        reads.history,
        loading=loading,
        selected_window=_selected_window(request),
    )
    context["outlook"] = _compose_outlook(
        upcoming,
        status,
        newest,
        loading=loading,
        key=key,
        city_name=entry.get("name") if isinstance(entry, dict) else None,
    )
    # The opaque stamp the page was rendered from: the script compares it with each answer so the
    # first poll of an unchanged hour rewrites nothing.
    context["detail_valid_time"] = _opaque_valid_time(getattr(newest, "row", None)) or ""
    return render(request, "citydetail/detail.html", context)


def _drivers_json(sections):
    """The drivers block as finished strings; a missing reading carries the words, never a 0."""
    rows = sections["drivers"] or []
    all_missing = bool(rows) and all(r["value"] is None for r in rows)
    normal = sections["normal_in_use"]
    return {
        "reason_label": "Reason" if normal else None,
        "reasons": list(sections["reasons"]) if normal else [],
        "weather_label": "Weather at that time" if normal else None,
        "no_weather": _NO_WEATHER if all_missing else None,
        "rows": []
        if all_missing
        else [
            {
                "name": r["name"],
                "value": r["value"] if r["value"] is not None else _NO_WEATHER,
                "explanation": r["explanation"],
                "note": r["note"],
            }
            for r in rows
        ],
    }


def _technical_json(groups):
    return [
        {
            "name": g["name"],
            "note": g["note"],
            "fields": [
                {
                    "label": f["label"],
                    "column": f["column"],
                    "column_label": f"({f['column']})",
                    "value": f["value"],
                }
                for f in g["fields"]
            ],
        }
        for g in groups
    ]


def _opaque_valid_time(row):
    """The row's valid_time as an opaque string (only ever compared), or None."""
    valid_time = row.get("valid_time") if isinstance(row, dict) else None
    return valid_time if isinstance(valid_time, str) else None


def _history_json(composed):
    """The history block of the endpoint: the opaque change value, the finished time line, the two
    window captions, the two hidden flags and the two server-rendered fragments (D-26).

    The fragments are ``render_to_string`` of the same include templates the page renders, with the
    same context, so the markup is identical and autoescaped (T-02-14). ``composed`` is None for a
    slug with no city: nothing to show, so the change value is "" and the fragments are None.
    """
    if composed is None:
        return {
            "change": "",
            "time_line": None,
            "captions": {key: None for key in _WINDOW_KEYS},
            "switch_hidden": True,
            "tables_hidden": True,
            "fragments": None,
        }
    context = {"history": composed}
    captions = composed.get("captions") or {}
    return {
        "change": composed["change"],
        "time_line": composed["time_line"],
        "captions": {key: captions.get(key) for key in _WINDOW_KEYS},
        "switch_hidden": composed["switch_hidden"],
        "tables_hidden": composed["tables_hidden"],
        "fragments": {
            "body": render_to_string("citydetail/_history_body.html", context).strip(),
            "tables": render_to_string("citydetail/_history_tables.html", context).strip(),
        },
    }


def _outlook_json(composed):
    """The outlook block of the endpoint: change value, time line, label flag, notice and the body
    fragment (the same include the page renders). None composed means no city (change "")."""
    if composed is None:
        return {
            "change": "",
            "time_line": None,
            "label_hidden": True,
            "notice": None,
            "fragments": None,
        }
    return {
        "change": composed["change"],
        "time_line": composed["time_line"],
        "label_hidden": composed["label_hidden"],
        "notice": composed["notice"],
        "fragments": {
            "body": render_to_string(
                "citydetail/_outlook_body.html", {"outlook": composed}
            ).strip(),
        },
    }


def _detail_json(sections, row, history_context=None, outlook_context=None):
    """The schema-1 response body: finished strings, whole seconds, an opaque valid_time only, plus
    the additive ``history`` and ``outlook`` blocks (schema stays 1)."""
    available = not sections["unavailable"]
    details_time = sections["details_time"]
    body = {
        "schema": 1,
        "refresh_after_s": _refresh_after_s(),
        "valid_time": _opaque_valid_time(row),
        "available": available,
        "note": sections["note"],
        "unavailable_text": None if available else sections["unavailable_text"],
        "details_time": f"{sections['time_label']} {details_time}" if details_time else None,
        "missing": dict(_MISSING),
        "drivers": None,
        "forecast": None,
        "about": None,
        "technical": None,
        "history": _history_json(history_context),
        "outlook": _outlook_json(outlook_context),
    }
    if available:
        body.update(
            drivers=_drivers_json(sections),
            forecast=dict(sections["forecast"]),
            about=sections["rating_basis"],
            technical=_technical_json(sections["technical"]),
        )
    return body


@never_cache
@require_GET
def city_detail_data(request, slug):
    """``/city/<slug>/data/``: the detail refresh endpoint (schema 1).

    Returns finished display strings, whole seconds and an opaque ``valid_time`` only; the
    script composes nothing (D-04, DATA-07). An unknown slug is still 200 with ``available``
    false: there is no card, so there is nothing to refresh.
    """
    key = key_for_slug(slug)
    if key is None:
        return JsonResponse(_detail_json(_empty_sections(), None))

    reads = _detail_reads(key)
    entry, loading = reads.entry, reads.loading
    newest, upcoming, status = reads.newest, reads.upcoming, reads.status
    sections = _compose_sections(
        entry, newest, loading=loading, upcoming=upcoming, status=status, key=key
    )
    # The script re-applies the visitor's chosen window after a swap (UI-SPEC Refresh rule 4), so
    # the fragments are always rendered with the default window selected.
    history_context = _compose_history(entry, reads.history, loading=loading)
    outlook_context = _compose_outlook(
        upcoming,
        status,
        newest,
        loading=loading,
        key=key,
        city_name=entry.get("name") if isinstance(entry, dict) else None,
    )
    return JsonResponse(
        _detail_json(sections, getattr(newest, "row", None), history_context, outlook_context)
    )


def _empty_sections():
    """Sections for a slug with no city: nothing to show, nothing to refresh."""
    return {
        "note": None,
        "unavailable": True,
        "unavailable_text": _SECTION_UNAVAILABLE,
        "details_time": None,
        "time_label": "Details for",
        "normal_in_use": False,
        "reasons": [],
        "drivers": None,
        "forecast": None,
        "rating_basis": None,
        "technical": None,
    }
