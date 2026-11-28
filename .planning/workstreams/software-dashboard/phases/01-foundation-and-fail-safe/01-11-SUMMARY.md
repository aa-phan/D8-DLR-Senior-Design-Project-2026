---
phase: 01-foundation-and-fail-safe
plan: 11
subsystem: testing
tags: [django, python, requests, threading, timeout, deadline, ui-18, fail-safe]

requires:
  - phase: 01-foundation-and-fail-safe
    provides: supabase.fetch, the data layer's lock and 60 s back-off, the Home, History and Forecast pages, /api/ratings/ (plans 01-01 to 01-07)
provides:
  - SUPABASE_DEADLINE_S = 3.5, one total wall-clock deadline on a database read, with SUPABASE_TIMEOUT sized under it
  - supabase.fetch running the old request body (now _request) in a daemon worker joined for the deadline
  - tests/slow_db.py, a local SlowDatabase server (ok, silent, trickle_body, trickle_headers) and use_slow_database
  - the UI-18 page-time tests (test_page_time_bound.py) and DeadlineTests in test_supabase.py
  - README, FOUNDATION-INTERFACE.md and DASHBOARD-REQUIREMENTS.md UI-13 stating the 3.5 s wait, tied to the setting by test_docs.py
affects: [01-12, dashboard-detail workstream]

actuals:
  tokens: 7700
  tasks: 3
  commits: 4

plan_head_before: df4ac9a5e8052463143141263bcd6ce254837e11
plan_head_after: ec6471308be5942b24c9a9449f643688afec133e

tech-stack:
  added: []
  patterns:
    - "Bound a blocking call that a per-receive timeout cannot bound with a daemon worker thread joined for a total deadline; the worker touches no shared state"
    - "Re-raise a worker's UpstreamError as a fresh one with from None so the message stays the kind and the context is suppressed"
    - "A local scripted HTTP server (SlowDatabase) with live-mutable mode, so a test can switch a database from good to trickling mid-test"

key-files:
  created:
    - frontend/dlrcore/tests/slow_db.py
    - frontend/dlrcore/tests/test_page_time_bound.py
  modified:
    - frontend/frontend/settings.py
    - frontend/dlrcore/supabase.py
    - frontend/dlrcore/tests/test_supabase.py
    - frontend/dlrcore/tests/test_docs.py
    - frontend/README.md
    - .planning/workstreams/software-dashboard/docs/FOUNDATION-INTERFACE.md
    - .planning/workstreams/software-dashboard/docs/DASHBOARD-REQUIREMENTS.md

key-decisions:
  - "A total deadline of 3.5 s through a worker thread joined with a timeout, not a tighter timeout tuple: requests applies its read timeout to each receive, so a byte every 0.5 s never trips it, and the connect timeout does not cover the name lookup"
  - "SUPABASE_TIMEOUT becomes (3.05, 3.0): each wait sits at or under the deadline, so a silent server ends the request by itself at about 3.0 s and a trickle ends at the 3.5 s deadline"
  - "An abandoned worker is a daemon thread that touches no cache and no lock; the data layer's existing timeout branch sets the 60 s back-off, so at most one such request per endpoint starts each minute (T-01-29, accepted)"
  - "datalayer.py is unchanged: the timeout kind raised at the deadline already gives timed_out True, so the first render is the Loading shell (D-02)"
  - "UI-13 wording changes from about 5 seconds to the page's 3.5-second database wait; UI-18's 5 s page and 10 s refresh thresholds are untouched (orchestrator gap decision 2)"

patterns-established:
  - "UI-18 test naming: every timing test is test_ui_18_* and its class docstring names UI-18"
  - "use_slow_database overrides SUPABASE_URL only, so page tests prove the production timeouts; the deadline tests shorten SUPABASE_DEADLINE_S alone to prove the views add no wait of their own"

requirements-completed: [UI-18, UI-13, SW-NF1]

