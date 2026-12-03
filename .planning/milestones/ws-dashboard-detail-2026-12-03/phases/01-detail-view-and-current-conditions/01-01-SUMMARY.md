---
phase: 01-detail-view-and-current-conditions
plan: 01
subsystem: ui
tags: [django, server-rendered, citydetail, formatting, wording-guard, secret-leak-guard]

requires:
  - phase: software-dashboard/01 (dlrcore foundation)
    provides: shared base.html shell, _city_panel.html card, payload/banner builders, key_for_slug, formatting helpers, the three foundation guard checkers
provides:
  - citydetail Django app (url name `city` kept; `city_data` endpoint stub)
  - Server-rendered detail page, shared card on top plus DET-01, DET-02, DET-05, DET-06 sections
  - Detail-only formatting primitives (degF, mph, W/m2, UTC datetime) with ROUND_HALF_UP and no strftime
  - Test scaffold: 32-column fixtures, state/forecast variants, view tests, and the three foundation guards re-run against this app
affects: [01-02 (live refresh endpoint and browser script), 01-03 (wiring into INSTALLED_APPS and frontend/urls.py, get_city_newest checkpoint)]

actuals:
  tokens: 17721   # chars/4 over the 20 files changed (frontend/ only)
  tasks: 4
  commits: 5      # MEASURED: git rev-list --count 6cce91d..HEAD (task commits only; summary commit follows)
plan_head_before: 6cce91d0b9df51ae898a32786a8bc9e8cbbc0cdc
plan_head_after: 8db0b9cde5fc892c47e1987c725acd758c1b8ed1

tech-stack:
  added: []
  patterns:
    - "Every display string composed server-side in views.py into a `sections` dict; templates only print finished strings"
    - "Missing value = U+2014 dash + hidden 'No data' (never a zero); detail hooks use data-detail-section / data-detail-slot, never data-city"
    - "Wording guard scoped BY SELECTOR (strip <details> and the rating-basis body) instead of loosening FORBIDDEN_WORDS"
    - "Test-only URLconf (citydetail/tests/urls.py) plus override_settings(INSTALLED_APPS) so the app is testable before plan 03 wires it"

key-files:
  created:
    - frontend/citydetail/__init__.py
    - frontend/citydetail/apps.py
    - frontend/citydetail/urls.py
    - frontend/citydetail/views.py
    - frontend/citydetail/formatting.py
    - frontend/citydetail/templates/citydetail/detail.html
    - frontend/citydetail/templates/citydetail/_note_slot.html
    - frontend/citydetail/templates/citydetail/_drivers.html
    - frontend/citydetail/templates/citydetail/_forecast.html
    - frontend/citydetail/templates/citydetail/_about.html
    - frontend/citydetail/templates/citydetail/_technical.html
    - frontend/citydetail/static/citydetail/detail.css
    - frontend/citydetail/tests/__init__.py
    - frontend/citydetail/tests/urls.py
    - frontend/citydetail/tests/fixtures.py
    - frontend/citydetail/tests/test_formatting.py
    - frontend/citydetail/tests/test_view.py
    - frontend/citydetail/tests/test_wording.py
    - frontend/citydetail/tests/test_no_cross_city.py
    - frontend/citydetail/tests/test_no_secret_in_output.py
  modified: []

key-decisions:
  - "URL name stays plain `city` (no namespace, <str:slug>) so homepage reverse('city', ...) keeps resolving with no homepage edit (D-11, D-12)"
  - "detail.css linked at the top of {% block content %} because base.html has no head block (RESEARCH Pitfall 8)"
  - "Wording guard scoped by selector: <details> block and rating_basis body are removed before scanning; no allow=, word list unchanged"
  - "Detail top reuses _city_panel.html, so it shows no Provisional badge / 'Current until' / estimate label (documented assumption)"

