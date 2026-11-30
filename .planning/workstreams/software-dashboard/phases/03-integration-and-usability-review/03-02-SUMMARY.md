---
phase: 03-integration-and-usability-review
plan: 02
subsystem: testing
tags: [fault-injection, playwright, overview, screenshots, sw-f12, d-10, fail-safe, sta-02, sta-03, ui-14]

requires:
  - phase: 02-overview-page
    provides: the overview at /, OverviewLiveTestCase, shot(), the card slots and colour constants
  - phase: 01-foundation-and-fail-safe
    provides: the data layer seam (dlrcore.supabase.fetch), the fault fixtures (ROW_LATE_91, ROW_FALLBACK_G4, ROW_STATUS_MISSING), the banner constants
provides:
  - frontend/homepage/test_fault_injection_browser.py, FaultDisplayTests with five overview-level fault displays, each asserted in words and saved as a full-page screenshot
  - five screenshots under 03-screenshots/ for TEST-RESULTS.md criterion 2
  - one paragraph under the ch. 5.2 table of DASHBOARD-REQUIREMENTS.md documenting the display of a row the table cannot place, and the doc test that checks it
affects: [03-06 TEST-RESULTS.md (criterion 2 evidence), 03-07 report]

actuals:
  tokens: 3000
  tasks: 3
  commits: 3

plan_head_before: e5cd499cec99a8e9649a5b0881d430a201184b06
plan_head_after: f4f6bc35a0669cbacc2635e088f014184f0d7951

tech-stack:
  added: []
  patterns:
    - "Faults enter only through mock.patch of dlrcore.supabase.fetch (stub_fetch); under the test runner the Supabase address is https://supabase.invalid with a fake key, so no request can reach the real database"
    - "Each fault test sits beside three healthy weather-based cities at 1366 by 768, so one frame shows the fault against normal cards"
    - "Each docstring cites the Phase 1 or 2 test that already proves the case, so the new test adds overview evidence and a picture without repeating the proof"

key-files:
  created:
    - frontend/homepage/test_fault_injection_browser.py
    - .planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-screenshots/fault-stale-row.png
    - .planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-screenshots/fault-fallback.png
    - .planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-screenshots/fault-missing-status.png
    - .planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-screenshots/fault-database-never.png
    - .planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-screenshots/fault-database-after-success.png
  modified:
    - frontend/dlrcore/tests/test_docs.py
    - .planning/workstreams/software-dashboard/docs/DASHBOARD-REQUIREMENTS.md

key-decisions:
  - "The missing-status display is documented in DASHBOARD-REQUIREMENTS.md ch. 5.2 as one paragraph under the state table (a clarification of the existing rule, no behaviour change, precedent plan 01-08); test_docs.py pins the wording"
  - "The missing-status test asserts the age line 'Last updated 12 min ago' (the fixture row is 12 minutes old); MalformedRowTests proves the state code and amps, not the age line, so the age line is pinned here"

patterns-established:
  - "fault_rows(fault_row): three healthy rows plus the fault row in El Paso's place, the one helper every fault test uses"

requirements-completed: [SW-F12]

coverage:
  - id: D1
    description: "Stale row (91 minutes old) on the overview: Data late, Use normal rating, 1,825 A per wire, Last updated 1 h 31 min ago, clock icon, caution role, no Current until, 2,150 absent from the card"
    requirement: SW-F12
    verification:
      - kind: e2e
        ref: "frontend/homepage/test_fault_injection_browser.py#FaultDisplayTests.test_stale_row_shows_data_late_and_the_normal_rating"
        status: pass
    human_judgment: false
  - id: D2
    description: "Fallback row on the overview: Normal rating in use, At normal rating, G4 reason, equal icon, neutral role, no error colours"
    requirement: SW-F12
    verification:
      - kind: e2e
        ref: "frontend/homepage/test_fault_injection_browser.py#FaultDisplayTests.test_fallback_row_shows_normal_rating_in_use_without_error_style"
        status: pass
    human_judgment: false
  - id: D3
    description: "Row with no status on the overview: Data late on the normal rating, and the display documented in ch. 5.2"
    requirement: SW-F12
    verification:
      - kind: e2e
        ref: "frontend/homepage/test_fault_injection_browser.py#FaultDisplayTests.test_missing_status_row_shows_data_late"
        status: pass
      - kind: unit
        ref: "frontend/dlrcore/tests/test_docs.py#RequirementsDocumentTests.test_ch_5_2_documents_a_row_the_table_cannot_place"
        status: pass
    human_judgment: false
  - id: D4
    description: "Database never reached, and database lost after a success, on the overview: four Data unavailable cards with the never banner; the database banner with the last success time over unchanged cards"
    requirement: SW-F12
    verification:
      - kind: e2e
        ref: "frontend/homepage/test_fault_injection_browser.py#FaultDisplayTests.test_database_never_reached_shows_four_unavailable_cards_and_the_never_banner"
        status: pass
      - kind: e2e
        ref: "frontend/homepage/test_fault_injection_browser.py#FaultDisplayTests.test_database_lost_after_success_keeps_the_cards_and_shows_the_database_banner"
        status: pass
    human_judgment: false
  - id: D5
    description: "The five screenshots show what each test names, with no address bar or key visible"
    requirement: SW-F12
    verification: []
    human_judgment: true
    rationale: "A person reads a picture; the executor viewed all five and saw the named display with no address bar, host or key, but the report author makes the final call on what to show"

duration: 12min
completed: 2026-11-30
status: complete
---

# Phase 3 Plan 02: Fault injection on the overview Summary

