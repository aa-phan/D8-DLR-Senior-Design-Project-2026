---
phase: 01-foundation-and-fail-safe
plan: 08
subsystem: docs
tags: [requirements, django-test, owner-decisions, traceability, isa-101, iso-9241]

requires:
  - phase: 01-foundation-and-fail-safe
    provides: plan 01-03 owner decisions (gaps, editions, sleep); plan 01-07 browser script and its conservative sleep rule; plan 01-05 banner templates; plan 01-04 data layer LATEST_SELECT
provides:
  - "DASHBOARD-REQUIREMENTS.md restated for the server-plus-script design (ch. 3.2 OD-2, ch. 7, FRESH-02, UI-13, UI-14)"
  - "UI-17, UI-18 and UI-19 in DASHBOARD-REQUIREMENTS.md and REQUIREMENTS.md, on the ROADMAP Requirements lines of their phases"
  - "ISO-9241-TRACEABILITY.md with every gap approved and the sleep decision recorded as implemented"
  - "frontend/dlrcore/tests/test_docs.py: doc-to-code consistency checks"
affects: [01-09, phase-2, phase-3, dashboard-detail]

actuals:
  tokens: 5000
  tasks: 3
  commits: 3

tech-stack:
  added: []
  patterns:
    - "Doc-to-code test: a SimpleTestCase compares a requirement bullet with the code it describes (select list, rendered banner partial)"

key-files:
  created:
    - frontend/dlrcore/tests/test_docs.py
  modified:
    - .planning/workstreams/software-dashboard/docs/DASHBOARD-REQUIREMENTS.md
    - .planning/workstreams/software-dashboard/REQUIREMENTS.md
    - .planning/workstreams/software-dashboard/ROADMAP.md
    - .planning/workstreams/software-dashboard/docs/ISO-9241-TRACEABILITY.md
    - frontend/dlrcore/tests/test_traceability.py

key-decisions:
  - "Owner's gap decisions applied exactly: UI-17 and UI-19 in ch. 6.2 on Phase 3 (SD-3); UI-18 in ch. 6.8 on Phase 1 (SD-1) with the 5 s page and 10 s refresh starting thresholds in its text"
  - "Sleep decision option-conservative recorded in Residual risks as IMPLEMENTED and tested by SleepChoiceTests (01-07); FRESH-02 carries the matching sentence"
  - "2025 editions kept; no heading or edition string changed"

requirements-completed: [DATA-02, DATA-05, FRESH-02, UI-13, UI-14, SW-F11]

coverage:
  - id: D1
    description: "DATA-02 says Django reads latest_rating once with ten columns, reuses it for 2 minutes and the script refreshes every 2 minutes; its column list equals LATEST_SELECT in order"
    requirement: "DATA-02"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_docs.py#RequirementsDocumentTests.test_data_02_column_list_equals_the_data_layer_select"
        status: pass
    human_judgment: false
  - id: D2
    description: "ch. 3.2 OD-2 row and ch. 7 state server reads through one shared cache plus a browser script; DATA-03 to DATA-05 keep every number and the rpc/assert_fresh ban"
    requirement: "DATA-05"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_docs.py#test_od_2_row_and_chapter_7_state_server_reads_plus_a_script, test_data_03_and_data_04_keep_their_numbers, test_data_05_still_bans_assert_fresh_and_keeps_its_numbers"
        status: pass
    human_judgment: true
    rationale: "Tests check that the old claims are gone and the numbers stay; whether the restated prose reads correctly to the Data Science owner and the Phase 3 reviewers is a human reading."
  - id: D3
    description: "FRESH-02 uses Django's adjusted age and late seconds with the browser's monotonic timer and the conservative sleep sentence, and keeps both Done-when tests"
    requirement: "FRESH-02"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_docs.py#test_fresh_02_names_the_monotonic_timer_and_keeps_both_done_when_tests"
        status: pass
    human_judgment: false
  - id: D4
    description: "UI-13 states the 5 second Loading budget; UI-14 carries the three banner sentences character for character as _banner.html renders them"
    requirement: "UI-14"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_docs.py#test_ui_14_carries_each_banner_sentence_as_the_template_renders_it, test_ui_13_loading_needs_no_database_answer_and_about_five_seconds"
        status: pass
    human_judgment: false
  - id: D5
    description: "Approved gaps UI-17, UI-18 and UI-19 are in both requirements files and on the ROADMAP Requirements line of the owner's phase; the traceability list marks all three gap (approved) and nothing else was added"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_traceability.py#test_drafted_ids_enter_requirements_only_once_approved, test_owner_decisions_are_recorded, test_approved_gaps_are_on_the_roadmap_requirements_line_of_their_phase"
        status: pass
    human_judgment: false
  - id: D6
    description: "Residual risks records Sleep decision: option-conservative as implemented and tested; no em or en dash in any edited document"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_traceability.py#test_owner_decisions_are_recorded, test_no_em_or_en_dash_anywhere; test_docs.py#test_no_em_or_en_dash_in_the_document"
        status: pass
    human_judgment: false

