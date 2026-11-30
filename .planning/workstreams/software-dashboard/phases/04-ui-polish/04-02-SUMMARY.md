---
phase: 04-ui-polish
plan: 02
subsystem: ui
tags: [css, django, macos-hig, cards, summary, banner, playwright]

requires:
  - phase: 04-ui-polish
    provides: "plan 04-01 tokens (--radius-card, --radius-control), 57px toolbar, test_polish.py helpers and test_polish_browser.py"
provides:
  - "12px rounded city cards with 24px padding-block, all four inside 752px at 1366x768"
  - "20px semibold tabular count line (24px tall) and tabular named line"
  - "balanced headline with -0.01em tracking and balanced estimate label"
  - "8px state-badge and banner corners, 48px banner that fills its slot, semibold banner time"
  - "large-monitor tier (min 1600x900) with 32px page top padding and card padding-block"
  - "CardRuleTests, SummaryBannerRuleTests, OverviewFitTests, SummaryBannerTests"
affects: [04-03, 04-04]

actuals:
  tokens: 9000
  tasks: 2
  commits: 3
plan_head_before: 13a35ce43f937520002aa85f84a0c40d173b4218
plan_head_after: 234e2532f91e9082ef108691c0f8f8d2072a2514

tech-stack:
  added: []
  patterns:
    - "Fit tests log the measured card bottom through logging and assert it against a named budget constant"
    - "Static tests read the large-monitor @media block by exact header and compare its rules as a list"

key-files:
  created: []
  modified:
    - frontend/homepage/static/css/style.css
    - frontend/homepage/test_polish.py
    - frontend/homepage/test_polish_browser.py
    - .planning/workstreams/software-dashboard/phases/04-ui-polish/04-screenshots/

key-decisions:
  - "A3: the 12px card corner is kept; the 4px band tapers cleanly into the 1px sides in the 1366 and 1920 screenshots"
  - "No height fallback was needed: the 24px card padding-block and the 16px summary margin both stay"
  - "The banner time rule is `.banner [data-slot=\"banner-time\"]` with font-weight only, so error tokens stay in .banner rules"

patterns-established:
  - "New stylesheet rules go above the reduced-motion guard; the large-monitor tier sits directly above it"

requirements-completed: [OVR-01, OVR-02, UI-01, UI-02, UI-04, UI-05, UI-06, UI-11, UI-13, UI-14, DATA-06]

coverage:
  - id: D1
    description: "Four rounded 24px-padded cards in one row, every bottom at or under 752px at 1366x768 in the all-states, worst-case and never-had-data fixtures"
    requirement: "UI-01"
    verification:
      - kind: automated_ui
        ref: "homepage.test_polish_browser.OverviewFitTests"
        status: pass
      - kind: automated_ui
        ref: "homepage.test_overview_browser.OverviewLayoutTests.test_four_cards_fit_1366_by_768"
        status: pass
    human_judgment: false
  - id: D2
    description: "Summary count line is 20px semibold, one 24px line, tabular numerals, no status colour"
    requirement: "OVR-02"
    verification:
      - kind: automated_ui
        ref: "homepage.test_polish_browser.SummaryBannerTests.test_the_count_line_is_20px_semibold_and_one_24px_line"
        status: pass
      - kind: unit
        ref: "homepage.test_polish.SummaryBannerRuleTests"
        status: pass
    human_judgment: false
  - id: D3
    description: "Database banner is exactly 48px and one line at 1366 and 1024, time semibold, moves no card"
    requirement: "UI-14"
    verification:
      - kind: automated_ui
        ref: "homepage.test_polish_browser.SummaryBannerTests.test_the_database_banner_is_48px_one_line_and_moves_no_card"
        status: pass
      - kind: automated_ui
        ref: "homepage.test_overview_browser.OverviewLayoutTests.test_e1_a_database_banner_moves_no_card"
        status: pass
    human_judgment: false
  - id: D4
    description: "Badge corners 8px, padding tier 32px at 1920x1080 and 24px at 1366x768"
    requirement: "UI-01"
    verification:
      - kind: automated_ui
        ref: "homepage.test_polish_browser.SummaryBannerTests.test_the_badge_has_8px_corners"
        status: pass
      - kind: automated_ui
        ref: "homepage.test_polish_browser.SummaryBannerTests.test_the_padding_steps_up_on_a_large_monitor"
        status: pass
    human_judgment: false
  - id: D5
    description: "Overall look of the cards, count line and banner against the macOS direction, including the A3 band taper at the 12px corner"
    verification: []
    human_judgment: true
    rationale: "Visual taste is not asserted by any test; the executor judged the 1366 and 1920 screenshots, and the phase-level review reads them again"

duration: 14min
completed: 2026-11-30
status: complete
---

# Phase 4 Plan 02: Overview card, summary and banner polish Summary

