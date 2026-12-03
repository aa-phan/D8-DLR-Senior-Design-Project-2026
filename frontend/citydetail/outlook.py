"""Pure outlook model for "Tomorrow's outlook" (DET-04, DATA-04; UI-SPEC "Tomorrow's outlook").

``views`` only gathers the inputs (one city's upcoming rows, its status row, the read envelopes and
the newest row's normal rating) and hands them to ``compose_section``; every decision and every
display string is made here, so the page and the refresh fragment say the same thing. The module
imports only from ``dlrcore.formatting`` and holds no clock reading: a row leaves the table only
when its own aged lead time has run out, never because of the wall clock (the fixtures carry fixed
2026 times).

Interface (all values are finished strings or None, and a None cell shows the dash in the page):

* ``build_outlook(rows, *, elapsed_s, normal_amps)`` -> ``{"rows": [...]}`` where each row has
  ``time`` (the row's own ``valid_time`` string, opaque), ``time_text``, ``predicted``, ``range``
  and ``compared``.
* ``compose_section(...)`` -> ``state`` and ``model`` (plus the label and sentences the template
  prints).
"""

from dlrcore.formatting import (
    MAGNITUDE_LIMIT,
    amps_display,
    central_datetime_display,
    headline_for_percent,
    parse_timestamp,
    whole_percent,
)

LABEL = "Planning estimate, not validated. Does not affect the current rating."
UNAVAILABLE_TEXT = (
    "Details unavailable right now. This page updates automatically when they're back."
)


def _number(value):
    """A real number (not a bool, NaN, an infinity or an absurd magnitude), else None."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    # The chained comparison also rejects NaN and both infinities, and is exact for a huge int.
    return value if -MAGNITUDE_LIMIT < value < MAGNITUDE_LIMIT else None


def _lead_used_up(row, elapsed_s):
    """True when the row's lead time, aged by ``elapsed_s``, has run out (RESEARCH Pitfall 7).

    A row whose ``lead_minutes`` is missing or unreadable is NOT used up: D-20 says none is dropped.
    """
    lead_minutes = _number(row.get("lead_minutes"))
    if lead_minutes is None:
        return False
    aged = _number(elapsed_s)
    return lead_minutes * 60 - (aged if aged is not None else 0) <= 0


def _instant(row):
    return parse_timestamp(row.get("valid_time")) if isinstance(row, dict) else None


def _in_time_order(rows):
    """Rows nearest target first; a row whose time cannot be read goes last, order kept."""
    keyed = []
    for position, row in enumerate(rows):
        instant = _instant(row)
        keyed.append((instant is None, instant.timestamp() if instant else 0.0, position, row))
    return [row for *_, row in sorted(keyed, key=lambda item: item[:3])]


def _range_text(row):
    """"Likely between 1,950 A and 2,250 A", or None when any of the three numbers is missing."""
    predicted = amps_display(row.get("forecast_amps"))
    low = amps_display(row.get("forecast_ci_lower_amps"))
    high = amps_display(row.get("forecast_ci_upper_amps"))
    if predicted is None or low is None or high is None:
        return None
    return f"Likely between {low} and {high}"


def _compared_text(row, normal_amps):
    percent = whole_percent(row.get("forecast_amps"), normal_amps)
    return None if percent is None else headline_for_percent(percent)


def build_outlook(rows, *, elapsed_s, normal_amps):
    """The table rows for one city: every upcoming row in time order but the ones used up."""
    shown = []
    for row in _in_time_order([r for r in rows if isinstance(r, dict)]):
        if _lead_used_up(row, elapsed_s):
            continue
        instant = _instant(row)
        shown.append(
            {
                "time": row.get("valid_time"),
                "time_text": central_datetime_display(instant) if instant else None,
                "predicted": amps_display(row.get("forecast_amps")),
                "range": _range_text(row),
                "compared": _compared_text(row, normal_amps),
            }
        )
    return {"rows": shown}


def compose_section(*, rows, upcoming, normal_amps, **_unused):
    """The outlook section's context: ``rows`` state with the table, or ``unavailable``.

    ``rows`` are one city's upcoming rows. ``upcoming`` is the read's envelope as a dict with
    ``never_had_data`` and ``elapsed_s``, or None while the reader is absent. Unavailable means
    the read never succeeded.
    """
    context = {
        "state": "rows",
        "label": LABEL,
        "unavailable_text": UNAVAILABLE_TEXT,
        "model": None,
    }
    if upcoming is None or upcoming.get("never_had_data"):
        context["state"] = "unavailable"
        return context
    context["model"] = build_outlook(
        rows or (), elapsed_s=upcoming.get("elapsed_s"), normal_amps=normal_amps
    )
    return context
