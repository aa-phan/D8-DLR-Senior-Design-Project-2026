"""Value-match checker (D-09, SW-F12, ROADMAP Phase 3 success criterion 1).

It answers one question: does every value the dashboard shows equal what the raw database row
says it should be? Three parts do the work:

* the ORACLE turns a raw ``latest_rating`` or ``day_ahead_upcoming`` row into the text an
  operator should see, using only the requirement text (DASHBOARD-REQUIREMENTS ch. 5.2 to 5.5
  and 6.5, COLUMN-GUIDE ch. 3, the Phase 1 and 2 UI contracts);
* the COLLECTOR reads what the browser actually shows, slot by slot, with ``innerText`` on the
  elements that are visible (the raw-text reader joins words without a space and also returns
  the text of hidden slots, so it is never used);
* the COMPARER reports every field as MATCH, MISMATCH, INDETERMINATE or UNCLAIMED.

Independence rule (RESEARCH Pitfall 1): this module imports only the standard library. It never
imports ``dlrcore.states``, ``dlrcore.formatting``, ``dlrcore.payload`` or ``dlrcore.views``,
because a checker that agrees with the code it checks proves nothing. A test parses this file
with ``ast`` and fails on any import from ``dlrcore``.

Verdicts:

* MATCH          the displayed text equals the expected text;
* MISMATCH       it differs, or a value is shown that should not be, or is missing;
* INDETERMINATE  the seconds the server held the rows (the Bracket) allow two different answers,
                 for example an age that straddles a whole minute or the 90-minute boundary:
                 rerun, never a pass and never a fail;
* UNCLAIMED      a visible ``data-slot`` the oracle does not know. It counts as a failure, so
                 "zero mismatches" cannot hide an unchecked value (Pattern 3).

Text is compared after collapsing runs of ASCII white space to one space and nothing else: the
middle dot U+00B7, the thousands comma, the percent sign and the CST or CDT label are exact.
"""

import math
import re
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

CENTRAL = ZoneInfo("America/Chicago")
LATE_AFTER_S = 5400  # a rating is late once its effective age reaches 90 minutes (FRESH-02)
FORECAST_ROW_LIMIT = 4  # the Forecast page shows at most four rows (UI-SPEC E6)
CACHE_GUARD_S = 100  # the data layer re-reads after 120 s; a run must finish well inside that
MAGNITUDE_LIMIT = 10**9  # a number this large counts as missing

# Fixed card order of the overview (OVR-01) and the display names.
CITIES = (
    ("AUSTIN", "Austin"),
    ("CORPUS_CHRISTI", "Corpus Christi"),
    ("MIDLAND", "Midland"),
    ("EL_PASO", "El Paso"),
)
CITY_ORDER = tuple(key for key, _ in CITIES)

MATCH = "MATCH"
MISMATCH = "MISMATCH"
INDETERMINATE = "INDETERMINATE"
UNCLAIMED = "UNCLAIMED"
VERDICTS = (MATCH, MISMATCH, INDETERMINATE, UNCLAIMED)
NOT_SHOWN = "(not shown)"
DEPENDS_ON_TIME = "(depends on elapsed time)"

DOT = "\u00b7"  # the middle dot between the two parts of the amps line (HEAD-01, LBL-01)
DASH = "\u2014"  # the missing-value dash (UI-08)
# UI-08: a missing value shows a dash, with "No data" for hover and for screen readers. The
# screen-reader words are part of the slot's rendered text.
MISSING_TEXT = f"{DASH} No data"
ESTIMATE_LABEL = f"Model estimate {DOT} not a verified line limit"  # LBL-01
NO_ROW_TEXT = "No rating received yet"  # UI-15
BANNER_TAIL = "Ratings below are from the last successful update."

# Slots the comparer does not claim, listed by name in every report (never skipped silently).
EXCLUDED_SLOTS = {
    "announcer": "screen-reader text kept off screen (sr-only); not a displayed value",
    "placeholder": "grey loading bar with no text; visible only in the Loading state",
}

# State table (ch. 5.2, STA-01, UI-05, state badge icons): code -> (role, label, icon).
STATE_TABLE = {
    "weather_based": ("info", "Weather-based rating", "info"),
    "below_normal": ("caution", "Below normal", "down"),
    "normal_in_use": ("neutral", "Normal rating in use", "equal"),
    "data_late": ("caution", "Data late", "clock"),
    "data_unavailable": ("caution", "Data unavailable", "clock"),
}
# Summary wording (02-UI-SPEC copywriting contract): the order of the count line and the words,
# then the order of the second line that names cities.
SUMMARY_COUNT = (
    ("weather_based", "weather-based"),
    ("below_normal", "below normal"),
    ("normal_in_use", "normal rating in use"),
    ("data_late", "data late"),
    ("data_unavailable", "data unavailable"),
)
SUMMARY_NAMED = (("data_late", "Data late"), ("below_normal", "Below normal"))

# Plain reasons for the safety-check codes (STA-03, COLUMN-GUIDE ch. 3) in check order.
REASON_TEXT = (
    ("G1", "Weather sensor did not report in time"),
    ("G2", "Weather data link was lost"),
    ("G3", "A weather reading was outside believable limits"),
    ("G4", "The calculated rating was outside the believable range"),
    ("G6", "An automatic check found the reading unusual, or could not run"),
)
STATION_UNREACHABLE = "No weather station could be reached"
UNKNOWN_CHECK = "A safety check failed"
REASON_NOT_RECORDED = "Reason not recorded"

