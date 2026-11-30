---
phase: 03-integration-and-usability-review
plan: 07
subsystem: testing
tags: [django, usability, owner-waiver, check-results, pre-registered-bars, ui-03, ui-17, ui-19]

requires:
  - phase: 03-integration-and-usability-review
    provides: "03-05 check_results gate and the pre-registered bars; 03-06 protocol, review record and results evidence; 03-04 live value match"
provides:
  - "03-PREFLIGHT.md: suite, runner exposure and the owner's to-do list (Task 1)"
  - "Bars confirmed by the owner before any session: BAR-STATUS confirmed, BAR-LAG-S 300 (Task 2)"
  - "Owner waiver of UI-03, UI-17 and UI-19 recorded in TEST-RESULTS.md, USABILITY-RECORDING-SHEET.csv and DOMAIN-REVIEW.md (Task 3 resolved by waiver)"
  - "check_results: a distinct 'waived' disposition and exit 4 (complete with waivers); 0 unreachable while a waiver exists"
affects: [03-08]

plan_head_before: 06a917975bb6f77f709cb3a2483d23636f7274d5
plan_head_after: b50acea5549c72bde201ef2290ad838c56d3bb75

actuals:
  tokens: 10100
  tasks: 3
  commits: 4

tech-stack:
  added: []
  patterns:
    - "A waiver is recognised only when two things agree: the owner's '- OWNER-WAIVER: date | IDs | words' record in the waivers section and the marker in the evidence file (WAIVED-BY-OWNER row status, Waiver line, findings line); a marker without a record, a record without a marker, or a marker over real data is [invalid] and waives nothing"
    - "Exit precedence 1 (open or invalid) over 3 (a recorded bar missed) over 4 (waivers) over 0; a waived verdict or a recognised waiver can never produce 0"

key-files:
  created:
    - .planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-PREFLIGHT.md
  modified:
    - .planning/workstreams/software-dashboard/docs/TEST-RESULTS.md
    - .planning/workstreams/software-dashboard/docs/USABILITY-RECORDING-SHEET.csv
    - .planning/workstreams/software-dashboard/docs/DOMAIN-REVIEW.md
    - frontend/dlrcore/tests/usability_results.py
    - frontend/dlrcore/management/commands/check_results.py
    - frontend/dlrcore/tests/test_usability_results.py
    - frontend/dlrcore/tests/test_phase3_docs.py

key-decisions:
  - "D-13 human sessions waived by owner 2026-11-29; UI-03, UI-17, UI-19 deferred, not met"
  - "Bars decision: option-300 (BAR-LAG-S 300 s end to end), commit 2c44a9e; other bars as written"
  - "Waived results read 'not run (waived by owner)' and --report shows 'waived by owner (date)'; criterion 3 is not claimed as met"
  - "The findings section carries a WAIVED-BY-OWNER line instead of 'No findings.', because nothing was tested; plan 03-08 may still add Results rows"

requirements-completed: []

coverage:
  - id: D1
    description: "Pre-flight of the session kit with the protocol's own commands, and the owner's to-do list"
    requirement: UI-17
    verification:
      - kind: other
        ref: "03-PREFLIGHT.md (commit 30b28bd): suite OK, Exposure 5.02 s, fixture B on screen"
        status: pass
    human_judgment: false
  - id: D2
    description: "Bars confirmed by the owner in a commit that changed only TEST-RESULTS.md bar lines, before any session"
    requirement: UI-17
    verification:
      - kind: other
        ref: "git log -G BAR- on TEST-RESULTS.md prints exactly 2 commits (dede294, 2c44a9e); the waiver commit b50acea changes no bar line"
        status: pass
    human_judgment: false
  - id: D3
    description: "check_results treats the owner waiver as a distinct disposition (waived, exit 4), never pass and never 0, recognised only from explicit markers"
    requirement: UI-17
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_usability_results.py#WaiverTests and CommandTests.test_exit_four_is_complete_with_waivers_and_names_them"
        status: pass
    human_judgment: false
  - id: D4
    description: "The human usability work (five-second test, timed tasks, satisfaction, domain review) was not run"
    requirement: UI-03
    verification: []
    human_judgment: true
    rationale: "Waived by the owner on 2026-11-29, so UI-03, UI-17 and UI-19 are deferred, not met; a person would have to run the sessions and the review to close them"

duration: 2h (across the original run and this continuation)
completed: 2026-11-30
status: complete
---

# Phase 3 Plan 07: Human checkpoint resolved by owner waiver Summary

**The owner confirmed the bars (300 s lag bar) and then waived the testers, sessions and domain review, so check_results now reports UI-03, UI-17 and UI-19 as "waived" and exits 4 (complete with waivers), never 0.**

## Task outcomes

1. **Task 1 (tracer), commit 30b28bd.** Pre-flight: full suite OK (795 tests), fixture A Exposure 5.02 s, fixture B on screen, live value match already live (175 fields, 0 mismatches). The owner's to-do list went into 03-PREFLIGHT.md.
2. **Task 2 (decision), commits 2c44a9e and fdb8299.** Bars decision: option-300. BAR-LAG-S is 300 s end to end; the other bars stand as written. BAR-STATUS reads "confirmed | by the owner on 2026-11-29". Commit 2c44a9e (2026-11-29T23:54:38-06:00) changed only TEST-RESULTS.md, only bar lines and the "Bars dated" line. `git log -G BAR-` on that file still prints exactly 2 commits.
3. **Task 3 (human action), resolved by owner waiver, commit b50acea.** The owner replied on 2026-11-29: "we don't need testers and reviewers". This is a scope decision, not a test result. No T1 to T5 or R1 session, domain reviewer or rehearsal took place and nothing was invented.

