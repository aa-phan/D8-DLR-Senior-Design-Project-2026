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


def day_ahead_row(
    city, valid_time, forecast_amps=2000, lead_minutes=60, low=None, high=None,
    band_source="test-split",
):
    """A fresh ``day_ahead_upcoming`` row carrying every DAY_AHEAD_SELECT column."""
    return {
        "city": city,
        "valid_time": valid_time,
        "forecast_amps": forecast_amps,
        "forecast_ci_lower_amps": forecast_amps - 100 if low is None else low,
        "forecast_ci_upper_amps": forecast_amps + 100 if high is None else high,
        "lead_minutes": lead_minutes,
        "band_source": band_source,
    }


CITY_KEYS = ("AUSTIN", "CORPUS_CHRISTI", "MIDLAND", "EL_PASO")


def without(source, *keys):
    """A copy of a row with the named keys removed (a column the database did not send)."""
    return {k: v for k, v in source.items() if k not in keys}


def _fallback(gates, **overrides):
    """A fallback row that is not late: the safe outcome (STA-03). Rating equals the normal one."""
    fields = {"status": "fallback", "fallback_gates": gates, "rating_amps": 1825}
    fields.update(overrides)
    return row(**fields)


# Normal states (ch. 5.2 orders 2 to 4).
ROW_WEATHER_BASED = row()  # 2,150 A against 1,825 A normal: +18% above normal
ROW_BELOW_NORMAL = row(rating_amps=1500)  # 18% below normal
ROW_SAME_AS_NORMAL = row(rating_amps=1824)  # rounds to 0%
ROW_PROVISIONAL = row(is_provisional=True)

# Normal rating in use, with each reason case (STA-03).
ROW_FALLBACK_G4 = _fallback(["G4"], age_minutes=12, is_stale=False)
ROW_FALLBACK_EXHAUSTED = _fallback(["EXHAUSTED"], exhausted=True)
ROW_FALLBACK_EXHAUSTED_G4 = _fallback(["G4"], exhausted=True)
ROW_FALLBACK_UNKNOWN = _fallback(["G9"])
ROW_FALLBACK_G5 = _fallback(["G5"])
ROW_FALLBACK_EMPTY = _fallback([])
ROW_FALLBACK_NULL_GATES = _fallback(None)
ROW_FALLBACK_G4_G1 = _fallback(["G4", "G1"])
ROW_FALLBACK_NO_STATIC = _fallback(["G4"], static_rating_amps=None)

# Late rows (ch. 5.2 order 1). Each keeps a weather-based rating of 2,150 A that must never show.
ROW_LATE_91 = row(age_minutes=91, is_stale=True)
ROW_STALE_FLAG_SMALL_AGE = row(age_minutes=10, is_stale=True)
ROW_STALE_NULL = row(is_stale=None)
ROW_AGE_NULL = row(age_minutes=None)

# Rows the ch. 5.2 table cannot place (RESEARCH Open Question 2).
ROW_STATUS_UNKNOWN = row(status="mystery")
ROW_STATUS_MISSING = without(row(), "status")
ROW_OK_NO_RATING = row(rating_amps=None)
ROW_OK_NO_STATIC = row(static_rating_amps=None)
ROW_OK_ZERO_STATIC = row(static_rating_amps=0)

# DATA-08: columns the dashboard does not know change nothing.
ROW_EXTRA_COLUMN = row(brand_new_column=1, rating_mw=999)


def rows_all_four():
    """One fresh row for each of the four cities, with different amps per city."""
    amps = {"AUSTIN": 2150, "CORPUS_CHRISTI": 1500, "MIDLAND": 1825, "EL_PASO": 2000}
    return [row(city, rating_amps=amps[city]) for city in CITY_KEYS]


def rows_all_states(midland_gates=("G4",)):
    """One row per city, each in a different ch. 5.2 state.

    Austin is weather-based (and provisional), Corpus Christi is below normal (1,500 of 1,825 A),
    Midland is normal rating in use (a fallback row, with the given gate codes) and El Paso is
    data late (91 minutes old, flagged stale).
    """
    return [
        row("AUSTIN", is_provisional=True),
        row("CORPUS_CHRISTI", rating_amps=1500),
        row("MIDLAND", status="fallback", fallback_gates=list(midland_gates), rating_amps=1825),
        row("EL_PASO", age_minutes=91, is_stale=True),
    ]


def rows_three_cities():
    """Rows for Austin, Corpus Christi and Midland; El Paso has none."""
    return [r for r in rows_all_four() if r["city"] != "EL_PASO"]
