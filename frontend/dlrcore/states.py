"""The one place the city state rules live (DASHBOARD-REQUIREMENTS ch. 5.2).

``decide_state`` takes exactly one row, so combining cities (DATA-06) is structural:
there is no signature that accepts several. It is pure, never raises for any input, reads
only named keys with ``row.get`` and ignores every column it does not know (DATA-08).

Order (the first match wins):

1. no row, a late rating, or a row the table cannot place   -> Data late (or Data unavailable
   when the normal rating is unknown or the database was never reached)
2. status "fallback"                                        -> Normal rating in use
3. status "ok" and the rounded percentage is -1 or lower    -> Below normal
4. status "ok" otherwise                                    -> Weather-based rating

A late or unplaceable state never carries a weather-based value (STA-02, SW-NF1). A number at
or beyond MAGNITUDE_LIMIT (either sign) counts as missing.
"""

import math
from dataclasses import dataclass
from datetime import timedelta

from .formatting import (
    MAGNITUDE_LIMIT,
    amps_display,
    headline_for_percent,
    parse_timestamp,
    whole_percent,
)

CITIES = (
    ("AUSTIN", "Austin"),
    ("CORPUS_CHRISTI", "Corpus Christi"),
    ("MIDLAND", "Midland"),
    ("EL_PASO", "El Paso"),
)

# A rating is late once its effective age (database age plus time elapsed here) reaches 90 min.
# One rule for Python and for the browser script, which only asks "elapsed >= late_in_s".
LATE_AFTER_S = 5400

_NAMES = dict(CITIES)

# D-01: the one map between the city keys and the slugs in /city/<slug>/. The overview links
# each card by it, the temporary redirect reads it, and the dashboard-detail route will too.
CITY_SLUGS = {
    "AUSTIN": "austin",
    "CORPUS_CHRISTI": "corpus-christi",
    "MIDLAND": "midland",
    "EL_PASO": "el-paso",
}
_KEYS_BY_SLUG = {slug: key for key, slug in CITY_SLUGS.items()}


def slug_for_key(key):
    """The URL slug for a city key, or None for an unknown or non-string value. Never raises."""
    return CITY_SLUGS.get(key) if isinstance(key, str) else None


def key_for_slug(slug):
    """The city key for a URL slug, or None. Exact and case sensitive; never raises."""
    return _KEYS_BY_SLUG.get(slug) if isinstance(slug, str) else None

_NO_ROW_TEXT = "No rating received yet"
_SEPARATOR = " · "  # middle dot U+00B7

# Plain reasons for the safety-check codes (COLUMN-GUIDE ch. 3, UI-SPEC "Reasons"). A code
# never appears in any display string: known codes map to these lines, unknown ones to one line.
REASON_TEXT = {
    "G1": "Weather sensor did not report in time",
    "G2": "Weather data link was lost",
    "G3": "A weather reading was outside believable limits",
    "G4": "The calculated rating was outside the believable range",
    "G6": "An automatic check found the reading unusual, or could not run",
}
# The checks run in this order and the first failure stops the run (COLUMN-GUIDE ch. 3).
CHECK_ORDER = ("G1", "G2", "G3", "G4", "G6")
STATION_UNREACHABLE = "No weather station could be reached"
UNKNOWN_CHECK = "A safety check failed"
REASON_NOT_RECORDED = "Reason not recorded"
_EXHAUSTED_CODE = "EXHAUSTED"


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


