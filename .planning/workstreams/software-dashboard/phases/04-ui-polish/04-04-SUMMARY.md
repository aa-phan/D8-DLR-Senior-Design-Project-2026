---
phase: 04-ui-polish
plan: 04
subsystem: testing
tags: [playwright, screenshots, fault-injection, value-match, evidence, macos-hig, axe]

requires:
  - phase: 04-ui-polish
    provides: "plans 04-01 to 04-03: toolbar and segmented nav, rounded cards, banner and summary polish, History and Forecast shells"
provides:
  - "Complete 40-picture 04-screenshots set regenerated on the polished pages"
  - "Fault-injection, value-match, fixture, full browser and full suite results on the polished pages (all passing, no skip)"
  - "Guard results: no motion, blur, shadow, smooth scroll or sticky outside the reduced-motion guard; only the five expected frontend files differ from c51ac6c"
  - "By-eye review of twelve screenshots against the UI-SPEC checks, no findings"
affects: [phase-4-verification]

actuals:
  tokens: 2500
  tasks: 3
  commits: 2
plan_head_before: b1578683b7e1262c947ed439f704e323d5a16035
plan_head_after: c2a57b4b897ff109bb0c6126fb5d124abbdfb884

tech-stack:
  added: []
  patterns:
    - "Evidence plan edits no source: it runs checks, writes screenshots and commits them"

key-files:
  created:
    - .planning/workstreams/software-dashboard/phases/04-ui-polish/04-screenshots/fixture-a-1366x768.png
    - .planning/workstreams/software-dashboard/phases/04-ui-polish/04-screenshots/fixture-a-1920x1080.png
    - .planning/workstreams/software-dashboard/phases/04-ui-polish/04-screenshots/fixture-b-1366x768.png
    - .planning/workstreams/software-dashboard/phases/04-ui-polish/04-screenshots/fixture-b-1920x1080.png
  modified:
    - .planning/workstreams/software-dashboard/phases/04-ui-polish/04-screenshots/

key-decisions:
  - "No source edited and no test touched: every check passed on the first run, so no gap plan is needed"

patterns-established:
  - "Run the whole browser tag with DLR_SCREENSHOT_DIR set to regenerate every shot() picture in one pass; re-rendered banner and age text makes a few earlier PNGs differ byte-wise, so commit the folder"

requirements-completed: [UI-01, UI-02, UI-04, UI-05, UI-06, UI-07, UI-08, UI-11, UI-13, UI-14, UI-15, UI-16, OVR-01, OVR-02, OVR-03, DATA-06, DATA-07]

coverage:
  - id: E1
    description: "Five injected faults (stale row, fallback, missing status, database never reached, database lost after success) show their documented displays on the polished overview"
    requirement: "UI-14"
    verification:
      - kind: automated_ui
        ref: "homepage.test_fault_injection_browser.FaultDisplayTests (5 tests)"
        status: pass
    human_judgment: false
  - id: E2
    description: "Value-match twin reports zero mismatches in value, unit label and timezone label on Overview, History and Forecast; fixture A and B screenshots regenerated at 1920x1080 and 1366x768"
    requirement: "DATA-07"
    verification:
      - kind: automated_ui
        ref: "dlrcore.tests.test_valuematch.ValueMatchTwinTests (12 tests)"
        status: pass
      - kind: automated_ui
        ref: "dlrcore.tests.test_usability_fixtures (4 tests)"
        status: pass
    human_judgment: false
  - id: E3
    description: "Full suite and whole browser tag pass with no skip; test methods and assertion calls rise above the c51ac6c counts"
    requirement: "UI-02"
    verification:
      - kind: automated_ui
        ref: "manage.py test (956 tests) and manage.py test --tag browser (141 tests)"
        status: pass
      - kind: unit
        ref: "method and assertion-call grep counts: 956 and 2610 against 891 and 2469"
        status: pass
    human_judgment: false
  - id: E4
    description: "Outside the reduced-motion guard the stylesheet declares no transition, animation, keyframes, backdrop filter, box-shadow, smooth scroll or sticky; the guard is the last block"
    requirement: "UI-11"
    verification:
      - kind: unit
        ref: "perl/sed/grep guard command on frontend/homepage/static/css/style.css"
        status: pass
    human_judgment: false
  - id: E5
    description: "Overview, History and Forecast screenshots at 1920x1080 and 1366x768 meet the UI-SPEC by-eye checks (title in line with first card, nothing clipped, card bottoms clear, blue reserved, greyscale tells states apart by word and icon)"
    requirement: "UI-01"
    verification: []
    human_judgment: true
    rationale: "Visual taste and layout polish are not asserted by any test; the executor read twelve screenshots with the Read tool and recorded the By-eye review table. The owner's own look is left to /gsd-verify-work."

