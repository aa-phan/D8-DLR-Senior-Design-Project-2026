"""Display formatting shared by every page and the JSON payload.

Rounding is always ROUND_HALF_UP on ``Decimal`` (ties go away from zero);
``format(x, ",.0f")`` is half-even and is not used.
"""

from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

CENTRAL = ZoneInfo("America/Chicago")

_ONE = Decimal("1")


def _to_decimal(value):
    """A finite Decimal for an int, float or Decimal, else None (bool is not a number)."""
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        return None
    number = Decimal(str(value))
    return number if number.is_finite() else None


def amps_display(value):
    """Whole amps with a thousands separator, e.g. 2150.4 -> "2,150 A"; None if not a number."""
    number = _to_decimal(value)
    if number is None:
        return None
    return f"{int(number.quantize(_ONE, rounding=ROUND_HALF_UP)):,} A"


def whole_percent(rating, normal):
    """Whole percent of ``rating`` above (positive) or below (negative) ``normal``."""
    change = (Decimal(str(rating)) / Decimal(str(normal)) - 1) * 100
    return int(change.quantize(_ONE, rounding=ROUND_HALF_UP))


def headline_for_percent(percent):
    """The ch. 5.2 headline: "+18% above normal", "Same as normal" or "12% below normal"."""
    if percent > 0:
        return f"+{percent}% above normal"
    if percent < 0:
        return f"{abs(percent)}% below normal"
    return "Same as normal"


def parse_timestamp(value):
    """An aware datetime from an ISO 8601 string, or None.

    Accepts "+00:00", a trailing "Z" and fractional seconds; a missing offset means UTC.
    """
    if not isinstance(value, str):
        return None
    text = value[:-1] + "+00:00" if value.endswith(("Z", "z")) else value
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=timezone.utc)


def central_datetime_display(dt):
    """Placeholder until the GREEN step of this task."""
    return None


def age_phrase(minutes):
    """Placeholder until the GREEN step of this task."""
    return None


def age_words(minutes):
    """Placeholder until the GREEN step of this task."""
    return None


def lead_phrase(seconds):
    """Placeholder until the GREEN step of this task."""
    return None


def central_time_display(dt):
    """Central Time, 12-hour, e.g. "2:00 PM CST".

    Built by hand: ``%p`` is locale-dependent and ``%-I`` fails on Windows.
    """
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    local = dt.astimezone(CENTRAL)
    meridiem = "AM" if local.hour < 12 else "PM"
    return f"{local.hour % 12 or 12}:{local.minute:02d} {meridiem} {local.tzname()}"