_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")

# The slots each kind of city block carries (overview card, History panel).
CARD_LEAVES = (
    "label", "provisional", "headline-figure", "headline-words", "amps", "amps-missing", "age",
    "age-missing", "until-time", "reasons-label", "reason",
)
CARD_ORDER = (
    "label", "provisional", "badge", "headline", "headline-figure", "headline-words", "amps",
    "amps-missing", "age", "age-missing", "until", "until-time", "reasons", "reasons-label",
    "reason-list", "reason",
)
PANEL_LEAVES = ("label", "headline", "amps", "amps-missing", "age", "age-missing",
                "reasons-label", "reason")
PANEL_ORDER = ("label", "badge", "headline", "amps", "amps-missing", "age", "age-missing",
               "reasons", "reasons-label", "reason-list", "reason")
PAGE_SLOTS = ("summary-count", "summary-named", "banner", "banner-time")

FORECAST_HEADERS = (
    "Time (Central Time)", "Predicted (A per wire)", "Range low (A per wire)",
    "Range high (A per wire)", "Time from now",
)
FORECAST_NOTE = "Planning estimate, not validated. Does not affect the current rating."


# --------------------------------------------------------------------------------------------
# Oracle: numbers, clock and wording restated from the requirement text
# --------------------------------------------------------------------------------------------


def _num(value):
    """A believable number or None (bool, text, NaN, infinity and huge values are missing)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value if -MAGNITUDE_LIMIT < value < MAGNITUDE_LIMIT else None


def half_up(value):
    """Round to a whole number, ties away from zero (UI-06 "half up"; never ``round``)."""
    return int(Decimal(str(value)).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def amps_text(value):
    """Whole amps with a thousands separator and the unit: "2,150 A" (UI-06)."""
    return f"{half_up(value):,} A"


def parse_iso(value):
    """An aware datetime from an ISO 8601 string (a trailing Z allowed), or None."""
    if not isinstance(value, str):
        return None
    text = value[:-1] + "+00:00" if value.endswith(("Z", "z")) else value
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=timezone.utc)


def clock_text(moment):
    """Central Time on a 12-hour clock with the zone's own abbreviation: "2:30 PM CST" (UI-07)."""
    local = moment.astimezone(CENTRAL)
    meridiem = "AM" if local.hour < 12 else "PM"
    return f"{local.hour % 12 or 12}:{local.minute:02d} {meridiem} {local.tzname()}"


def datetime_text(moment):
    """Central Time with the date: "Nov 27, 3:00 PM CST" (Forecast time cell)."""
    local = moment.astimezone(CENTRAL)
    return f"{_MONTHS[local.month - 1]} {local.day}, {clock_text(moment)}"


def until_text(valid_time):
    """"Current until" time: the row's valid time plus 90 minutes, in Central Time (FRESH-01)."""
    moment = parse_iso(valid_time)
    if moment is None:
        return None
    try:
        return clock_text(moment + timedelta(seconds=LATE_AFTER_S))
    except OverflowError:
        return None


def span_text(minutes):
    """Whole minutes as "45 min", "6 h 30 min" or "1 d 2 h" (minutes dropped from a day on)."""
    if minutes < 60:
        return f"{minutes} min"
    if minutes < 1440:
        hours, rest = divmod(minutes, 60)
        return f"{hours} h" if rest == 0 else f"{hours} h {rest} min"
    days, rest = divmod(minutes, 1440)
    hours = rest // 60
    return f"{days} d" if hours == 0 else f"{days} d {hours} h"


def age_text(minutes):
    """The age phrase for whole minutes: "just now", "12 min ago", "1 h 31 min ago" (FRESH-01)."""
    return "just now" if minutes < 1 else f"{span_text(minutes)} ago"


def lead_text(minutes):
    """The Forecast "Time from now" phrase for whole minutes: "in 45 min"."""
    return f"in {span_text(minutes)}"


def headline_for(percent):
    """The ch. 5.2 headline for a whole percent."""
    if percent > 0:
        return f"+{percent}% above normal"
    if percent < 0:
        return f"{abs(percent)}% below normal"
    return "Same as normal"


def split_headline(headline):
    """The overview card writes a percentage headline as figure then words ("+18%", "above normal").

    A word-only phrase ("Same as normal", "At normal rating", "Use normal rating") is one whole
    phrase in the figure slot (02-UI-SPEC: figure and words, or a word-only phrase).
    """
    figure, separator, words = headline.partition(" ")
    if separator and figure.endswith("%") and words:
        return figure, words
    return headline, None


def reason_lines(row):
    """Plain reason lines for a fallback row (STA-03), in check order."""
    gates = row.get("fallback_gates")
    gates = gates if isinstance(gates, list) else []
    codes = {code for code in gates if isinstance(code, str)}
    if row.get("exhausted") is True or "EXHAUSTED" in codes:
        return [STATION_UNREACHABLE]
    if not gates:
        return [REASON_NOT_RECORDED]
    known = dict(REASON_TEXT)
    lines = [text for code, text in REASON_TEXT if code in codes]
    if any(not (isinstance(code, str) and code in known) for code in gates):
        lines.append(UNKNOWN_CHECK)
    return lines


def pick_row(rows, key):
    """The one row for a city; for a repeat the later valid time wins, a tie keeps the first."""
    chosen = None
    for candidate in rows or ():
        if not isinstance(candidate, dict) or candidate.get("city") != key:
            continue
        if chosen is None:
            chosen = candidate
            continue
        new, old = parse_iso(candidate.get("valid_time")), parse_iso(chosen.get("valid_time"))
        if new is not None and old is not None and new > old:
            chosen = candidate
    return chosen


