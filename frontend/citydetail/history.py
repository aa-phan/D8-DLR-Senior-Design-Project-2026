"""The history chart model: one city's ``city_rating`` rows turned into finished drawing data.

Pure Python. Nothing here imports Django; it reads only ``dlrcore.formatting`` and
``dlrcore.states``. The page and the refresh endpoint both call ``build_history`` and the template
only loops and prints, so the browser computes no coordinate, scale, tick or path (D-14, DATA-07).
Every number leaves this module as a string (coordinates at fixed precision with no trailing
zeros), so a template can never print a localised decimal. One city's rows go in per call; nothing
here combines cities (DATA-06). Labels are built by hand from the Central Time instant (month and
weekday tables, no locale-dependent date formatting; the platform directives fail on Windows).

Model interface (plans 02-04, 02-06 and 02-07 depend on these keys)
-------------------------------------------------------------------
``build_history(rows, *, city_key, city_name)`` returns a dict with ``city_key``, ``city_name``,
``has_rows``, ``newest_valid_time`` (the newest row's ``valid_time`` string, opaque, only ever
compared), ``newest_text`` ("2:00 PM CST") and ``windows``: a list of two dicts, 24 hours then
7 days (empty when there are no readable rows). A window dict has:

* ``key`` ("24h" / "7d"), ``hours``, ``label`` (the switch text), ``chart_label`` (the chart's
  ``aria-label`` with city and window), ``caption`` and ``gaps_text`` ("" when no gap).
* ``points``: one per row with a rating value, oldest first. A point has ``time`` (the row's
  ``valid_time``), ``state`` (``weather_based``, ``below_normal``, ``normal_in_use`` or "" when
  the card's rule cannot place the hour), ``x``, ``y``, ``label`` (its ``aria-label``),
  ``hit`` (``x``, ``width``: the hour slot clipped to the plot, tiling the plot with no gap) and
  ``tip`` (``x``, ``y``, ``width``, ``height`` and ordered ``lines``, each ``text``, ``kind``
  "label", "body" or "note", and ``missing`` true when the text is the "No data" stand-in).
* ``segments``: ``d`` (an SVG path) and ``role`` ("info", "caution" or "neutral"), one run of
  consecutive hours per role, never joined across a gap. ``normal_segments``: ``d`` only, the
  dashed normal-rating line broken at gaps. ``normal_label``: ``x`` and two ``lines`` (``text``,
  ``y``) or None.
* ``shading``: ``x``, ``y``, ``width``, ``height`` rectangles for Normal rating in use runs.
* ``markers``: "Settings changed" lines with ``x``, ``time``, ``label``, ``labelled``,
  ``label_x`` and ``anchor`` ("start" or "end").
* ``archive``: ``x``, ``y``, ``width``, ``height`` strips for origin backfill runs; ``archive_label``
  (``x``, ``y``, ``text``) once, at the leftmost run, or None.
* ``gridlines`` (``y``, ``label``), ``ticks`` (``x``, ``label_x``, ``anchor``, ``row1``, ``row2``;
  ``row2`` is "" where there is no second line) and ``dots`` (``x``, ``y``, ``role``, ``kind``).
  A point gets at most one dot, the first kind that applies: "isolated" (no neighbour either
  side), "end" (the newest point) or "below" (Below normal).
* ``table_rows``: newest first, one per row in the window (also rows with no rating). Each has
  ``time``, ``time_text``, ``rating`` and ``compared`` (None when missing), ``state_text`` (None
  when the hour cannot be placed) and ``extra`` (the "Settings changed this hour" / "Archive"
  second line, or None).
"""

import math
from datetime import timedelta

from dlrcore.formatting import (
    CENTRAL,
    amps_display,
    central_time_display,
    headline_for_percent,
    parse_timestamp,
    whole_percent,
)
from dlrcore.states import decide_state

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
PLOT_H = PLOT_BOTTOM - PLOT_TOP
ARCHIVE_TOP = PLOT_BOTTOM
ARCHIVE_H = 24
ARCHIVE_BASELINE = 256
NORMAL_LABEL_X = 848
NORMAL_LABEL_LINE_H = 16

