"""The cached data layer between the pages and the database.

Rules (DATA-02, DATA-05):

* One request per endpoint reads every city. A cached answer is reused while it is younger
  than ``DLR_CACHE_TTL_S`` (120 s) and shared by every viewer.
* After a failed request nothing is requested for ``DLR_BACKOFF_S`` (60 s).
* The last good answer is kept and served during an outage, with ``db_ok`` False.
* One lock per endpoint lets exactly one thread call the database on a miss.
* Freshness, back-off and ages come from the monotonic clock, never the wall clock.
  Cache entries are stored without expiry: LocMemCache expiry uses the wall clock, so a
  server clock step would otherwise change caching. The cache stays the storage layer so a
  settings change can swap the backend later.

Nothing here raises to a caller and nothing returns None. Cache keys are fixed strings and
no request input ever reaches them or the request parameters.

``_monotonic`` and ``_utcnow`` are always called through this module so tests can patch them.
"""

import logging
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone

from django.conf import settings
from django.core.cache import cache

from . import supabase

logger = logging.getLogger(__name__)

# Exactly the ten columns of DATA-02, on one line so a text search finds the whole list.
LATEST_SELECT = "city,valid_time,rating_amps,static_rating_amps,status,fallback_gates,exhausted,age_minutes,is_stale,is_provisional"  # noqa: E501
DAY_AHEAD_SELECT = "city,valid_time,forecast_amps,forecast_ci_lower_amps,forecast_ci_upper_amps,lead_minutes"  # noqa: E501

_monotonic = time.monotonic


def _utcnow():
    return datetime.now(timezone.utc)


# One lock per endpoint, keyed by the fixed endpoint name.
_locks = {"latest": threading.Lock(), "dayahead": threading.Lock()}


@dataclass(frozen=True)
class Snapshot:
    rows: tuple
    fetched_mono: float
    fetched_utc: datetime


@dataclass(frozen=True)
class LatestRatings:
    rows_by_city: dict
    elapsed_s: float
    db_ok: bool
    last_success_utc: datetime | None
    never_had_data: bool
    timed_out: bool


@dataclass(frozen=True)
class DayAhead:
    rows_by_city: dict  # city key -> tuple of rows sorted by valid_time
    elapsed_s: float
    db_ok: bool
    last_success_utc: datetime | None
    never_had_data: bool
    timed_out: bool


def _parse_time(value):
    """An aware datetime from an ISO 8601 string (trailing Z allowed), or None."""
    if not isinstance(value, str):
        return None
    text = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=timezone.utc)


def _is_fresh(snapshot):
    return (
        snapshot is not None
        and _monotonic() - snapshot.fetched_mono < settings.DLR_CACHE_TTL_S
    )


def _cached_read(name, table, params):
    """Return ``(snapshot or None, db_ok, timed_out)`` for one endpoint.

    ``name`` is "latest" or "dayahead" and is never built from request input.
    ``timed_out`` is True only for the read that itself waited on a timed-out request.
    """
    last_good_key = f"dlr:{name}:last_good"
    backoff_key = f"dlr:{name}:backoff_until"

    snapshot = cache.get(last_good_key)
    if _is_fresh(snapshot):
        return snapshot, True, False

    with _locks[name]:
        # Another thread may have refreshed the cache while this one waited for the lock.
        snapshot = cache.get(last_good_key)
        if _is_fresh(snapshot):
            return snapshot, True, False

        deadline = cache.get(backoff_key)
        if deadline is not None and _monotonic() < deadline:
            return snapshot, False, False

        try:
            rows = supabase.fetch(table, params)
        except supabase.UpstreamError as error:
            cache.set(backoff_key, _monotonic() + settings.DLR_BACKOFF_S, None)
            return snapshot, False, error.kind == "timeout"
        except Exception as error:  # a read must never take a page down
            logger.warning("dlrcore: unexpected %s reading %s", type(error).__name__, table)
            cache.set(backoff_key, _monotonic() + settings.DLR_BACKOFF_S, None)
            return snapshot, False, False

        fresh = Snapshot(tuple(rows), _monotonic(), _utcnow())
        cache.set(last_good_key, fresh, None)
        cache.delete(backoff_key)
        return fresh, True, False


def _rows_by_city(snapshot):
    """One row per city. For a repeated city the later valid_time wins; a tie, or a time
    that cannot be read, keeps the first row in the answer."""
    chosen = {}
    for row in snapshot.rows:
        if not isinstance(row, dict) or not isinstance(row.get("city"), str):
            continue
        city = row["city"]
        current = chosen.get(city)
        if current is None:
            chosen[city] = row
            continue
        new_time = _parse_time(row.get("valid_time"))
        old_time = _parse_time(current.get("valid_time"))
        if new_time is not None and old_time is not None and new_time > old_time:
            chosen[city] = row
    return chosen


def _day_ahead_by_city(snapshot):
    """Rows grouped per city, each group sorted by valid_time (unreadable times last)."""
    latest_possible = datetime.max.replace(tzinfo=timezone.utc)
    groups = {}
    for row in snapshot.rows:
        if not isinstance(row, dict) or not isinstance(row.get("city"), str):
            continue
        groups.setdefault(row["city"], []).append(row)
    return {
        city: tuple(
            sorted(rows, key=lambda r: _parse_time(r.get("valid_time")) or latest_possible)
        )
        for city, rows in groups.items()
    }


def _envelope(snapshot, db_ok, timed_out):
    """The fields every result shares, aged at the moment of this read."""
    if snapshot is None:
        return {
            "elapsed_s": 0.0,
            "db_ok": False,
            "last_success_utc": None,
            "never_had_data": True,
            "timed_out": timed_out,
        }
    return {
        "elapsed_s": _monotonic() - snapshot.fetched_mono,
        "db_ok": db_ok,
        "last_success_utc": snapshot.fetched_utc,
        "never_had_data": False,
        "timed_out": timed_out,
    }


def get_latest_ratings():
    """All cities' latest rows from one request, cached. Never returns None, never raises."""
    snapshot, db_ok, timed_out = _cached_read(
        "latest", "latest_rating", {"select": LATEST_SELECT, "order": "city"}
    )
    rows = _rows_by_city(snapshot) if snapshot is not None else {}
    return LatestRatings(rows_by_city=rows, **_envelope(snapshot, db_ok, timed_out))


def get_day_ahead_upcoming():
    """The day-ahead outlook for all cities from one request, cached like the latest read."""
    snapshot, db_ok, timed_out = _cached_read(
        "dayahead",
        "day_ahead_upcoming",
        {"select": DAY_AHEAD_SELECT, "order": "city.asc,valid_time.asc"},
    )
    rows = _day_ahead_by_city(snapshot) if snapshot is not None else {}
    return DayAhead(rows_by_city=rows, **_envelope(snapshot, db_ok, timed_out))
