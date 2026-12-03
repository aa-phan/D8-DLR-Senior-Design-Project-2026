---
phase: 01-foundation-and-fail-safe
plan: 03
subsystem: docs
tags: [iso-9241, isa-101, traceability, django-test, owner-decisions]

requires:
  - phase: 01-foundation-and-fail-safe
    provides: plan 01-01 test scaffolding and the software-dashboard requirements checklist
provides:
  - principle-level ISO 9241 and ANSI/ISA-101.01 traceability list (SW-F11, frontend spec F2 deliverable)
  - consistency test keeping the list in step with REQUIREMENTS.md and DASHBOARD-REQUIREMENTS.md
  - recorded owner answers on the drafted gaps, the edition choice and the browser-sleep residual risk
affects: [01-07, 01-08, 01-09, phase-2, phase-3, dashboard-detail]

actuals:
  tokens: 27000
  tasks: 3
  commits: 1

tech-stack:
  added: []
  patterns:
    - "Document-consistency test: a SimpleTestCase parses a Markdown table and cross-checks IDs against the requirements files"

key-files:
  created:
    - .planning/workstreams/software-dashboard/docs/ISO-9241-TRACEABILITY.md
    - frontend/dlrcore/tests/test_traceability.py
  modified: []

key-decisions:
  - "Gap decision (D-14): G-A, G-B and G-C all approved; G-B moves from SD-3 to SD-1"
  - "Edition choice: 2025 editions of ISO 9241-112 and ISO 9241-171"
  - "Sleep decision: option-conservative"

requirements-completed: [SW-F11]

coverage:
  - id: D1
    description: "ISO-9241-TRACEABILITY.md maps every principle of ISO 9241-110, -112, -11, -210, -171 and ANSI/ISA-101.01 to requirement IDs, a check method, a proving phase and a status"
    requirement: "SW-F11"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_traceability.py (python manage.py test dlrcore.tests.test_traceability)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Owner decisions on the drafted gaps, the edition choice and the sleep residual risk are recorded for plans 01-07 and 01-08 to act on"
    verification: []
    human_judgment: true
    rationale: "These are the owner's own answers; automation cannot check that they match what the owner intended, only that they are recorded."

plan_head_before: 546a3f63fb678951a29999664f35b0f50aa0c6cf
plan_head_after: 7da601565654ad930b401c7af0a2b7debac16dcf

duration: 1 session across a checkpoint (Task 1 build, then owner answers)
completed: 2026-11-26
status: complete
---

# Phase 1 Plan 03: ISO 9241 and ISA-101 Traceability Summary

**Principle-level traceability list for ISO 9241 Parts 11, 110, 112, 171, 210 and ANSI/ISA-101.01, kept honest by a consistency test, with the owner's decisions on three drafted gap requirements, the standards editions and the browser-sleep risk recorded for plans 01-07 and 01-08.**

## Performance

- **Duration:** one build session (Task 1), a checkpoint on Tasks 2 and 3, then a short continuation to record the owner's answers
- **Completed:** 2026-11-26
- **Tasks:** 3 of 3 (1 tracer, 2 owner decisions)
- **Files modified:** 2 created, 0 modified

## Accomplishments

- Wrote the traceability list with the eleven required sections. Every principle has exactly one row and one status, and every quoted definition carries its clause and edition. Secondary-source glosses are labelled.
- Wrote the consistency test: no em or en dashes, section and row order, status vocabulary, "not applicable" reasons, drafted gap IDs with "Done when:" tests, "Proved in" codes, and every cited ID checked against REQUIREMENTS.md.
- Put the three drafted gaps, the edition choice and the sleep decision to the owner as explicit decisions and recorded the answers below. No requirement file was changed.

## Task Commits

1. **Task 1: Tracer, traceability list plus consistency test** - `7da6015` (docs)
2. **Task 2: Owner decides gaps and editions** - no commit; decision recorded in this SUMMARY
3. **Task 3: Owner decides browser sleep handling** - no commit; decision recorded in this SUMMARY

**Plan metadata:** recorded in the `docs(01-03)` close-out commit that adds this file.

## Files Created/Modified

- `.planning/workstreams/software-dashboard/docs/ISO-9241-TRACEABILITY.md` - the principle-level traceability list
- `frontend/dlrcore/tests/test_traceability.py` - consistency test against REQUIREMENTS.md and DASHBOARD-REQUIREMENTS.md

## Owner Decisions

Recorded 2026-11-26. The owner replied "go with recommended" to the recommendation "all, G-B in SD-1, conservative".

### Gap decision (D-14)

The owner approved all three drafted gaps (option-all):