# Axis (UI-SPEC "Amps axis"): steps, gridline count and spacing.
AXIS_STEPS = (50, 100, 200, 250, 500, 1000)
AXIS_MIN_SPAN = 150
AXIS_MIN_LINES = 4
AXIS_MAX_LINES = 6
AXIS_MIN_GAP_PX = 36

# Tooltip (UI-SPEC Component Contract): size, offset and the room each size needs.
TIP_W = 200
TIP_H = 112
TIP_H_NOTE = 136
TIP_OFFSET = 8

# Label width estimate for the edge clamp and the marker overlap rule (px per character).
CHAR_W = 8
LABEL_EDGE_SLACK = 8
MARKER_LABEL = "Settings changed"
MARKER_FLIP_WITHIN = 128
MARKER_LABEL_OFFSET = 8

NO_DATA = "No data"
SETTINGS_NOTE = "Settings changed this hour"
ARCHIVE_NOTE = "Archive"
NOTE_JOINER = " · "

_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")

# The states the chart draws; any other decide_state code means "cannot be placed".
_STATE_TEXT = {
    "weather_based": "Weather-based rating",
    "below_normal": "Below normal",
    "normal_in_use": "Normal rating in use",
}
_STATE_ROLE = {"weather_based": "info", "below_normal": "caution", "normal_in_use": "neutral"}
_NEUTRAL = "neutral"

_EL_PASO_SENTENCE = (
    " El Paso is on Mountain Time; this page uses Central Time so cities can be compared."
)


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


def hour_state(city_key, row):
    """The state the card would show for this row, or None when it cannot be placed.

    History rows carry no age or stale flag, so ``decide_state`` gets synthetic freshness (age 0,
    not stale); without it every hour would read as Data late. One rule, no copy of the card's
    -1% threshold (RESEARCH Pitfall 3).
    """
    synthetic = {**row, "age_minutes": 0, "is_stale": False}
    code = decide_state(city_key, synthetic, 0).code
    return code if code in _STATE_TEXT else None


def settings_changes(rows):
    """One flag per row (ascending, the full read): True at the first hour whose settings differ.

    ``config_fingerprint`` is compared with the previous row; the two model hashes are compared
    with the last known value. A NULL on any of them neither triggers a marker nor resets the
    comparison (UI-SPEC Marks, Open Item 5; RESEARCH Pitfall 6).
    """
    last = {"config_fingerprint": None, "forecast_model_sha256": None, "anomaly_model_sha256": None}
    flags = []
    for row in rows:
        changed = False
        for column, known in last.items():
            value = row.get(column)
            if value is None:
                continue
            if known is not None and value != known:
                changed = True
            last[column] = value
        flags.append(changed)
    return flags


def nice_axis(values, min_span=AXIS_MIN_SPAN):
    """``(low, high, step, lines)`` clean tick values around ``values`` (UI-SPEC "Amps axis").

    Pad the range by 5%, widen a flat series to ``min_span`` amps, then take the first step of
    50, 100, 200, 250, 500, 1,000 that gives 4 to 6 gridlines at least 36 px apart.
    """
    low, high = min(values), max(values)
    pad = 0.05 * (high - low)
    low, high = low - pad, high + pad
    if high - low < min_span:
        middle = (high + low) / 2
        low, high = middle - min_span / 2, middle + min_span / 2
    best = None
    for step in AXIS_STEPS:
        start, end = math.floor(low / step) * step, math.ceil(high / step) * step
        lines = round((end - start) / step) + 1
        if (
            AXIS_MIN_LINES <= lines <= AXIS_MAX_LINES
            and PLOT_H / (lines - 1) >= AXIS_MIN_GAP_PX
        ):
            return start, end, step, lines
        if best is None or abs(lines - 5) < abs(best[3] - 5):
            best = (start, end, step, lines)
    return best


def _usable(value):
    """The value as a float when it is a believable number the page can show, else None."""
    return float(value) if amps_display(value) is not None else None


def _time_text(instant):
    return central_time_display(instant) or NO_DATA


def _percent_text(rating, normal):
    percent = whole_percent(rating, normal)
    return None if percent is None else headline_for_percent(percent)