@dataclass(frozen=True)
class Bracket:
    """The seconds the server held the rows when it rendered: somewhere in [lo_s, hi_s].

    The server ages every row by the time since it read the answer, and the oracle cannot know
    that time exactly. It measures a window around it and accepts only what is true across the
    whole window; anything else is INDETERMINATE.
    """

    lo_s: float
    hi_s: float

    def __post_init__(self):
        if self.lo_s > self.hi_s:
            raise ValueError("a bracket runs from low to high")

    def aged(self, age_minutes):
        """Effective age in seconds at the two ends: never below zero."""
        return (max(0, age_minutes * 60 + self.lo_s), max(0, age_minutes * 60 + self.hi_s))


def _minute_of(seconds):
    return int(math.floor(seconds / 60))


@dataclass(frozen=True)
class ExpectedCard:
    """What one city block should show: its state, role, icon and every leaf slot.

    ``slots`` maps a leaf slot name to the list of texts the page shows for it (empty when the
    slot must not be visible) or to INDETERMINATE.
    """

    key: str
    name: str
    kind: str  # "card" (overview) or "panel" (History)
    state: str
    role: str
    icon: str
    slots: dict


def _place(row, bracket, never_had_data, name):
    """Decide one city's state and texts from its row (ch. 5.2). Pure; mirrors no dashboard code.

    Returns a dict, or one whose "code" is INDETERMINATE when the bracket makes the state itself
    uncertain.
    """
    if never_had_data:
        return {
            "code": "data_unavailable", "headline": "Use normal rating", "amps": None,
            "age": f"Can't show a rating for {name} right now. "
                   "This page updates automatically when the rating is back.",
            "reasons": [], "until": None, "provisional": False,
        }
    if not isinstance(row, dict) or not row:
        return _late(row, None, NO_ROW_TEXT)

    age_minutes = _num(row.get("age_minutes"))
    flagged_stale = row.get("is_stale") is not False
    if age_minutes is None:
        lateness = "late"
    elif flagged_stale:
        lateness = "late"
    else:
        low, high = bracket.aged(age_minutes)
        if low >= LATE_AFTER_S:
            lateness = "late"
        elif high < LATE_AFTER_S - 1:
            lateness = "current"
        else:
            lateness = "unsure"

    if lateness == "unsure":
        # The effective age is within a second of 90 minutes at one end of the window.
        return {
            "code": INDETERMINATE, "headline": INDETERMINATE, "amps": INDETERMINATE,
            "age": INDETERMINATE, "reasons": INDETERMINATE, "until": INDETERMINATE,
            "provisional": row.get("is_provisional") is True,
        }

    normal = _num(row.get("static_rating_amps"))
    normal = normal if normal is not None and normal > 0 else None
    if lateness == "late":
        return _late(row, age_minutes, None, bracket)

    status = row.get("status")
    rating = _num(row.get("rating_amps"))
    normal_line = f"{amps_text(normal)} per wire" if normal is not None else None
    age = _age_phrase("Updated", age_minutes, bracket)
    until = until_text(row.get("valid_time"))
    provisional = row.get("is_provisional") is True
    if status == "fallback":
        return {
            "code": "normal_in_use", "headline": "At normal rating", "amps": normal_line,
            "age": age, "reasons": reason_lines(row), "until": until, "provisional": provisional,
        }
    if status == "ok" and rating is not None and normal is not None:
        percent = half_up((Decimal(str(rating)) / Decimal(str(normal)) - 1) * 100)
        return {
            "code": "below_normal" if percent <= -1 else "weather_based",
            "headline": headline_for(percent),
            "amps": f"{amps_text(rating)} per wire {DOT} normal {amps_text(normal)}",
            "age": age, "reasons": [], "until": until, "provisional": provisional,
        }
    if normal is None:
        # A row the table cannot place and no usable normal rating: nothing safe to show.
        return {
            "code": "data_unavailable", "headline": "Use normal rating", "amps": None,
            "age": f"Can't show a rating for {name} right now. "
                   "This page updates automatically when the rating is back.",
            "reasons": [], "until": None, "provisional": False,
        }
    return _late(row, age_minutes, None, bracket)


def _age_phrase(prefix, age_minutes, bracket):
    """"Updated 12 min ago", or INDETERMINATE when the bracket spans a whole-minute change."""
    low, high = bracket.aged(age_minutes)
    if _minute_of(low) != _minute_of(high):
        return INDETERMINATE
    return f"{prefix} {age_text(_minute_of(low))}"


def _late(row, age_minutes, fixed_age, bracket=None):
    """Data late: no row, a late rating or a row the table cannot place (STA-02, UI-15)."""
    row = row if isinstance(row, dict) else {}
    normal = _num(row.get("static_rating_amps"))
    amps = f"{amps_text(normal)} per wire" if normal is not None and normal > 0 else None
    if fixed_age is not None:
        age = fixed_age
    elif age_minutes is None:
        age = None
    else:
        age = _age_phrase("Last updated", age_minutes, bracket)
    return {
        "code": "data_late", "headline": "Use normal rating", "amps": amps, "age": age,
        "reasons": [], "until": None, "provisional": row.get("is_provisional") is True,
    }


