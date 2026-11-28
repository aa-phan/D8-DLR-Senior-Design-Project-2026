---
phase: 01-foundation-and-fail-safe
plan: 10
subsystem: testing
tags: [django, python, fail-safe, containment, decimal, zoneinfo]

requires:
  - phase: 01-foundation-and-fail-safe
    provides: decide_state, the formatters, build_payload and the Home and Forecast pages (plans 01-02 to 01-07)
provides:
  - MAGNITUDE_LIMIT (10**9) bound on every row number; a number at or beyond it counts as missing
  - total formatters and a total decide_state (no raise for any number or timestamp a row can carry)
  - per-city containment in the payload and per-row containment on the Forecast page
  - test_extreme_values.py, the gap truth 8 tests at four levels
affects: [01-11, 01-12, dashboard-detail workstream]

actuals:
  tokens: 14000
  tasks: 3
  commits: 6

plan_head_before: 8cff5c4feba8963bd0c61d52f41026a330b6bdc7
plan_head_after: 0bfb0344b3e1517dad664f51014ad194d91981be

tech-stack:
  added: []
  patterns:
    - "Bound a number with one chained comparison (-LIMIT < x < LIMIT): exact for a huge int, false for NaN and infinities"
    - "Contain a failure at the unit that owns it (one city entry, one forecast row) and log the exception type and key only"

key-files:
  created:
    - frontend/dlrcore/tests/test_extreme_values.py
  modified:
    - frontend/dlrcore/formatting.py
    - frontend/dlrcore/states.py
    - frontend/dlrcore/payload.py
    - frontend/homepage/views.py

key-decisions:
  - "MAGNITUDE_LIMIT is 10**9 (either sign): below it Decimal quantize at 28 digits and float arithmetic cannot overflow, and 999,999,999 A still formats"
  - "A rating whose change from normal cannot be shown (whole_percent is None) is a row the table cannot place: Data late with the normal rating, never a weather-based figure"
  - "An extreme valid_time keeps the state decided by age, staleness and status, and only current_until_display becomes null (valid_time is not a state input)"
  - "When building one city's entry raises, that city falls back to decide_state(key, None, ...) and one warning names the exception type and city key, with no row value"
  - "A static_rating_amps of 1e-300 now gives Data late with '0 A per wire'; a lower bound on a believable normal rating would change the ch. 5.2 rules, so it is recorded for the owner, not made here"

patterns-established:
  - "Number bound: _usable in formatting.py and _number in states.py use the same chained comparison against MAGNITUDE_LIMIT"
  - "Containment warning shape: 'unexpected %s <doing what> <key>' with type(error).__name__ only"

requirements-completed: [SW-NF1, STA-02]

coverage:
  - id: D1
    description: "decide_state never raises and returns an explicit state for 1e29, 1e300, 1e308, -1e308 and 10**400 in rating_amps, static_rating_amps and age_minutes (status ok and fallback), and for 9999-12-31 and year-1 timestamps"
    requirement: "SW-NF1"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_extreme_values.py#DecideStateExtremeTests"
        status: pass
    human_judgment: false
  - id: D2
    description: "An extreme number is treated as missing: extreme rating gives Data late with the normal rating, extreme normal rating gives Data unavailable (ok) or Normal rating in use (fallback), extreme age gives Data late with no age"
    requirement: "STA-02"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_extreme_values.py#DecideStateExtremeTests"
        status: pass
    human_judgment: false
  - id: D3
    description: "One poisoned MIDLAND row leaves /api/ratings/ and all four Home pages at 200, with MIDLAND explicit and the other three cities unchanged"
    requirement: "SW-NF1"
    verification:
      - kind: integration
        ref: "frontend/dlrcore/tests/test_extreme_values.py#ApiExtremeTests,HomePageExtremeTests,ApiMatrixExtremeTests,HomeMatrixExtremeTests"
        status: pass
    human_judgment: false
  - id: D4
    description: "The Forecast page answers 200 for every city while MIDLAND's day-ahead rows carry extreme amps, lead times or timestamps: unshowable values are the dash, unusable lead times drop the row, other cities unchanged"
    requirement: "SW-NF1"
    verification:
      - kind: integration
        ref: "frontend/dlrcore/tests/test_extreme_values.py#ForecastExtremeTests"
        status: pass
    human_judgment: false
  - id: D5
    description: "An unexpected exception for one city or one forecast row is contained to that city or row; the warning carries the exception type and the city key only"
    requirement: "SW-NF1"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_extreme_values.py#PayloadContainmentTests,ForecastExtremeTests.test_an_unexpected_failure_drops_that_row_only"
        status: pass
    human_judgment: false

