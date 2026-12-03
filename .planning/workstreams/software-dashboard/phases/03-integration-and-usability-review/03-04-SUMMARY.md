---
phase: 03-integration-and-usability-review
plan: 04
subsystem: testing
tags: [django, management-command, playwright, value-match, live-data, observation, sw-f12, d-09, d-12]

requires:
  - phase: 03-integration-and-usability-review
    provides: "03-01 valuematch.py (run_value_match, format_report, exit_code, until_text); 03-03 dlrcore/management/ package and the in-process server pattern"
provides:
  - "manage.py value_match: live criterion 1 run (one read, frozen rows, headless Chromium, per-field Markdown report, exit 0/1/2/3)"
  - "manage.py observe_refresh: dashboard-side SW-F12 observation of an hourly write against a stated bar (exit 0/1/2)"
  - "dlrcore/tests/observation.py: CityChange, lag_rows, format_observation, observation_exit, Tracker"
  - "03-VALUE-MATCH-LIVE.md: the live value-match report (175 fields, 0 mismatches, 0 unclaimed)"
affects: [03-06 TEST-RESULTS.md, 03-07 hourly-write observation run by the owner]

actuals:
  tokens: 15000
  tasks: 3
  commits: 3

plan_head_before: e937a969dda8b758af2e60e8d7ac17b0079c7e63
plan_head_after: 4b2bbd8135ed23a0ee1cd36ae509d795a07af178

tech-stack:
  added: []
  patterns:
    - "Pass-through recorder around dlrcore.supabase.fetch: keeps each table's rows and the failure kind (or exception type name), never error text"
    - "Frozen-rows fetch as a safety net behind the data layer's own cache; the cache read window is passed to run_value_match as the monotonic bracket"
    - "Spy in server threads only appends under a lock; the command thread drains it and writes all output"
    - "Tracker holds every comparison (baseline, newer valid time, until-text equality, computed_at match) so the command stays thin and the rules are unit-tested"

key-files:
  created:
    - frontend/dlrcore/management/commands/value_match.py
    - frontend/dlrcore/management/commands/observe_refresh.py
    - frontend/dlrcore/tests/observation.py
    - frontend/dlrcore/tests/test_live_commands.py
    - .planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-VALUE-MATCH-LIVE.md
  modified: []

key-decisions:
  - "value_match keeps the data layer's cache populated after its one real read, so the server serves exactly those rows with the read bracketed as (start of read, end of read); the frozen fetch only answers if the cache expires (the driver already aborts a run over 100 s)"
  - "A failed or empty day_ahead_upcoming read is also 'no observation' (returncode 2), not a Forecast pass: the plan names only latest_rating, but a run that could not read a table must not report 'Mismatches: 0'"
  - "Lag seconds are rounded up, so 160.2 s against a bar of 160 s is over the bar; exactly 160 s is within it"
  - "observation_exit treats fewer than four cities, or no cities, as not observed (2)"
  - "observe_refresh reads computed_at through the original fetch (outside the spy) at most once per 60 s and only after a change; after the window it waits out the remaining throttle (at most 60 s) for one last read if a change still lacks its write time"

patterns-established:
  - "Live commands carry a browser-tagged twin test with patched fetch, plus 'no address or key in output' tests against the test settings' values"

requirements-completed: [SW-F12]

