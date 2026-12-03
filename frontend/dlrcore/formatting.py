"""Display formatting shared by every page and the JSON payload.

Rounding is always ROUND_HALF_UP on ``Decimal`` (ties go away from zero);
``format(x, ",.0f")`` is half-even and is not used.

Every clock string is built by hand from hour, minute and a month table. The platform
date-format directives for the AM/PM marker and for a day or hour without padding depend on
the locale or fail on Windows, so no date-format call is made in this module. Time zone data
comes from ``zoneinfo`` with the pinned ``tzdata`` package, which Windows needs.
"""

import math
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

CENTRAL = ZoneInfo("America/Chicago")

_ONE = Decimal("1")

# A number at or beyond this size, either sign, is not a believable rating, age or lead time
# and counts as missing; below it Decimal quantize (28 digits) and float arithmetic cannot overflow.
MAGNITUDE_LIMIT = 10**9

_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _usable(value):
    """The value when it is a non-bool int or float strictly inside the magnitude limit, else None.

    The range comparison comes before any ``math.isfinite`` call or float conversion: a chained
    comparison is exact for a huge int (``math.isfinite(10**400)`` raises OverflowError) and is
    false for NaN and both infinities, so one comparison covers all of them.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return value if -MAGNITUDE_LIMIT < value < MAGNITUDE_LIMIT else None


def _to_decimal(value):
    """A finite, believable Decimal for an int, float or Decimal, else None (bool is no number)."""
    if isinstance(value, Decimal):
        if not value.is_finite() or not -MAGNITUDE_LIMIT < value < MAGNITUDE_LIMIT:
            return None
        return value
    usable = _usable(value)
    return None if usable is None else Decimal(str(usable))


def _whole(value):
    """A believable number rounded down to a whole number, never below zero; else None."""
    usable = _usable(value)
    if usable is None:
        return None
    return max(0, math.floor(usable))


def amps_display(value):
    """Whole amps with a thousands separator, e.g. 2150.4 -> "2,150 A"; None if not a number."""
    number = _to_decimal(value)
    if number is None:
        return None
    return f"{int(number.quantize(_ONE, rounding=ROUND_HALF_UP)):,} A"


def whole_percent(rating, normal):
    """Whole percent of ``rating`` above (positive) or below (negative) ``normal``.

    None when either value is unusable (not a believable number), when ``normal`` is zero, or
    when the result is absurd (a magnitude at or beyond MAGNITUDE_LIMIT). It never raises.
    """
    rating_number = _to_decimal(rating)
    normal_number = _to_decimal(normal)
    if rating_number is None or normal_number is None or normal_number == 0:
        return None
    try:
        change = (rating_number / normal_number - 1) * 100
        if not -MAGNITUDE_LIMIT < change < MAGNITUDE_LIMIT:
            return None
        return int(change.quantize(_ONE, rounding=ROUND_HALF_UP))
    except ArithmeticError:  # decimal.InvalidOperation is one
        return None


def headline_for_percent(percent):
    """The ch. 5.2 headline: "+18% above normal", "Same as normal" or "12% below normal"."""
    if percent > 0:
        return f"+{percent}% above normal"
    if percent < 0:
        return f"{abs(percent)}% below normal"
    return "Same as normal"


def split_headline(headline):
    """Split a headline into ``(figure, words)``: "+18% above normal" -> ("+18%", "above normal").

    D-08: the split is the server's, so the browser never cuts a phrase.
    ``headline_for_percent`` stays the one writer of the wording. A headline whose first token
    is not a percentage ("Same as normal", "At normal rating", "Use normal rating") is word
    only: it comes back whole with ``None`` as the words. It never raises, for any input.
    """
    if not isinstance(headline, str):
        return (headline, None)
    figure, separator, words = headline.partition(" ")
    if separator and figure.endswith("%") and words:
        return (figure, words)
    return (headline, None)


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


def _central(dt):
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(CENTRAL)


def _clock(local):
    meridiem = "AM" if local.hour < 12 else "PM"
    return f"{local.hour % 12 or 12}:{local.minute:02d} {meridiem} {local.tzname()}"


def central_time_display(dt):
    """Central Time, 12-hour, e.g. "2:00 PM CST" (a naive datetime is taken as UTC).

    None when the time cannot be shown in Central Time (either end of the datetime range).
    """
    try:
        return _clock(_central(dt))
    except OverflowError:
        return None


def central_datetime_display(dt):
    """Central Time with the date, e.g. "Nov 27, 3:00 PM CST" (no zero before the day).

    None when the time cannot be shown in Central Time (either end of the datetime range).
    """
    try:
        local = _central(dt)
    except OverflowError:
        return None
    return f"{_MONTHS[local.month - 1]} {local.day}, {_clock(local)}"


def _plural(count, unit):
    return f"{count} {unit}" if count == 1 else f"{count} {unit}s"


def _short_span(minutes):
    """Whole minutes as "45 min", "6 h 30 min" or "1 d 2 h" (minutes dropped from a day on)."""
    if minutes < 60:
        return f"{minutes} min"
    if minutes < 1440:
        hours, rest = divmod(minutes, 60)
        return f"{hours} h" if rest == 0 else f"{hours} h {rest} min"
    days, rest = divmod(minutes, 1440)
    hours = rest // 60
    return f"{days} d" if hours == 0 else f"{days} d {hours} h"


def _spoken_span(minutes):
    """The same span in words for screen readers: "3 hours 10 minutes"."""
    if minutes < 60:
        return _plural(minutes, "minute")
    if minutes < 1440:
        hours, rest = divmod(minutes, 60)
        words = _plural(hours, "hour")
        return words if rest == 0 else f"{words} {_plural(rest, 'minute')}"
    days, rest = divmod(minutes, 1440)
    hours = rest // 60
    words = _plural(days, "day")
    return words if hours == 0 else f"{words} {_plural(hours, 'hour')}"


def age_phrase(minutes):
    """UI-SPEC age phrase for whole minutes: "just now", "12 min ago", "3 h 10 min ago".

    The browser script implements the same algorithm; both read age_phrase_vectors.json.
    None, a non-number or NaN gives None (the page shows the missing-value dash).
    """
    whole = _whole(minutes)
    if whole is None:
        return None
    return "just now" if whole == 0 else f"{_short_span(whole)} ago"


def age_words(minutes):
    """The age phrase for a screen reader: "3 hours 10 minutes ago"."""
    whole = _whole(minutes)
    if whole is None:
        return None
    return "just now" if whole == 0 else f"{_spoken_span(whole)} ago"


def lead_phrase(seconds):
    """How far ahead a time is: "in 45 min", "in 6 h 30 min", "in under 1 min"."""
    whole = _whole(seconds)
    if whole is None:
        return None
    minutes = whole // 60
    return "in under 1 min" if minutes == 0 else f"in {_short_span(minutes)}"