patterns-established:
  - "Foundation guards are re-run per app by importing the foundation checkers (visible_text, violations, find_combinations, leaks_in) rather than copying them"
  - "detail_responses(client) in test_wording is the shared 'every state' page set for the wording and secret-leak guards"

requirements-completed: [DET-01, DET-02, DET-05, DET-06]

coverage:
  - id: D1
    description: "citydetail app scaffold; /city/<slug>/ and /city/<slug>/data/ resolve; unknown slug returns 200 with the no-card empty state; url name stays `city`"
    verification:
      - kind: unit
        ref: "citydetail/tests/test_view.py#DetailTracerTests"
        status: pass
    human_judgment: false
  - id: D2
    description: "Detail formatting primitives match UI-SPEC vectors (30 C -> 86 F, 5 m/s -> 11 mph, 612 W/m2, UTC datetime), ROUND_HALF_UP, None for missing input, no strftime"
    requirement: "DET-01"
    verification:
      - kind: unit
        ref: "citydetail/tests/test_formatting.py"
        status: pass
    human_judgment: false
  - id: D3
    description: "DET-01 weather drivers with fixed explanations, missing-reading handling and reason-first order in the Normal-rating-in-use state"
    requirement: "DET-01"
    verification:
      - kind: unit
        ref: "citydetail/tests/test_view.py#DetailSectionsTests"
        status: pass
    human_judgment: false
  - id: D4
    description: "DET-02 next-hour forecast line by forecast_status (ok, ok-late, cold_start, failed, NULL, partial) with no number for the non-ok statuses"
    requirement: "DET-02"
    verification:
      - kind: unit
        ref: "citydetail/tests/test_view.py#DetailSectionsTests"
        status: pass
    human_judgment: false
  - id: D5
    description: "DET-05 About this rating equals rating_basis character for character, escaped, pre-wrap; missing shows the dash"
    requirement: "DET-05"
    verification:
      - kind: unit
        ref: "citydetail/tests/test_view.py#DetailSectionsTests"
        status: pass
    human_judgment: false
  - id: D6
    description: "DET-06 Technical details is a collapsed native <details> listing all 19 fields in 5 groups; missing field shows the dash"
    requirement: "DET-06"
    verification:
      - kind: unit
        ref: "citydetail/tests/test_view.py#DetailSectionsTests"
        status: pass
    human_judgment: false
  - id: D7
    description: "Foundation guards (wording scoped by selector, cross-city scan, secret leak) pass against the detail app's own pages, endpoint and static files"
    verification:
      - kind: unit
        ref: "citydetail/tests/test_wording.py, test_no_cross_city.py, test_no_secret_in_output.py"
        status: pass
    human_judgment: false
  - id: D8
    description: "Long rating_basis wraps inside the 640px column at 200% zoom with no horizontal scroll; Technical-details label/value stack and vertical-only scroll at 390x844 (UI-SPEC E3/E4)"
    verification: []
    human_judgment: true
    rationale: "Visual/responsive layout; the plan marks both as verification: backstop, no automated browser test in this plan"

duration: ~25min active (resumed across two sessions; tasks 1-3 committed 2026-11-30, task 4 and close-out 2026-12-01)
completed: 2026-12-01
status: complete
---

# Phase 1 Plan 01: Detail Page App, Sections and Foundation Guards Summary

**New `citydetail` Django app that server-renders the shared city card plus four sections (weather drivers in degF/mph/W/m2, next-hour forecast by status, character-exact rating basis, collapsed 19-field Technical details), with the three foundation guards re-run against its own pages.**

## Performance

