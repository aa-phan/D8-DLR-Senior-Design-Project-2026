---
phase: 04-ui-polish
plan: 01
subsystem: ui
tags: [css, django, macos-hig, toolbar, segmented-nav, focus-ring, contrast, playwright]

requires:
  - phase: 02-overview
    provides: overview cards, nav markup and the stylesheet tests this plan keeps green
provides:
  - four :root tokens (--color-system-blue, --color-system-blue-strong, --radius-control, --radius-card)
  - system-blue 3px focus ring on links, selects and buttons
  - system font stack led by -apple-system
  - one-row 57px toolbar header on every page, title aligned to the page content edge
  - segmented Overview / History / Forecast navigation with a white current segment and blue underline
  - UI-SPEC contrast pairs in test_contrast.py
  - test_polish.py and test_polish_browser.py, extended by plans 04-02 and 04-03
affects: [04-02, 04-03, 04-04]

actuals:
  tokens: 5500
  tasks: 2
  commits: 3
plan_head_before: bd02ccf4a6018aa1c3f496e5ebb3880835efbbd8
plan_head_after: 3b862d6395aa279efa9f89855da70eaf9d0fa17f

tech-stack:
  added: []
  patterns:
    - "Static stylesheet contract tests that split base rules from @media rules by brace matching"
    - "Browser tests import OverviewLiveTestCase and shot only, never a class with tests of its own"

key-files:
  created:
    - frontend/homepage/test_polish.py
    - frontend/homepage/test_polish_browser.py
    - .planning/workstreams/software-dashboard/phases/04-ui-polish/04-screenshots/ (nav-320x568, focus-nav-1366x768, focus-card-1366x768, overview shots)
  modified:
    - frontend/homepage/static/css/style.css
    - frontend/dlrcore/tests/test_contrast.py
    - frontend/homepage/test_overview_browser.py

key-decisions:
  - "The selected segment keeps its 1px --color-border edge: it measures 3.10 to 1 on --neutral-bg, so the UI-SPEC fallback was not needed"
  - "--color-accent stays #111827 for link and nav text; the system blue is confined to the focus ring and the current-nav underline by PolishGuardTests"
  - "Only the focus-ring colour assertion was re-pinned (rgb(17, 24, 39) to rgb(0, 102, 204)); width, style and offset are still asserted exactly"

patterns-established:
  - "New stylesheet rules go above the reduced-motion guard, which stays the last block"

requirements-completed: [UI-01, UI-04, UI-05, UI-11, UI-16, OVR-03]

coverage:
  - id: D1
    description: "System-blue token and 3px focus ring at a 2px offset on nav links and cards"
    requirement: "UI-16"
    verification:
      - kind: automated_ui
        ref: "homepage.test_overview_browser.CardNavigationTests.test_tab_order_and_enter"
        status: pass
      - kind: automated_ui
        ref: "homepage.test_polish_browser.ToolbarTests.test_focus_on_the_nav_links_shows_the_system_blue_ring"
        status: pass
    human_judgment: false
  - id: D2
    description: "Contrast pairs for the system blue, the nav track and the segment edge"
    requirement: "UI-05"
    verification:
      - kind: unit
        ref: "dlrcore.tests.test_contrast"
        status: pass
    human_judgment: false
  - id: D3
    description: "One-row 57px toolbar header on /, /history/ and /forecast/ at 1366x768 and 1920x1080, title aligned with the first card"
    requirement: "UI-01"
    verification:
      - kind: automated_ui
        ref: "homepage.test_polish_browser.ToolbarTests.test_the_header_is_one_row_and_57px_tall_on_every_page"
        status: pass
      - kind: automated_ui
        ref: "homepage.test_polish_browser.ToolbarTests.test_the_title_lines_up_with_the_first_card"
        status: pass
    human_judgment: false
  - id: D4
    description: "Segmented navigation: 32px segments on a neutral track, white current segment with blue underline and aria-current, wraps cleanly at 320px"
    requirement: "UI-16"
    verification:
      - kind: automated_ui
        ref: "homepage.test_polish_browser.ToolbarTests.test_the_current_page_is_the_white_underlined_segment"
        status: pass
      - kind: automated_ui
        ref: "homepage.test_polish_browser.ToolbarTests.test_nav_wraps_under_the_title_at_320"
        status: pass
    human_judgment: false
  - id: D5
    description: "Overall look of the toolbar and segmented control against the macOS direction"
    verification: []
    human_judgment: true
    rationale: "Visual taste is not asserted by any test; the screenshots in 04-screenshots/ are the evidence for the phase-level review"

duration: 11min
completed: 2026-11-30
status: complete
---

# Phase 4 Plan 01: Toolbar header and segmented navigation Summary

**macOS-style shell on every page: system-blue focus ring, SF-first font stack, a one-row 57px toolbar header and a segmented Overview / History / Forecast control, pinned by static and browser tests.**

## Performance

