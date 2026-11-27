"""The schema 1 JSON contract for GET /api/ratings/.

This shape is the interface the dashboard-detail workstream builds against (D-01).
Keys may be added later; none may be renamed or removed. The payload carries display
strings and seconds only: never a raw amps number and never the key.
"""

from datetime import datetime, timezone

from django.conf import settings

from .formatting import central_time_display
from .states import CITIES, decide_state

SCHEMA_VERSION = 1


def _announce(name, label, headline):
    return f"{name}, {label.lower()}, {headline}"


def _age_line(state):
    if state.age_text is None:
        return None
    if state.age_s is None or state.age_prefix is None:
        return state.age_text
    return f"{state.age_prefix} {state.age_text}"


def _city_entry(key, name, result):
    state = decide_state(
        key,
        result.rows_by_city.get(key),
        result.elapsed_s,
        never_had_data=result.never_had_data,
    )
    late = state.late
    return {
        "key": state.key,
        "name": state.name,
        "state": state.code,
        "role": state.role,
        "label": state.label,
        "headline": state.headline,
        "amps_line": state.amps_line,
        "reasons": list(state.reasons),
        "age_prefix": state.age_prefix,
        "age_s": state.age_s,
        "age_text": state.age_text,
        "age_line": _age_line(state),
        "late_in_s": state.late_in_s,
        "current_until_display": None,
        "is_provisional": state.is_provisional,
        "announce": _announce(state.name, state.label, state.headline),
        "late": {
            "state": late.code,
            "role": late.role,
            "label": late.label,
            "headline": late.headline,
            "amps_line": late.amps_line,
            "age_prefix": late.age_prefix,
            "announce": _announce(state.name, late.label, late.headline),
        },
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
    }


def banner_for(payload):
    """Placeholder until the GREEN step of this task."""
    return None
