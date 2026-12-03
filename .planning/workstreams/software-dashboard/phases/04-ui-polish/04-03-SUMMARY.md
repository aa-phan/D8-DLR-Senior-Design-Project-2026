---
phase: 04-ui-polish
plan: 03
subsystem: ui
tags: [css, django, macos-hig, history, forecast, forms, empty-state, playwright, axe]

requires:
  - phase: 04-ui-polish
    provides: "plan 04-01 tokens (--color-system-blue, --radius-control, --radius-card), focus ring, toolbar; plan 04-02 rounded cards, banner and summary polish"
provides:
  - "History city panel with 12px corners and a 4px top band that follows data-role (info, neutral, caution)"
  - "System-blue primary button (strong blue on hover and press), 40px select with 8px corners and 192px minimum width"
  - "Boxed empty states: white, 1px border, 12px corners, 24px padding"
  - "Forecast table in a white 960px-max container with 12px corners, header and row hairlines, no line under the last row"
  - "PanelRuleTests, FormTableRuleTests, HistoryShellTests, ForecastShellTests, ForecastNoClipTests, ShellControlTests"
  - "Twelve shell screenshots and two focus screenshots in 04-screenshots"
affects: [04-04]

actuals:
  tokens: 5700
  tasks: 2
  commits: 3
plan_head_before: babc4c48a340b221f3a29901876a5a8f3ffed9c4
plan_head_after: d8344eb3c76b806d88779d88ffef38fa5bd14a93

tech-stack:
  added: []
  patterns:
    - "Panel band keys off the panel's data-role in CSS only, so live.js needs no edit to recolour it"
    - "No-clip test resizes one loaded page across five widths and logs scrollWidth and clientWidth through logging"
    - "A ForecastPageMixin shares the Forecast open and database-banner-on-reload steps across three browser classes"

key-files:
  created: []
  modified:
    - frontend/homepage/static/css/style.css
    - frontend/homepage/test_polish.py
    - frontend/homepage/test_polish_browser.py
    - .planning/workstreams/software-dashboard/phases/04-ui-polish/04-screenshots/

key-decisions:
  - "overflow: hidden from 768px stays: the widest possible content never overflowed at any sampled width, so the overflow-x auto fallback was not needed"
  - "Each .city-panel role rule declares only border-top-color with its own edge token; no error token or tint in any panel rule"
  - "The widest-row test finds its row by its 12:00 PM CST label, because the page lists rows by time"

patterns-established:
  - "New stylesheet rules go above the reduced-motion guard (the 768px clip block sits with the table rules)"

requirements-completed: [UI-05, UI-06, UI-07, UI-08, UI-13, UI-14, UI-15, UI-16, DATA-07]