duration: 25min
completed: 2026-11-28
status: complete
---

# Phase 1 Plan 10: Extreme row values never take a page down Summary

**A MAGNITUDE_LIMIT bound on every row number, overflow-safe Central Time and valid-time handling, and per-city and per-row containment, so one poisoned database row can no longer turn /api/ratings/, Home or Forecast into a 500 (gap truth 8, WR-03).**

## Performance

- **Duration:** about 25 min (start time was not captured; estimate)
- **Completed:** 2026-11-28T06:30Z
- **Tasks:** 3
- **Files modified:** 5 (4 source, 1 new test module)

## Accomplishments

- A number at or beyond 10**9 (either sign) now counts as missing in `formatting._usable`, `formatting._to_decimal` and `states._number`. An extreme rating gives Data late with "1,825 A per wire" and "Use normal rating", an extreme normal rating gives Data unavailable (ok) or Normal rating in use with no amps line (fallback), and an extreme age gives Data late with no age.
- `whole_percent`, the age and lead phrases, `central_time_display` and `central_datetime_display` return None instead of raising; `states._current_until` guards the valid-time sum. Every probe from the verifier (1e29, 1e300, 1e308, 10**400, 9999-12-31T23:59:59Z with offsets, year 1) now decides.
- `payload._city_entry` contains a failure for one city: that city falls back to `decide_state(key, None, ...)`, the other three entries are equal to the unfailed build, and one warning logs the exception type and city key only.
- `_outlook_rows` drops rows with an unusable lead time and contains a failure per row with a type-only warning.
- The new `test_extreme_values.py` has 31 tests (28 subtests-heavy methods) at four levels: `decide_state`, Home, `/api/ratings/` and Forecast.

## Task Commits

1. **Task 1: Tracer, one MIDLAND rating of 1e29** - RED `cf17ec7` (test), GREEN `eae2f59` (feat)
2. **Task 2: decide_state and the formatters are total** - RED `5e8f0db` (test), GREEN `7c50c0f` (feat)
3. **Task 3: Forecast page survives extreme rows, per row** - RED `59af82c` (test), GREEN `0bfb034` (feat)

**Plan metadata:** committed after this summary (docs: complete plan)

## TDD Gate Compliance

RED then GREEN commits exist for every task (no REFACTOR commit was needed).

- **Task 1 RED:** `manage.py test dlrcore.tests.test_extreme_values` ran 3 tests: ApiExtremeTests and HomePageExtremeTests errored with `decimal.InvalidOperation` raised from `amps_display` on rating_amps 1e29 (the planned failure), and PayloadContainmentTests errored with the injected `ArithmeticError` escaping `build_payload`. Semantic assessment: all three target tests executed and failed for the planned reason (no bound, no containment); no import, syntax or fixture fault.
- **Task 2 RED:** 21 tests, 10 failures and 13 errors, all in the planned places: `InvalidOperation` and `OverflowError` from `whole_percent`, the phrase helpers, `central_*_display` and the `valid_time + timedelta` sum, plus the API and Home matrices for extreme valid times. Existing test classes still passed.
- **Task 3 RED:** 4 tests, 3 errors: `OverflowError` for lead_minutes 1e308 and 10**400, and the injected `RuntimeError` escaping the view. The extreme-amps case already passed because Task 1 and 2 made `amps_display` total; it stays as a regression guard.

## Files Created/Modified

