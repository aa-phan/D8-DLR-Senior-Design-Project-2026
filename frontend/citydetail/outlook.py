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
* ``caption(rows, *, city_key)``, ``footer(normal_amps)``, ``time_line_*`` and ``NOTICE_LATE`` --
  the wording of the section.
* ``compose_section(...)`` -> ``state`` ("loading", "unavailable", "empty" or "rows"),
  ``label_hidden``, ``notice``, ``time_line``, ``caption``, ``footer`` and ``model``.
The Day-ahead group of Technical details is not composed here: it sits in ``views``, beside the
other Technical formatting.
"""

import math

from dlrcore.formatting import (
    CENTRAL,
    MAGNITUDE_LIMIT,
    amps_display,
    central_datetime_display,
    central_time_display,
    headline_for_percent,
    parse_timestamp,
    whole_percent,
)

LABEL = "Planning estimate, not validated. Does not affect the current rating."
NOTICE_LATE = "Outlook delayed. Some expected values have not arrived yet."
EMPTY_TEXT = "No outlook available right now."
UNAVAILABLE_TEXT = (
    "Details unavailable right now. This page updates automatically when they're back."
)
_ISSUED = "Issued {time}"
_AS_OF = "Outlook as of {time}"
_REFRESH_FAILED = "Can't refresh right now. This page updates automatically when it's back."
_EL_PASO_SENTENCE = (
    " El Paso is on Mountain Time; this page uses Central Time so cities can be compared."
)
_CAPTION = (
    "Predicted amps per wire for each upcoming 6-hour target. Times in Central Time ({zone})."
)
_FOOTER = "Compared with the current normal rating, {amps} per wire."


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


def _normal_known(normal_amps):
    """True when the normal rating is a usable, non-zero number (a percentage can be formed)."""
    return whole_percent(normal_amps, normal_amps) is not None


def footer(normal_amps):
    """"Compared with the current normal rating, 1,825 A per wire.", or None when unknown."""
    if not _normal_known(normal_amps):
        return None
    return _FOOTER.format(amps=amps_display(normal_amps))


def _zone_names(rows):
    names = set()
    for row in rows:
        instant = _instant(row)
        if instant is None:
            continue
        try:
            names.add(instant.astimezone(CENTRAL).tzname())
        except (OverflowError, ValueError):
            continue
    return names


def caption(rows, *, city_key):
    """The caption under the notice slot: "... Times in Central Time (CST)." plus El Paso's line."""
    names = _zone_names(rows)
    if {"CST", "CDT"} <= names:
        zone = "CST and CDT"
    else:
        zone = next(iter(names)) if len(names) == 1 else "CST"
    text = _CAPTION.format(zone=zone)
    if city_key == "EL_PASO":
        text += _EL_PASO_SENTENCE
    return text


def time_line_issued(status_row):
    """"Issued 6:00 AM CST" from the status row's newest issue time, or None."""
    time = _issue_time_text(status_row)
    return None if time is None else _ISSUED.format(time=time)


def time_line_failed(status_row, last_success_utc):
    """"Outlook as of 6:00 AM CST. Can't refresh right now. ..." (D-03, D-23).

    The time is the newest issue time; when there is none, the last successful read time. With
    neither, the sentence stands without the "as of" clause.
    """
    time = _issue_time_text(status_row)
    if time is None and last_success_utc is not None:
        time = central_time_display(last_success_utc)
    if time is None:
        return _REFRESH_FAILED
    return f"{_AS_OF.format(time=time)}. {_REFRESH_FAILED}"


def _issue_time_text(status_row):
    if not isinstance(status_row, dict):
        return None
    instant = parse_timestamp(status_row.get("newest_issued_at"))
    return central_time_display(instant) if instant else None


def _never_succeeded(envelope):
    return envelope is None or bool(envelope.get("never_had_data"))


def _failed_after_success(envelope):
    return (
        envelope is not None
        and not envelope.get("never_had_data")
        and not envelope.get("db_ok", True)
    )


def compose_section(
    *,
    rows,
    status_row,
    upcoming,
    status,
    normal_amps,
    loading,
    city_key,
    city_name,
):
    """The outlook section's context (UI-SPEC "Tomorrow's outlook", D-03, D-23).

    ``rows`` are one city's upcoming rows and ``status_row`` its one status row (or None).
    ``upcoming`` and ``status`` are the two reads' envelopes as dicts with ``db_ok``,
    ``never_had_data``, ``elapsed_s`` and ``last_success_utc``, or None while a reader is absent.
    ``city_name`` is accepted so the section can name the city; no state needs it yet.

    Returns ``state`` ("loading", "unavailable", "empty" or "rows"), ``label_hidden`` (the label
    shows in every state but "unavailable"), ``notice``, ``time_line``, ``caption``, ``footer`` and
    ``model`` (the table rows, rows state only).
    """
    context = {
        "state": "rows",
        "label_hidden": False,
        "label": LABEL,
        "notice": None,
        "time_line": None,
        "caption": None,
        "footer": None,
        "model": None,
        "empty_text": EMPTY_TEXT,
        "unavailable_text": UNAVAILABLE_TEXT,
    }
    if loading:
        context["state"] = "loading"
        return context
    if _never_succeeded(upcoming):
        context.update(state="unavailable", label_hidden=True)
        return context

    elapsed_s = upcoming.get("elapsed_s")
    model = build_outlook(rows or (), elapsed_s=elapsed_s, normal_amps=normal_amps)

    if isinstance(status_row, dict) and status_row.get("is_late") is True:
        context["notice"] = NOTICE_LATE

    if _failed_after_success(upcoming) or _failed_after_success(status):
        last_success = upcoming.get("last_success_utc") or (status or {}).get("last_success_utc")
        context["time_line"] = time_line_failed(status_row, last_success)
    else:
        context["time_line"] = time_line_issued(status_row)

    if not model["rows"]:
        context["state"] = "empty"
        return context

    context.update(
        model=model,
        caption=caption(rows, city_key=city_key),
        footer=footer(normal_amps),
    )
    return context