coverage:
  - id: D1
    description: "UI-18 page half: with a local database that sends nothing for 7 s, trickles its headers or trickles its body, Home answers 200 in under 5 s on the production timeouts and shows Loading"
    requirement: "UI-18"
    verification:
      - kind: integration
        ref: "frontend/dlrcore/tests/test_page_time_bound.py#UI18PageTimeTests"
        status: pass
    human_judgment: false
  - id: D2
    description: "GET /api/ratings/ and the Forecast page answer in under 5 s against the trickling server: never_had_data true, four data_unavailable cities, and the never-had-data banner on Forecast"
    requirement: "UI-18"
    verification:
      - kind: integration
        ref: "frontend/dlrcore/tests/test_page_time_bound.py#UI18PageTimeTests.test_ui_18_ratings_endpoint_answers_within_5_s_while_the_database_trickles,UI18PageTimeTests.test_ui_18_forecast_page_answers_within_5_s_while_the_database_trickles"
        status: pass
    human_judgment: false
  - id: D3
    description: "supabase.fetch raises UpstreamError('timeout') at the total deadline even when the request function itself blocks; message is the kind only, context suppressed; SUPABASE_DEADLINE_S is at most 4.0 and each wait fits inside it"
    requirement: "UI-18"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_supabase.py#DeadlineTests"
        status: pass
      - kind: unit
        ref: "frontend/dlrcore/tests/test_page_time_bound.py#UI18ConfigurationTests"
        status: pass
    human_judgment: false
  - id: D4
    description: "Cached values show under the database banner within the deadline plus 1 s while the database trickles; two viewers share one request and both answer in time; a read inside the back-off answers at once and starts no new request"
    requirement: "UI-13"
    verification:
      - kind: integration
        ref: "frontend/dlrcore/tests/test_page_time_bound.py#UI18PageDeadlineTests"
        status: pass
    human_judgment: false
  - id: D5
    description: "README, FOUNDATION-INTERFACE.md and DASHBOARD-REQUIREMENTS.md UI-13 state the 3.5 s wait tied to settings.SUPABASE_DEADLINE_S; UI-18's own 5 s and 10 s text is unchanged"
    requirement: "SW-NF1"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_docs.py#TimeoutDocumentTests,RequirementsDocumentTests.test_ui_13_loading_names_the_page_database_wait"
        status: pass
    human_judgment: false

duration: 30min
completed: 2026-11-28
status: complete
---

# Phase 1 Plan 11: UI-18 page time bound Summary

**One 3.5 s total deadline on every database read, a daemon worker joined with a timeout inside supabase.fetch, so a silent, header-trickling or body-trickling database can no longer hold a page, /api/ratings/ or Forecast past UI-18's 5 seconds (gap truth 9, server half), proved by a real local slow server and 17 new tests.**

## Performance

- **Duration:** about 30 min (start time was not captured; estimate)
- **Completed:** 2026-11-28T06:40Z
- **Tasks:** 3
- **Files modified:** 9 (7 modified, 2 new test modules)

## Accomplishments