- `frontend/dlrcore/formatting.py` - MAGNITUDE_LIMIT, `_usable`, bounded `_to_decimal` and `_whole`, total `whole_percent`, None-on-overflow Central Time displays
- `frontend/dlrcore/states.py` - `_number` bounded, `_current_until`, an unplaceable percentage falls to Data late
- `frontend/dlrcore/payload.py` - logger, `_entry(state)`, per-city containment in `_city_entry`
- `frontend/homepage/views.py` - logger, bounded lead time and per-row containment in `_outlook_rows`
- `frontend/dlrcore/tests/test_extreme_values.py` - new; constants BAD_CITY, EXTREME_NUMBERS, EXTREME_TIMES; classes ApiExtremeTests, HomePageExtremeTests, PayloadContainmentTests, FormattingExtremeTests, DecideStateExtremeTests, ForecastExtremeTests, ApiMatrixExtremeTests, HomeMatrixExtremeTests

## Decisions Made

See `key-decisions` above. No schema 1 key was added, renamed or removed (D-01); the state is still decided once in Python in the ch. 5.2 order (D-04); the Forecast failure copy is unchanged (D-05, D-07).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Test expectation for 9999-12-31T23:59:59Z on the Forecast page**
- **Found during:** Task 3 (RED run)
- **Issue:** The plan lists "an extreme valid_time" as showing the dash. 9999-12-31T23:59:59Z is still December 31, 5:59 PM in Central Time, so it displays; only 9999-12-31T23:59:59-12:00 and 0001-01-01T00:00:00Z overflow.
- **Fix:** The test expects zero dashes for the Z value and one for the other two, matching the actual rule "a time that cannot be shown in Central Time is the dash".
- **Files modified:** frontend/dlrcore/tests/test_extreme_values.py
- **Commit:** 59af82c

**2. [Rule 3 - Blocking] FORECAST_ROW_LIMIT (4) prevents one page holding every poisoned MIDLAND row at once**
- **Found during:** Task 3 (test design)
- **Issue:** The behavior list describes eight MIDLAND rows, but the table shows at most four.
- **Fix:** Each poisoned row is tested in its own subTest alongside one ordinary row; the same assertions hold.
- **Files modified:** frontend/dlrcore/tests/test_extreme_values.py
- **Commit:** 59af82c

**Total deviations:** 2 auto-fixed (1 bug in a test expectation, 1 blocking test-design constraint). **Impact:** none on behavior; tests are narrower per case but cover every listed value.

## Issues Encountered

One pre-existing, unrelated failure remains in the quick and full suites: `test_traceability...test_approved_gaps_are_on_the_roadmap_requirements_line_of_their_phase (UI-18)` fails with `4 != 1` because the gap-closure planning commit `8cff5c4` put UI-18 on `ROADMAP.md` four times. Plan 01-10 changes no planning file. Logged in `deferred-items.md` for plans 01-11/01-12. Every other test passes: quick suite 360 tests, full suite 388 tests with the browser tests run.

## Known Stubs

None.

## Threat Flags

None. The plan's threat model (T-01-25, T-01-26, T-01-27) is mitigated: bound and containment tests cover denial of service, no weather-based figure from an extreme number, and no row value in the warnings.

## Next Phase Readiness

Gap truth 8 is closed. Plan 01-11 (UI-18) and 01-12 (WR-02, WR-04, FOUNDATION-INTERFACE.md) remain, and 01-12 or 01-11 should resolve the roadmap-count test above. Recorded for the owner: static_rating_amps 1e-300 shows "0 A per wire" under Data late.

## Self-Check: PASSED

- Files present: formatting.py, states.py, payload.py, homepage/views.py, tests/test_extreme_values.py
- Commits present on HEAD: cf17ec7, eae2f59, 5e8f0db, 7c50c0f, 59af82c, 0bfb034
- Acceptance greps: MAGNITUDE_LIMIT in formatting.py (3), states.py (4), views.py (3); `logger.warning` in payload.py (1) and views.py (1); `def _entry` (1); `def _current_until` (1); `except OverflowError` in formatting.py (2) and states.py (1); `class ForecastExtremeTests` (1)
- Verification: `test_extreme_values`, `test_states`, `test_formatting`, `test_api` pass unchanged; the full suite passes except the one pre-existing traceability test above