def _runs(items):
    """Split items (each with a ``slot``) into runs of consecutive hour slots."""
    runs = []
    for item in items:
        if runs and item["slot"] == runs[-1][-1]["slot"] + 1:
            runs[-1].append(item)
        else:
            runs.append([item])
    return runs


def _path(coords):
    first, rest = coords[0], coords[1:]
    return f"M{_number(first[0])} {_number(first[1])}" + "".join(
        f" L{_number(x)} {_number(y)}" for x, y in rest
    )


def _abbreviations(instants):
    names = {instant.astimezone(CENTRAL).tzname() for instant in instants}
    if {"CST", "CDT"} <= names:
        return "CST and CDT"
    return next(iter(names)) if len(names) == 1 else "CST"


def _slot_edges(x, step):
    """The hour slot around x, clipped to the plot: (left, right)."""
    return max(PLOT_LEFT, x - step / 2), min(PLOT_RIGHT, x + step / 2)


def _tick_anchor(x, text_width):
    half = text_width / 2
    if x - half < PLOT_LEFT - LABEL_EDGE_SLACK:
        return "start", PLOT_LEFT
    if x + half > PLOT_RIGHT + LABEL_EDGE_SLACK:
        return "end", PLOT_RIGHT
    return "middle", x


def _hour_label(hour):
    return f"{hour % 12 or 12} {'AM' if hour < 12 else 'PM'}"


def _date_label(local):
    return f"{_MONTHS[local.month - 1]} {local.day}"


def _ticks(start, hours, x_of):
    """Ticks chosen by converting each hourly instant to Central Time (UI-07, Pitfall 4)."""
    short = hours <= 24
    ticks = []
    for slot in range(hours):
        local = (start + timedelta(hours=slot)).astimezone(CENTRAL)
        if short:
            if local.hour % 3 != 0:
                continue
            row1 = _hour_label(local.hour)
            row2 = _date_label(local) if (not ticks or local.hour == 0) else ""
        else:
            if local.hour != 0:
                continue
            row1, row2 = _date_label(local), _WEEKDAYS[local.weekday()]
        x = x_of(slot)
        anchor, label_x = _tick_anchor(x, CHAR_W * max(len(row1), len(row2)))
        ticks.append(
            {
                "x": _number(x),
                "label_x": _number(label_x),
                "anchor": anchor,
                "row1": row1,
                "row2": row2,
            }
        )
    return ticks


def _tip_geometry(px, py, height):
    """Tooltip box position: 8 px above the point (below when the room is short), 8 px right
    (left when it would pass the right edge of the drawing)."""
    below = py < TIP_OFFSET + height
    y = py + TIP_OFFSET if below else py - TIP_OFFSET - height
    x = px + TIP_OFFSET
    if x + TIP_W > VIEW_W:
        x = px - TIP_OFFSET - TIP_W
    return x, y


def _marker_spans(x):
    """(anchor, label_x, left, right) for a marker label at ``x`` (flipped near the right edge)."""
    width = CHAR_W * len(MARKER_LABEL)
    if PLOT_RIGHT - x <= MARKER_FLIP_WITHIN:
        label_x = x - MARKER_LABEL_OFFSET
        return "end", label_x, label_x - width, label_x
    label_x = x + MARKER_LABEL_OFFSET
    return "start", label_x, label_x, label_x + width


