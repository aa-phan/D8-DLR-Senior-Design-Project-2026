---
phase: 03-integration-and-usability-review
plan: 08
subsystem: testing
tags: [django, check-results, owner-waiver, owner-no-skeleton, test-results, sw-f12, sw-nf3]

requires:
  - phase: 03-integration-and-usability-review
    provides: "03-07 owner waiver and exit 4, the live observation (03-OBSERVATION.md); 03-04 live value match; 03-02 fault screenshots; 03-05 check_results gate"
provides:
  - "TEST-RESULTS.md finished: no result marker left, waived sections say not run (waived by owner, 2026-11-29) and claim nothing, SW-F12 observation table, live value-match table, ISO rows filled, Paste map of generic per-criterion tables"
  - "check_results accepts the owner's explicit dated OWNER-NO-SKELETON record: shown as waived, exit 4 at best, never 0, never inferred from a missing file"
  - "FinishedResultsTests pin the finished state of the results document"
affects: [phase-3-verification, test-and-evaluation-report]

plan_head_before: 2165db42b86245b46a0aee3930edac727a5d51f9
plan_head_after: f2e893b851a05eaf3c9f2dde9864c825a13702fc

actuals:
  tokens: 13000
  tasks: 2
  commits: 3

tech-stack:
  added: []
  patterns:
    - "Owner decisions that stand in for missing evidence are explicit dated records in 'Known limits and waivers' (OWNER-WAIVER, OWNER-NO-SKELETON); a missing or blank file never counts as one; a record over real evidence is invalid; both give exit 4 at best"

key-files:
  created: []
  modified:
    - .planning/workstreams/software-dashboard/docs/TEST-RESULTS.md
    - frontend/dlrcore/tests/usability_results.py
    - frontend/dlrcore/management/commands/check_results.py
    - frontend/dlrcore/tests/test_usability_results.py
    - frontend/dlrcore/tests/test_phase3_docs.py

key-decisions:
  - "T&E skeleton: owner said go without on 2026-11-30; no skeleton is written. A generic Paste map replaces the skeleton mapping and the owner maps the tables into the T&E report"
  - "check_results exits 4 (complete with waivers), not 0 or 3, as the final state; no bar is missed"
  - "Criterion 3 is not claimed as met; UI-03, UI-17, UI-19 stay unmet and unmarked in REQUIREMENTS.md"

requirements-completed: []

coverage:
  - id: D1
    description: "TEST-RESULTS.md result sections filled from check_results --report and the evidence files; waived sections claim nothing"
    requirement: SW-F12
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_phase3_docs.py#FinishedResultsTests"
        status: pass
    human_judgment: false
  - id: D2
    description: "SW-F12 observation recorded: bar 300 s, 4 of 4 cities, write to page 97, 27, 79 and 11 s"
    requirement: SW-F12
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_phase3_docs.py#FinishedResultsTests.test_the_per_city_lag_rows_equal_the_observation_file"
        status: pass
    human_judgment: false
  - id: D3
    description: "check_results accepts the owner's OWNER-NO-SKELETON record, shows it as waived and never exits 0"
    requirement: SW-F12
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_usability_results.py#NoSkeletonTests"
        status: pass
    human_judgment: false
  - id: D4
    description: "ISO 9241 rows say what the evidence shows (SW-NF3): effectiveness, efficiency, satisfaction and users involved are not run (waived); whole user experience stays partial"
    requirement: SW-NF3
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_phase3_docs.py#FinishedResultsTests.test_the_iso_rows_are_filled_and_claim_no_more_than_the_waived_evidence"
        status: pass
    human_judgment: true
    rationale: "The report author decides how the partial ISO rows are worded in the T&E report"
  - id: D5
    description: "The human usability work (UI-03, UI-17, UI-19) was not run and is reported as such"
    requirement: UI-03
    verification: []
    human_judgment: true
    rationale: "Owner waiver of 2026-11-29; no tester or reviewer evidence exists"

duration: 35min
completed: 2026-11-30
status: complete
---

# Phase 3 Plan 08: Finished results and the no-skeleton gate Summary

**TEST-RESULTS.md is finished from the recorded evidence (waived sections claim nothing, SW-F12 4 of 4 within 300 s, live value match 175 fields and 0 mismatches), and check_results now ends at exit 4 with only waivers and the non-blocking detail line left.**

## Performance

- **Duration:** about 35 min
- **Tasks:** 2
- **Files modified:** 5
- **Commits:** 3 (measured from the plan ledger)

## Final gate state

`check_results` with the offline prefix exits **4** (complete with waivers, not met). It prints no `[human]`, `[invalid]` or `[results]` item. The remaining lines are:

- `[waived] UI-03 and UI-17 sessions waived by the owner (2026-11-29)`
- `[waived] UI-19 domain review waived by the owner (2026-11-29)`
- `[waived] 03-TE-SKELETON.md not provided; owner record OWNER-NO-SKELETON (2026-11-30), generic tables in TEST-RESULTS.md`
- `[detail] TEST-RESULTS.md section 'Pending detail-view checks (D-02)' still holds PENDING-DETAIL` (14 lines, never blocking)

