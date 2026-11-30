---
phase: 03-integration-and-usability-review
plan: 06
subsystem: testing
tags: [usability, domain-review, protocol, test-results, iso-9241, ui-19, ui-03, ui-17, sw-nf3, d-02, d-04, d-07, d-10]

requires:
  - phase: 03-integration-and-usability-review
    provides: "03-02 fault screenshots and FaultDisplayTests, 03-03 usability_fixtures and the usability_session runner, 03-04 the live value match report, 03-05 TEST-RESULTS.md bars and the check_results gate"
provides:
  - ".planning/workstreams/software-dashboard/docs/DOMAIN-REVIEW.md: the UI-19 record in the format check_results parses, with a requirement-keyed checklist and the list of IDs a finding may use"
  - ".planning/workstreams/software-dashboard/docs/USABILITY-PROTOCOL.md: the facilitator protocol, with the script word for word from usability_fixtures"
  - "TEST-RESULTS.md criterion 1 and 2 evidence, ISO 9241 rows (SW-NF3), 14 PENDING-DETAIL checks, known limits and the D-01 waiver"
  - "ISO-9241-TRACEABILITY.md: Whole user experience row set to partial with the missing part named"
  - "frontend/dlrcore/tests/test_phase3_docs.py: DomainReviewTemplateTests, ProtocolTests, ResultsEvidenceTests"
affects: [03-07 owner confirmation of bars and the T&E skeleton, 03-08 results from check_results --report, dashboard-detail Phase 2 (PENDING-DETAIL list)]

actuals:
  tokens: 10800
  tasks: 3
  commits: 5

plan_head_before: 31e313b344897c98be31c74f8ce910bd0e0c916f
plan_head_after: d68c74c2dd1309e431e5db2c418d4bb22d6e036a

tech-stack:
  added: []
  patterns:
    - "Documents that a person fills are read by the gate as [human] fields; a structure test proves the template parses as pending and never as [invalid]"
    - "Wording that must match code (QUESTIONS_A, TASKS_B, SATISFACTION_QUESTION, SATISFACTION_SCALE) is compared by a test with the document text, so the script cannot drift from the runner"
    - "Evidence tables cite the test by name and a test checks that each named test and screenshot exists"

key-files:
  created:
    - .planning/workstreams/software-dashboard/docs/DOMAIN-REVIEW.md
    - .planning/workstreams/software-dashboard/docs/USABILITY-PROTOCOL.md
    - frontend/dlrcore/tests/test_phase3_docs.py
  modified:
    - .planning/workstreams/software-dashboard/docs/TEST-RESULTS.md
    - .planning/workstreams/software-dashboard/docs/ISO-9241-TRACEABILITY.md

key-decisions:
  - "Whole user experience is set to partial (D-02 assumed it already was; the list had process evidence). partial is in the fixed vocabulary and its definition is D-02's intent. One table row, reversible; Efficiency and Satisfaction stay gap (approved)"
  - "Task A measures the summary line plus the cards (03-03 carry-forward): stated in the protocol and in Known limits, so the UI-03 figure is read as the whole overview"
  - "Headed Chrome --kiosk was not exercised in automation; the protocol makes the facilitator's rehearsal cover it, and Known limits says so"
  - "The lag bar is described in words in Known limits (owner decides at 03-07, a correct system can take about 240 s); the bar-line prefix stays in the bars section, so no bar was touched"

patterns-established:
  - "Pending markers by owner of the action: PENDING-HUMAN (a person acts), PENDING-RESULTS (a later plan fills from output), PENDING-DETAIL (reported, never blocks), each in its own sections only"

requirements-completed: [UI-19, UI-03, UI-17, SW-F12, SW-NF3]