coverage:
  - id: D1
    description: "History panel has 12px corners and a 4px top band in its role colour (info for Weather-based rating, caution for Data late, neutral for Normal rating in use), and the database banner moves nothing"
    requirement: "UI-13"
    verification:
      - kind: unit
        ref: "homepage.test_polish.PanelRuleTests"
        status: pass
      - kind: automated_ui
        ref: "homepage.test_polish_browser.HistoryShellTests"
        status: pass
    human_judgment: false
  - id: D2
    description: "Primary button is system blue with white text and strong blue on hover; select is 40px high, at least 192px wide, 8px corners; Tab reaches select then button with the 3px blue ring"
    requirement: "UI-05"
    verification:
      - kind: unit
        ref: "homepage.test_polish.FormTableRuleTests"
        status: pass
      - kind: automated_ui
        ref: "homepage.test_polish_browser.ShellControlTests"
        status: pass
    human_judgment: false
  - id: D3
    description: "Empty states on History and Forecast (Choose a city, no outlook) are white 1px-bordered boxes with 12px corners and 24px padding, copy unchanged"
    requirement: "UI-15"
    verification:
      - kind: automated_ui
        ref: "homepage.test_polish_browser.ForecastShellTests.test_the_empty_states_are_white_boxes_with_12px_corners_and_24px_padding"
        status: pass
      - kind: automated_ui
        ref: "homepage.test_polish_browser.ForecastShellTests.test_the_no_outlook_state_is_the_same_box"
        status: pass
    human_judgment: false
  - id: D4
    description: "Forecast table in a rounded container at most 960px wide; four rows under the database banner; no cell clipped from 768 to 1920 with 999,999,999 A in all three amp columns and a two-digit-hour label; still scrolls inside its wrapper at 390"
    requirement: "UI-08"
    verification:
      - kind: automated_ui
        ref: "homepage.test_polish_browser.ForecastNoClipTests"
        status: pass
      - kind: automated_ui
        ref: "homepage.test_polish_browser.ForecastShellTests"
        status: pass
      - kind: automated_ui
        ref: "dlrcore.tests.test_live_browser.LayoutBackstopTests.test_e6_the_forecast_table_scrolls_inside_its_wrapper_at_390"
        status: pass
    human_judgment: false
  - id: D5
    description: "axe-core finds no WCAG 2.1 A or AA violation on History (city, empty, banner) and Forecast (rows, empty, banner)"
    requirement: "UI-16"
    verification:
      - kind: automated_ui
        ref: "homepage.test_polish_browser.HistoryShellTests.test_axe_finds_nothing_on_history_with_a_city_and_with_the_banner"
        status: pass
      - kind: automated_ui
        ref: "homepage.test_polish_browser.ShellControlTests.test_axe_finds_nothing_on_forecast_or_the_empty_history"
        status: pass
    human_judgment: false
  - id: D6
    description: "Overall look of the History and Forecast shells against the macOS direction"
    verification: []
    human_judgment: true
    rationale: "Visual taste is not asserted by any test; the executor judged the shell screenshots (history, history-banner, history-empty, forecast, forecast-banner, forecast-empty, focus-select, focus-button) and the phase-level review reads them again"

duration: 11min
completed: 2026-11-30
status: complete
---

# Phase 4 Plan 03: History and Forecast shell polish Summary

**History panel with a role-coloured 4px band and 12px corners, a system-blue Show button with a 192px select, boxed empty states, and a Forecast table in a rounded 960px container that clips nothing from 768 to 1920 with the widest content the formatter can produce.**

## Performance

- **Duration:** 11 min
- **Tasks:** 2 (one tracer, one TDD)
- **Files modified:** 3 source files plus the shell screenshots

## No-clip measurements (Chromium, headless, widest content)

Four rows, one of them 999,999,999 A in Predicted, Range low and Range high with a 12:00 PM CST label and a 23 h 59 min lead. Container is `.table-wrap` with `overflow: hidden`.

| Viewport width | scrollWidth | clientWidth |
|----------------|-------------|-------------|
| 768 | 702 | 702 |
| 1024 | 958 | 958 |
| 1280 | 958 | 958 |
| 1366 | 958 | 958 |
| 1920 | 958 | 958 |

- The `overflow-x: auto` fallback was not needed. The 768px-and-up rule stays `overflow: hidden`.
- At 768, 1366 and 1920 the table's right edge is inside the container's right edge, and the page has no horizontal scroll at any sampled width.
- At 1366 and 1920 the container is 960px wide (its cap); at 390 the wrapper still scrolls (`overflow-x: auto`, test_e6 passes).

## Accomplishments

- `.city-panel` takes `--radius-card` and a 4px neutral top band; three one-declaration role rules recolour the band from `data-role`, so a live state change needs no script edit. Checked for Weather-based (info), Data late (caution) and Normal rating in use (neutral).
- `.city-form select` is 8px-cornered with a 192px minimum width; `.button-primary` is system blue with white text and strong blue on hover and press, with no transition.
- `.empty-state` becomes a white, 1px-bordered, 12px-cornered box with 24px padding; History empty, Forecast empty and Forecast no-outlook share the rule.
- `.table-wrap` becomes a white, bordered, 12px-cornered container capped at 960px; `.data-table` gets a caption padding, a hairline under the header row, and no line under the last row.
- 3 static tests in `PanelRuleTests`, 7 in `FormTableRuleTests`; 3 browser tests in `HistoryShellTests`, 4 in `ForecastShellTests`, 1 in `ForecastNoClipTests`, 3 in `ShellControlTests`.