def _number(value):
    """A believable number or None.

    bool, non-numbers, NaN, infinity and a magnitude at or beyond MAGNITUDE_LIMIT do not count.
    The range comparison is exact for a huge int, where ``math.isfinite`` would raise.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return value if -MAGNITUDE_LIMIT < value < MAGNITUDE_LIMIT else None


def _normal_rating(row):
    """The normal rating when it is a positive number, else None."""
    normal = _number(row.get("static_rating_amps"))
    return normal if normal is not None and normal > 0 else None


def _normal_line(row):
    normal = _normal_rating(row)
    return f"{amps_display(normal)} per wire" if normal is not None else None


def _late_variant(row):
    return LateVariant(
        code="data_late",
        role="caution",
        label="Data late",
        headline="Use normal rating",
        amps_line=_normal_line(row),
        age_prefix="Last updated",
    )


def _unavailable_variant():
    return LateVariant(
        code="data_unavailable",
        role="caution",
        label="Data unavailable",
        headline="Use normal rating",
        amps_line=None,
        age_prefix=None,
    )


def _reasons(row):
    """Plain reason lines for a fallback row, in check order (STA-03).

    ``exhausted`` true gives only the station line. Otherwise one line per distinct known code
    in check order, then one UNKNOWN_CHECK line if any code is unrecognised (G5 included, and
    anything that is not a string). A missing, null or empty list gives REASON_NOT_RECORDED.
    """
    gates = row.get("fallback_gates")
    gates = gates if isinstance(gates, list) else []
    codes = {code for code in gates if isinstance(code, str)}
    if row.get("exhausted") is True or _EXHAUSTED_CODE in codes:
        return (STATION_UNREACHABLE,)
    if not gates:
        return (REASON_NOT_RECORDED,)
    lines = [REASON_TEXT[code] for code in CHECK_ORDER if code in codes]
    if any(not (isinstance(code, str) and code in REASON_TEXT) for code in gates):
        lines.append(UNKNOWN_CHECK)
    return tuple(lines)


def _late_state(key, name, row, age_s):
    """Data late: no row, a late rating, or a row the state table cannot place."""
    variant = _late_variant(row)
    # age_text is fixed text in place of an age phrase: set only when there is no row at all.
    # With an age the page composes "<prefix> <phrase>"; with a row but no age it shows a dash.
    age_text = _NO_ROW_TEXT if not row else None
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
        age_text=age_text,
        late_in_s=0,
        current_until_utc=None,
        is_provisional=row.get("is_provisional") is True,
        late=variant,
    )


def _current_until(valid_time):
    """When the rating stops being current: the valid time plus 90 min, else None.

    None for no valid time and for one so close to the end of the datetime range that the sum
    overflows. valid_time decides this one value only, never the state (D-04).
    """
    if not valid_time:
        return None
    try:
        return valid_time + timedelta(seconds=LATE_AFTER_S)
    except OverflowError:
        return None


def _unavailable_state(key, name):
    """Data unavailable: the database was never reached, or the normal rating is unknown."""
    variant = _unavailable_variant()
    return CityState(
        key=key,
        name=name,
        code=variant.code,
        role=variant.role,
        label=variant.label,
        headline=variant.headline,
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
        late=variant,
    )


def decide_state(key, row, elapsed_s, *, never_had_data=False):
    """Decide one city's state from its single row (or None) and the elapsed server seconds."""
    name = _NAMES.get(key, key)

    if never_had_data:
        return _unavailable_state(key, name)

    if not isinstance(row, dict):
        row = {}
    if not row:
        return _late_state(key, name, row, None)

    # Effective age: the database age plus the time since this answer was read. A negative age
    # (clock skew upstream) counts as zero, the longer-lived reading of "how old is this".
    age_minutes = _number(row.get("age_minutes"))
    if age_minutes is None:
        effective_s = None
        age_s = None
    else:
        effective_s = max(0, age_minutes * 60 + elapsed_s)
        age_s = math.floor(effective_s)
    late_in_s = (
        0 if effective_s is None else max(0, math.floor(LATE_AFTER_S - effective_s))
    )
    if row.get("is_stale") is not False or late_in_s == 0:
        return _late_state(key, name, row, age_s)

    status = row.get("status")
    rating = _number(row.get("rating_amps"))
    normal = _normal_rating(row)
    reasons = ()

    if status == "fallback":
        code, role, label = "normal_in_use", "neutral", "Normal rating in use"
        headline, amps_line = "At normal rating", _normal_line(row)
        reasons = _reasons(row)
    elif status == "ok" and rating is not None and normal is not None:
        percent = whole_percent(rating, normal)
        if percent is None:
            # The table cannot place a rating whose change from normal cannot be shown.
            return _late_state(key, name, row, age_s)
        headline = headline_for_percent(percent)
        amps_line = f"{amps_display(rating)} per wire{_SEPARATOR}normal {amps_display(normal)}"
        if percent <= -1:
            code, role, label = "below_normal", "caution", "Below normal"
        else:
            code, role, label = "weather_based", "info", "Weather-based rating"
    elif normal is None:
        # The table cannot place this row and the normal rating is unknown (Open Question 2).
        return _unavailable_state(key, name)
    else:
        return _late_state(key, name, row, age_s)

    current_until = _current_until(parse_timestamp(row.get("valid_time")))

    return CityState(
        key=key,
        name=name,
        code=code,
        role=role,
        label=label,
        headline=headline,
        amps_line=amps_line,
        reasons=reasons,
        age_prefix="Updated",
        age_s=age_s,
        age_text=None,
        late_in_s=late_in_s,
        current_until_utc=current_until,
        is_provisional=row.get("is_provisional") is True,
        late=_late_variant(row),
    )