**Five injected faults (a 91-minute-old row, a fallback row, a row with no status, a database never reached, a database lost after a success) each shown on the overview beside three healthy cities, asserted in the displayed words and saved as a full-page screenshot, plus one ch. 5.2 paragraph documenting the display of a row the table cannot place.**

## Performance

- **Duration:** about 12 min (start time was not captured; estimated from the session)
- **Completed:** 2026-11-30
- **Tasks:** 3 (one tracer, two TDD)
- **Files modified:** 8 (6 new: the test module and five screenshots; 2 changed)

## Accomplishments

- `FaultDisplayTests` runs five browser tests at 1366 by 768. Every fault enters through the patched `dlrcore.supabase.fetch`; nothing touches the real database or the Data Science pipeline (T-03-03).
- Stale row: El Paso reads "Data late", "Use normal rating", "1,825 A per wire", "Last updated 1 h 31 min ago", shows the clock icon in the caution role, hides "Current until", and "2,150" appears nowhere in the card.
- Fallback row: "Normal rating in use", "At normal rating", "1,825 A per wire", the Reason label with the G4 sentence, the equal icon, the neutral role, and no border, background or badge colour from the error set.
- Missing status: "Data late" on the normal rating with "Last updated 12 min ago", caution role, no 2,150. The display is now written under the ch. 5.2 table and `test_docs.py` checks the sentence.
- Database never reached: four "Data unavailable" cards and the one banner "Can't reach the rating database. No ratings have been received yet." Database lost after a success: the one database banner with the last success time, every card keeping its label and headline.
- The tracer gate held: the stale-row test passed alone, then again inside the three-task and five-task runs before expansion continued.

## Task Commits

1. **Task 1: Tracer, the stale-row fault on the overview** - `20311d7` (test)
2. **Task 2: Fallback and missing-status faults, ch. 5.2 sentence** - `b78930d` (test)
3. **Task 3: Database unreachable, never and after a success** - `f4f6bc3` (test)

**Plan metadata:** committed with this file (docs: complete plan)

_Note: Task 2 followed RED then GREEN in one commit. The doc test failed first ("cannot place" not found in ch. 5), then passed after the paragraph was added._

## Files Created/Modified

- `frontend/homepage/test_fault_injection_browser.py` - `fault_rows()` and `FaultDisplayTests` with five tests
- `frontend/dlrcore/tests/test_docs.py` - `test_ch_5_2_documents_a_row_the_table_cannot_place`
- `.planning/workstreams/software-dashboard/docs/DASHBOARD-REQUIREMENTS.md` - one paragraph (2 added lines, 0 deleted) between the ch. 5.2 table and STA-01
- `.planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-screenshots/fault-*.png` - five full-page screenshots

## Decisions Made

See `key-decisions` above. The ch. 5.2 sentence records an existing rule (Phase 1 decision 01-04 and the `data_late` row of the FOUNDATION-INTERFACE.md state codes); no behaviour changed.

## Deviations from Plan

### Environment notes (not code deviations)

- The per-plan commit ledger (`.git/worktrees/dashboard-dev/gsd-plan-head-before-03-02`) could not be written: the sandbox refuses writes inside the git directory. The base commit `e5cd499` was read from `git rev-parse HEAD` before the first commit, and `commits: 3` was cross-checked with `gsd-tools check evaluation-scope --plan 03-02 --commits-only` and `git rev-list --count e5cd499..HEAD`.
- The `agent-*` branch allow-list of the pre-commit assertion was not applied: the orchestrator ran this plan sequentially on `feature/dashboard`. HEAD was a named non-default branch at every commit and the root-pin guard passed before each one.
- The start time was not captured, so the duration is an estimate.

**Total deviations:** 0 auto-fixed. **Impact:** none on the plan's goal; every acceptance criterion passes.

## Findings Against the Dashboard

None. All five faults produced the documented display on the first run. The one documentation gap the plan named (the missing-status display absent from ch. 5.2) is closed by this plan.

## Issues Encountered

None.

## Known Stubs

None. No placeholder text or hardcoded empty value reaches the UI from these files.

## Threat Flags

None. No new endpoint, auth path, file access or schema change. T-03-04 (screenshots): the executor viewed all five images; each shows only the page, with no address bar, host or key.

## Next Phase Readiness

- TEST-RESULTS.md (03-06) can cite the five `fault-*.png` files for criterion 2 and name `FaultDisplayTests` as the command that regenerates them.
- Regenerate with `cd frontend && DLR_SCREENSHOT_DIR=../.planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-screenshots .venv/bin/python manage.py test homepage.test_fault_injection_browser --tag browser -v 2`. The after-success banner shows the wall-clock time of the run, so that one image changes each time it is regenerated.

## Self-Check: PASSED

- FOUND: `frontend/homepage/test_fault_injection_browser.py` and all five `fault-*.png` files (`ls` lists 5)
- FOUND: `20311d7`, `b78930d`, `f4f6bc3` (listed by `gsd-tools check evaluation-scope --plan 03-02 --commits-only`)
- Acceptance criteria re-run: `rg -c "class FaultDisplayTests"` prints 1; `rg -c "Last updated 1 h 31 min ago"` prints 1; `rg -c "def test_"` prints 5; `rg -c "cannot place"` on DASHBOARD-REQUIREMENTS.md prints 1; `git diff --numstat` on that file showed 2 added and 0 deleted lines before the commit.
- Plan verification: `manage.py test homepage.test_fault_injection_browser --tag browser -v 2` ran 5 tests OK with no skips; `manage.py test dlrcore.tests.test_docs dlrcore.tests.test_traceability dlrcore.tests.test_interface_doc` ran 47 tests OK; `manage.py test dlrcore homepage --exclude-tag browser` ran 502 tests OK.