## Task Commits

1. **Task 1: Tracer, History panel with role band and rounded corners** - `57f05f1` (feat)
2. **Task 2 RED: failing select, button, empty-state and Forecast table checks** - `1557b1b` (test)
3. **Task 2 GREEN: button, select, empty states, rounded Forecast table** - `d8344eb` (feat)

## TDD Gate Compliance

- RED (`1557b1b`): `RED_EVIDENCE_OK` from `gsd check tdd-red-evidence` (unittest format, target `FormTableRuleTests.test_the_primary_button_is_system_blue_with_white_text`, 7 of 7 static tests failing). Semantic assessment: the target executed and failed on the planned assertion (`'var(--color-accent)' != 'var(--color-system-blue)'`); the other failures are the planned values too (container `max-width` 100% vs 960px, empty-state box missing, `overflow` undeclared). The browser classes also failed on planned assertions (container 1302 px wide vs at most 960, empty state `['0px','0px','0px',transparent]` vs a white 12px box, button `rgb(17, 24, 39)` vs `rgb(0, 102, 204)`, overflow `visible` vs `hidden`). A first RED draft of the no-clip test indexed the widest row by position and failed on a test-data fault (`2:00 PM CST` vs `12:00 PM CST`, because rows are listed by time); I fixed that before the RED commit so every committed failure is on the planned behaviour.
- GREEN (`d8344eb`): 218 targeted static tests, 28 targeted browser tests, and the full non-browser run (815 tests) pass.
- Task 1 is `type="tracer"`. Tracer gate in auto mode: both verify commands re-run and passed, so expansion proceeded.

## Files Created/Modified

- `frontend/homepage/static/css/style.css` - panel corners and band, select, primary button, empty state box, table container and lines
- `frontend/homepage/test_polish.py` - PanelRuleTests, FormTableRuleTests
- `frontend/homepage/test_polish_browser.py` - HistoryShellTests, ForecastShellTests, ForecastNoClipTests, ShellControlTests
- `.planning/workstreams/software-dashboard/phases/04-ui-polish/04-screenshots/` - history, history-banner, history-empty, forecast, forecast-banner, forecast-empty at 1920x1080 and 1366x768; focus-select and focus-button at 1366x768; the LayoutBackstopTests shots

## Decisions Made

See `key-decisions` in the frontmatter.

## Deviations from Plan

None - plan executed exactly as written. The overflow-x auto fallback the plan allowed for was not triggered.

Housekeeping, not a deviation: the browser run rewrites `overview-banner-1920x1080.png` (the banner time differs), and it was committed with Task 2.

## Issues Encountered

None. `homepage/tests.py`, `homepage/test_overview.py`, all templates, `live.js`, `test_live_browser.py` and `test_wording.py` are unchanged from `c51ac6c`.

## Known Stubs

None.

## Threat Flags

None. No new endpoint, auth path or file access beyond the planned screenshot writes. T-04-05 is mitigated by ForecastNoClipTests (measured above) and T-04-06 by PanelRuleTests and HistoryShellTests.

## Next Phase Readiness

Plan 04-04 can regenerate the Phase 3 evidence and run the full gate. All History and Forecast page tests pass unedited, and the shell screenshots it needs are in 04-screenshots.

## Self-Check: PASSED

- Files exist: style.css, test_polish.py, test_polish_browser.py, focus-select-1366x768.png, forecast-banner-1920x1080.png and the eight other plan screenshots (each non-empty)
- Commits exist: 57f05f1, 1557b1b, d8344eb
- Acceptance greps pass (1 `max-width: 960px`, 1 `min-width: 192px`, reduced-motion guard last); `git diff c51ac6c` over the protected tests, templates and live.js is empty
- Full runs: 815 non-browser tests OK; 141 browser tests (`homepage dlrcore --tag browser`) OK with no skips