def _window(key, hours, label, ordered, changes, *, city_key, city_name):
    newest = _instant(ordered[-1])
    start = newest - timedelta(hours=hours - 1)
    first = len(ordered) - len(window_rows(ordered, hours))
    step = PLOT_W / (hours - 1)

    def x_of(slot):
        return PLOT_LEFT + slot * step

    entries = []
    for offset, row in enumerate(ordered[first:]):
        instant = _instant(row)
        slot = min(hours - 1, max(0, round((instant - start).total_seconds() / 3600)))
        rating = _usable(row.get("rating_amps"))
        normal = _usable(row.get("static_rating_amps"))
        state = hour_state(city_key, row)
        notes = []
        if changes[first + offset]:
            notes.append(SETTINGS_NOTE)
        if row.get("origin") == "backfill":
            notes.append(ARCHIVE_NOTE)
        entries.append(
            {
                "row": row,
                "instant": instant,
                "slot": slot,
                "x": x_of(slot),
                "rating": rating,
                "normal": normal,
                "state": state,
                "role": _STATE_ROLE.get(state, _NEUTRAL),
                "changed": changes[first + offset],
                "archive": row.get("origin") == "backfill",
                "extra": NOTE_JOINER.join(notes) if notes else None,
            }
        )

    # Axis: every rating and normal rating in the window, padded and widened to clean values.
    values = [v for e in entries for v in (e["rating"], e["normal"]) if v is not None]
    axis = nice_axis(values) if values else None

    def y_of(value):
        low, high = axis[0], axis[1]
        return PLOT_BOTTOM - (value - low) / (high - low) * PLOT_H

    gridlines = []
    if axis is not None:
        low, _high, axis_step, line_count = axis
        for index in range(line_count):
            value = low + index * axis_step
            gridlines.append({"y": _number(y_of(value)), "label": f"{value:,}"})

    # Points: one per row with a rating value.
    marked = [e for e in entries if e["rating"] is not None]
    for entry in marked:
        entry["y"] = y_of(entry["rating"])
    runs = _runs(marked)
    isolated = {id(run[0]) for run in runs if len(run) == 1}

    points = []
    for entry in marked:
        row = entry["row"]
        amps = amps_display(entry["rating"])
        percent = _percent_text(entry["rating"], row.get("static_rating_amps"))
        state_text = _STATE_TEXT.get(entry["state"])
        time_text = _time_text(entry["instant"])
        lines = [
            {"text": time_text, "kind": "label", "missing": False},
            {"text": amps, "kind": "label", "missing": False},
            {"text": percent or NO_DATA, "kind": "body", "missing": percent is None},
            {"text": state_text or NO_DATA, "kind": "body", "missing": state_text is None},
        ]
        if entry["extra"]:
            lines.append({"text": entry["extra"], "kind": "note", "missing": False})
        height = TIP_H_NOTE if entry["extra"] else TIP_H
        tip_x, tip_y = _tip_geometry(entry["x"], entry["y"], height)
        left, right = _slot_edges(entry["x"], step)
        points.append(
            {
                "time": row["valid_time"],
                "state": entry["state"] or "",
                "x": _number(entry["x"]),
                "y": _number(entry["y"]),
                "label": f"{time_text}: {amps}, {percent or NO_DATA}, {state_text or NO_DATA}",
                "hit": {"x": _number(left), "width": _number(right - left)},
                "tip": {
                    "x": _number(tip_x),
                    "y": _number(tip_y),
                    "width": str(TIP_W),
                    "height": str(height),
                    "lines": lines,
                },
            }
        )

    # Rating segments: runs of consecutive hours, each edge in the later point's role.
    segments = []
    for run in runs:
        role, coords = None, []
        for before, after in zip(run, run[1:]):
            if after["role"] != role:
                if coords:
                    segments.append({"d": _path(coords), "role": role})
                role, coords = after["role"], [(before["x"], before["y"])]
            coords.append((after["x"], after["y"]))
        if coords:
            segments.append({"d": _path(coords), "role": role})

    # Dots: one per point at most (isolated, then end, then below).
    dots = []
    for entry in marked:
        if id(entry) in isolated:
            kind = "isolated"
        elif entry is marked[-1]:
            kind = "end"
        elif entry["state"] == "below_normal":
            kind = "below"
        else:
            continue
        dots.append(
            {"x": _number(entry["x"]), "y": _number(entry["y"]), "role": entry["role"], "kind": kind}
        )

    # The dashed normal-rating line: broken wherever the rating line is, and where the normal
    # rating is missing.
    with_normal = [e for e in marked if e["normal"] is not None]
    normal_segments = [
        {"d": _path([(e["x"], y_of(e["normal"])) for e in run])}
        for run in _runs(with_normal)
        if len(run) > 1
    ]
    normal_label = None
    if with_normal:
        middle = y_of(with_normal[-1]["normal"])
        normal_label = {
            "x": str(NORMAL_LABEL_X),
            "lines": [
                {"text": "Normal", "y": _number(middle - NORMAL_LABEL_LINE_H / 4)},
                {"text": "rating", "y": _number(middle + NORMAL_LABEL_LINE_H * 3 / 4)},
            ],
        }

    # Shading for Normal rating in use runs (whole hour slots).
    shading = []
    for run in _runs([e for e in marked if e["state"] == "normal_in_use"]):
        left = _slot_edges(run[0]["x"], step)[0]
        right = _slot_edges(run[-1]["x"], step)[1]
        shading.append(
            {
                "x": _number(left),
                "y": str(PLOT_TOP),
                "width": _number(right - left),
                "height": str(PLOT_H),
            }
        )

    # Settings changed markers; a later label that would overlap an earlier one is dropped.
    markers, taken = [], []
    for entry in entries:
        if not entry["changed"]:
            continue
        anchor, label_x, left, right = _marker_spans(entry["x"])
        labelled = not any(left < other_right and other_left < right for other_left, other_right in taken)
        if labelled:
            taken.append((left, right))
        markers.append(
            {
                "x": _number(entry["x"]),
                "time": entry["row"]["valid_time"],
                "label": MARKER_LABEL,
                "labelled": labelled,
                "label_x": _number(label_x),
                "anchor": anchor,
            }
        )

    # Archive strips (origin backfill) and a single label at the leftmost.
    archive, archive_label = [], None
    for run in _runs([e for e in entries if e["archive"]]):
        left = _slot_edges(run[0]["x"], step)[0]
        right = _slot_edges(run[-1]["x"], step)[1]
        archive.append(
            {
                "x": _number(left),
                "y": str(ARCHIVE_TOP),
                "width": _number(right - left),
                "height": str(ARCHIVE_H),
            }
        )
        if archive_label is None:
            archive_label = {
                "x": _number(left + 8),
                "y": str(ARCHIVE_BASELINE),
                "text": ARCHIVE_NOTE,
            }

    instants = [start + timedelta(hours=slot) for slot in range(hours)]
    caption = (
        f"Amps per wire, one point per hour. Times in Central Time ({_abbreviations(instants)})."
    )
    if city_key == "EL_PASO":
        caption += _EL_PASO_SENTENCE

    missing = hours - len({e["slot"] for e in marked})
    if missing == 0:
        gaps_text = ""
    else:
        unit = "hour" if missing == 1 else "hours"
        gaps_text = f"No rating for {missing} {unit} in this window."

    table_rows = []
    for entry in reversed(entries):
        shown = entry["rating"] is not None
        table_rows.append(
            {
                "time": entry["row"]["valid_time"],
                "time_text": _time_text(entry["instant"]),
                "rating": amps_display(entry["rating"]) if shown else None,
                "compared": (
                    _percent_text(entry["rating"], entry["row"].get("static_rating_amps"))
                    if shown
                    else None
                ),
                "state_text": _STATE_TEXT.get(entry["state"]),
                "extra": entry["extra"],
            }
        )

    name = str(city_name) if city_name else "this city"
    return {
        "key": key,
        "hours": hours,
        "label": label,
        "chart_label": (
            f"Rating history chart for {name}, {label.lower()}. Use the left and right arrow "
            "keys to move between hours, or open Show as table."
        ),
        "caption": caption,
        "gaps_text": gaps_text,
        "points": points,
        "segments": segments,
        "normal_segments": normal_segments,
        "normal_label": normal_label,
        "shading": shading,
        "markers": markers,
        "archive": archive,
        "archive_label": archive_label,
        "gridlines": gridlines,
        "ticks": _ticks(start, hours, x_of),
        "dots": dots,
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
    model["newest_text"] = _time_text(_instant(ordered[-1]))
    # Markers are computed on the full read before slicing, so the first point of a window is
    # compared with the row before it (RESEARCH Pitfall 6).
    changes = settings_changes(ordered)
    model["windows"] = [
        _window(key, hours, label, ordered, changes, city_key=city_key, city_name=city_name)
        for key, hours, label in WINDOWS
    ]
    return model