def expected_card(key, name, row, bracket, *, never_had_data=False):
    """The overview card a row should produce: state, role, icon and the text of every leaf slot."""
    placed = _place(row, bracket, never_had_data, name)
    return _assemble(key, name, "card", placed)


def expected_panel(key, name, row, bracket, *, never_had_data=False):
    """The History panel a row should produce: the card without "Current until" and Provisional."""
    placed = _place(row, bracket, never_had_data, name)
    return _assemble(key, name, "panel", placed)


def _assemble(key, name, kind, placed):
    code = placed["code"]
    if code == INDETERMINATE:
        role = icon = INDETERMINATE
        label = INDETERMINATE
    else:
        role, label, icon = STATE_TABLE[code]
    headline = placed["headline"]
    slots = {"label": label if label == INDETERMINATE else [label]}

    def only(value):
        """One slot's list: INDETERMINATE stays, None means hidden, text is shown."""
        if value == INDETERMINATE:
            return INDETERMINATE
        return [value] if value else []

    if kind == "card":
        slots["provisional"] = ["Provisional"] if placed["provisional"] else []
        if headline == INDETERMINATE:
            slots["headline-figure"] = slots["headline-words"] = INDETERMINATE
        else:
            figure, words = split_headline(headline)
            slots["headline-figure"] = [figure]
            slots["headline-words"] = [words] if words else []
        slots["until-time"] = only(placed["until"])
    else:
        slots["headline"] = only(headline)

    amps, age = placed["amps"], placed["age"]
    if amps == INDETERMINATE:
        slots["amps"] = slots["amps-missing"] = INDETERMINATE
    else:
        slots["amps"] = only(amps)
        slots["amps-missing"] = [] if amps else [MISSING_TEXT]
    if age == INDETERMINATE:
        slots["age"] = slots["age-missing"] = INDETERMINATE
    else:
        slots["age"] = only(age)
        slots["age-missing"] = [] if age else [MISSING_TEXT]
    reasons = placed["reasons"]
    if reasons == INDETERMINATE:
        slots["reasons-label"] = slots["reason"] = INDETERMINATE
    else:
        slots["reasons-label"] = ["Reason"] if reasons else []
        slots["reason"] = list(reasons)
    return ExpectedCard(key, name, kind, code, role, icon, slots)


def _joined(parts, separator=" "):
    """One container text from the lists of its children; INDETERMINATE if any child is."""
    items = []
    for part in parts:
        if part == INDETERMINATE:
            return INDETERMINATE
        items.extend(part)
    return [separator.join(items)] if items else []


def expected_visible(card):
    """Every known slot of a city block, leaves and containers: name -> list of texts.

    A container is claimed when its visible text equals the join of its claimed children and
    the fixed words around them (badge, headline, until, reasons, reason-list).
    """
    slots = dict(card.slots)
    slots["badge"] = _joined([card.slots["label"]])
    slots["reason-list"] = _joined([card.slots["reason"]])
    slots["reasons"] = _joined([card.slots["reasons-label"], card.slots["reason"]])
    if card.kind == "card":
        slots["headline"] = _joined([card.slots["headline-figure"], card.slots["headline-words"]])
        until = card.slots["until-time"]
        slots["until"] = until if until == INDETERMINATE else (
            [f"Current until {until[0]}"] if until else []
        )
    return slots


# --------------------------------------------------------------------------------------------
# Oracle: summary, banner, forecast
# --------------------------------------------------------------------------------------------


def expected_summary(cards):
    """The two summary lines for (name, state code) pairs in card order (OVR-02, D-12, D-13, D-17).

    Counting cities per state is allowed (DATA-06); the lines never carry a rating. A state the
    count order does not list is left out. Any uncertain state makes both lines INDETERMINATE.
    """
    cards = list(cards)
    if any(state == INDETERMINATE for _, state in cards):
        return INDETERMINATE, INDETERMINATE
    count = " \u00b7 ".join(
        f"{n} {words}"
        for state, words in SUMMARY_COUNT
        if (n := sum(1 for _, code in cards if code == state))
    )
    groups = []
    for state, words in SUMMARY_NAMED:
        names = [name for name, code in cards if code == state]
        if names:
            groups.append(f"{words}: {', '.join(names)}")
    return count, " \u00b7 ".join(groups)


def _clock_over(window_utc):
    """The clock text for a wall-clock window, or INDETERMINATE when it crosses a minute."""
    low, high = clock_text(window_utc[0]), clock_text(window_utc[1])
    return low if low == high else INDETERMINATE


def expected_banner(kind, window_utc=None):
    """The banner a failed read should show (UI-14): ``(text, time)``; (``""``, None) for none.

    ``window_utc`` is the wall-clock window in which the last successful answer was read.
    """
    if kind is None:
        return "", None
    if kind == "never":
        return "Can't reach the rating database. No ratings have been received yet.", None
    source = {"database": "rating database", "server": "dashboard server"}[kind]
    when = _clock_over(window_utc)
    if when == INDETERMINATE:
        return INDETERMINATE, INDETERMINATE
    return f"Can't reach the {source} since {when}. {BANNER_TAIL}", when


def expected_page(summary=None, banner=None):
    """The page-level slots (outside any city block) a page should show.

    ``summary`` is ``(count, named)`` or None for a page that has none; ``banner`` is
    ``(text, time)`` from ``expected_banner``.
    """
    page = {}
    if summary is not None:
        page["summary-count"] = _wrap(summary[0])
        page["summary-named"] = _wrap(summary[1])
    text, when = banner if banner is not None else ("", None)
    page["banner"] = _wrap(text)
    page["banner-time"] = _wrap(when)
    return page


