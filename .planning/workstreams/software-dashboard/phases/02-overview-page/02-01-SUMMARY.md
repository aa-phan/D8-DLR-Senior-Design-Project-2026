---
phase: 02-overview-page
plan: 01
subsystem: testing
tags: [django, playwright, test-retarget, d-05, pitfall-7]

requires:
  - phase: 01-foundation-and-fail-safe
    provides: the History page rendering the shared _city_panel.html, the browser test base, the Phase 1 one-card tests
provides:
  - ONE_CARD_URL ("/history/") and one_card_path(city) in dlrcore/tests/browser.py, the single place a test names the one-card page
  - every one-card test (live browser, server render, page-time bound, extreme values) reached through them, with no root-path one-card URL left
  - OneCardTracerTests and test_history_renders_the_shared_panel, free of any Home comparison
  - UnavailablePayloadTests key check tied to build_unavailable_payload(), so additive schema 1 keys (D-08, D-14) need no edit there
affects: [02-03, 02-04, 02-06, dashboard-detail workstream]

actuals:
  tokens: 7200
  tasks: 2
  commits: 2

plan_head_before: 37f0463d7d034449b2fd41f25d0d162b77dd4020
plan_head_after: ae84dfa9b2120666defacca76aa021fd93d85d29

tech-stack:
  added: []
  patterns:
    - "One constant plus one path builder name the page that shows a single city's panel in tests; a later replacement of History is a one-line change"

key-files:
  created: []
  modified:
    - frontend/dlrcore/tests/browser.py
    - frontend/dlrcore/tests/test_live_browser.py
    - frontend/homepage/tests.py
    - frontend/dlrcore/tests/test_page_time_bound.py
    - frontend/dlrcore/tests/test_extreme_values.py

key-decisions:
  - "Test class names HomePageExtremeTests and HomeMatrixExtremeTests in test_extreme_values.py were left as they are; only the URL changed. Plan 02-06 adds the overview cases to that file and can rename them then"
  - "FailureMatrixTests.URLS keeps the bare '/' entry and the two History entries and gains one_card_path('Austin'), so the overview must also answer 200 at '/'"

patterns-established:
  - "Tests reach one city's panel only through one_card_path(city) or ONE_CARD_URL, never through the root path"

requirements-completed: []
# OVR-01 is listed in the plan only as the enabler of D-05; the four cards in the viewport are
# built in 02-04 and proved in 02-07, so OVR-01 stays unchecked in REQUIREMENTS.md.

coverage:
  - id: D1
    description: "Every test that opens one city's card reaches it through ONE_CARD_URL or one_card_path, so D-05 can turn the old root query URL into a redirect without breaking them"
    requirement: "OVR-01"
    verification:
      - kind: automated_ui
        ref: "frontend/dlrcore/tests/test_live_browser.py"
        status: pass
      - kind: integration
        ref: "frontend/homepage/tests.py"
        status: pass
      - kind: integration
        ref: "frontend/dlrcore/tests/test_page_time_bound.py"
        status: pass
      - kind: integration
        ref: "frontend/dlrcore/tests/test_extreme_values.py"
        status: pass
    human_judgment: false
  - id: D2
    description: "The Home-identity tests (HomePageTest, test_home_marks_ratings_as_the_current_page, test_history_titles_nav_and_note, the bare '/' entry of FailureMatrixTests.URLS, the '/' set in test_wording.py) are untouched for plan 02-04"
    requirement: "OVR-01"
    verification:
      - kind: unit
        ref: "frontend/homepage/tests.py#HomePageTest"
        status: pass
    human_judgment: false

duration: 15min
completed: 2026-11-29
status: complete
---

# Phase 2 Plan 01: Retarget the one-card tests Summary

**Every test that loads one city's panel now goes through `ONE_CARD_URL` ("/history/") and `one_card_path(city)`, so plan 02-04 can make `/` the overview and the old query URL a redirect without breaking about 87 tests or letting a Playwright goto pass on the wrong page.**

## Performance