- **Duration:** 11 min
- **Started:** 2026-11-30T21:05Z
- **Completed:** 2026-11-30T21:16Z
- **Tasks:** 2 (one tracer, one TDD)
- **Files modified:** 5 source files plus 11 screenshots

## Accomplishments

- Four additive :root tokens; no pinned token changed value and `--color-accent` was not repointed.
- Focus ring colour moved to `--color-system-blue`; `CardNavigationTests` re-pinned in two lines (docstring and the colour string) at the same strictness.
- `test_contrast.py` gained 4 text pairs and 5 non-text pairs (additions only, 12 lines added, 0 deleted).
- Header is a single flex row, 57px tall, with the title's left edge on the card edge; the nav is a 40px neutral track of 32px segments.
- 22 new tests: 16 static in `test_polish.py`, 6 browser in `test_polish_browser.py`.

## Measured values (Chromium, headless)

| Check | 1366x768 | 1920x1080 |
|-------|----------|-----------|
| Header height on /, /history/, /forecast/ | 57px on all three | 57px on all three |
| h1 left edge on / | 32px | 240px |
| First card left edge on / | 32px | 240px |

Contrast ratios (WCAG 2.1): system blue on white 5.57, on neutral tint 4.69; white on `--color-system-blue-strong` 6.95; `--color-text` on `--neutral-bg` 12.44; `--color-accent` on `--neutral-bg` 14.96; **`--color-border` on `--neutral-bg` 3.10**, so the selected segment keeps its 1px edge (no UI-SPEC fallback taken).

## Task Commits

1. **Task 1: Tracer, system blue from the token to the focused card ring** - `e452c18` (feat)
2. **Task 2 RED: failing toolbar and segmented-nav checks** - `03ead08` (test)
3. **Task 2 GREEN: toolbar header and segmented navigation** - `3b862d6` (feat)

No REFACTOR commit; nothing to clean up.

## TDD Gate Compliance

- RED (`03ead08`): the target test `homepage.test_polish.ToolbarRuleTests.test_the_header_is_one_flex_row` and 7 other static tests failed on the planned assertions (missing `display: flex`, 24px links, no segment fill), and 13 browser subtests failed with `98.59 != 57` header height, `24 != 32` link height, `272 != 240` title edge at 1920. `gsd_run check tdd-red-evidence` returned `RED_EVIDENCE_OK` (`target_test_failed`). Semantic assessment: the tests executed and failed on the intended behaviour, not on import, fixture or syntax faults.
- GREEN (`3b862d6`): 45 targeted static tests and 31 browser tests pass; full `manage.py test` run is 913 tests, OK.
- Task 1 is `type="tracer"`, not TDD. Tracer gate: verify re-run in auto mode passed, "Tracer verified end-to-end, expanding".

## Files Created/Modified

- `frontend/homepage/static/css/style.css` - tokens, focus ring, font stack, toolbar header, segmented nav, 767px nav padding block
- `frontend/dlrcore/tests/test_contrast.py` - UI-SPEC contrast pairs (additions only)
- `frontend/homepage/test_overview_browser.py` - the one re-pin, ring colour `rgb(0, 102, 204)`
- `frontend/homepage/test_polish.py` - PolishTokenTests, PolishGuardTests, ToolbarRuleTests
- `frontend/homepage/test_polish_browser.py` - ToolbarTests
- `.planning/workstreams/software-dashboard/phases/04-ui-polish/04-screenshots/` - nav-320x568, focus-nav-1366x768, focus-card-1366x768 and the overview shots the layout tests save

## Decisions Made

See `key-decisions` in the frontmatter. The 320px screenshot shows the nav track wrapping "Forecast" to a second line inside the track; all links stay inside 0 to 320px and the nav sits below the title, as the plan's test requires.

## Deviations from Plan

None - plan executed exactly as written.

One housekeeping note, not a deviation: the overview layout tests also wrote their usual overview PNGs into `04-screenshots/` when `DLR_SCREENSHOT_DIR` was set, and these were committed with Task 2 as the plan's artifact table anticipates.

## Issues Encountered

None. `homepage/tests.py`, `homepage/test_overview.py`, `live.js` and all templates are unchanged from `c51ac6c`.

## Known Stubs

None.

## Threat Flags

None. No new endpoint, auth path or file access beyond the planned screenshot writes.

## Next Phase Readiness

Plan 04-02 can build on the 40px-shorter header (card padding, summary count line). `test_polish.py` and `test_polish_browser.py` are ready to extend; `StylesheetTestCase` there separates base rules from `@media` rules, which later plans can reuse.

## Self-Check: PASSED

- Files exist: style.css, test_contrast.py, test_overview_browser.py, test_polish.py, test_polish_browser.py, nav-320x568.png, focus-nav-1366x768.png, focus-card-1366x768.png
- Commits exist: e452c18, 03ead08, 3b862d6
- Acceptance greps and plan verification commands pass; full suite 913 tests OK