plan_head_before: e4749e89f98d2f7414127adb25e46526adfcc813
plan_head_after: 3bc3daa743e4ad65f4128bb8936553d7f6980b97

duration: 5min
completed: 2026-11-27
status: complete
---

# Phase 1 Plan 08: Requirements documents restated Summary

**DASHBOARD-REQUIREMENTS.md now states the built design (Django reads through one shared cache, a small script refreshes every 2 minutes and keeps ages counting, three banner sentences word for word), with the owner's approved UI-17, UI-18 and UI-19 applied and a test tying the text to the code**

## Performance

- **Duration:** 5 min
- **Started:** 2026-11-27T05:38:35Z
- **Completed:** 2026-11-27T05:43Z
- **Tasks:** 3 (1 tracer, 2 auto)
- **Files modified:** 6 (1 created, 5 modified)

## Accomplishments

- **Tracer.** DATA-02 restated for server reads; `test_docs.py` compares its ten-column list with `dlrcore.datalayer.LATEST_SELECT`, in order, and rejects U+2014 and U+2013.
- **ch. 3.2 OD-2 and ch. 7.** The OD-2 row and the ch. 7 opening paragraph describe server reads plus a script. DATA-03 and DATA-04 name Django's reads through the shared data layer and cache and the script's refresh; DATA-05 adds "however many browsers are open", the 60 second back-off after a failure, no asking while hidden, and keeps the `rpc/assert_fresh` ban. All numbers kept (10 minutes, 168 rows, the 1,000-row limit, 60 seconds).
- **FRESH-02, UI-13, UI-14.** FRESH-02 says Django sends the adjusted age and the seconds until late and the script counts with the monotonic timer; it carries the sleep sentence for option-conservative. UI-13 ties Loading to "Django has never had a database answer and the first one does not arrive within about 5 seconds". UI-14 carries all three banner sentences; a test renders `_banner.html` for each kind and checks the sentence is in the bullet.
- **Owner decisions (D-14).** UI-17 and UI-19 added after UI-03 in ch. 6.2, UI-18 after UI-15 in ch. 6.8 with the 5 s page and 10 s refresh thresholds, each with its Done-when line. REQUIREMENTS.md gained three checklist lines. ROADMAP: UI-18 on the Phase 1 line, UI-17 and UI-19 on the Phase 3 line, two scoped Edits. The traceability list marks all three `gap (approved)`; G-B and the ISA-101 clause 8 row are now proved in SD-1.
- **Residual risks.** "Owner decision: pending" replaced by "Sleep decision: option-conservative", marked IMPLEMENTED and tested (01-07: `SleepChoiceTests` in `frontend/dlrcore/tests/test_live_browser.py`), with what it means for an operator and its accepted cost.
- Quick suite: `manage.py test dlrcore homepage --exclude-tag browser` ran 316 tests, OK (306 before, plus 8 in `test_docs.py`, plus 2 in `test_traceability.py`).

## Task Commits

1. **Task 1: Tracer, DATA-02 restated and column test** - `52b6c32` (docs)
2. **Task 2: OD-2, ch. 7, FRESH-02, UI-13, UI-14** - `afee2d3` (docs)
3. **Task 3: Owner decisions applied** - `3bc3daa` (docs)

**Plan metadata:** the `docs(01-08)` commit that adds this file and the STATE and ROADMAP progress updates.

## Files Created/Modified

- `frontend/dlrcore/tests/test_docs.py` - doc-to-code checks (DATA-02 columns, OD-2 and ch. 7 wording, banner sentences, DATA-03 to DATA-05 numbers, FRESH-02, UI-13, dashes)
- `.planning/workstreams/software-dashboard/docs/DASHBOARD-REQUIREMENTS.md` - restated requirements and UI-17 to UI-19
- `.planning/workstreams/software-dashboard/REQUIREMENTS.md` - three checklist lines
- `.planning/workstreams/software-dashboard/ROADMAP.md` - UI-18 on the Phase 1 Requirements line, UI-17 and UI-19 on the Phase 3 line
- `.planning/workstreams/software-dashboard/docs/ISO-9241-TRACEABILITY.md` - gap statuses, G-B phase change, Residual risks decision
- `frontend/dlrcore/tests/test_traceability.py` - two tests for the owner decisions and the ROADMAP lines (no heading or edition strings changed)

## Decisions Made

