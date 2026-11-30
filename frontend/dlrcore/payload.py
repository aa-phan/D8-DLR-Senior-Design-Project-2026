"""The schema 1 JSON contract for GET /api/ratings/.

This shape is the interface the dashboard-detail workstream builds against (D-01).
Keys may be added later; none may be renamed or removed. The payload carries display
strings and seconds only: never a raw amps number and never the key. Every sentence the
screen shows arrives here, so the browser script composes no state wording (DATA-07).
"""

import logging
from collections import Counter
from datetime import datetime, timezone

from django.conf import settings

from .datalayer import LatestRatings
from .formatting import age_phrase, age_words, central_time_display, split_headline
from .states import CITIES, decide_state

logger = logging.getLogger(__name__)

SCHEMA_VERSION = 1

# The summary block's words and orders as data (D-14, D-17). "count" is the order of the count
# line, "named" the order of the second line that names cities. Changing an order, or adding a
# group, is a one-line edit here. States and words only, never a rating value (DATA-06).
SUMMARY = {
    "count": (
        ("weather_based", "weather-based"),
        ("below_normal", "below normal"),
        ("normal_in_use", "normal rating in use"),
        ("data_late", "data late"),
        ("data_unavailable", "data unavailable"),
    ),
    "named": (
        ("data_late", "Data late"),
        ("below_normal", "Below normal"),
    ),
}


def _spoken_headline(headline):
    """The headline for a screen reader: lower case, without the leading plus sign."""
    return headline.lstrip("+").lower()


def _age_line(state):
    """The visible age line: fixed text, a prefix and an age phrase, or None (a dash)."""
    if state.age_text is not None:
        return state.age_text
    if state.age_s is None or state.age_prefix is None:
        return None
    return f"{state.age_prefix} {age_phrase(state.age_s // 60)}"


def _announce(state):
    """The screen-reader sentence for the state as it is now (UI-16)."""
    parts = [state.name, state.label.lower(), _spoken_headline(state.headline)]
    if state.code != "data_unavailable":
        if state.age_s is not None and state.age_prefix is not None:
            parts.append(f"{state.age_prefix.lower()} {age_words(state.age_s // 60)}")
        elif state.age_text is not None:
            parts.append(state.age_text.lower())
    return ", ".join(parts)


def _late_announce(state):
    """The sentence the script announces when the card flips; it appends the age words."""
    late = state.late
    return f"{state.name}, {late.label.lower()}, {_spoken_headline(late.headline)}"


def _city_entry(key, name, result):
    """One city's entry. A failure while building it stays with this city (SW-NF1).

    The fallback is the state for a city with no row. The warning carries the exception type
    and the city key only, never a row value.
    """
    try:
        state = decide_state(
            key,
            result.rows_by_city.get(key),
            result.elapsed_s,
            never_had_data=result.never_had_data,
        )
        return _entry(state)
    except Exception as error:  # one city's row must never take the other cities down
        logger.warning("dlrcore: unexpected %s deciding %s", type(error).__name__, key)
        fallback = decide_state(
            key, None, result.elapsed_s, never_had_data=result.never_had_data
        )
        return _entry(fallback)


def _entry(state):
    """One city's schema 1 entry from its decided state."""
    late = state.late
    until = state.current_until_utc
    headline_figure, headline_words = split_headline(state.headline)
    late_figure, late_words = split_headline(late.headline)
    return {
        "key": state.key,
        "name": state.name,
        "state": state.code,
        "role": state.role,
        "label": state.label,
        "headline": state.headline,
        "headline_figure": headline_figure,
        "headline_words": headline_words,
        "amps_line": state.amps_line,
        "reasons": list(state.reasons),
        "age_prefix": state.age_prefix,
        "age_s": state.age_s,
        "age_text": state.age_text,
        "age_line": _age_line(state),
        "late_in_s": state.late_in_s,
        "current_until_display": central_time_display(until) if until is not None else None,
        "is_provisional": state.is_provisional,
        "announce": _announce(state),
        "late": {
            "state": late.code,
            "role": late.role,
            "label": late.label,
            "headline": late.headline,
            "headline_figure": late_figure,
            "headline_words": late_words,
            "amps_line": late.amps_line,
            "age_prefix": late.age_prefix,
            "announce": _late_announce(state),
        },
    }