coverage:
  - id: D1
    description: "DOMAIN-REVIEW.md is a ready-to-fill UI-19 record; check_results reads Reviewer, Reviewer role, Review start and Findings as [human] fields and reports no [invalid] item"
    requirement: UI-19
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_phase3_docs.py#DomainReviewTemplateTests"
        status: pass
    human_judgment: false
  - id: D2
    description: "USABILITY-PROTOCOL.md holds the recruit criteria, privacy rule, setup with the offline start lines, the script word for word, the help rule, timing and failure rules, interruption rule and recording column guide"
    requirement: UI-03
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_phase3_docs.py#ProtocolTests"
        status: pass
    human_judgment: false
  - id: D3
    description: "TEST-RESULTS.md carries criterion 1 (fixture twin and live run: 175 fields, 0 mismatches) and criterion 2 (five faults with documented display, proving test and screenshot), the SW-NF3 ISO rows, 14 PENDING-DETAIL checks and the known limits with the D-01 waiver"
    requirement: SW-F12
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_phase3_docs.py#ResultsEvidenceTests"
        status: pass
    human_judgment: false
  - id: D4
    description: "Whole user experience row is partial with the missing part named; Efficiency and Satisfaction stay gap (approved)"
    requirement: SW-NF3
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_traceability.py and test_phase3_docs.py#ResultsEvidenceTests.test_whole_user_experience_is_partial_with_the_missing_part_named"
        status: pass
    human_judgment: false
  - id: D5
    description: "The protocol is runnable by a facilitator who has never seen the project, and the review checklist questions read plainly to a grid operator"
    requirement: UI-17
    verification: []
    human_judgment: true
    rationale: "Whether the wording works with a real person is only shown by the facilitator's rehearsal and the sessions themselves"

duration: 16min
completed: 2026-11-30
status: complete
---

# Phase 3 Plan 06: Review record, usability protocol and results evidence Summary

**The human half of criterion 3 is runnable: a UI-19 review record the gate reads as fields to fill, a facilitator protocol with the script word for word from the runner's own constants, and TEST-RESULTS.md carrying the criterion 1 and 2 evidence, the SW-NF3 ISO rows, 14 pending detail-view checks and the D-01 waiver, with the Whole user experience row corrected to partial.**

## Performance

- **Duration:** about 16 min (the start time was not captured; estimated from the first commit at 05:12Z)
- **Completed:** 2026-11-30T05:24Z
- **Tasks:** 3 (one tracer, two TDD)
- **Commits:** 5, measured from the HEAD recorded before the first commit (31e313b)
- **Files:** 3 created, 2 modified

## Accomplishments

- DOMAIN-REVIEW.md: three `PENDING-HUMAN` field lines (Reviewer, Reviewer role, Review start) with the allowed roles and the ISO 8601 example on the lines below, a how-to, a 17-line checklist keyed by requirement ID, the matching ID list with REQUIREMENTS.md titles and the nearest-ID rule, and a findings table the gate reads as pending. `check_results` now lists four [human] items for it and no [invalid].
- USABILITY-PROTOCOL.md: the script reads the three five-second questions, the three tasks, the satisfaction question and its scale exactly as `usability_fixtures` defines them, and a test compares them. The only help is "Please do what you think is best." Task 3 is described as landing on the History page (D-01) with its finding route (OVR-03 or DET-03), and WR-01, WR-02 and WR-03 are listed as things not to explain. All 16 recording sheet columns are explained, including "Exposure:" and `cap`.
- TEST-RESULTS.md criterion 1: the twin command (42 tests, OK, none skipped, run 2026-11-30 UTC), the CST, CDT and March DST coverage, the negative controls and the independence test, plus the live run from 03-VALUE-MATCH-LIVE.md (175 fields, 0 mismatches, 0 unclaimed, 0 indeterminate).
- TEST-RESULTS.md criterion 2: a five-row table (stale row, fallback row, row with no status, database never reached, database lost after a success), each with injection, documented display, where documented, the proving `FaultDisplayTests` test plus the earlier test it cites, and the screenshot path. A test checks that each named test and each screenshot exists. I re-ran `FaultDisplayTests` for this plan: 5 tests OK.
- ISO rows, 14 `PENDING-DETAIL:` lines (one per check, the marker only in that section), and the known limits and waivers (the D-01 dependency waiver with "0 of 2 phases", task 3 on the History page, WR-01 to WR-03, summary line plus cards, `--kiosk`, Chrome or Chromium, descriptive figures, the single-item satisfaction rating, the lag bar, the single live run).
- No bar line was touched: `git log -G BAR-` still lists only `dede294`.