def _wrap(text):
    if text == INDETERMINATE:
        return INDETERMINATE
    return [text] if text else []


@dataclass(frozen=True)
class ExpectedForecast:
    """The Forecast page for one city: either the empty-state sentence or a table."""

    name: str
    empty: object  # sentence, INDETERMINATE, or None when a table is expected
    rows: object  # list of 5-cell lists, or INDETERMINATE
    caption: str
    loaded: object  # "Outlook loaded at ..." sentence or INDETERMINATE


def expected_forecast(key, name, rows, bracket, loaded_window_utc, *, never_had_data=False):
    """The Forecast table for one city (DATA-04, UI-SPEC E6), restated from the requirement text.

    The city's rows sorted by valid time; a row's lead time is its ``lead_minutes`` less the
    seconds the server held the answer; a row with no lead time or none left is dropped; the
    first four remain; "Time from now" is the lead time rounded UP to whole minutes. A database
    that never answered gives the "can't load" sentence instead of a table.
    """
    if never_had_data:
        return ExpectedForecast(
            name, f"Can't load the day-ahead outlook for {name} right now.", [],
            _caption(name), None,
        )
    mine = [r for r in rows or () if isinstance(r, dict) and r.get("city") == key]
    far = datetime.max.replace(tzinfo=timezone.utc)
    mine.sort(key=lambda r: parse_iso(r.get("valid_time")) or far)
    kept = []
    for row in mine:
        lead = _num(row.get("lead_minutes"))
        if lead is None:
            continue
        best, worst = lead * 60 - bracket.lo_s, lead * 60 - bracket.hi_s  # most and least left
        if best <= 0:
            continue  # used up at every point of the window
        if worst <= 0:
            return ExpectedForecast(name, None, INDETERMINATE, _caption(name), INDETERMINATE)
        moment = parse_iso(row.get("valid_time"))
        minutes_best, minutes_worst = math.ceil(best / 60), math.ceil(worst / 60)
        kept.append([
            datetime_text(moment) if moment else DASH,
            _amps_or_dash(row.get("forecast_amps")),
            _amps_or_dash(row.get("forecast_ci_lower_amps")),
            _amps_or_dash(row.get("forecast_ci_upper_amps")),
            lead_text(minutes_best) if minutes_best == minutes_worst else INDETERMINATE,
        ])
        if len(kept) == FORECAST_ROW_LIMIT:
            break
    if not kept:
        return ExpectedForecast(
            name, f"No day-ahead outlook is available for {name} right now.", [],
            _caption(name), None,
        )
    loaded = _clock_over(loaded_window_utc)
    return ExpectedForecast(
        name, None, kept, _caption(name),
        INDETERMINATE if loaded == INDETERMINATE else f"Outlook loaded at {loaded}.",
    )


def _caption(name):
    return f"Day-ahead outlook for {name}. Times in Central Time."


def _amps_or_dash(value):
    number = _num(value)
    return amps_text(number) if number is not None else MISSING_TEXT


# --------------------------------------------------------------------------------------------
# Collector: what the browser actually shows
# --------------------------------------------------------------------------------------------

# One pass over the page. A slot counts only when the browser renders it (checkVisibility covers
# the hidden attribute, display none on an ancestor and visibility), and its text is innerText,
# which puts a space or a line break between the headline figure and its words.
_READ_CARDS = """() => {
  const shown = (el) => el.checkVisibility({checkVisibilityCSS: true, visibilityProperty: true});
  return [...document.querySelectorAll('[data-city]')].map((block) => {
    const slots = [];
    for (const el of block.querySelectorAll('[data-slot]')) {
      if (shown(el)) slots.push([el.getAttribute('data-slot'), el.innerText]);
    }
    const icons = [...block.querySelectorAll("[data-slot='badge'] svg[data-icon]")]
      .filter(shown).map((svg) => svg.getAttribute('data-icon'));
    const name = block.querySelector('.city-name');
    const estimate = block.querySelector('.estimate-label');
    return {
      city: block.getAttribute('data-city'),
      state: block.getAttribute('data-state'),
      role: block.getAttribute('data-role'),
      icons,
      name: name ? name.innerText : null,
      estimate: estimate && shown(estimate) ? estimate.innerText : null,
      slots,
    };
  });
}"""
_READ_PAGE = """() => {
  const shown = (el) => el.checkVisibility({checkVisibilityCSS: true, visibilityProperty: true});
  const out = [];
  for (const el of document.querySelectorAll('[data-slot]')) {
    if (shown(el) && !el.closest('[data-city]')) out.push([el.getAttribute('data-slot'), el.innerText]);
  }
  return out;
}"""
_READ_ORDER = "() => [...document.querySelectorAll('section.city-card')].map((s) => s.getAttribute('data-city'))"
_READ_FORECAST = """() => {
  const text = (el) => (el ? el.innerText : null);
  const empty = document.querySelector('.empty-state');
  return {
    caption: text(document.querySelector('table.data-table caption')),
    headers: [...document.querySelectorAll('table.data-table thead th')].map(text),
    rows: [...document.querySelectorAll('table.data-table tbody tr')]
      .map((tr) => [...tr.querySelectorAll('td')].map(text)),
    notes: [...document.querySelectorAll('p.note')].map(text),
    empty: text(empty),
  };
}"""


def _group(pairs):
    grouped = {}
    for name, text in pairs:
        grouped.setdefault(name, []).append(text)
    return grouped