- **Duration:** about 15 min
- **Started:** start time not captured at launch (estimated)
- **Completed:** 2026-11-29T00:27Z
- **Tasks:** 2
- **Files modified:** 5

## Accomplishments

- Tracer: `browser.py` gained `ONE_CARD_URL` and `one_card_path()`. `LiveTestCase.load` and the five direct Austin gotos in `test_live_browser.py` use it; the Forecast goto is untouched. The browser suite ran 44 tests, OK, none skipped, before any other file changed.
- `homepage/tests.py`: all one-card URLs go through `one_card_path`; `HomeTracerTests` is now `OneCardTracerTests` and asserts the `history.html` template and the title "Rating history - Line ratings"; the empty-state test uses `ONE_CARD_URL`; the history panel test lost its Home comparison; the unavailable-payload key check compares with `build_unavailable_payload()`.
- `test_page_time_bound.py` (three methods renamed `test_ui_18_one_card_page_...`) and `test_extreme_values.py` (two `client.get(ONE_CARD_URL, {"category": ...})` calls) retargeted.
- Full suite: 427 tests, OK, browser tests run and not skipped. Quick suite (`dlrcore homepage --exclude-tag browser`): 383 tests, OK.

## Task Commits

1. **Task 1 (tracer): live browser tests through ONE_CARD_URL** - `f87ab48` (test)
2. **Task 2: server-side one-card tests retargeted** - `ae84dfa` (test)

Tracer gate: the tracer's `<verify>` is automated only and the human verify mode is end-of-phase, so it was re-run end to end (44 browser tests, OK) and expansion continued.

## Files Created/Modified

- `frontend/dlrcore/tests/browser.py` - `ONE_CARD_URL`, `one_card_path`
- `frontend/dlrcore/tests/test_live_browser.py` - `load` and five Austin gotos via `one_card_path`
- `frontend/homepage/tests.py` - retargeted URLs, `OneCardTracerTests`, `test_history_renders_the_shared_panel`, payload key check
- `frontend/dlrcore/tests/test_page_time_bound.py` - `one_card_path` URLs, renamed methods
- `frontend/dlrcore/tests/test_extreme_values.py` - `ONE_CARD_URL` in two client calls

## Decisions Made

See key-decisions above. No architectural decision was needed.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] One extra root-path URL in EmptyStateTests**
- **Found during:** Task 2 acceptance grep
- **Issue:** `test_placeholder_is_disabled_and_selected_when_nothing_is_chosen` rendered `"/?category=Atlantis"`, which the plan's list did not name but its grep (`"/?category=`) catches. It would have started failing under D-05.
- **Fix:** it uses `one_card_path("Atlantis")`.
- **Files modified:** `frontend/homepage/tests.py`
- **Commit:** ae84dfa

The plan's Task 1 step 3 (search for Home-only assertions in `test_live_browser.py`) found none: the file has no title or nav-link assertions.

## Issues Encountered

- A first `sed` edit and a Python heredoc edit were refused by the session (sed parse error, then a permission denial); the edits were made with the Edit tool instead. No file was left half-edited.
- `.planning/workstreams/software-dashboard/state.json` and `config.json` were dirty before the run and were not staged.

## Known Stubs

None.

## Threat Flags

None. T-02-01 is mitigated as planned: the retarget lands before D-05 and goes straight to `ONE_CARD_URL`, so no redirect is in any test path; `PageTestCase` keeps its status 200 assertion.

## Next Phase Readiness

- Plan 02-03 may add schema 1 keys without touching `UnavailablePayloadTests`.
- Plan 02-04 still has to change the Home-identity tests listed in D2 above and the `/` set in `test_wording.py`.
- When `dashboard-detail` replaces `/history/`, `ONE_CARD_URL` is the one line to change; tell that workstream these tests exist.

## Self-Check: PASSED

- FOUND: frontend/dlrcore/tests/browser.py (ONE_CARD_URL, one_card_path)
- FOUND: commits f87ab48 and ae84dfa
