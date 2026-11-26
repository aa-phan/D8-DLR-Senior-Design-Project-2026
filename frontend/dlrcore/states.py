"""The one place the city state rules live (DASHBOARD-REQUIREMENTS ch. 5.2).

Thin version: plan 01-04 completes reasons, malformed rows and the edge cases.
``decide_state`` takes exactly one row, so combining cities (DATA-06) is structural:
there is no signature that accepts several.
"""

import math
from dataclasses import dataclass

from .formatting import amps_display, whole_percent

CITIES = (
    ("AUSTIN", "Austin"),
    ("CORPUS_CHRISTI", "Corpus Christi"),
    ("MIDLAND", "Midland"),
    ("EL_PASO", "El Paso"),
)

# A rating is late once its effective age reaches 90 minutes.
LATE_AFTER_S = 5400

_NAMES = dict(CITIES)

_NO_ROW_TEXT = "No rating received yet"
_SEPARATOR = " · "  # middle dot U+00B7


@dataclass(frozen=True)
class LateVariant:
    code: str
    role: str
    label: str
    headline: str
    amps_line: str | None
    age_prefix: str | None


@dataclass(frozen=True)
class CityState:
    key: str
    name: str
    code: str
    role: str
    label: str
    headline: str
    amps_line: str | None
    reasons: tuple
    age_prefix: str | None
    age_s: int | None
    age_text: str | None
    late_in_s: int
    current_until_utc: object
    is_provisional: bool
    late: LateVariant


def _normal_line(row):
    normal = amps_display((row or {}).get("static_rating_amps"))
    return f"{normal} per wire" if normal else None


def _late_variant(row):
    return LateVariant(
        code="data_late",
        role="caution",
        label="Data late",
        headline="Use normal rating",
        amps_line=_normal_line(row),
        age_prefix="Last updated",
    )


def _number(value):
    """A finite number or None; bool and non-numbers do not count."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return value if math.isfinite(value) else None


def _age_text(age_s):
    return f"{age_s // 60} min ago"


def _late_state(key, name, row, age_s):
    variant = _late_variant(row)
    return CityState(
        key=key,
        name=name,
        code=variant.code,
        role=variant.role,
        label=variant.label,
        headline=variant.headline,
        amps_line=variant.amps_line,
        reasons=(),
        age_prefix=variant.age_prefix,
        age_s=age_s,
        age_text=_age_text(age_s) if age_s is not None else (_NO_ROW_TEXT if row is None else None),
        late_in_s=0,
        current_until_utc=None,
        is_provisional=bool((row or {}).get("is_provisional")),
        late=variant,
    )


def decide_state(key, row, elapsed_s, *, never_had_data=False):
    """Decide one city's state from its single row (or None) and the elapsed server seconds."""
    name = _NAMES.get(key, key)

    if never_had_data:
        unavailable = LateVariant(
            code="data_unavailable",
            role="caution",
            label="Data unavailable",
            headline="Use normal rating",
            amps_line=None,
            age_prefix=None,
        )
        return CityState(
            key=key,
            name=name,
            code=unavailable.code,
            role=unavailable.role,
            label=unavailable.label,
            headline=unavailable.headline,
            amps_line=None,
            reasons=(),
            age_prefix=None,
            age_s=None,
            age_text=(
                f"Can't show a rating for {name} right now. "
                "This page updates automatically when the rating is back."
            ),
            late_in_s=0,
            current_until_utc=None,
            is_provisional=False,
            late=unavailable,
        )

    if row is None:
        return _late_state(key, name, None, None)

    age_minutes = _number(row.get("age_minutes"))
    effective_s = None if age_minutes is None else age_minutes * 60 + elapsed_s
    age_s = None if effective_s is None else math.floor(effective_s)
    if row.get("is_stale") is not False or effective_s is None or effective_s >= LATE_AFTER_S:
        return _late_state(key, name, row, age_s)

    status = row.get("status")
    rating = _number(row.get("rating_amps"))
    normal = _number(row.get("static_rating_amps"))
    normal_line = _normal_line(row)

    if status == "fallback":
        code, role, label = "normal_in_use", "neutral", "Normal rating in use"
        headline, amps_line = "At normal rating", normal_line
    elif status == "ok" and rating is not None and normal:
        percent = whole_percent(rating, normal)
        amps_line = f"{amps_display(rating)} per wire{_SEPARATOR}normal {amps_display(normal)}"
        if percent <= -1:
            code, role, label = "below_normal", "caution", "Below normal"
            headline = f"{abs(percent)}% below normal"
        else:
            code, role, label = "weather_based", "info", "Weather-based rating"
            headline = f"+{percent}% above normal" if percent > 0 else "Same as normal"
    else:
        return _late_state(key, name, row, age_s)

    return CityState(
        key=key,
        name=name,
        code=code,
        role=role,
        label=label,
        headline=headline,
        amps_line=amps_line,
        reasons=(),
        age_prefix="Updated",
        age_s=age_s,
        age_text=_age_text(age_s),
        late_in_s=max(0, math.floor(LATE_AFTER_S - effective_s)),
        current_until_utc=None,
        is_provisional=bool(row.get("is_provisional")),
        late=_late_variant(row),
    )