def collect_cards(page):
    """Every city block on the page, keyed by its ``data-city`` (never by position)."""
    blocks = {}
    for item in page.evaluate(_READ_CARDS):
        icons = item["icons"]
        blocks.setdefault(item["city"], []).append({
            "city": item["city"],
            "state": item["state"],
            "role": item["role"],
            "icon": icons[0] if len(icons) == 1 else ("+".join(icons) or None),
            "name": item["name"],
            "estimate": item["estimate"],
            "slots": _group(item["slots"]),
        })
    return blocks


def collect_card_slots(page, key):
    """One city block: its visible slots, state, role and badge icon; None when it is absent."""
    found = collect_cards(page).get(key)
    if not found:
        return None
    if len(found) > 1:
        found[0]["duplicates"] = len(found)
    return found[0]


def collect_page_slots(page):
    """The visible slots outside any city block (summary, banner, announcer)."""
    return _group(page.evaluate(_READ_PAGE))


def card_order(page):
    """The ``data-city`` keys of the overview cards in the order they appear."""
    return page.evaluate(_READ_ORDER)


def collect_forecast(page):
    """The Forecast page: caption, headers, each body row's five cells and the notes."""
    return page.evaluate(_READ_FORECAST)


# --------------------------------------------------------------------------------------------
# Comparer
# --------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Result:
    page: str
    city: str
    field: str
    displayed: str
    expected: str
    verdict: str


_WHITE = re.compile(r"[ \t\n\r\f\v]+")


def collapse(text):
    """Collapse runs of ASCII white space to one space and trim. Nothing else is normalised."""
    return _WHITE.sub(" ", text).strip(" \t\n\r\f\v") if isinstance(text, str) else text


def _show(texts):
    shown = [collapse(t) for t in (texts or ()) if collapse(t) != ""]
    return " / ".join(shown) if shown else NOT_SHOWN


def _judge(page_name, city, field, displayed, expected):
    """One Result from displayed texts and expected texts (each a list, or INDETERMINATE)."""
    shown = [collapse(t) for t in displayed or () if collapse(t) != ""]
    if expected == INDETERMINATE:
        return Result(page_name, city, field, _show(shown), DEPENDS_ON_TIME, INDETERMINATE)
    wanted = [collapse(t) for t in expected]
    verdict = MATCH if shown == wanted else MISMATCH
    return Result(page_name, city, field, _show(shown), _show(wanted), verdict)


def _as_lists(slots):
    """A slot mapping whose values may be one text or a list of texts, as lists."""
    return {
        name: [value] if isinstance(value, str) else list(value) for name, value in slots.items()
    }


def _attribute(page_name, city, field, displayed, expected):
    if expected == INDETERMINATE:
        return Result(page_name, city, field, str(displayed), DEPENDS_ON_TIME, INDETERMINATE)
    verdict = MATCH if displayed == expected else MISMATCH
    return Result(page_name, city, field, str(displayed), str(expected), verdict)


def compare(page_name, displayed, expected):
    """Compare one city block with what the oracle expects; one Result per field.

    ``displayed`` is a mapping with ``city``, ``state``, ``role``, ``icon``, ``name``,
    ``estimate`` (a card only) and ``slots`` (slot name to one text or a list of texts, for the
    visible slots only), as ``collect_card_slots`` returns it. A visible slot the oracle does not
    know is UNCLAIMED. The announcer and placeholder slots are excluded by name.
    """
    city = expected.key
    if displayed is None:
        return [Result(page_name, city, "city block", NOT_SHOWN, "one block", MISMATCH)]
    results = []
    if displayed.get("duplicates"):
        results.append(Result(
            page_name, city, "city blocks", str(displayed["duplicates"]), "1", MISMATCH
        ))
    results.append(_attribute(page_name, city, "name", displayed.get("name"), expected.name))
    results.append(_attribute(page_name, city, "data-state", displayed.get("state"), expected.state))
    results.append(_attribute(page_name, city, "data-role", displayed.get("role"), expected.role))
    results.append(_attribute(page_name, city, "badge icon", displayed.get("icon"), expected.icon))
    if expected.kind == "card":
        results.append(_attribute(
            page_name, city, "estimate label", collapse(displayed.get("estimate")),
            ESTIMATE_LABEL,
        ))
    wanted = expected_visible(expected)
    seen = _as_lists(displayed.get("slots", {}))
    order = CARD_ORDER if expected.kind == "card" else PANEL_ORDER
    for name in order:
        have, want = seen.get(name, []), wanted.get(name, [])
        if want != INDETERMINATE and not want and not [t for t in have if collapse(t) != ""]:
            continue  # nothing expected and nothing shown
        results.append(_judge(page_name, city, name, have, want))
    for name in seen:
        if name in order or name in EXCLUDED_SLOTS:
            continue
        results.append(Result(
            page_name, city, name, _show(seen[name]), "(a slot the oracle does not know)",
            UNCLAIMED,
        ))
    return results


def match_page_slots(page_name, displayed, expected):
    """Compare the page-level slots (summary, banner) with ``expected_page``."""
    seen = _as_lists(displayed)
    results = []
    for name in PAGE_SLOTS:
        have, want = seen.get(name, []), expected.get(name)
        if want is None:
            continue
        if want != INDETERMINATE and not want and not [t for t in have if collapse(t) != ""]:
            continue
        results.append(_judge(page_name, "(page)", name, have, want))
    for name in seen:
        if name in PAGE_SLOTS and name in expected or name in EXCLUDED_SLOTS:
            continue
        results.append(Result(
            page_name, "(page)", name, _show(seen[name]), "(a slot the oracle does not know)",
            UNCLAIMED,
        ))
    return results


