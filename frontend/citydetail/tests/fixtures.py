"""Fixture rows and a fake newest-read envelope for the detail app's own tests.

``city_rating_row`` carries the 32 ``city_rating`` columns this phase reads (D-02): the 19
Technical-details fields, the three weather drivers, the four forecast fields, ``rating_basis``,
and the five labelling columns (``city``, ``valid_time``, ``status``, ``rating_amps``,
``static_rating_amps``). ``_fake_newest`` mirrors the ``LatestRatings`` envelope plus a single
``row`` -- the shape plan 03's checkpoint confirms against Aaron's real ``get_city_newest``.
"""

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