**Rounded 12px cards with 24px padding inside the 752px budget, a 20px tabular count line, balanced headline wrapping, 8px badge and banner corners with a semibold banner time, and a 1600x900 padding tier, all pinned by static and browser tests.**

## Performance

- **Duration:** 14 min
- **Tasks:** 2 (one tracer, one TDD)
- **Files modified:** 3 source files plus the overview screenshots

## Measured values (Chromium, headless, 1366x768)

| Fixture | Largest card bottom | Budget |
|---------|---------------------|--------|
| All states (`rows_all_states()`) | 689.59 px | 752 |
| Worst case (Midland G6 reason) | 713.59 px | 752 |
| Never had data (four Data unavailable cards) | 737.59 px | 752 |

- Height fallback taken: none. Card padding-block stays 24px and the summary margin 16px.
- A3 decision: 12px kept. In `overview-1366x768.png` and `overview-banner-1920x1080.png` the 4px role band curves into the 1px side borders without a visible defect.
- Banner: 48px tall, one 24px text line, at 1366 and 1024 wide; no card or summary box moves when it appears.
- Padding tier: `a.city-link` and `main` both compute to 32px top padding at 1920x1080 and 24px at 1366x768.

## Accomplishments

- Cards take `--radius-card` and 24px `padding-block`; the summary block gets a 16px bottom margin.
- `.summary-count` is 20px, line-height 1.2, tabular numerals, so the line is 24px and the block keeps its height.
- `.headline` gains -0.01em tracking and `text-wrap: balance`; the estimate label gains `text-wrap: balance`.
- `.state-badge` and `.banner` use `--radius-control`; `.banner` has `min-height: 48px`; the banner time is semibold.
- New `@media (min-width: 1600px) and (min-height: 900px)` block with exactly two rules, placed above the reduced-motion guard.
- 4 browser tests in `OverviewFitTests`, 4 in `SummaryBannerTests`, 2 static in `CardRuleTests`, 12 static in `SummaryBannerRuleTests`.

## Task Commits

1. **Task 1: Tracer, rounded roomier cards inside 752px** - `d0f4f1e` (feat)
2. **Task 2 RED: failing summary, banner, badge and tier checks** - `af09d16` (test)
3. **Task 2 GREEN: summary count line, balanced type, badge and banner corners, large-monitor tier** - `234e253` (feat)

## TDD Gate Compliance

- RED (`af09d16`): 10 static failures and 1 error plus 5 browser failures on the intended behaviour (`'16px' != '20px'`, `'4px' != '8px'`, banner `42 != 48`, padding `24px != 32px`, missing tier block). The tests executed and failed on the planned assertions, not on import or fixture faults.
- GREEN (`234e253`): 143 targeted static tests and 57 browser tests pass with no skips; the full `manage.py test` run is 935 tests, OK.
- Task 1 is `type="tracer"`. Tracer gate in auto mode: both verify commands re-run and passed, so expansion proceeded.

## Files Created/Modified

- `frontend/homepage/static/css/style.css` - card radius and padding, summary margin and count line, headline and label wrapping, badge and banner corners, banner time weight, large-monitor tier
- `frontend/homepage/test_polish.py` - CardRuleTests, SummaryBannerRuleTests
- `frontend/homepage/test_polish_browser.py` - OverviewFitTests, SummaryBannerTests
- `.planning/workstreams/software-dashboard/phases/04-ui-polish/04-screenshots/` - regenerated overview shots plus `overview-banner-1920x1080.png` and `overview-greyscale-1366.png`

## Decisions Made

See `key-decisions` in the frontmatter.

## Deviations from Plan

None - plan executed exactly as written.

Housekeeping, not a deviation: 04-01 screenshots (focus and nav shots) were regenerated by the browser run and committed with Task 2, since the layout tests rewrite them.

## Issues Encountered

None. `homepage/tests.py`, `homepage/test_overview.py`, all templates and `live.js` are unchanged from `c51ac6c`; `test_overview_browser.py` still differs from `c51ac6c` by only plan 04-01's 2-line re-pin.

## Known Stubs

None.

## Threat Flags

None. No new endpoint, auth path or file access beyond the planned screenshot writes. T-04-03 and T-04-04 are mitigated by OverviewFitTests and SummaryBannerTests.

## Next Phase Readiness

Plan 04-03 can polish History and Forecast on the same tokens. The 3 measured card bottoms leave 14 px of slack at 1366x768 in the tallest fixture.

## Self-Check: PASSED

- Files exist: style.css, test_polish.py, test_polish_browser.py, overview-1366x768.png, overview-worst-1366x768.png, overview-e9-unavailable-1366x768.png, overview-greyscale-1366.png, overview-banner-1920x1080.png, overview-1920x1080.png, overview-e1-1366.png
- Commits exist: d0f4f1e, af09d16, 234e253
- Acceptance greps pass (2 `text-wrap: balance`, 1 tier block, reduced-motion guard last); full suite 935 tests OK