def match_forecast(page_name, key, displayed, expected):
    """Compare the Forecast page of one city: caption, headers, every cell, the notes."""
    results = []

    def add(field, shown, want):
        results.append(_judge(page_name, key, field, [shown] if shown else [], _wrap(want)))

    notes = displayed.get("notes") or []
    if expected.empty is not None:
        add("empty state", displayed.get("empty"), expected.empty)
        if displayed.get("rows"):
            results.append(Result(
                page_name, key, "table rows", str(len(displayed["rows"])), "0", MISMATCH
            ))
        return results
    add("caption", displayed.get("caption"), expected.caption)
    add("headers", " ".join(displayed.get("headers") or []), " ".join(FORECAST_HEADERS))
    add("estimate note", notes[0] if notes else None, FORECAST_NOTE)
    rows = displayed.get("rows") or []
    if expected.rows == INDETERMINATE:
        results.append(Result(
            page_name, key, "table rows", str(len(rows)), DEPENDS_ON_TIME, INDETERMINATE
        ))
    else:
        results.append(_attribute(page_name, key, "table rows", len(rows), len(expected.rows)))
        for number, want_row in enumerate(expected.rows, start=1):
            have_row = rows[number - 1] if number <= len(rows) else []
            for cell, want in enumerate(want_row):
                field = f"row {number} {('time', 'predicted', 'low', 'high', 'from now')[cell]}"
                have = have_row[cell] if cell < len(have_row) else None
                results.append(_judge(
                    page_name, key, field, [have] if have else [], _wrap(want)
                ))
    add("loaded note", notes[1] if len(notes) > 1 else None, expected.loaded)
    return results


# --------------------------------------------------------------------------------------------
# Driver
# --------------------------------------------------------------------------------------------


def _bracket_for(window, before, after):
    """The Bracket for a page read between ``before`` and ``after`` (monotonic seconds)."""
    return Bracket(max(0.0, before - window[1]), max(0.0, after - window[0]))


class _WallClock:
    """Converts monotonic seconds to UTC with one reference pair sampled at the start."""

    def __init__(self):
        self._mono = time.monotonic()
        self._utc = datetime.now(timezone.utc)

    def utc(self, mono):
        return self._utc + timedelta(seconds=mono - self._mono)

    def window(self, mono_window):
        return (self.utc(mono_window[0]), self.utc(mono_window[1]))


def check_overview_page(page, latest_rows, bracket, *, never_had_data=False, banner=None):
    """Compare the overview in ``page`` with the oracle: cards, summary, banner and card order.

    ``latest_rows`` are the raw rows the server was given; ``banner`` is None or
    ``(kind, window_utc)`` for a banner the page should show.
    """
    results = []
    cards = collect_cards(page)
    expected_cards = []
    for key, name in CITIES:
        row = None if never_had_data else pick_row(latest_rows, key)
        expected = expected_card(key, name, row, bracket, never_had_data=never_had_data)
        expected_cards.append(expected)
        found = cards.get(key)
        displayed = None
        if found:
            displayed = dict(found[0])
            if len(found) > 1:
                displayed["duplicates"] = len(found)
        results.extend(compare("overview", displayed, expected))
    for key in cards:
        if key not in CITY_ORDER:
            results.append(Result("overview", key, "city block", key, "a known city", UNCLAIMED))
    summary = expected_summary([(c.name, c.state) for c in expected_cards])
    banner_kind, banner_window = banner if banner else (None, None)
    results.extend(match_page_slots(
        "overview", collect_page_slots(page),
        expected_page(summary, expected_banner(banner_kind, banner_window)),
    ))
    order = card_order(page)
    results.append(_attribute(
        "overview", "(page)", "card order", ", ".join(order), ", ".join(CITY_ORDER)
    ))
    return results


def check_panel_page(page, key, name, latest_rows, bracket, *, never_had_data=False, banner=None):
    """Compare a History page with the oracle: the one city panel and the banner slot."""
    expected = expected_panel(
        key, name, None if never_had_data else pick_row(latest_rows, key), bracket,
        never_had_data=never_had_data,
    )
    found = collect_cards(page).get(key)
    displayed = None
    if found:
        displayed = dict(found[0])
        if len(found) > 1:
            displayed["duplicates"] = len(found)
    page_name = f"history ({name})"
    results = compare(page_name, displayed, expected)
    banner_kind, banner_window = banner if banner else (None, None)
    results.extend(match_page_slots(
        page_name, collect_page_slots(page),
        expected_page(None, expected_banner(banner_kind, banner_window)),
    ))
    return results


def check_forecast_page(
    page, key, name, day_ahead_rows, bracket, loaded_window_utc, *, never_had_data=False
):
    """Compare a Forecast page with the oracle: table or empty sentence, notes and the banner."""
    expected = expected_forecast(
        key, name, day_ahead_rows, bracket, loaded_window_utc, never_had_data=never_had_data
    )
    page_name = f"forecast ({name})"
    results = match_forecast(page_name, key, collect_forecast(page), expected)
    banner = expected_banner("never") if never_had_data else expected_banner(None)
    results.extend(match_page_slots(
        page_name, collect_page_slots(page), expected_page(None, banner)
    ))
    return results