duration: 25min
completed: 2026-11-30
status: complete
---

# Phase 4 Plan 04: Evidence run for the UI polish Summary

**All Phase 3 fault-injection, value-match and usability checks pass on the polished pages with 956 tests and no skip; 40 screenshots regenerated into 04-screenshots; the Phase 3 originals are untouched; the by-eye review of twelve pictures found no defect.**

## Performance

- **Duration:** about 25 min (the three browser runs took 8, 6.5 and 7.5 min of that)
- **Tasks:** 3 (one tracer, two auto)
- **Files modified:** 0 source files; 40 screenshots in `04-screenshots`

## Run results

| Run | Command (from `frontend/`) | Result line |
|-----|----------------------------|-------------|
| Fault injection | `DLR_SCREENSHOT_DIR=... manage.py test homepage.test_fault_injection_browser --tag browser -v 2` | `Ran 5 tests in 7.656s` / `OK` |
| Value-match twin | `manage.py test dlrcore.tests.test_valuematch --tag browser -v 2` | `Ran 12 tests in 37.903s` / `OK` |
| Usability fixtures | `DLR_SCREENSHOT_DIR=... manage.py test dlrcore.tests.test_usability_fixtures --tag browser -v 2` | `Ran 4 tests in 47.189s` / `OK` |
| Whole browser tag | `DLR_SCREENSHOT_DIR=... manage.py test --tag browser -v 2` | `Ran 141 tests in 386.326s` / `OK` |
| Full suite | `manage.py test` | `Ran 956 tests in 447.530s` / `OK` |
| Doc tests | `manage.py test dlrcore.tests.test_docs dlrcore.tests.test_traceability dlrcore.tests.test_interface_doc dlrcore.tests.test_phase3_docs -v 2` | `Ran 78 tests in 0.726s` / `OK` |

- `test_overview_fixture_a_matches` and `test_every_page_of_fixture_a_matches_with_the_summary_wording` both ended `ok`.
- No `FAIL:` or `ERROR:` line in any run, and no `skipped=` in any summary line. The one "skip" word in the browser log is the DST test description "the hour is skipped".
- 04-03's note that the History panel band and Forecast table container tests are the only pins of those rules: both are inside the 956-test full run and passed (`PanelRuleTests`, `HistoryShellTests`, `FormTableRuleTests`, `ForecastShellTests`, `ForecastNoClipTests`).

## Fault evidence

The five fault pictures were regenerated into `04-screenshots` on the polished overview and read beside their Phase 3 originals. `fault-database-never.png` shows the red never banner ("Can't reach the rating database. No ratings have been received yet.") over four "Data unavailable" cards, each saying "Use normal rating" with the rating shown as a dash, every card fully on screen with its bottom at about 738 px of the 768 px screen, the 57px toolbar with the segmented nav and 12px rounded cards (the Phase 3 original has the plain stacked header, 4px-radius cards and the old nav). `fault-stale-row.png` shows Austin, Corpus Christi and Midland as Weather-based at +18% above normal and El Paso as "Data late" showing "Use normal rating" at 1,825 A with "Last updated 1 h 31 min ago", the count line "3 weather-based · 1 data late" and "Data late: El Paso" beneath it, all cards clear of the screen edge. The other three (`fault-fallback`, `fault-missing-status`, `fault-database-after-success`) passed their tests with the same wording as Phase 3. The Phase 3 folder is untouched: `git diff --quiet c51ac6c -- .../03-screenshots` exits 0 and `git status --porcelain` on it prints nothing.

## Guards

| Guard | Result |
|-------|--------|
| Motion, blur, shadow, smooth scroll, sticky outside the reduced-motion guard | count 0; `prefers-reduced-motion` is in the last 10 lines of `style.css` |
| Changed frontend files against c51ac6c | exactly `frontend/dlrcore/tests/test_contrast.py`, `frontend/homepage/static/css/style.css`, `frontend/homepage/test_overview_browser.py`, `frontend/homepage/test_polish.py`, `frontend/homepage/test_polish_browser.py` |
| `test_overview_browser.py` numstat | `2	2` (the two-line re-pin only) |
| `test_contrast.py` numstat | `12	0` (additions only, no deletion) |
| `git status --porcelain -- frontend` | prints nothing; every Phase 4 frontend file is committed |
| 03-screenshots | unchanged |
| 40 screenshots in 04-screenshots | all present and non-empty (`ls` count 40) |

**Counts:** 956 test methods against 891 at c51ac6c (+65) and 2610 assertion calls against 2469 (+141). The count equals the 956 tests the runner executed.

## By-eye review

Screenshots read with the Read tool. "Applies" checks are marked pass; a dash means the check does not apply to that picture. Card bottoms are the measured values from 04-02 (689.6, 713.6 and 737.6 px of 752 allowed) and agree with what the pictures show.