def _summary_block():
    """A fresh copy of SUMMARY as lists of {state, label}, so a caller cannot change the constant."""
    return {
        group: [{"state": state, "label": label} for state, label in items]
        for group, items in SUMMARY.items()
    }


def build_payload(result, *, now_utc=None):
    """Build the schema 1 payload from a ``LatestRatings`` result."""
    now = now_utc or datetime.now(timezone.utc)
    last_success = result.last_success_utc
    return {
        "schema": SCHEMA_VERSION,
        "refresh_after_s": settings.DLR_REFRESH_S,
        "generated_display": central_time_display(now),
        "database": {
            "reachable": result.db_ok,
            "never_had_data": result.never_had_data,
            "last_success_display": (
                central_time_display(last_success) if last_success is not None else None
            ),
        },
        "cities": [_city_entry(key, name, result) for key, name in CITIES],
        "summary": _summary_block(),
    }


def build_unavailable_payload(now_utc=None):
    """The schema 1 payload for a read that never reached the database (every city unavailable).

    It is the page-level fallback the script shows when it holds no good payload and a fetch
    fails, so even then every word on the card is the server's own (DATA-07, WR-02, WR-04).
    """
    return build_payload(
        LatestRatings(
            rows_by_city={},
            elapsed_s=0.0,
            db_ok=False,
            last_success_utc=None,
            never_had_data=True,
            timed_out=False,
        ),
        now_utc=now_utc,
    )


SUMMARY_SEPARATOR = " · "  # middle dot U+00B7, the separator states.py uses too


def _labelled_states(summary, group):
    """The (state, label) pairs of one summary group, or None when the group is malformed."""
    items = summary.get(group)
    if not isinstance(items, list):
        return None
    pairs = []
    for item in items:
        if not isinstance(item, dict):
            return None
        pairs.append((item.get("state"), item.get("label")))
    return pairs


def summary_lines(summary, cards):
    """The overview's two summary lines, ``(count line, named line)``.

    ``summary`` is the payload's ``summary`` block; ``cards`` is a list of ``(display name,
    state code)`` pairs in card order. The count line is "2 weather-based · 1 data late" in the
    block's ``count`` order, leaving out a state with no city. The named line names the cities
    in the states of the block's ``named`` order, "Data late: Midland, El Paso", leaving out an
    empty group. A state code the block does not list is not counted. A malformed summary gives
    two empty lines, never an exception. Counts and names only, never a rating value (DATA-06).
    """
    if not isinstance(summary, dict):
        return ("", "")
    counted = _labelled_states(summary, "count")
    named = _labelled_states(summary, "named")
    if counted is None or named is None:
        return ("", "")
    counts = Counter(state for _, state in cards)
    count_parts = [
        f"{counts[state]} {label}" for state, label in counted if counts.get(state, 0) > 0
    ]
    named_parts = []
    for state, label in named:
        names = [name for name, card_state in cards if card_state == state]
        if names:
            named_parts.append(f"{label}: {', '.join(names)}")
    return (SUMMARY_SEPARATOR.join(count_parts), SUMMARY_SEPARATOR.join(named_parts))


def banner_for(payload):
    """Which banner the pages and the script show, from the payload's database block.

    None when the database answered; ``{"kind": "database", "time": <last success>}`` when it
    failed after an earlier success; ``{"kind": "never", "time": None}`` when no answer was
    ever received (D-05, D-07). The script's server banner (the browser cannot reach Django)
    replaces either, and is chosen there because only the browser knows it.
    """
    database = payload["database"]
    if database["never_had_data"]:
        return {"kind": "never", "time": None}
    if database["reachable"]:
        return None
    time = database["last_success_display"]
    if time is None:
        return {"kind": "never", "time": None}  # no time to show, so say nothing was received
    return {"kind": "database", "time": time}
