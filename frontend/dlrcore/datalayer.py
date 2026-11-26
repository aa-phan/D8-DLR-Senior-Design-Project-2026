"""The cached data layer between the pages and the database.

Thin version (tracer): one cached read of ``latest_rating``. Task 3 adds the last-good
copy, the failure back-off, the single-flight lock and the day-ahead read.

Clock hooks ``_monotonic`` and ``_utcnow`` are always called through this module so
tests can patch them.
"""

import time
from dataclasses import dataclass
from datetime import datetime, timezone

from django.conf import settings
from django.core.cache import cache

from . import supabase

LATEST_SELECT = (
    "city,valid_time,rating_amps,static_rating_amps,status,"
    "fallback_gates,exhausted,age_minutes,is_stale,is_provisional"
)

_monotonic = time.monotonic


def _utcnow():
    return datetime.now(timezone.utc)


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


def get_latest_ratings():
    """All cities' latest rows from one request, cached. Never returns None, never raises."""
    snapshot = cache.get("dlr:latest:last_good")
    if snapshot is None or _monotonic() - snapshot.fetched_mono >= settings.DLR_CACHE_TTL_S:
        try:
            rows = supabase.fetch("latest_rating", {"select": LATEST_SELECT, "order": "city"})
        except supabase.UpstreamError as error:
            return LatestRatings({}, 0.0, False, None, True, error.kind == "timeout")
        snapshot = Snapshot(tuple(rows), _monotonic(), _utcnow())
        cache.set("dlr:latest:last_good", snapshot, None)
    return LatestRatings(
        rows_by_city={r["city"]: r for r in snapshot.rows if isinstance(r.get("city"), str)},
        elapsed_s=_monotonic() - snapshot.fetched_mono,
        db_ok=True,
        last_success_utc=snapshot.fetched_utc,
        never_had_data=False,
        timed_out=False,
    )