def run_value_match(
    base_url, browser, latest_rows, day_ahead_rows, read_window=None, *,
    viewport=(1366, 768), clock_utc, day_ahead_read_window=None,
):
    """Render the overview, then History and Forecast for each city, and compare every value.

    ``latest_rows`` and ``day_ahead_rows`` are the raw rows the server reads (the caller makes
    the server answer with exactly these). ``latest_rows`` None means that table was never
    reachable: every card is expected as Data unavailable under the "never" banner.
    ``day_ahead_rows`` None means the same for the Forecast pages (the "can't load" sentence).

    ``read_window`` and ``day_ahead_read_window`` are ``(low, high)`` in ``time.monotonic()``
    seconds: the window in which the server read each table. None means "the server reads it on
    the first request for it", which the driver brackets itself. The server must not re-read
    during the run (its cache lives 120 s, and the run guards against taking longer than
    CACHE_GUARD_S), or the bracket would no longer hold.

    The page runs under Playwright's fake clock, installed before the first request, so the
    script's own ticker cannot rewrite what the server rendered. Returns a list of Result.
    """
    never = latest_rows is None
    day_never = day_ahead_rows is None
    wall = _WallClock()
    context = browser.new_context(
        service_workers="block", viewport={"width": viewport[0], "height": viewport[1]}
    )
    try:
        page = context.new_page()
        page.clock.install(time=clock_utc)
        results = []

        def visit(path):
            before = time.monotonic()
            page.goto(f"{base_url}{path}")
            after = time.monotonic()
            return before, after

        before, after = visit("/")
        window = read_window or (before, after)
        latest_banner = ("never", None) if never else None
        results.extend(check_overview_page(
            page, latest_rows, _bracket_for(window, before, after),
            never_had_data=never, banner=latest_banner,
        ))
        day_window = day_ahead_read_window
        for key, name in CITIES:
            query = urlencode({"category": name})
            before, after = visit(f"/history/?{query}")
            results.extend(check_panel_page(
                page, key, name, latest_rows, _bracket_for(window, before, after),
                never_had_data=never, banner=latest_banner,
            ))
            before, after = visit(f"/forecast/?{query}")
            day_window = day_window or (before, after)
            results.extend(check_forecast_page(
                page, key, name, day_ahead_rows, _bracket_for(day_window, before, after),
                wall.window(day_window), never_had_data=day_never,
            ))
        if time.monotonic() - min(window[0], day_window[0]) >= CACHE_GUARD_S:
            raise RuntimeError(
                "the run took too long: the server cache may have refreshed, so the ages are "
                "no longer bracketed; rerun with a longer cache time"
            )
        return results
    finally:
        context.close()


# --------------------------------------------------------------------------------------------
# Report and exit code
# --------------------------------------------------------------------------------------------


def _count(results, verdict):
    return sum(1 for r in results if r.verdict == verdict)


def exit_code(results):
    """0 only when every field matched; 1 on any MISMATCH or UNCLAIMED or when nothing was checked;
    3 when the only non-matches are INDETERMINATE (rerun). Nothing checked is never a pass."""
    results = list(results)
    if not results:
        return 1
    if _count(results, MISMATCH) or _count(results, UNCLAIMED):
        return 1
    if _count(results, INDETERMINATE):
        return 3
    return 0


def _cell(text):
    """A Markdown table cell: the text in code quotes, the pipe escaped, the dash spelled out."""
    safe = str(text).replace("|", "\\|").replace("\n", " ").replace(DASH, "[dash]")
    return f"`{safe}`" if safe else ""


def format_report(results, meta):
    """The Markdown report. ``meta`` is read for source, run time, row counts and viewport only,
    so no URL, host name or key can reach the report (T-03-02).

    ``meta["source"]`` is "live" or "fixture"; ``meta["run_utc"]`` an aware datetime;
    ``meta["row_counts"]`` a mapping table name to row count; ``meta["viewport"]`` (width, height).
    """
    results = list(results)
    run = meta.get("run_utc")
    lines = [
        "# Value match report",
        "",
        f"Source: {meta.get('source', 'fixture')}",
        f"Mismatches: {_count(results, MISMATCH)}",
        f"Unclaimed: {_count(results, UNCLAIMED)}",
        f"Indeterminate: {_count(results, INDETERMINATE)}",
        f"Fields checked: {len(results)}",
    ]
    if run is not None:
        lines.append(f"Run (UTC): {run.astimezone(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')} UTC")
        lines.append(f"Run (Central): {datetime_text(run)}")
    counts = meta.get("row_counts") or {}
    if counts:
        lines.append(
            "Rows read: " + ", ".join(f"{table} {count}" for table, count in counts.items())
        )
    viewport = meta.get("viewport")
    if viewport:
        lines.append(f"Viewport: {viewport[0]} x {viewport[1]}")
    lines += ["", "Excluded slots (listed, never silently skipped):", ""]
    lines += [f"- `{name}`: {reason}" for name, reason in EXCLUDED_SLOTS.items()]
    lines += [
        "",
        "| page | city | field | displayed | expected | verdict |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    rank = {MISMATCH: 0, UNCLAIMED: 0, INDETERMINATE: 1, MATCH: 2}
    for r in sorted(results, key=lambda item: rank[item.verdict]):
        lines.append(
            f"| {_cell(r.page)} | {_cell(r.city)} | {_cell(r.field)} | {_cell(r.displayed)} "
            f"| {_cell(r.expected)} | {r.verdict} |"
        )
    return "\n".join(lines) + "\n"