## Task Commits

1. **Task 1: Tracer, the domain review record** - `86cde79` (feat). Tracer gate: the verify command re-ran OK before expansion.
2. **Task 2: Protocol** - `300be89` (test, RED: the file did not exist) then `da91e6c` (feat, GREEN)
3. **Task 3: Results evidence and the traceability row** - `5373cdb` (test, RED: 7 failures) then `d68c74c` (feat, GREEN)

**Plan metadata:** committed with this file (docs: complete plan)

## Files Created/Modified

- `.planning/workstreams/software-dashboard/docs/DOMAIN-REVIEW.md` - UI-19 record template
- `.planning/workstreams/software-dashboard/docs/USABILITY-PROTOCOL.md` - facilitator protocol and script
- `.planning/workstreams/software-dashboard/docs/TEST-RESULTS.md` - criterion 1 and 2 evidence, ISO rows, PENDING-DETAIL list, known limits (bar lines unchanged)
- `.planning/workstreams/software-dashboard/docs/ISO-9241-TRACEABILITY.md` - the Whole user experience row only
- `frontend/dlrcore/tests/test_phase3_docs.py` - 22 structure tests in three classes

## Decisions Made

See `key-decisions`. The one to review: the plan resolves the D-02 versus traceability discrepancy by setting the row to partial (it was process evidence), which `test_traceability` accepts.

## Deviations from Plan

None - plan executed exactly as written. Small choices inside the plan's latitude:

- The domain review's "Screens reviewed" line is a fourth `- ` line next to the three field lines; the gate ignores it.
- The recording guide in the protocol also says that a sixth person doing the five-second part at 1366 by 768 adds `--viewport 1366x768` to the fixture A line, a case the plan's repeat rule allows but does not spell out.
- The protocol points out that for task 3 the tester may use the page's Overview link or the browser's Back; either counts and the facilitator points to neither. This follows from the base template, which has an Overview link in the header.

## Verification

- `manage.py test dlrcore.tests.test_phase3_docs dlrcore.tests.test_traceability dlrcore.tests.test_usability_results`: 153 tests OK.
- `manage.py test` (full suite): 795 tests OK in 274 s, no "skipped=".
- `check_results` with the offline prefix: exit 1, items are [human], [results] and [detail] only, no [invalid]; "Pending detail-view checks: 14"; the live value match reads pass.
- Task acceptance greps: 3 field lines, 1 findings header, 14 PENDING-DETAIL lines, Whole user experience row ends "| partial |", the protocol holds the question, the help sentence, 4 offline-prefix lines and the History sentence.

## Issues Encountered

None.

## Known Stubs

None. The `PENDING-HUMAN` and `PENDING-RESULTS` values are the intended open fields the gate counts; they are not stubs that hide a missing feature.

## Threat Flags

None. No new endpoint, auth path or schema change. T-03-15 (tester identity): the protocol states numbers only, no recording, and a test rejects e-mail address patterns. T-03-16 (claiming more than the evidence): Whole user experience is partial with the missing part named, and session-dependent cells stay `PENDING-RESULTS`, both pinned by `ResultsEvidenceTests`.

## Next Phase Readiness

- Plan 03-07 (owner): confirm the bars (and decide the lag bar), name the reviewer, fix the session dates, provide the T&E skeleton. The domain review start must be written before the first session.
- Plan 03-08: fill the criterion 3 sections from `check_results --report` once the sessions and the review are recorded.
- dashboard-detail Phase 2: run the 14 `PENDING-DETAIL` checks and re-review the Whole user experience row.

## Self-Check: PASSED

- FOUND: `DOMAIN-REVIEW.md`, `USABILITY-PROTOCOL.md`, `TEST-RESULTS.md`, `ISO-9241-TRACEABILITY.md`, `frontend/dlrcore/tests/test_phase3_docs.py`
- FOUND in HEAD history: `86cde79`, `300be89`, `da91e6c`, `5373cdb`, `d68c74c` (5 commits from `31e313b`)
- Acceptance criteria re-run after the last commit; plan verification re-run (full suite 795 OK).