## What the waiver changed

- **TEST-RESULTS.md**, "Known limits and waivers": a dated `OWNER-WAIVER` record for UI-03, UI-17 and UI-19. The results for them read "not run (waived by owner)". The findings table placeholder became a `WAIVED-BY-OWNER` line that says nothing was tested (it is not "No findings."). No bar line changed.
- **USABILITY-RECORDING-SHEET.csv**: header kept; T1 to T5 and R1 carry status `WAIVED-BY-OWNER` and no data.
- **DOMAIN-REVIEW.md**: a `- Waiver: WAIVED-BY-OWNER 2026-11-29` line, the three fields read "not run (waived by owner)", the findings table is replaced by a plain statement that nothing is recorded. The checklist and how-to stay, so withdrawing the waiver is possible.
- **check_results** (logic in `dlrcore/tests/usability_results.py`, the command stays thin):
  - New verdict "waived" and new exit code 4 = complete with waivers. Precedence: 1 (anything open or invalid) over 3 (a recorded bar missed) over 4 over 0.
  - A waiver is recognised only when the owner's record and the file marker agree. A blank or missing file never waives; a marker without a record, a record without a marker, a partly waived sheet, a waived row or review that holds data, an unknown ID, a bad date or a duplicate record are all `[invalid]` and waive nothing.
  - `--report` and the terminal summary show "waived by owner (2026-11-29)"; the summary adds "Waived by the owner, not met: ...". The report never contains a bar prefix, a pending marker, the waiver token or a forbidden dash.

## Result of the gate now

`check_results` (offline prefix) exits 1: 7 open items remain, all expected.

- `[human] 03-OBSERVATION.md not written` (the orchestrator is producing the SW-F12 refresh observation separately; this plan did not run observe_refresh and did not create or edit that file).
- `[human] 03-TE-SKELETON.md not provided by the owner` (D-11, not waived).
- Five `[results]` items for plan 03-08 (the three criterion 3 sections, SW-F12 and the ISO rows) and one non-blocking `[detail]` line.
- Verdicts: UI-03, Response time (UI-17) and Satisfaction (UI-17) are waived; Live value match is pass; SW-F12 lag is not run.

## Verification

- `cd frontend && .venv/bin/python manage.py test dlrcore homepage --exclude-tag browser`: 706 tests, OK, none skipped.
- Tests added (`WaiverTests`, two `CommandTests`, real-document checks): waiver gives 4, a waiver never gives 0 in any combination, a blank row without a marker stays open (exit 1), marker or record alone is invalid, a recorded failure gives 3 over a waiver, `--report` and summary wording.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Tests broken by the bars confirmation**
- **Found during:** Task 3 (first run of test_usability_results)
- **Issue:** 19 existing tests failed after commit 2c44a9e: they assumed `BAR-STATUS: proposed`, a 120 s lag bar and a blank sheet, and read the real documents.
- **Fix:** the tests now read the confirmed lag bar from the document, set the status with a regex, and build their blank sheet and results text from helpers instead of the real files; the real-document tests now assert the waived state.
- **Files modified:** frontend/dlrcore/tests/test_usability_results.py, frontend/dlrcore/tests/test_phase3_docs.py
- **Commit:** b50acea

**2. [Rule 2 - Missing critical functionality] Findings section needed a waiver form**
- **Found during:** Task 3
- **Issue:** with the sessions and the review waived, the findings table placeholder would have kept the gate permanently open, and writing "No findings." would have claimed a result that does not exist.
- **Fix:** an explicit `WAIVED-BY-OWNER:` line in the findings section, valid only with the owner record, and distinct from "No findings.".
- **Commit:** b50acea

## Open items

- `03-OBSERVATION.md` (SW-F12 refresh observation, being produced separately by the orchestrator; the gate keeps that item open until the file exists with a bar of 300 s).
- `03-TE-SKELETON.md` (D-11), for the owner.
- Plan 03-08 fills the `[results]` sections from `check_results --report`.
- UI-03, UI-17 and UI-19 are deferred, not met, and are not marked complete in REQUIREMENTS.md. SW-F12 and SW-NF3 are also left unmarked: SW-F12 awaits the observation and SW-NF3's acceptance is the waived usability review.

## Known Stubs

None. The `PENDING-RESULTS` markers that remain in TEST-RESULTS.md are the planned hand-off to plan 03-08, not stubs.

## Threat Flags

None. No new network endpoint, auth path or file access. The waiver adds no tester name, contact detail or recording to the repository (T-03-17 and T-03-18 hold: the bars commit holds only bar lines, no names exist).

## Self-Check: PASSED

- 03-PREFLIGHT.md, TEST-RESULTS.md, DOMAIN-REVIEW.md, USABILITY-RECORDING-SHEET.csv, usability_results.py, check_results.py: found.
- Commits 30b28bd, 2c44a9e, fdb8299 and b50acea are ancestors of HEAD.
- `git log -G BAR-` on TEST-RESULTS.md prints exactly 2 lines.