coverage:
  - id: D1
    description: "value_match reports zero mismatches for fixture rows, fails on a wrong display, and treats a failed or empty read as no observation"
    requirement: SW-F12
    verification:
      - kind: e2e
        ref: "cd frontend && .venv/bin/python manage.py test dlrcore.tests.test_live_commands.ValueMatchCommandTests --tag browser"
        status: pass
    human_judgment: false
  - id: D2
    description: "Neither command prints or writes the database address or key"
    requirement: SW-F12
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_live_commands.py#ValueMatchCommandTests.test_output_carries_no_address_or_key and ObserveCommandTests.test_a_window_with_no_new_row_is_not_observed"
        status: pass
    human_judgment: false
  - id: D3
    description: "observe_refresh computes write-to-server, server-to-page and write-to-page lags; equal to the bar is within, one second more is over, no page time is not observed"
    requirement: SW-F12
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_live_commands.py#ObservationTests and TrackerTests"
        status: pass
    human_judgment: false
  - id: D4
    description: "observe_refresh follows a new valid time from the dashboard's own read to the card's Current until text (headless run, about 63 s)"
    requirement: SW-F12
    verification:
      - kind: e2e
        ref: "frontend/dlrcore/tests/test_live_commands.py#ObserveCommandTests.test_a_new_row_is_followed_from_the_server_to_the_page"
        status: pass
    human_judgment: false
  - id: D5
    description: "Live value match against the real database: 175 fields, 0 mismatches, 0 unclaimed, 0 indeterminate"
    requirement: SW-F12
    verification:
      - kind: manual
        ref: ".planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-VALUE-MATCH-LIVE.md"
        status: pass
    human_judgment: false
  - id: D6
    description: "End-to-end observation across a real hourly pipeline write against a bar"
    requirement: SW-F12
    verification: []
    human_judgment: true
    rationale: "Needs a real hourly write; the owner runs observe_refresh in plan 03-07 after fixing the bar (D-13)"

duration: 40min
completed: 2026-11-30
status: complete
---

# Phase 3 Plan 04: Live value match and refresh observation Summary

**Two read-only commands: `value_match` (live criterion 1, per-field Markdown report) and `observe_refresh` (per-city write, server and page timestamps against a stated bar), plus the first live run: 175 fields checked against the real database, 0 mismatches, 0 unclaimed.**

## Performance

- **Duration:** about 40 min of work (estimate; excludes the 8-minute full-suite run)
- **Tasks:** 3 (one tracer, one TDD, one live run)
- **Files:** 5 created, 0 modified

## Accomplishments

- `manage.py value_match` reads `latest_rating` and `day_ahead_upcoming` once through the data layer, serves those same rows to an in-process server on 127.0.0.1, renders overview, History and Forecast per city in headless Chromium and compares with `run_value_match`. A wrong display (tested by shifting the amps formatter by one amp) exits 1 with a MISMATCH row. A failed or empty read writes "Result: no observation" with a PENDING-HUMAN line and exits 2, never "Mismatches: 0".
- The live run on this machine worked: `Rows read: latest_rating 4, day_ahead_upcoming 12`, `Fields checked: 175`, `Mismatches: 0`, `Unclaimed: 0`, `Indeterminate: 0`, viewport 1366 x 768, run 2026-11-30 04:38 UTC. The report was committed after Task 3's verify (no host or key shapes).
- `manage.py observe_refresh --bar-s N` runs the real dashboard with the real clock, spies on the dashboard's own reads, detects a new valid time at the server and on the card, reads `computed_at` at most once per 60 s after a change, and reports three lags per city. A full run with a new row appearing mid-run was exercised end to end (the page polls no sooner than 60 s, so that test takes about a minute).
- The comparison rules live in `dlrcore/tests/observation.py` (`lag_rows`, `observation_exit`, `format_observation`, `Tracker`) and are unit-tested, including the bar edge: 160 s against a bar of 160 is within; against 159 it is over.

## Task Commits

1. **Task 1: Tracer, value_match reads once, freezes, serves, renders, reports** - `4ecb029` (feat)
2. **Task 2: observe_refresh and the observation helpers** - `6a0a5f8` (feat)
3. **Task 3: Live value match recorded** - `4b2bbd8` (test)

Tracer gate: auto mode off, `human_verify_mode` end-of-phase, tracer `<verify>` automated-only; the verify re-ran green before Task 2, so expansion continued.

## Files Created/Modified

- `frontend/dlrcore/management/commands/value_match.py` - live criterion 1 command
- `frontend/dlrcore/management/commands/observe_refresh.py` - dashboard-side observation command
- `frontend/dlrcore/tests/observation.py` - lag arithmetic, verdicts, report, change tracker
- `frontend/dlrcore/tests/test_live_commands.py` - 25 tests (`ValueMatchCommandTests`, `ObservationTests`, `TrackerTests`, `ObserveCommandTests`)
- `.planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-VALUE-MATCH-LIVE.md` - the live report

## Findings Against the Dashboard

None. The live run found no MISMATCH, UNCLAIMED or INDETERMINATE row, so nothing is filed against UI-06, UI-07, HEAD-01, FRESH-01, STA-02 or STA-03.

## Decisions Made

