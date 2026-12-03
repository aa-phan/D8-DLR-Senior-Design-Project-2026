---
phase: 01-foundation-and-fail-safe
plan: 04
subsystem: api
tags: [django, state-machine, fail-safe, formatting, central-time, json-contract, tdd]

requires:
  - phase: 01-foundation-and-fail-safe
    provides: "plan 01-01 thin states.py, formatting.py, payload.py, fixtures.row() and GET /api/ratings/"
provides:
  - "dlrcore.states.decide_state complete: ch. 5.2 order, 90-minute late rule, plain reasons, malformed-row handling, current-until time"
  - "dlrcore.formatting: age_phrase, age_words, lead_phrase, central_datetime_display, parse_timestamp, headline_for_percent (all hand-built, no strftime)"
  - "dlrcore.payload: age_line, announce, late.announce, current_until_display filled; banner_for(payload)"
  - "frontend/dlrcore/tests/fixtures.py named rows (ROW_*, rows_all_four, rows_three_cities, without) shared with plans 01-05 to 01-07"
  - "frontend/dlrcore/tests/age_phrase_vectors.json: 12 shared age-phrase vectors for Python and the browser script"
affects: [01-05, 01-06, 01-07, 01-08, dashboard-detail]

actuals:
  tokens: 17900
  tasks: 3
  commits: 5

tech-stack:
  added: []
  patterns:
    - "One pure state function over exactly one row; combining cities is structurally impossible and an AST scan proves no call site does it"
    - "late_in_s = max(0, floor(5400 - age*60 - elapsed)) is the single late rule; the script only asks 'elapsed >= late_in_s'"
    - "Every sentence the screen shows is built in the payload; codes map to fixed lines and no database text is copied into a string"
    - "Clock strings are built by hand from hour, minute and a month table; zoneinfo plus the pinned tzdata supplies the zone"

key-files:
  created:
    - frontend/dlrcore/tests/test_states.py
    - frontend/dlrcore/tests/test_formatting.py
    - frontend/dlrcore/tests/test_no_cross_city.py
    - frontend/dlrcore/tests/age_phrase_vectors.json
  modified:
    - frontend/dlrcore/states.py
    - frontend/dlrcore/formatting.py
    - frontend/dlrcore/payload.py
    - frontend/dlrcore/tests/fixtures.py
    - frontend/dlrcore/tests/test_api.py

key-decisions:
  - "age_text is fixed text only (No rating received yet, the Data unavailable sentence) and None whenever a row has an age; the page composes '<age_prefix> <phrase>' from age_s. This is what 01-07's script contract needs ('age_text when set'); 01-01's thin version had put '12 min ago' there"
  - "A fallback row that carries the code EXHAUSTED shows the station line even if the exhausted flag is false, because COLUMN-GUIDE ch. 3 lists EXHAUSTED as a code with a documented plain reason; the flag-true path is unchanged"
  - "A negative age_minutes counts as zero minutes (the longer-lived reading), and a static_rating_amps that is zero or negative counts as unknown, so a late card never prints '0 A per wire'"
  - "Reasons never trust array order or element type: known codes sort into G1, G2, G3, G4, G6; any non-string or unrecognised element, G5 included, adds one 'A safety check failed' line last"
  - "A row the ch. 5.2 table cannot place shows Data late with the normal rating, or Data unavailable with no amps when the normal rating is unknown (RESEARCH Open Question 2, as recommended)"

patterns-established:
  - "Pattern: RED commits stub new functions as returning None so tests fail on planned assertions, not on import errors"
  - "Pattern: payload tests build LatestRatings directly with a fixed now_utc; endpoint tests patch dlrcore.supabase.fetch and clear the cache in setUp"

requirements-completed: [STA-02, STA-03, UI-15, DATA-06, DATA-07, DATA-08, FRESH-02, SW-NF1]

