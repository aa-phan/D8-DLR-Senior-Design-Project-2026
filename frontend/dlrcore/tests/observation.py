"""Dashboard-side observation of one hourly write (SW-F12, D-12): the arithmetic and the report.

``manage.py observe_refresh`` watches the real dashboard across a new hourly row and hands what it
saw to these helpers. Everything that adds, subtracts or compares times lives here, so the command
stays thin and the rules can be tested without a browser.

Times are aware UTC datetimes. A lag is a whole number of seconds, rounded up, so a measured
160.2 s against a bar of 160 s is over the bar and no fraction of a second can turn a miss into a
pass. A lag exactly equal to the bar is within it.
"""

import math
from dataclasses import dataclass
from datetime import datetime, timezone

from .valuematch import CITIES, CITY_ORDER, parse_iso

CITY_COUNT = 4
WITHIN = "within bar"
OVER = "over bar"
NOT_OBSERVED = "not observed"
NO_WRITE_TIME = "not observed (no write time)"
DATA_LATE = "data_late"  # the state attribute a late card carries

RESULTS = {0: "Result: pass", 1: "Result: over bar", 2: "Result: not observed"}


@dataclass(frozen=True)
class CityChange:
    """What was seen for one city: its old and new valid time and the four instants."""

    city: str
    old_valid_time: str | None
    new_valid_time: str | None
    computed_at: datetime | None
    server_seen_utc: datetime | None
    page_seen_utc: datetime | None


@dataclass(frozen=True)
class LagRow:
    city: str
    write_to_server_s: int | None
    server_to_page_s: int | None
    write_to_page_s: int | None
    verdict: str
    change: CityChange


def _seconds(start, end):
    """Whole seconds from ``start`` to ``end`` rounded up, or None when either is missing."""
    if start is None or end is None:
        return None
    return math.ceil((end - start).total_seconds())


def lag_rows(changes, bar_s):
    """One LagRow per change: the three lags and the verdict against ``bar_s`` seconds.

    No page time means the new value never reached the screen: "not observed". A page time
    without a write time (computed_at could not be read) is "not observed (no write time)".
    """
    rows = []
    for change in changes:
        write_to_page = _seconds(change.computed_at, change.page_seen_utc)
        if change.page_seen_utc is None:
            verdict = NOT_OBSERVED
        elif change.computed_at is None:
            verdict = NO_WRITE_TIME
        else:
            verdict = WITHIN if write_to_page <= bar_s else OVER
        rows.append(
            LagRow(
                city=change.city,
                write_to_server_s=_seconds(change.computed_at, change.server_seen_utc),
                server_to_page_s=_seconds(change.server_seen_utc, change.page_seen_utc),
                write_to_page_s=write_to_page,
                verdict=verdict,
                change=change,
            )
        )
    return rows


def observation_exit(rows):
    """0 when all four cities are within the bar, 2 when any is not observed (or a city is
    missing, or nothing was seen), otherwise 1 (some city is over the bar)."""
    rows = list(rows)
    if len(rows) < CITY_COUNT or any(r.verdict not in (WITHIN, OVER) for r in rows):
        return 2
    if any(r.verdict == OVER for r in rows):
        return 1
    return 0


def _clock(moment):
    return moment.astimezone(timezone.utc).strftime("%H:%M:%S") if moment else "-"


def _date_clock(moment):
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _number(value):
    return "-" if value is None else str(value)


def format_observation(rows, meta):
    """The Markdown report. ``meta``: ``bar_s`` and aware UTC ``start_utc`` and ``end_utc``.

    Only city names, times and counts are read, so no address or key can reach it (T-03-08).
    """
    rows = list(rows)
    names = dict(CITIES)
    observed = sum(1 for r in rows if r.verdict in (WITHIN, OVER))
    lines = [
        "# Dashboard-side refresh observation (SW-F12, D-12)",
        "",
        f"Bar: {meta['bar_s']} s",
        f"Window: {_date_clock(meta['start_utc'])} to {_date_clock(meta['end_utc'])} (UTC)",
        f"Observed: {observed} of {CITY_COUNT}",
        RESULTS[observation_exit(rows)],
        "",
        "| city | new valid time | written (computed_at) | server read it | page showed it "
        "| write to server (s) | server to page (s) | write to page (s) | verdict |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        change = r.change
        lines.append(
            f"| {names.get(r.city, r.city)} | {change.new_valid_time or '-'} "
            f"| {_clock(change.computed_at)} | {_clock(change.server_seen_utc)} "
            f"| {_clock(change.page_seen_utc)} | {_number(r.write_to_server_s)} "
            f"| {_number(r.server_to_page_s)} | {_number(r.write_to_page_s)} | {r.verdict} |"
        )
    return "\n".join(lines) + "\n"


class Tracker:
    """Follows each city from its baseline valid time to a newer one, then to the screen.

    The first valid time the dashboard reads for a city is its baseline. A later read with a newer
    valid time is that city's change (the first one only). The page shows the change when the
    card's "Current until" time equals the new valid time plus 90 minutes and the card is not late.
    """

    def __init__(self, keys=CITY_ORDER):
        self.keys = tuple(keys)
        self.baseline = {}
        self.changed = {}  # key -> new valid time (the text as read)
        self.server_seen = {}
        self.page_seen = {}
        self.computed_at = {}

    def note_read(self, when, valid_times):
        """Record one read of latest_rating: ``valid_times`` maps city key to its valid time text.

        Returns the keys that just changed."""
        fresh = []
        for key in self.keys:
            text = valid_times.get(key)
            moment = parse_iso(text)
            if moment is None:
                continue
            if key not in self.baseline:
                self.baseline[key] = text
                continue
            if key in self.changed:
                continue
            before = parse_iso(self.baseline[key])
            if before is not None and moment > before:
                self.changed[key] = text
                self.server_seen[key] = when
                fresh.append(key)
        return fresh

    def note_page(self, when, cards, until_text):
        """Record the cards on screen: ``cards`` maps key to ``(state, until-time text)``.

        ``until_text`` turns a valid time into the "Current until" text. Returns the keys whose
        new value just reached the page."""
        fresh = []
        for key, text in self.changed.items():
            if key in self.page_seen or key not in cards:
                continue
            state, shown = cards[key]
            if state != DATA_LATE and shown == until_text(text):
                self.page_seen[key] = when
                fresh.append(key)
        return fresh

    def note_computed(self, rows):
        """Take computed_at from rows of ``city, valid_time, computed_at`` for the changed cities."""
        for row in rows:
            key = row.get("city")
            if key not in self.changed or key in self.computed_at:
                continue
            same = parse_iso(row.get("valid_time")) == parse_iso(self.changed[key])
            written = parse_iso(row.get("computed_at"))
            if same and written is not None:
                self.computed_at[key] = written

    def wants_computed_at(self):
        """True while some changed city still has no write time."""
        return any(key not in self.computed_at for key in self.changed)

    def everything_seen(self):
        return len(self.page_seen) == len(self.keys)

    def changes(self):
        return [
            CityChange(
                city=key,
                old_valid_time=self.baseline.get(key),
                new_valid_time=self.changed.get(key),
                computed_at=self.computed_at.get(key),
                server_seen_utc=self.server_seen.get(key),
                page_seen_utc=self.page_seen.get(key),
            )
            for key in self.keys
        ]


def utc_now():
    return datetime.now(timezone.utc)