See `key-decisions`. All three come from 01-03-SUMMARY.md, not from this plan.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Consistency] Status vocabulary line for "gap (drafted)" reworded**
- **Found during:** Task 3
- **Issue:** the plan's acceptance criterion requires `grep -c "gap (drafted)"` on the traceability list to print 0, but "How to read this list" defined that status in a bullet, so the count could not reach 0 while the definition stayed.
- **Fix:** replaced the definition bullet with a sentence saying a gap starts as a drafted requirement and that every gap has now been decided. `test_traceability.py` still accepts the old value in its vocabulary set; only the document no longer uses it.
- **Files modified:** `.planning/workstreams/software-dashboard/docs/ISO-9241-TRACEABILITY.md`
- **Committed in:** `3bc3daa`

**2. [Rule 1 - Stale text] Assumption A8 and the drafted-gaps intro brought in line with the decisions**
- **Found during:** Task 3
- **Issue:** the plan says to change nothing for the 2025 edition choice, but A8 still said the choice "is put to the owner and is not decided here", and the drafted-gaps intro said none of the IDs were in the requirements files.
- **Fix:** both sentences now record the owner's decision; no edition string, heading or citation changed.
- **Files modified:** `.planning/workstreams/software-dashboard/docs/ISO-9241-TRACEABILITY.md`
- **Committed in:** `3bc3daa`

**3. [Rule 2 - Missing critical] Extra tests for the owner's decisions**
- **Found during:** Task 3
- **Issue:** the plan's acceptance relied on the existing consistency test only. Nothing checked that the sleep decision is recorded, that no gap is left drafted, or that each approved ID is on the ROADMAP line of the phase the owner named.
- **Fix:** added `test_owner_decisions_are_recorded` and `test_approved_gaps_are_on_the_roadmap_requirements_line_of_their_phase`.
- **Files modified:** `frontend/dlrcore/tests/test_traceability.py`
- **Committed in:** `3bc3daa`

---

**Total deviations:** 3 auto-fixed (2 consistency, 1 missing critical)
**Impact on plan:** none on scope; the first two make the plan's own acceptance criteria satisfiable and the document truthful, the third guards T-01-23.

## Issues Encountered

- A first edit of the DATA-03 to DATA-05 block in Task 2 removed DATA-03's "While open..." sentence by mistake. I saw it in the next read, rewrote all three bullets before any commit, and the committed text keeps every number. No commit contained the error.
- The tool refused compound git commands, so the pin guard was run as plain commands: `git rev-parse --show-toplevel` equalled the pinned worktree path before the first write and before every commit; branch `feature/dashboard`. The commit ledger was held by hand in `$GIT_DIR/gsd-plan-head-before-01-08` (base `e4749e8`); `commits: 3` equals `git rev-list --count e4749e8..HEAD`.
- Left alone as instructed: modified `state.json` and untracked `config.json` and `milestone.lock` in the workstream directory.
- Other drift items in grounding/findings.md (rest-api.md R1 to R5, handoff H2 and H3, PRD P1 to P3, COLUMN-GUIDE C1, V13) stay deferred per CONTEXT. DATA-07 still says "the age between polls (FRESH-02)", which D-09 did not name, so it was not reworded.

## Phase 1 verification flag

UI-18 now sits on the Phase 1 Requirements line, so Phase 1 verification must cover it: a test with a slow database shows the Loading or banner state by 5 seconds for a page and 10 seconds for a refresh. The 5 s render budget (`SUPABASE_TIMEOUT` read timeout of 5.0 s in `frontend/settings.py`, with `timed_out` tested in `test_datalayer.py`) and the 10 s refresh abort (01-07's script, tested in `test_live_browser.py`) already exist in Phase 1 code, so this needs a stated-time check at verification, possibly a small gap-closure plan if the verifier finds no test that names UI-18 and times a page render and a refresh against 5 s and 10 s. The checklist line for UI-18 is left unchecked for the verifier.

## Known Stubs

None.

## Threat Flags

None. T-01-23 is mitigated: only the gaps in 01-03-SUMMARY.md were added, `test_drafted_ids_enter_requirements_only_once_approved` enforces approval before addition, and the ROADMAP edits were two scoped line Edits.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Plan 01-09 (`frontend/README.md`) can cite the restated ch. 7 and should document the conservative sleep rule and its outage cost.
- Phase 3 reads UI-17 and UI-19 as binding requirements; the dashboard-detail workstream sees the restated DATA-03 and DATA-04 wording but no number or Done-when event changed.

## Self-Check: PASSED

- `frontend/dlrcore/tests/test_docs.py` exists.
- Commits `52b6c32`, `afee2d3`, `3bc3daa` are ancestors of HEAD.
- `manage.py test dlrcore.tests.test_docs dlrcore.tests.test_traceability`: 22 tests OK. Quick suite: 316 tests OK.
- `grep -c "Owner decision: pending"` and `grep -c "gap (drafted)"` on the traceability list print 0; UI-17, UI-18 and UI-19 each appear once in ROADMAP.md.

---
*Phase: 01-foundation-and-fail-safe*
*Completed: 2026-11-27*
