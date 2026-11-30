"""Usability-session fixtures A and B, their answer keys and the question wordings (D-06, D-07, UI-03).

The testers see these rows instead of live ratings. Fixture A is ``rows_all_states()``, one city per
state. Fixture B puts every city in a different state than A, so a tester who saw A cannot answer B
from memory. The exact question wordings live here once, so the protocol, the recording sheet and
the answer keys cannot drift apart.

This module may import the dashboard (``build_payload``) because it is not the value-match oracle:
the answer keys are *derived* from the dashboard's own state rules, so a later change to those rules
fails a test instead of silently invalidating a key.

The fixtures are served only by ``manage.py usability_session``, which refuses to run unless
``settings.DEBUG`` is true. Nothing in the URL configuration, the templates or the settings can reach
them: a fake rating shown as current to an operator would break the project's first safety rule.
"""

import copy
import re
from datetime import datetime, timedelta, timezone

from dlrcore.datalayer import LatestRatings
from dlrcore.payload import build_payload

from .fixtures import ROW_FALLBACK_G4, row, rows_all_states

# D-07: the exact wording of every question the facilitator reads. The scale anchors are a
# discretion choice (CONTEXT "Claude's Discretion").
QUESTIONS_A = (
    "Which cities are on the normal rating?",
    "Which cities are late?",
    "Which cities are above normal?",
)
TASKS_B = (
    "Which city should you not trust right now?",
    "Which city has the most extra capacity?",
    "Open El Paso's details and come back.",
)
SATISFACTION_QUESTION = "How easy was it to understand the dashboard?"
SATISFACTION_SCALE = "1 means very hard, 5 means very easy"

FIXTURE_NAMES = ("a", "b")
_PERCENT = re.compile(r"^\+(\d+)%")


def base_rows(name):
    """The fixture's rows as written: one fresh copy each call, ages at the moment of launch."""
    if name == "a":
        return rows_all_states()
    if name == "b":
        return [
            row("AUSTIN", age_minutes=91, is_stale=True),
            row("CORPUS_CHRISTI"),  # 2,150 of 1,825 A: +18% above normal
            row("MIDLAND", rating_amps=1500),  # 18% below normal
            dict(ROW_FALLBACK_G4, city="EL_PASO"),  # normal rating in use (reason G4)
        ]
    raise ValueError(f"unknown fixture {name!r}; expected one of {FIXTURE_NAMES}")


def fixture_rows(name, now_utc, launch_utc):
    """The fixture's rows as the database would answer at ``now_utc``.

    Each row's ``valid_time`` is the launch moment minus its base age, and its ``age_minutes`` is the
    base age plus the whole minutes elapsed since launch. Every tester therefore sees the same
    states, numbers, ages and wording, ages count up and never jump back, and "Current until" always
    sits the same number of minutes after the room clock.
    """
    elapsed_minutes = max(0, int((now_utc - launch_utc).total_seconds() // 60))
    rows = copy.deepcopy(base_rows(name))
    for item in rows:
        base_age = item["age_minutes"]
        item["valid_time"] = (launch_utc - timedelta(minutes=base_age)).isoformat()
        item["age_minutes"] = base_age + elapsed_minutes
    return rows


def fixture_fetch(name, launch_utc):
    """A stand-in for ``dlrcore.supabase.fetch`` that answers ``latest_rating`` with the fixture.

    Any other table answers an empty list. No request is ever made, so no key is ever sent.
    """
    base_rows(name)  # an unknown fixture fails here, before anything starts

    def fetch(table, params=None):
        if table == "latest_rating":
            return fixture_rows(name, datetime.now(timezone.utc), launch_utc)
        return []

    return fetch


def _payload(name, now_utc):
    rows = fixture_rows(name, now_utc, now_utc)
    result = LatestRatings(
        rows_by_city={item["city"]: item for item in rows},
        elapsed_s=0.0,
        db_ok=True,
        last_success_utc=now_utc,
        never_had_data=False,
        timed_out=False,
    )
    return build_payload(result, now_utc=now_utc)


def _percent_above(entry):
    found = _PERCENT.match(entry["headline"])
    return int(found.group(1)) if found else None


def answer_key(name, now_utc):
    """The correct answers for a fixture, read from the payload the dashboard itself builds.

    Fixture A: ``normal``, ``late`` and ``above`` are sets of display names.
    Fixture B: ``not_trust`` and ``most_capacity`` are sets of display names, ``details`` is the one
    city whose details the tester opens. ``most_capacity`` is the single weather-based city with the
    largest percent above normal; two cities tying raises ValueError, so an ambiguous fixture cannot
    ship.
    """
    cities = _payload(name, now_utc)["cities"]

    def names(state):
        return {entry["name"] for entry in cities if entry["state"] == state}

    if name == "a":
        return {
            "normal": names("normal_in_use"),
            "late": names("data_late"),
            "above": {
                entry["name"]
                for entry in cities
                if entry["state"] == "weather_based" and _percent_above(entry) is not None
            },
        }
    if name == "b":
        above = [
            (_percent_above(entry), entry["name"])
            for entry in cities
            if entry["state"] == "weather_based" and _percent_above(entry) is not None
        ]
        top = sorted(above, reverse=True)
        if not top:
            raise ValueError("fixture b has no city above normal")
        if len(top) > 1 and top[0][0] == top[1][0]:
            raise ValueError("fixture b is ambiguous: two cities tie for the most extra capacity")
        return {
            "not_trust": names("data_late"),
            "most_capacity": {top[0][1]},
            "details": "El Paso",
        }
    raise ValueError(f"unknown fixture {name!r}; expected one of {FIXTURE_NAMES}")