coverage:
  - id: D1
    description: "decide_state follows ch. 5.2 in order and never shows a weather-based value for a late, unavailable or unplaceable row (late rows keep the normal rating only)"
    requirement: "STA-02"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_states.py#StateOrderTests, LateTextTests, MalformedRowTests"
        status: pass
    human_judgment: false
  - id: D2
    description: "A fallback row that is not late shows Normal rating in use with plain reason lines in check order, exhausted alone, one line for unknown codes, Reason not recorded for empty lists"
    requirement: "STA-03"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_states.py#ReasonTests"
        status: pass
      - kind: integration
        ref: "frontend/dlrcore/tests/test_api.py#FallbackReachesJsonTests"
        status: pass
    human_judgment: false
  - id: D3
    description: "The 90-minute rule and late_in_s agree at every boundary (89 min at 0, 30, 59, 59.5 and 60 s; 90 min; flag true with small age; missing age) so the script's single comparison matches Python"
    requirement: "FRESH-02"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_states.py#LateBoundaryTests"
        status: pass
    human_judgment: false
  - id: D4
    description: "Payload always has four city entries in fixed order, each from its own row alone; absent cities show Data late with a dash; unknown city keys are ignored"
    requirement: "UI-15"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_api.py#PayloadBoundaryTests"
        status: pass
    human_judgment: false
  - id: D5
    description: "Amps and percentages round half up (2150.5 gives 2,151 A; 18.5 gives +19%); Central Time strings are correct for CST and CDT with no Windows-unsafe directive; age phrases match 12 shared vectors"
    requirement: "DATA-07"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_formatting.py (27 tests)"
        status: pass
    human_judgment: false
  - id: D6
    description: "Unknown columns change neither the state nor the payload; the payload holds no number except schema, refresh_after_s, age_s and late_in_s and never the key"
    requirement: "DATA-08"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_states.py#ColumnAndPurityTests; test_api.py#PayloadBoundaryTests, PayloadThroughTheEndpointTests"
        status: pass
    human_judgment: false
  - id: D7
    description: "No code path combines city rating or capacity values (DATA-06). The automated AST scan passes and can fail (it flags max, sum and statistics calls over amps or city collections); the requirement's Done-when is a code review"
    requirement: "DATA-06"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_no_cross_city.py"
        status: pass
    human_judgment: true
    rationale: "DASHBOARD-REQUIREMENTS DATA-06 Done-when is a human code review of states.py and payload.py; the scan covers only calls to named combining functions"

plan_head_before: 7da601565654ad930b401c7af0a2b7debac16dcf
plan_head_after: 65ca5e97e2a420aff62854b9daa86651a9938b42

duration: 8min
completed: 2026-11-27
status: complete
---

# Phase 1 Plan 04: State rules, display formatting and complete payload Summary

**One pure decide_state with the 90-minute late_in_s rule, plain-language reasons in check order, malformed-row handling, hand-built Central Time and age phrases, and a schema 1 payload that carries every string the screen needs and no weather value for a late card**

## Performance

- **Duration:** 8 min
- **Started:** 2026-11-27T00:35:09Z
- **Completed:** 2026-11-27T00:42:47Z
- **Tasks:** 3 (5 task commits: 1 tracer, 2 TDD pairs)
- **Files modified:** 9 (4 created, 5 modified)

## Accomplishments

- A fallback row that is not late reaches `/api/ratings/` as Normal rating in use, neutral role, "At normal rating", the normal amps only and its plain reason line. The wording never contains a code, "fallback", "dynamic" or "static" (STA-03, defect V4).
- `decide_state` pins every boundary the plan lists: `late_in_s = max(0, floor(5400 - age*60 - elapsed))`; late when the flag is not false, the age is missing, or the budget is spent; 89 min at 59.5 s is already late. Malformed rows (unknown or missing status, ok without a rating, ok without a usable normal rating) resolve to Data late or Data unavailable, never to a weather-based value.
- Reasons follow check order G1, G2, G3, G4, G6 whatever the array order, collapse to one line for `exhausted`, one "A safety check failed" line for every unrecognised element (G5 included), and "Reason not recorded" for an empty, null or missing list.
- `formatting` gained age phrases (short and spoken), lead phrase, Central date-time, timestamp parsing and the percent headline, all without a platform date-format directive (a test reads the source to prove it). The 12 age-phrase vectors are one JSON file that plan 01-07's browser test reads against the script.
- The payload fills `age_line`, `announce`, `late.announce` and `current_until_display` and adds `banner_for`. Four entries always come back, each built from its own row alone; an AST scan over `dlrcore` and `homepage` finds no call that combines city values (DATA-06).

## Task Commits

1. **Task 1: Tracer, a fallback row with G4 reaches the JSON** - `fe60522` (feat)
2. **Task 2: State rules** - `2473de3` (test, RED), `3bb5293` (feat, GREEN)
3. **Task 3: Display formatting and the complete payload** - `af35b03` (test, RED), `65ca5e9` (feat, GREEN)

**Plan metadata:** recorded by the docs commit that follows this file.

## Files Created/Modified

- `frontend/dlrcore/states.py` - complete `decide_state`, `REASON_TEXT`, `CHECK_ORDER`, reason constants, late and unavailable builders
- `frontend/dlrcore/formatting.py` - age phrases, lead phrase, Central date-time, `parse_timestamp`, `headline_for_percent`
- `frontend/dlrcore/payload.py` - filled strings, `banner_for`
- `frontend/dlrcore/tests/fixtures.py` - 23 named rows, `rows_all_four()`, `rows_three_cities()`, `without()`
- `frontend/dlrcore/tests/age_phrase_vectors.json` - 12 shared vectors
- `frontend/dlrcore/tests/test_states.py` (54 tests), `test_formatting.py` (27), `test_no_cross_city.py` (9), `test_api.py` (payload classes added)

