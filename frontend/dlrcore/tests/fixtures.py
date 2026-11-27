"""Fixture rows shared by the Python tests (state, page and browser tests)."""


def row(city="AUSTIN", **overrides):
    """A fresh ``latest_rating`` row carrying every LATEST_SELECT column."""
    base = {
        "city": city,
        "valid_time": "2026-11-26T19:00:00+00:00",
        "rating_amps": 2150,
        "static_rating_amps": 1825,
        "status": "ok",
        "fallback_gates": [],
        "exhausted": False,
        "age_minutes": 12,
        "is_stale": False,
        "is_provisional": False,
    }
    base.update(overrides)
    return base


def day_ahead_row(city, valid_time, forecast_amps=2000, lead_minutes=60, low=None, high=None):
    """A fresh ``day_ahead_upcoming`` row carrying every DAY_AHEAD_SELECT column."""
    return {
        "city": city,
        "valid_time": valid_time,
        "forecast_amps": forecast_amps,
        "forecast_ci_lower_amps": forecast_amps - 100 if low is None else low,
        "forecast_ci_upper_amps": forecast_amps + 100 if high is None else high,
        "lead_minutes": lead_minutes,
    }


# A fallback row that is not late: the safe outcome, shown as Normal rating in use (STA-03).
ROW_FALLBACK_G4 = row(
    status="fallback",
    fallback_gates=["G4"],
    rating_amps=1825,
    static_rating_amps=1825,
    age_minutes=12,
    is_stale=False,
)
