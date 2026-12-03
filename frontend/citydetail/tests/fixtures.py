"""Fixture rows and a fake newest-read envelope for the detail app's own tests.

``city_rating_row`` carries the 32 ``city_rating`` columns this phase reads (D-02): the 19
Technical-details fields, the three weather drivers, the four forecast fields, ``rating_basis``,
and the five labelling columns (``city``, ``valid_time``, ``status``, ``rating_amps``,
``static_rating_amps``). ``_fake_newest`` mirrors the ``LatestRatings`` envelope plus a single
``row`` -- the shape plan 03's checkpoint confirms against Aaron's real ``get_city_newest``.
"""

from datetime import datetime, timedelta
from types import SimpleNamespace


def city_rating_row(city="AUSTIN", **overrides):
    """A fresh ``city_rating`` newest row carrying every column the detail page reads (D-02)."""
    base = {
        # Labelling columns (let the page label the details by their own hour and compute
        # the forecast percentages).
        "city": city,
        "valid_time": "2026-11-27T20:00:00+00:00",
        "status": "ok",
        "rating_amps": 2100,
        "static_rating_amps": 1825,
        # Three weather drivers (DET-01).
        "air_temp_c": 30,
        "wind_perp_ms": 5,
        "solar_radiation_wm2": 612,
        # Forecast (DET-02).
        "forecast_status": "ok",
        "forecast_amps": 2100,
        "forecast_ci_lower_amps": 1950,
        "forecast_ci_upper_amps": 2250,
        # About this rating (DET-05).
        "rating_basis": (
            "Per-conductor amperes from the IEEE 738 thermal model at one rating point per city. "
            "Not a verified equipment-limited circuit rating."
        ),
        # Technical details (DET-06, 19 fields).
        "station_id": "KAUS",
        "observation_time": "2026-11-27T20:00:00+00:00",
        "temp_source": "TCEQ",
        "wind_source": "ASOS",
        "solar_source": "NSRDB",
        "wind_speed_ms": 5,
        "wind_direction_deg": 270,
        "alerts": [],
        "detector_signal": "ok",
        "rating_mw": 2.15,
        "static_rating_mw": 1.83,
        "line_voltage_kv": 138,
        "power_factor": 0.95,
        "forecast_method": "ml",
        "forecast_horizon_min": 60,
        "config_version": "v3-powersystems-2026-11-02",
        "run_id": "local-2026-11-27T20:05:00-abc",
        "pipeline_version": "6cce91d",
        "computed_at": "2026-11-27T20:01:00+00:00",
    }
    base.update(overrides)
    return base


def without(source, *keys):
    """A copy of a row with the named keys removed (a column the database did not send)."""
    return {k: v for k, v in source.items() if k not in keys}


def _fake_newest(
    row=None,
    db_ok=True,
    never_had_data=False,
    timed_out=False,
    last_success_utc=None,
    elapsed_s=1.0,
):
    """A stand-in for ``get_city_newest``'s return value: the ``LatestRatings`` envelope plus
    a single ``row`` (or None). Matches the signature Aaron's function returns (D-01, D-02)."""
    return SimpleNamespace(
        row=row,
        elapsed_s=elapsed_s,
        db_ok=db_ok,
        last_success_utc=last_success_utc,
        never_had_data=never_had_data,
        timed_out=timed_out,
    )


# --- State and forecast variants, named so the view tests read clearly. ---

# A fully populated newest read (ok forecast, card not late).
ROW_POPULATED = city_rating_row()

# Normal rating in use: the detail page shows the plain reason first, then the drivers.
ROW_FALLBACK = city_rating_row(status="fallback", rating_amps=1825)

# Forecast status variants.
ROW_FORECAST_OK = city_rating_row()  # ok
ROW_FORECAST_COLD_START = city_rating_row(
    forecast_status="cold_start",
    forecast_amps=None,
    forecast_ci_lower_amps=None,
    forecast_ci_upper_amps=None,
)
ROW_FORECAST_FAILED = city_rating_row(
    forecast_status="failed",
    forecast_amps=None,
    forecast_ci_lower_amps=None,
    forecast_ci_upper_amps=None,
)
ROW_FORECAST_NULL = city_rating_row(
    forecast_status=None,
    forecast_amps=None,
    forecast_ci_lower_amps=None,
    forecast_ci_upper_amps=None,
)
# ok status but a missing band value -> the failed line, never a partial range (UI-SPEC).
ROW_FORECAST_PARTIAL = city_rating_row(forecast_status="ok", forecast_ci_lower_amps=None)

# A late row: valid_time well in the past (the card decides Data late; the detail page follows).
ROW_LATE = city_rating_row(valid_time="2026-11-27T17:00:00+00:00")

# A row missing one driver, and a row missing all three.
ROW_MISSING_ONE_DRIVER = city_rating_row(air_temp_c=None)
ROW_MISSING_ALL_DRIVERS = city_rating_row(
    air_temp_c=None, wind_perp_ms=None, solar_radiation_wm2=None
)


# --- Phase 2 fixtures (Wave 0, RESEARCH Pitfall 13): history, upcoming and status rows, plus the
# envelopes for the three reads Aaron adds. Every envelope carries the same five fields as
# ``_fake_newest`` so the shared composers see one shape. ---

NEWEST_HOUR = "2026-12-02T20:00:00+00:00"