## Decisions Made

See `key-decisions` above. The two that later plans must know: `age_text` is now fixed text only, so the page and script compose the age from `age_prefix` and `age_s` (the Python side already does this in `age_line`); and `EXHAUSTED` as a code is treated like `exhausted` true.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] `age_text` held a phrase for rows with an age**
- **Found during:** Task 3 (comparing the planned `age_line` rule with 01-07's script contract)
- **Issue:** 01-01's thin states set `age_text` to "12 min ago" for every row. The plan's `age_line` rule ("age_text when set") and 01-07 ("age_text when set, the dash when age_s is null, otherwise prefix plus phrase") both need `age_text` to be fixed text only. Left as it was, `age_line` would have shown "12 min ago" with no prefix.
- **Fix:** `age_text` is `None` for any row with an age and for a row with no age; it is set only for no row and for Data unavailable.
- **Files modified:** `frontend/dlrcore/states.py`
- **Verification:** `PayloadStringTests.test_age_text_is_fixed_text_only`, `test_age_line_*`
- **Committed in:** `65ca5e9`

**2. [Rule 2 - Missing Critical] Defensive handling the plan implied but did not list**
- **Found during:** Task 2
- **Issue:** `static_rating_amps` of 0 or a negative number would have printed "0 A per wire" on a late card, and a non-string or list element in `fallback_gates` would raise on a set lookup.
- **Fix:** the normal rating must be a positive number; reasons only look up string codes and count any other element as unrecognised. Tests cover both.
- **Files modified:** `frontend/dlrcore/states.py`
- **Verification:** `MalformedRowTests`, `ReasonTests.test_unrecognised_codes_collapse_into_one_line`
- **Committed in:** `3bb5293`

**3. [Rule 3 - Blocking] `parse_timestamp` added in Task 2, not Task 3**
- **Found during:** Task 2
- **Issue:** `current_until_utc` (a Task 2 behaviour) needs timestamp parsing, which the plan lists under Task 3.
- **Fix:** `parse_timestamp` was added with Task 2; its full tests live in `test_formatting.py` with Task 3.
- **Files modified:** `frontend/dlrcore/formatting.py`
- **Committed in:** `3bb5293`

---

**Total deviations:** 3 auto-fixed (1 bug, 1 missing critical, 1 blocking)
**Impact on plan:** none on scope; the first keeps the payload consistent with the 01-07 script contract.

## Issues Encountered

- **Plan commit ledger not persisted.** As in 01-01, the base is held by hand: `7da601565654ad930b401c7af0a2b7debac16dcf` (the 01-03 docs commit). `commits: 5` is measured with `git rev-list --count` from that base to `65ca5e9`.
- **Pin guard run as split commands.** The tool refuses compound git scripts, so `git rev-parse --show-toplevel` was compared with the pinned path before every write batch and commit (always equal). Branch is `feature/dashboard`.
- **RED stubs.** The Task 3 RED commit adds placeholder functions returning `None` so the tests fail on their planned assertions instead of on imports.
- **Tracer gate.** The tracer's `<verify>` is automated only; it was re-run after the commit and again as part of every later run, and passed, so expansion continued without a checkpoint.

## Flagged for the owner and the verifier

- DATA-06's Done-when is a human code review (Task 2 `<human-check>`). The automated scan passes and the author's own read of `states.py` and `payload.py` found no expression that combines amps or per-city values across cities, but the review is still the verifier's.
- RESEARCH Open Question 2 was resolved as recommended (unplaceable row gives Data late, or Data unavailable without a normal rating). If the owner prefers Normal rating in use with "Reason not recorded", only `states.py` and `test_states.py` change.
- The late boundary is "at or past 90 minutes of effective age" (one second earlier than "over 90 minutes"); recorded in the plan and implemented as written.

## User Setup Required

None - no external service configuration required.

## Known Stubs

None. No placeholder text or hardcoded empty display value remains in the files this plan changed.

## Threat Flags

None. No new endpoint, auth path or schema; T-01-11 (integrity of the displayed rating) and T-01-12 (no database text in display strings) are mitigated and tested.

## Next Phase Readiness

- Plans 01-05 and 01-06 can render pages from `build_payload` and `banner_for`; every string, the age line and the announcement arrive ready.
- Plan 01-07's script can read `age_phrase_vectors.json` directly; `late_in_s` and `age_s` are the only numbers it needs.
- Quick suite: `cd frontend && DJANGO_DEBUG=1 .venv/bin/python manage.py test dlrcore homepage --exclude-tag browser` runs 204 tests, OK.

## Self-Check: PASSED

All 9 files exist on disk; commits fe60522, 2473de3, 3bb5293, af35b03 and 65ca5e9 are ancestors of HEAD.

---
*Phase: 01-foundation-and-fail-safe*
*Completed: 2026-11-27*