Verdicts: UI-03, Response time (UI-17) and Satisfaction (UI-17) waived; SW-F12 lag pass (bar 300 s, 4 of 4); Live value match pass (0 mismatches). No bar is missed, so no "Bars missed" finding is filed ("Bars missed: none" is recorded under Known limits and waivers). Criterion 3 is not claimed as met.

## Accomplishments

- Filled every result section of TEST-RESULTS.md from `check_results --report` and the evidence files: domain review, five-second test and timed tasks read "not run (waived by owner, 2026-11-29)"; the SW-F12 section carries the bar, 4 of 4 cities and the per-city table copied from 03-OBSERVATION.md (Austin 97 s, Corpus Christi 27 s, Midland 79 s, El Paso 11 s write to page).
- Added a live value-match table (175 fields, 0 mismatches, 0 unclaimed, 0 indeterminate) and filled the six ISO 9241 rows without claiming more than the evidence.
- Added the Paste map and the OWNER-NO-SKELETON record, and made check_results recognise only that explicit dated record: never inferred from a missing or blank file, invalid over a real skeleton, a bad date or a second record, exit 4 at best.
- Added `NoSkeletonTests` (13 tests plus a command test) and `FinishedResultsTests` (9 tests); updated four tests that expected the earlier open state.

## Task Commits

1. **Task 1 (tracer): fill the domain review, five-second, timed task and SW-F12 results** - `3f2ef69` (docs)
2. **Task 2a: OWNER-NO-SKELETON record in check_results** - `3a920fb` (feat)
3. **Task 2b: paste map, ISO rows and finished-state checks** - `f2e893b` (docs)

## Verification

- `manage.py test dlrcore.tests.test_phase3_docs dlrcore.tests.test_usability_results dlrcore.tests.test_traceability`: 204 tests OK, none skipped.
- Full `manage.py test`: 846 tests OK in 262 s, none skipped (includes the headless-browser tests).
- `check_results` offline: exit 4 as above.
- `rg -c "PENDING-HUMAN|PENDING-RESULTS"` on TEST-RESULTS.md prints nothing; 14 lines start `PENDING-DETAIL:`.
- `git log -G BAR- -- TEST-RESULTS.md` prints exactly 2 commits (dede294, 2c44a9e).
- Tracer gate: after Task 1 the four filled sections cleared with no `[invalid]` item; the remaining ISO and skeleton items were closed in Task 2.

## Deviations from Plan

### Owner decisions that changed the plan

**1. [Owner decision] No T&E skeleton, generic Paste map**
- The plan mapped every heading of 03-TE-SKELETON.md. The owner said "go without" on 2026-11-30, so the Paste map holds one row per criterion pointing at an existing heading of TEST-RESULTS.md, and `FinishedResultsTests` checks the mapping against the skeleton only if one ever exists, otherwise it requires the OWNER-NO-SKELETON record.
- **Files:** TEST-RESULTS.md, usability_results.py, check_results.py and their tests.

**2. [Owner decision] Final exit 4, not 0 or 3**
- The plan expected exit 0 or 3. Owner waivers (2026-11-29) and the no-skeleton record make 4 the end state; 0 is unreachable by design. The plan's verify clause `test $s -eq 0 -o $s -eq 3` would fail on 4; the gate was checked against the owner's target instead (exit 4, no `[human]`, `[invalid]` or `[results]` item).

**3. [Owner decision] Waived sections claim nothing**
- The acceptance line wanting an "x of 5" figure in the five-second section cannot hold: no tester ran. The section instead says the pre-registered bar (4 of 5) was never tested.

### Auto-fixed issues

**4. [Rule 1 - Bug] Tests that pinned the earlier open state**
- **Found during:** Task 2b
- **Issue:** `test_check_results_is_open_while_a_human_item_remains`, `test_the_real_documents_are_pending_not_broken`, the real-document report test and the ISO-rows test asserted exit 1 or a PENDING-RESULTS marker, which is no longer true.
- **Fix:** rewrote them to the finished state (exit 4, no open item, only waived and detail items, ISO cells not run).
- **Commit:** `f2e893b`

**5. [Rule 3 - Blocking] The legend named the markers it forbids**
- **Issue:** the "How to use this document" legend contained the literal PENDING-HUMAN and PENDING-RESULTS, which the plan's acceptance count must not find.
- **Fix:** reworded the legend to say those markers are all replaced, naming only PENDING-DETAIL.
- **Commit:** `f2e893b`

### Not done

- `requirements.mark-complete` was not run for SW-F12 or SW-NF3: REQUIREMENTS.md has no rows for them (only UI-03, UI-17 and UI-19 exist, and those stay unmarked because they are not met).

## Known Stubs

None. No stub values flow into any page; the only edited code is the gate and its tests.

## Threat Flags

None. No network endpoint, auth path or schema changed. T-03-19 mitigated: tables are copied from the gate (`test_the_gate_tables_are_copied_not_retyped`) and the finished state is pinned. T-03-20: the findings table holds no row and no identity.

## Self-Check: PASSED

- FOUND: `.planning/workstreams/software-dashboard/docs/TEST-RESULTS.md`, `frontend/dlrcore/tests/usability_results.py`, `frontend/dlrcore/management/commands/check_results.py`, `frontend/dlrcore/tests/test_usability_results.py`, `frontend/dlrcore/tests/test_phase3_docs.py`
- FOUND commits: 3f2ef69, 3a920fb, f2e893b