See `key-decisions` above. Two matter to later plans: the observation bar is a required argument that plan 03-07 fixes before the hourly run, and observed write-to-server lags compare the database's `computed_at` with this machine's clock, so a skewed local clock shows up as a skewed lag.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing critical functionality] A failed day-ahead read is also "no observation"**
- **Found during:** Task 1
- **Issue:** The plan's no-observation rule names only the latest read. If `day_ahead_upcoming` failed while `latest_rating` worked, the driver would be handed `None` and would compare the Forecast pages against the "can't load" sentence, reporting MATCH for a table that was never read.
- **Fix:** Either table failing (database error, never had data) is returncode 2 with the table name and failure kind in the reason. An empty day-ahead table that answered is still a valid read.
- **Files modified:** frontend/dlrcore/management/commands/value_match.py
- **Commit:** 4ecb029

### Process notes

**2. [Process] TDD order for Task 2**
- The helpers and the command were written before the tests for them, so there was no separate RED commit. The first browser run of the new-row test failed (RED in effect): the test's fixture times were in the future relative to the real clock, so the "new" time was older than the baseline and the tracker rightly ignored it. The test, not the code, was fixed (times derive from the real clock; `DLR_REFRESH_S=60` so the run is about a minute).

**3. [Process] `DJANGO_DEBUG=1` for the live run**
- The first live attempt stopped at settings with "DJANGO_SECRET_KEY is not set" (debug off). The README documents `DJANGO_DEBUG=1` in front of the command for a single local run, so the run used it. No credential was read, printed or copied; the database settings loaded by themselves and the read succeeded. The PENDING-HUMAN fallback was not needed.

### Environment notes (not code deviations)

- The per-plan commit ledger file in the git directory could not be written (the sandbox refuses writes there, as in plans 03-01 and 03-03). The base commit `e937a96` was recorded before the first commit; `git rev-list --count e937a96..HEAD` is 3 before this metadata commit.
- Plan was run sequentially on `feature/dashboard`, not an agent worktree, so the `agent-*` branch allow-list was not applied; HEAD was a named non-default branch and the root-pin guard passed before every commit.

**Total deviations:** 1 auto-fixed (Rule 2), 2 process notes. **Impact:** none on scope.

## Issues Encountered

- The new-row test cannot be shorter than about a minute because the page never polls faster than every 60 s. It adds about 63 s to the browser suite.

## Known Stubs

None.

## Threat Flags

None. Both commands only call `dlrcore.supabase.fetch` (GET, read-only key) and add no endpoint, URL, setting or schema.

## Next Phase Readiness

- Plan 03-06 can quote `03-VALUE-MATCH-LIVE.md` for criterion 1: live source, 175 fields, 0 mismatches.
- Plan 03-07 runs `manage.py observe_refresh --bar-s <bar>` (with `DJANGO_DEBUG=1` if no secret key is set) across one hourly write; start it a few minutes before the write and leave the default 75-minute window.
- The detail view's share of the value match stays pending (D-02).

## Self-Check: PASSED

- FOUND: `value_match.py`, `observe_refresh.py`, `observation.py`, `test_live_commands.py`, `03-VALUE-MATCH-LIVE.md`
- FOUND commits: `4ecb029`, `6a0a5f8`, `4b2bbd8`
- Acceptance: `rg -c "from dlrcore.tests.valuematch import"` prints 1; `rg -c "returncode=2"` prints 1; no `SUPABASE_URL` or `SUPABASE_PUBLISHABLE_KEY` in the commands; `rg -c "def lag_rows|def format_observation|def observation_exit"` prints 3; `rg -c "city,valid_time,computed_at"` prints 1; Task 3 verify exits 0 and the report is tracked.
- `manage.py test dlrcore.tests.test_live_commands`: 25 tests OK (18 without the browser tag, 7 with it, no skips); `test_hygiene` and `test_no_cross_city`: 15 tests OK.
- Full suite `cd frontend && .venv/bin/python manage.py test`: 656 tests OK in about 8 minutes (an asyncio "task destroyed" notice from Playwright teardown printed in the output; it is not a failure).
- `requirements.mark-complete SW-F12` found no SW-F12 row in REQUIREMENTS.md (it is a test-requirement ID from the dashboard docs), so no checkbox changed.
