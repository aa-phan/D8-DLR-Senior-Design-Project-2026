"""The history chart model: one city's ``city_rating`` rows turned into finished drawing data.

Pure Python. Nothing here imports Django; it reads only ``dlrcore.formatting``. The page and the
refresh endpoint both call ``build_history`` and the template only loops and prints, so the browser
computes no coordinate, scale, tick or path (D-14, DATA-07). Every number leaves this module as a
string (coordinates at fixed precision), so a template can never print a localised decimal.

One city's rows go in per call; nothing here combines cities (DATA-06).
"""

from datetime import timedelta

from dlrcore.formatting import (
    amps_display,
    central_time_display,
    headline_for_percent,
    parse_timestamp,
    whole_percent,
)

# The view always reads this many hours: one read serves both windows (D-24).
READ_HOURS = 168
# (key, hours, switch label). The 24-hour window is the default and comes first.
WINDOWS = (("24h", 24, "Last 24 hours"), ("7d", 168, "Last 7 days"))

# UI-SPEC Chart Contract, Geometry (viewBox 0 0 904 312).
VIEW_W = 904
VIEW_H = 312
PLOT_LEFT = 64
PLOT_RIGHT = 840
PLOT_TOP = 24
PLOT_BOTTOM = 240
PLOT_W = PLOT_RIGHT - PLOT_LEFT


def _number(value):
    """A coordinate as a fixed-precision string with no trailing zeros ("64", "75.5")."""
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def _instant(row):
    """The row's valid_time as an aware datetime, or None when it cannot be read."""
    return parse_timestamp(row.get("valid_time")) if isinstance(row, dict) else None


def sorted_rows(rows):
    """Readable rows, oldest first; a row with an unreadable time is dropped and the first row
    wins for a repeated instant."""
    keyed = []
    for row in rows or ():
        instant = _instant(row)
        if instant is not None:
            keyed.append((instant, row))
    keyed.sort(key=lambda pair: pair[0])
    out, seen = [], set()
    for instant, row in keyed:
        if instant in seen:
            continue
        seen.add(instant)
        out.append(row)
    return out


def window_rows(rows, hours):
    """The rows in a window: at or after the newest instant minus (hours - 1) hours.

    The window ends at the newest row, never at the wall clock (UI-SPEC Time axis).
    """
    ordered = sorted_rows(rows)
    if not ordered:
        return []
    start = _instant(ordered[-1]) - timedelta(hours=hours - 1)
    return [row for row in ordered if _instant(row) >= start]


def _rating(row):
    """The row's rating when it can be shown, else None."""
    value = row.get("rating_amps")
    return value if amps_display(value) is not None else None


def _percent_text(row):
    percent = whole_percent(row.get("rating_amps"), row.get("static_rating_amps"))
    return None if percent is None else headline_for_percent(percent)


def _window(key, hours, label, ordered):
    newest = _instant(ordered[-1])
    start = newest - timedelta(hours=hours - 1)
    rows = [row for row in ordered if _instant(row) >= start]

    slotted = []
    for row in rows:
        slot = round((_instant(row) - start).total_seconds() / 3600)
        rating = _rating(row)
        if rating is not None:
            slotted.append((slot, row, rating))

    ratings = [rating for _slot, _row, rating in slotted]
    low, high = (min(ratings), max(ratings)) if ratings else (0, 1)
    span = (high - low) or 1

    def x_of(slot):
        return PLOT_LEFT + slot * PLOT_W / (hours - 1)

    def y_of(rating):
        return PLOT_BOTTOM - (rating - low) / span * (PLOT_BOTTOM - PLOT_TOP)

    points, runs = [], []
    previous = None
    for slot, row, rating in slotted:
        x, y = _number(x_of(slot)), _number(y_of(rating))
        instant = _instant(row)
        time_text = central_time_display(instant)
        percent = _percent_text(row)
        label_text = f"{time_text}: {amps_display(rating)}"
        if percent is not None:
            label_text += f", {percent}"
        points.append(
            {"time": row["valid_time"], "state": "", "x": x, "y": y, "label": label_text}
        )
        if previous is not None and slot == previous + 1:
            runs[-1].append((x, y))
        else:
            runs.append([(x, y)])
        previous = slot

    segments = [
        {"d": "M" + " L".join(f"{x} {y}" for x, y in run), "role": "info"}
        for run in runs
        if len(run) > 1
    ]

    table_rows = []
    for row in reversed(rows):
        rating = _rating(row)
        table_rows.append(
            {
                "time": row["valid_time"],
                "time_text": central_time_display(_instant(row)),
                "rating": None if rating is None else amps_display(rating),
                "compared": None if rating is None else _percent_text(row),
            }
        )

    return {
        "key": key,
        "hours": hours,
        "label": label,
        "points": points,
        "segments": segments,
        "table_rows": table_rows,
    }


def build_history(rows, *, city_key, city_name):
    """The chart model for one city: has_rows, newest_valid_time, newest_text and two windows."""
    ordered = sorted_rows(rows)
    model = {
        "city_key": city_key,
        "city_name": city_name,
        "has_rows": bool(ordered),
        "newest_valid_time": None,
        "newest_text": None,
        "windows": [],
    }
    if not ordered:
        return model
    model["newest_valid_time"] = ordered[-1]["valid_time"]
    model["newest_text"] = central_time_display(_instant(ordered[-1]))
    model["windows"] = [_window(key, hours, label, ordered) for key, hours, label in WINDOWS]
    return model