- `supabase.fetch` keeps its name and signature but now starts a daemon thread (`dlr-db-<table>`) running `_request` (the old body, unchanged) and joins it for `SUPABASE_DEADLINE_S`. A worker still alive at the deadline is abandoned and `UpstreamError("timeout")` is raised `from None`. An `UpstreamError` from the worker is re-raised as a fresh one of the same kind; any other exception is re-raised unchanged so the data layer's catch-all keeps the page up. `datalayer.py` did not change.
- Settings: `SUPABASE_DEADLINE_S = 3.5` and `SUPABASE_TIMEOUT = (3.05, 3.0)`, with a comment on why a deadline and not a tighter tuple.
- Measured against the production settings: the Home page against a body trickle answers in 3.5 s with the Loading shell (the verifier's earlier reproduction took 5.0 s for a silent server and about 22 s for a trickle). A silent server for 7 s ends at the 3.0 s read wait.
- `slow_db.py` gives a reusable `SlowDatabase` with four modes and a live-mutable `mode`, so one test can serve a good answer and then switch to a trickle.
- Eleven `test_ui_18_*` tests cover Home (silent, header trickle, body trickle), `/api/ratings/`, Forecast, History under a 1 s deadline, cached values under the database banner, two viewers sharing one request, and a read inside the back-off. Four `DeadlineTests` cover the deadline beating the per-receive timeout, a blocked request function, error pass-through and the return path.
- The README, FOUNDATION-INTERFACE.md and UI-13 state the 3.5 s wait; `TimeoutDocumentTests` fails if any of them drifts from `settings.SUPABASE_DEADLINE_S`, and a test pins UI-18's own "within 5 seconds" and "within 10 seconds".

## Task Commits

1. **Task 1: Tracer, Home answers in under 5 s while the database trickles its body** - RED `2e2153d` (test), GREEN `29f6c1d` (feat)
2. **Task 2: UI-18 across silent and header-trickling servers, other pages, cached data, two viewers, stage independence** - `9c6b91b` (test)
3. **Task 3: README, interface document and UI-13 state the 3.5 s wait** - `ec64713` (docs)

**Plan metadata:** committed after this summary (docs: complete plan)

## TDD Gate Compliance

- **Task 1 RED (`2e2153d`):** `manage.py test dlrcore.tests.test_page_time_bound` ran 1 test and failed on the planned assertion: `AssertionError: 21.876437458209693 not less than 5.0` at `self.assertLess(elapsed, 5.0)`. The target test executed; no import, syntax or fixture fault. The settings reference sits after that assertion so the failure is the timing one, not an `AttributeError`. GREEN (`29f6c1d`) passes in 3.5 s.
- **Task 2 has no separate feat commit, by plan structure.** Task 1's tracer already implements the whole mechanism, so Task 2's tests are green when written (an "unexpected green" under the fail-fast rule, investigated and explained, not a wrong test). To prove they can fail, I temporarily swapped in the pre-deadline `supabase.py` (from `2e2153d`) and ran the timing tests: `test_ui_18_history_page_is_bounded_by_the_deadline` failed with `21.68 not less than 2.0` and `DeadlineTests.test_a_trickling_body_ends_at_the_deadline_not_at_a_receive_timeout` with `21.81 not less than 1.5`. The real module was then restored (verified: no diff against HEAD). The two `UI18ConfigurationTests` passed under the mutation too, as they read settings, which stayed in place; they guard the numbers, not the mechanism.
- No REFACTOR commit was needed. The `gsd_run check tdd-red-evidence` classifier was not run: the plan is `type: execute` and Task 1 is a tracer, so the gate is advisory here.

## Files Created/Modified

- `frontend/frontend/settings.py` - SUPABASE_DEADLINE_S, SUPABASE_TIMEOUT (3.05, 3.0), explanatory comment
- `frontend/dlrcore/supabase.py` - `_request` (old body) and the deadline-bounded `fetch`, updated docstring
- `frontend/dlrcore/tests/slow_db.py` - new; SlowDatabase, use_slow_database
- `frontend/dlrcore/tests/test_page_time_bound.py` - new; UI18PageTimeTests, UI18PageDeadlineTests, UI18ConfigurationTests
- `frontend/dlrcore/tests/test_supabase.py` - DeadlineTests, import of SlowDatabase
- `frontend/dlrcore/tests/test_docs.py` - renamed UI-13 test, TimeoutDocumentTests
- `frontend/README.md` - "How long a page waits" paragraph, reworded Known limitation
- `.planning/workstreams/software-dashboard/docs/FOUNDATION-INTERFACE.md` - timeout row, supabase paragraph, cache-rules settings
- `.planning/workstreams/software-dashboard/docs/DASHBOARD-REQUIREMENTS.md` - UI-13 wording only

## Decisions Made

See `key-decisions` above. The state is still decided once in Python (D-04); the Loading rule is unchanged (D-02); cached values still show under the database banner (D-05); one request per endpoint holds (D-06); the planned document set was updated (D-09).

## Deviations from Plan

None - plan executed exactly as written. Two small implementation choices inside the plan's latitude: the fixture helper `CITY_KEYS` is imported from `fixtures.py` instead of redefined, and the two-viewer test closes its threads' Django database connections in a `finally` so test teardown cannot hit a locked in-memory database.

**Total deviations:** 0.

## Issues Encountered

One pre-existing, unrelated failure remains in every suite run, as the orchestrator stated: `test_traceability...test_approved_gaps_are_on_the_roadmap_requirements_line_of_their_phase (UI-18)` fails `4 != 1` because the gap-plan list in `ROADMAP.md` names UI-18. This plan edits no `ROADMAP.md` line to fix it. Results with that one failure excluded: quick suite (`dlrcore homepage --exclude-tag browser`) 378 tests, and the full suite 406 tests with the browser tests run, not skipped; all others pass.

The UI-18 timing tests add about 20 seconds to the quick suite (13 s before, about 32 s after). They are the proof, so they stay in it.

## Known Stubs

None.

## Threat Flags

None beyond the plan's register. T-01-28 (page blocked by a slow database) is mitigated by the deadline and the tests above. T-01-30 (URL or key in an error) is mitigated: the deadline error and the re-raised worker error are fresh `UpstreamError(kind) from None`, asserted by `DeadlineTests` and the existing `WireErrorTests`. T-01-29 (abandoned workers) is accepted and documented in the README Known limitations.

## Next Phase Readiness

The server half of gap truth 9 is closed. Plan 01-12 owns the 10 s refresh half, its test, the REQUIREMENTS.md tick for UI-18, and the roadmap-count test above. The UI-18 requirement is listed as complete by this plan's frontmatter, but its Done-when line also names the 10 s refresh, so 01-12 should confirm the refresh test before the phase closes.

## Self-Check: PASSED

- Files present: settings.py, supabase.py, tests/slow_db.py, tests/test_page_time_bound.py, tests/test_supabase.py, tests/test_docs.py, README.md, FOUNDATION-INTERFACE.md, DASHBOARD-REQUIREMENTS.md
- Commits present on HEAD: 2e2153d, 29f6c1d, 9c6b91b, ec64713
- Acceptance greps: `SUPABASE_DEADLINE_S = 3.5` (1), `SUPABASE_TIMEOUT = (3.05, 3.0)` (1), `daemon=True` in supabase.py (1), `SUPABASE_DEADLINE_S` in supabase.py (3), `def _request` (1), `def test_ui_18_` in test_page_time_bound.py (11), `UI-18` there (4), `class DeadlineTests` (1), `override_settings(SUPABASE_URL=` in slow_db.py (1), README `SUPABASE_DEADLINE_S` (1) and `test_page_time_bound.py` (1), `3.5-second total deadline` (1), `3.5-second database wait` (1), UI-18 unchanged sentence (1), `class TimeoutDocumentTests` (1)
- Verification: test_page_time_bound, test_supabase, test_docs, test_interface_doc, test_traceability, quick and full suites pass except the one pre-existing traceability test
