"""Detail-only display formatting primitives for the city detail page.

Mirrors the house style of ``dlrcore.formatting``: ROUND_HALF_UP on ``Decimal`` (ties away from
zero), and every clock/date string built by hand from hour, minute and a month table -- no
platform date-format call (the AM/PM and no-pad directives depend on the locale or fail on
Windows). A
None/invalid input returns None so the template shows the missing-value dash, never "0".

The shared primitives (``amps_display``, ``whole_percent``, ``headline_for_percent``,
``central_time_display``, ``central_datetime_display``, ``parse_timestamp``) are NOT re-implemented
here; the view imports and reuses them from ``dlrcore.formatting``.
"""

from datetime import timezone
from decimal import ROUND_HALF_UP, Decimal

# A number at or beyond this size (either sign) is not a believable reading and counts as missing;
# the same guard dlrcore.formatting uses.
_MAGNITUDE_LIMIT = 10**9

_ONE = Decimal("1")

_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _to_decimal(value):
    """A finite, believable ``Decimal`` for an int or float, else None (bool is no number).

    The range comparison comes before any float work: a chained comparison is exact for a huge
    int and is false for NaN and both infinities, so one comparison covers all of them.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if not -_MAGNITUDE_LIMIT < value < _MAGNITUDE_LIMIT:
        return None
    return Decimal(str(value))


def _whole(value):
    """A believable number rounded half up to a whole int, else None."""
    number = _to_decimal(value)
    if number is None:
        return None
    return int(number.quantize(_ONE, rounding=ROUND_HALF_UP))


def fahrenheit_display(celsius):
    """Air temperature in whole Fahrenheit, e.g. 30 -> "86 °F"; None for a missing/invalid input."""
    number = _to_decimal(celsius)
    if number is None:
        return None
    fahrenheit = number * Decimal("9") / Decimal("5") + Decimal("32")
    return f"{int(fahrenheit.quantize(_ONE, rounding=ROUND_HALF_UP))} °F"


def mph_display(ms):
    """Wind speed in whole miles per hour, e.g. 5 -> "11 mph"; None for a missing/invalid input."""
    number = _to_decimal(ms)
    if number is None:
        return None
    mph = number * Decimal("2.23694")
    return f"{int(mph.quantize(_ONE, rounding=ROUND_HALF_UP))} mph"


def watts_display(wm2):
    """Solar radiation in whole W/m2 with a thousands separator, e.g. 612 -> "612 W/m²".

    None for a missing/invalid input.
    """
    whole = _whole(wm2)
    if whole is None:
        return None
    return f"{whole:,} W/m²"


def _clock(local):
    """12-hour clock built by hand, e.g. "9:00 PM" (no platform date-format call)."""
    meridiem = "AM" if local.hour < 12 else "PM"
    return f"{local.hour % 12 or 12}:{local.minute:02d} {meridiem}"


def utc_datetime_display(dt):
    """UTC date and time, built by hand, e.g. "Nov 27, 9:00 PM UTC"; None for a missing input.

    A naive datetime is taken as UTC. Mirrors ``central_datetime_display`` in structure but keeps
    the instant in UTC, which the Technical-details section shows beside Central Time (DET-06).
    """
    if dt is None:
        return None
    try:
        aware = dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)
        local = aware.astimezone(timezone.utc)
    except (AttributeError, OverflowError, ValueError):
        return None
    return f"{_MONTHS[local.month - 1]} {local.day}, {_clock(local)} UTC"