- **G-A approved** as UI-17, proved in SD-3 (unchanged from the draft).
- **G-B approved** as UI-18, with the proving phase changed from SD-3 to SD-1. Phase 1 already builds the behaviour, and the starting thresholds are 5 s for a page render and 10 s for a refresh.
- **G-C approved** as UI-19, proved in SD-3 (unchanged from the draft).

No rejection, so no rejection reason applies. No wording change was requested beyond the G-B phase.

### Edition choice

2025 editions. The list cites ISO 9241-112:2025 and ISO 9241-171:2025, with the 2017 and 2008 editions in the footnote, as drafted.

### Sleep decision

Sleep decision: option-conservative

Meaning: when the page becomes visible again and its immediate refresh fails, every card shows "Data late" until a refresh succeeds. The script still measures time with the browser's monotonic timer only, never the desktop clock (D-04, FRESH-02). Accepted cost: during a server outage, switching tabs and back marks every card "Data late" even when its rating is under 90 minutes old.

## What the Next Plans Must Apply

This plan changed no requirement file. The owner's answers take effect as follows.

**Plan 01-08 (requirements documents):**

- Add UI-17, UI-18 and UI-19 to DASHBOARD-REQUIREMENTS.md (UI-17 and UI-19 in ch. 6.2 after UI-03; UI-18 in ch. 6.8 after UI-15), each with its "Done when:" line, and add the checklist lines to REQUIREMENTS.md under "UI design (ch. 6)".
- **G-B phase change.** UI-18 goes on the Requirements line of software-dashboard **Phase 1 (SD-1)**, not Phase 3. UI-17 and UI-19 go on Phase 3 (SD-3). The 01-08 plan text and the traceability list currently show G-B in SD-3, so 01-08 must change the "Proved in" cell of the Performance row (ISA-101 clause 8) and of the G-B drafted subsection from SD-3 to SD-1, state the 5 s page and 10 s refresh starting thresholds in the UI-18 text, and use one scoped Edit of the Phase 1 Requirements line in ROADMAP.md.
- Change the status of all three gaps to "gap (approved)" in the traceability list. The consistency test then requires each ID to be present in both requirements files, so the list and the requirements files must be changed in the same plan.
- Record "Sleep decision: option-conservative" in the list's Residual risks section, replacing "Owner decision: pending (plan 01-03 Task 3)".
- Edition choice needs no list change: the list already cites the 2025 editions.

**Phase 1 verification flag.** Because UI-18 lands in SD-1 once 01-08 applies it, the Phase 1 verification must cover it: a test with a slow database shows the Loading or banner state by the stated time. The page render budget and the refresh abort already exist in Phase 1 code, so the check needs a stated-time test, not new behaviour.

**Plan 01-07 (browser script):** implement the conservative rule. On `visibilitychange` to visible, run an immediate refresh; if it fails, mark every card "Data late" until a refresh succeeds.

**Plan 01-09 (frontend/README.md):** document the conservative sleep rule and its outage cost.

## Decisions Made

- All three drafted gaps approved, G-B proved in SD-1 (Phase 1 already builds the behaviour).
- 2025 editions cited.
- Conservative sleep handling: no late rating looks current after sleep, in line with the project's first safety rule, at the cost of extra "Data late" marking during outages.

## Deviations from Plan

None - plan executed exactly as written. Tasks 2 and 3 were checkpoints handled by a continuation after the owner answered. The G-B phase change is an owner amendment that the plan allows for ("with any wording or phase changes"), not a deviation.

## Issues Encountered

None. The full suite (`manage.py test dlrcore homepage --exclude-tag browser`) still passes with 204 tests after plan 01-04 landed in between. Plan 01-04's commits (fe60522 to d8df126) sit between this plan's Task 1 commit and this close-out; they are not this plan's commits.

## Known Stubs

None. Drafted requirement IDs UI-17, UI-18 and UI-19 are intentionally absent from the requirements files until plan 01-08 applies the owner's approval.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Plan 01-07 and plan 01-08 have every answer they need; plan 01-08's precondition (a "Gap decision (D-14)" entry, an "Edition choice" entry and a "Sleep decision:" line in this file) is met.
- Concern: the plan text of 01-08 still carries G-B in SD-3 in places; follow the G-B note above.

## Self-Check: PASSED

- `.planning/workstreams/software-dashboard/docs/ISO-9241-TRACEABILITY.md` exists.
- `frontend/dlrcore/tests/test_traceability.py` exists.
- Commit `7da6015` is an ancestor of HEAD.
- `manage.py test dlrcore homepage --exclude-tag browser` ran 204 tests, OK.
- No requirement file changed by this plan.

---
*Phase: 01-foundation-and-fail-safe*
*Completed: 2026-11-26*