- **Duration:** ~25 min active, resumed across two sessions (approximate; the first session's start time was not recorded)
- **Task commits:** 2026-11-30 15:12 to 15:23 (Tasks 1-3), 2026-12-01 21:01 (Task 4)
- **Completed:** 2026-12-01
- **Tasks:** 4 of 4
- **Files created:** 20 (all under `frontend/citydetail/`); no file outside the new app was touched

## Accomplishments

- Tracer: `url -> view -> template -> 200` for a known slug, and 200 with the "Choose a city" empty state (no card, no `data-city`) for an unknown or odd slug. URL name stays `city`, so the homepage `reverse('city', ...)` needs no edit.
- Formatting primitives (`fahrenheit_display`, `mph_display`, `watts_display`, `utc_datetime_display`) with `ROUND_HALF_UP`, hand-built time strings (zero `strftime`), and `None` for missing input; shared helpers are imported from `dlrcore.formatting`, not re-implemented.
- All four sections rendered server-side from one `get_city_newest` read, with every state, forecast status and missing-value case handled. The detail sections carry only `data-detail-*` hooks; exactly one `[data-city]` (the shared card) exists on a known page.
- Foundation guards re-run against this app: the wording guard runs the unchanged `FORBIDDEN_WORDS` list over 26 rendered pages with the `<details>` block and `rating_basis` body removed by selector; the cross-city AST scan covers `citydetail/*.py`; the secret-leak check covers every page state, the data endpoint, a 405 and the app's static files.
- Test suite for the app: 61 tests, all passing (`python manage.py test citydetail --exclude-tag browser`).

## Task Commits

1. **Task 1: App scaffold + end-to-end slug route (tracer)** - `be03a61` (feat)
2. **Task 2: Detail formatting primitives + fixtures** - `062a9f4` (test, RED) and `121c91c` (feat, GREEN)
3. **Task 3: Four sections, partials, stylesheet** - `f311ee6` (feat)
4. **Task 4: Three foundation guards against this app** - `8db0b9c` (test)

**Plan metadata:** recorded in the `docs(01-01)` commit that adds this SUMMARY.

## Files Created/Modified

- `frontend/citydetail/{__init__,apps,urls,views,formatting}.py` - app config, `city` and `city_data` routes, the page view and section builders, detail-only formatting
- `frontend/citydetail/templates/citydetail/` - `detail.html` plus `_note_slot`, `_drivers`, `_forecast`, `_about`, `_technical` partials
- `frontend/citydetail/static/citydetail/detail.css` - detail-only styles using existing tokens only
- `frontend/citydetail/tests/fixtures.py` - 32-column row factory, `without()`, `_fake_newest`, state and forecast variants
- `frontend/citydetail/tests/urls.py` - test-only URLconf mounting the app at `city/`
- `frontend/citydetail/tests/test_{formatting,view}.py` - formatting vectors and 24 server-render tests
- `frontend/citydetail/tests/test_wording.py` - wording guard scoped by selector, plus `detail_responses` (the shared every-state page set)
- `frontend/citydetail/tests/test_no_cross_city.py` - foundation AST scanner over this app
- `frontend/citydetail/tests/test_no_secret_in_output.py` - key/host leak check over pages, endpoint and static files

## Decisions Made

- Kept the page URL name as plain `city` with `<str:slug>` so an odd slug still reaches the view and renders the no-card page (D-11), and the homepage link keeps working unedited.
- Linked `detail.css` at the top of `{% block content %}` because `base.html` has no head block; browsers accept a body-level stylesheet link (RESEARCH Pitfall 8).
- Scoped the wording guard by selector (regex over the rendered HTML: the `<details>` element and the `rating-basis` paragraph) rather than loosening the word list or using `allow=`. Added self-tests proving the exempt regions really hold forbidden words, that they are really removed, that the plain-language sections survive, and that a forbidden word injected into a plain section is still caught.
- Task 4 imports only functions from the foundation test modules (never test classes), so no foundation test is collected twice.

## Deviations from Plan

### Auto-fixed Issues

**1. [Process - TDD commit shape] Task 3 tests and rendering committed together**
- **Found during:** Task 3 (marked `tdd="true"`)
- **Issue:** Task 3 landed as a single `feat` commit (24 view tests plus the rendering) instead of a separate RED `test` commit followed by GREEN. Recorded from the commit body of `f311ee6`; this is not a plan-level `type: tdd`, so the plan-level RED/GREEN gate does not apply. Task 2 did follow RED (`062a9f4`) then GREEN (`121c91c`).
- **Fix:** None needed for correctness; noted for traceability. The tests exercise real behavior and pass.
- **Files modified:** none
- **Committed in:** `f311ee6`

**2. [Process - Ledger] Plan commit ledger reconstructed at close-out**
- **Found during:** SUMMARY step (this resumed session)
- **Issue:** The per-plan ledger file (`gsd-plan-head-before-01-01`) from the first session no longer existed, so the measured commit count had no base.
- **Fix:** Recreated it from `git rev-parse be03a61^` = `6cce91d`, the docs commit immediately before the tracer. `commits: 5` is measured from that base.
- **Files modified:** `.git/gsd-plan-head-before-01-01` (untracked git metadata)

---

**Total deviations:** 2 (both process-level; no code deviations)
**Impact on plan:** None on scope or behavior. No Rule 1-4 code fixes were required in this session; Tasks 1-3 re-verified green before Task 4 began.

## Issues Encountered

None. Tasks 1-3 re-verified (41 tests) at the start of the session and Task 4's three guard files passed on the first run (20 tests); the full app suite is 61 tests.

## Known Stubs

| File | Item | Reason / resolving plan |
|------|------|-------------------------|
| `frontend/citydetail/views.py` | `city_detail` calls `datalayer.get_city_newest(key)`, which does not exist in `dlrcore.datalayer` yet | Aaron's function (D-01); stubbed in every test via `mock.patch("dlrcore.datalayer.get_city_newest", create=True)`. A real (unstubbed) request to a known slug would raise `AttributeError` until it ships. Plan 03 gates the real wiring behind a checkpoint. |
| `frontend/citydetail/views.py` | `city_detail_data` returns `{"schema": 1}` only | Refresh endpoint body is plan 02. |
| `frontend/frontend/urls.py`, `frontend/frontend/settings.py` | App not yet in `INSTALLED_APPS` or the project URLconf | Plan 03 wires both; until then tests use `citydetail/tests/urls.py` and `override_settings`. |

These are intentional, planned hand-offs (see plan `must_haves` assumptions), not defects in this plan's goal.

## Threat Flags

None. No network endpoint, auth path, file access or schema surface was added beyond the plan's threat model. `rating_basis` and `alerts` render through Django auto-escaping (T-01-01, asserted in `test_view`); the slug maps only through `key_for_slug` (T-01-02); the secret and cross-city guards cover T-01-03 and T-01-04.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Ready for 01-02 (refresh endpoint body and browser script): section hooks (`data-detail-section`, `data-detail-slot`) and the finished-string `sections` builder are in place.
- Ready for 01-03 once Aaron ships `get_city_newest`; that plan must wire `citydetail` into `INSTALLED_APPS` and `frontend/frontend/urls.py`, and Aaron should add `citydetail` to the foundation `SCANNED` tuple.
- Pre-existing uncommitted user changes (`frontend/frontend/settings.py`, workstream `state.json`, two `.verification-ledger.json` files) were left untouched.

## Self-Check: PASSED

- All 20 created files present on disk; all five task commits (`be03a61`, `062a9f4`, `121c91c`, `f311ee6`, `8db0b9c`) are ancestors of HEAD.
- `python manage.py test citydetail --exclude-tag browser`: 61 tests, OK.
- `grep -v '^#' citydetail/formatting.py | grep -c strftime` = 0; `data-city` count in the four section partials = 0; `import requests` count = 0; no change under `frontend/dlrcore/` or `frontend/homepage/` since `6cce91d`.

---
*Phase: 01-detail-view-and-current-conditions*
*Completed: 2026-12-01*