def history_row(valid_time, **overrides):
    """One ``city_rating`` row with the 8 columns the history chart reads (D-24)."""
    base = {
        "valid_time": valid_time,
        "rating_amps": 2150,
        "static_rating_amps": 1825,
        "status": "ok",
        "config_fingerprint": "cfg-a",
        "forecast_model_sha256": "fc-1",
        "anomaly_model_sha256": "an-1",
        "origin": "live",
    }
    base.update(overrides)
    return base


def _hour_iso(newest, hours_back):
    end = datetime.fromisoformat(newest)
    return (end - timedelta(hours=hours_back)).isoformat()


def history_rows(count, newest=NEWEST_HOUR, **overrides):
    """``count`` hourly rows, oldest first, the last at ``newest`` (same overrides on each)."""
    return [
        history_row(_hour_iso(newest, count - 1 - index), **overrides) for index in range(count)
    ]


def _with(rows, slot, **overrides):
    rows[slot] = {**rows[slot], **overrides}


def _ui09_done_when_rows():
    """The UI-09 "Done when" window: 24 hourly slots with a two-hour gap (slots 6 and 7 have no
    row), a fallback hour (slot 10), a below-normal hour (slot 14) and a configuration change at
    slot 18."""
    rows = history_rows(24)
    _with(rows, 10, status="fallback", rating_amps=1825)
    _with(rows, 14, rating_amps=1800)
    for slot in range(18, 24):
        _with(rows, slot, config_fingerprint="cfg-b")
    return [row for slot, row in enumerate(rows) if slot not in (6, 7)]


# The window with every UI-09 feature at once (22 rows, 22 chart points).
HISTORY_UI09_ROWS = tuple(_ui09_done_when_rows())
# Slot numbers (0 = oldest of the 24) of the named hours above, for tests.
UI09_GAP_SLOTS = (6, 7)
UI09_FALLBACK_SLOT = 10
UI09_BELOW_SLOT = 14
UI09_CHANGE_SLOT = 18


def _backfill_rows():
    """Eight hourly rows: the first three are origin backfill (an Archive run), the rest live."""
    rows = history_rows(8)
    for slot in range(3):
        _with(rows, slot, origin="backfill")
    return rows


HISTORY_BACKFILL_ROWS = tuple(_backfill_rows())

# One row only: a lone dot, no line.
HISTORY_SINGLE_ROW = (history_row(NEWEST_HOUR),)

# 168 hourly rows ending 2026-11-02 06:00 UTC (midnight CST): the window holds the 2026-11-01
# clock change (CDT to CST), so its local days are 24, 25 hours long and the caption says both.
CLOCK_CHANGE_NEWEST = "2026-11-02T06:00:00+00:00"
HISTORY_CLOCK_CHANGE_ROWS = tuple(history_rows(168, newest=CLOCK_CHANGE_NEWEST))


def upcoming_row(valid_time, **overrides):
    """One ``day_ahead_upcoming`` row with the columns the outlook uses (D-20, D-25)."""
    base = {
        "city": "AUSTIN",
        "valid_time": valid_time,
        "forecast_amps": 2100,
        "forecast_ci_lower_amps": 1950,
        "forecast_ci_upper_amps": 2250,
        "lead_minutes": 360,
        "band_source": "test-split",
    }
    base.update(overrides)
    return base


def status_row(**overrides):
    """One ``day_ahead_status`` row (the 7 columns, ``rest-api.md``)."""
    base = {
        "city": "AUSTIN",
        "checked_at": "2026-12-02T20:05:00+00:00",
        "next_target_time": "2026-12-03T00:00:00+00:00",
        "upcoming_count": 4,
        "newest_issued_at": "2026-12-02T06:03:00+00:00",
        "missing_targets": [],
        "is_late": False,
    }
    base.update(overrides)
    return base


def _envelope_fields(db_ok, never_had_data, timed_out, last_success_utc, elapsed_s):
    return {
        "elapsed_s": elapsed_s,
        "db_ok": db_ok,
        "last_success_utc": last_success_utc,
        "never_had_data": never_had_data,
        "timed_out": timed_out,
    }


def _fake_history(
    rows=(),
    db_ok=True,
    never_had_data=False,
    timed_out=False,
    last_success_utc=None,
    elapsed_s=1.0,
):
    """A stand-in for ``get_city_history``'s return value: ``rows`` (a tuple, any order) plus the
    five envelope fields."""
    return SimpleNamespace(
        rows=tuple(rows),
        **_envelope_fields(db_ok, never_had_data, timed_out, last_success_utc, elapsed_s),
    )


def _fake_day_ahead(
    rows_by_city=None,
    db_ok=True,
    never_had_data=False,
    timed_out=False,
    last_success_utc=None,
    elapsed_s=1.0,
):
    """A stand-in for ``get_day_ahead_upcoming``'s return value (city key -> tuple of rows)."""
    return SimpleNamespace(
        rows_by_city=dict(rows_by_city or {}),
        **_envelope_fields(db_ok, never_had_data, timed_out, last_success_utc, elapsed_s),
    )


def _fake_status(
    rows_by_city=None,
    db_ok=True,
    never_had_data=False,
    timed_out=False,
    last_success_utc=None,
    elapsed_s=1.0,
):
    """A stand-in for ``get_day_ahead_status``'s return value (city key -> one status row)."""
    return SimpleNamespace(
        rows_by_city=dict(rows_by_city or {}),
        **_envelope_fields(db_ok, never_had_data, timed_out, last_success_utc, elapsed_s),
    )