| Screenshot | Title in line with first card (1920) | Nothing clipped | Card bottoms clear of screen edge | Blue only on ring, button, current nav underline | Band corners (A3) | Focus ring visible | Greyscale tells states apart |
|------------|------|------|------|------|------|------|------|
| overview-1920x1080 | pass (both at x=240) | pass | pass (bottom about 690 of 1080) | pass | pass, 12px kept, band tapers cleanly | - | - |
| overview-1366x768 | - | pass | pass (about 689 of 768) | pass | pass | - | - |
| overview-worst-1366x768 | - | pass (three-line Midland reason fits) | pass (about 713) | pass | pass | - | - |
| overview-e9-unavailable-1366x768 | - | pass (banner plus four cards) | pass (about 738) | pass | pass | - | - |
| overview-greyscale-1366 | - | pass | pass | pass (no hue anywhere) | pass | - | pass: Weather-based, Below normal, Normal rating in use and Data late each keep their own word and icon (info circle, warning triangle, document box, clock); the Provisional tag stays |
| history-1920x1080 | pass (title and City label at x=240) | pass | pass | pass: blue only on the Show rating button and nav underline | pass: 12px panel with its 4px band | - | - |
| history-1366x768 | - | pass | pass | pass | pass | - | - |
| forecast-1920x1080 | pass (title and table at x=240) | pass: all five columns and four rows whole | pass | pass | - (no band, 12px table container) | - | - |
| forecast-1366x768 | - | pass | pass | pass | - | - | - |
| forecast-empty-1366x768 | - | pass | pass | pass | - (white 12px box, 24px padding) | - | - |
| focus-card-1366x768 | - | pass | pass | pass: the ring is the only system blue on the card | pass | pass: 3px ring with a gap, clear of the neighbour | - |
| focus-button-1366x768 | - | pass | pass | pass | - | pass: white gap then 3px blue ring around the blue button | - |

The blue Weather-based badge and band on cards are the Informational status colour from Phase 2, not the system blue, as the UI-SPEC "risk noted, accepted" paragraph allows.

**Findings:** none. No check failed for UI-01, UI-02, UI-05 or UI-16.

Observation, not a defect: at 1920x1080 the Overview content ends about 690 px down, leaving the lower third of the screen empty. UI-SPEC sets the 1440px content width and gives no instruction to fill the height, so no requirement is affected.

## Task Commits

1. **Task 1: Tracer, five injected faults re-run and saved** - `9609cd6` (test)
2. **Task 2: Value-match twin, fixtures and whole browser suite, 40-picture set** - `c2a57b4` (test)
3. **Task 3: Full suite, guards, counts, by-eye review** - no commit (read-only checks; its results are in this file)

Task 1 is `type="tracer"`. Tracer gate in auto mode: the verify commands re-ran end to end (5 tests OK, Phase 3 folder unchanged), so expansion proceeded.

## Files Created/Modified

- `.planning/workstreams/software-dashboard/phases/04-ui-polish/04-screenshots/` - the five fault pictures, the four fixture pictures, and the regenerated overview, banner, History, Forecast and one-card pictures (40 PNGs in total)

## Deviations from Plan

None - plan executed exactly as written. No source, template, script or test file was edited. Task 3 produced no file of its own; the plan lists no deliverable for it other than this summary.

## Issues Encountered

None. Out-of-scope files that `git status` lists and this plan left alone: `.impeccable/`, `.planning/workstreams/software-dashboard/config.json`, `milestone.lock`, `04-ui-polish/.gitkeep` (untracked), and `state.json` (modified by the workstream tooling, not by this plan's checks). None of them is under `frontend/`.

## Known Stubs

None. This plan created no source file.

## Threat Flags

None. T-04-07: every screenshot came from a test that stubs the read with fixture rows under the unreachable `https://supabase.invalid` address, so no live rating, key or address is in a picture (the pictures show fixture cities and fixture currents only). T-04-08: the Phase 3 originals are verified unchanged by `git diff --quiet c51ac6c` and `git status --porcelain`.

## Next Phase Readiness

Phase 4 evidence is complete. Remaining for the phase: `/gsd-verify-work` for the owner's own look at the screenshots, which is the one judgment no test asserts.

## Self-Check: PASSED

- Files exist: `04-screenshots` holds 40 non-empty PNGs including `fault-database-never.png`, `fixture-a-1366x768.png` and `forecast-1920x1080.png`
- Commits exist: `9609cd6`, `c2a57b4` (both ancestors of HEAD)
- Acceptance checks pass: both Task 1 verify commands exit 0, 03-screenshots clean, 40-picture inventory with no MISSING line, the five guard and count commands exit 0
