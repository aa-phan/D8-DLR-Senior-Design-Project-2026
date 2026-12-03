---
phase: 02-history-and-day-ahead-outlook
plan: 02
subsystem: ui
tags: [django, redirects, test-urlconf, test-runner, retire-forecast, d-27]
requires:
  - phase: 01-detail-view-and-current-conditions
    provides: "the 'city' route and slug map (slug_for_key, key_for_slug) that the redirects target"
provides:
  - "citydetail/redirects.py: history_redirect and forecast_redirect, never_cache 301 to /city/<slug>/ by exact display-name lookup, Austin otherwise"
  - "frontend/testing.py: test-only URLconf (one-card/ plus every production route) and OneCardTestRunner, enabled by TEST_RUNNER"
  - "ONE_CARD_URL = /one-card/ so the foundation's one-card tests keep their vehicle"
  - "Forecast page retired: view, row helper, row-limit constant, template and tests removed"
affects: [02-03, 02-04, 02-06]
actuals:
  tokens: 3544
  tasks: 3
  commits: 3
plan_head_before: e86cf2a28b5a4c9db61df2be27c9c8c7822dda8f
plan_head_after: 968015e996381cbefd0cbee500a514b68948711b
tech-stack:
  added: []
  patterns:
    - "Redirect target built only from a fixed name-to-key dict and slug_for_key; no request text in Location"
    - "Test-only route via a TEST_RUNNER that enables override_settings(ROOT_URLCONF) for the whole run"
key-files:
  created:
    - frontend/citydetail/redirects.py
    - frontend/frontend/testing.py
    - frontend/citydetail/tests/test_redirects.py
  modified:
    - frontend/frontend/urls.py
    - frontend/frontend/settings.py
    - frontend/homepage/views.py
    - frontend/homepage/tests.py
    - frontend/homepage/test_overview.py
    - frontend/dlrcore/tests/browser.py
    - frontend/dlrcore/tests/test_extreme_values.py
    - frontend/dlrcore/tests/test_page_time_bound.py
    - frontend/dlrcore/tests/test_wording.py
    - frontend/dlrcore/tests/valuematch.py
  deleted:
    - frontend/homepage/templates/forecast.html
key-decisions:
  - "A repeated ?category= is judged by Django's QueryDict.get (the last value) and falls to Austin unless that value is exactly a display name; the dict lookup is the only source of the target"
  - "valuematch.py names the one-card path in its own constant (ONE_CARD_PATH) instead of importing one_card_path, because its independence test forbids any dlrcore import"
  - "run_value_match keeps its day_ahead_rows and day_ahead_read_window parameters (ignored) so the value_match command and the twin tests keep calling it unchanged"
requirements-completed: [DET-03, DET-04]
coverage:
  - id: D1
    description: "/history/ and /forecast/ answer 301 to /city/<slug>/ for the four exact display names and /city/austin/ for anything else, with no request text in Location, no-store headers and no database read; route names still reverse"
    requirement: DET-03
    verification:
      - kind: unit
        ref: "citydetail.tests.test_redirects.ProductionRedirectTests"
        status: pass
    human_judgment: false
  - id: D2
    description: "The one-card page is served only by the test URLconf at /one-card/ (404 under frontend.urls, 200 with history.html under the test runner)"
    requirement: DET-04
    verification:
      - kind: unit
        ref: "citydetail.tests.test_redirects (ProductionRedirectTests.test_the_one_card_page_is_not_served_in_production, TestVehicleTests)"
        status: pass
    human_judgment: false
  - id: D3
    description: "Forecast page retired: view, day-ahead row helper, row-limit constant and forecast.html are gone; no test requests /forecast/ for content"
    requirement: DET-04
    verification:
      - kind: unit
        ref: "homepage.tests.ViewsModuleTests.test_the_forecast_page_code_is_gone"
        status: pass
    human_judgment: false
  - id: D4
    description: "Non-browser suite of homepage, dlrcore and citydetail is back to its documented baseline (1027 tests, only the two Windows-only failures)"
    verification:
      - kind: command
        ref: "python manage.py test homepage dlrcore citydetail --exclude-tag browser"
        status: pass
    human_judgment: false
duration: 7min
completed: 2026-12-03
status: complete
---

# Phase 2 Plan 02: Retire History and Forecast pages Summary

**Old History and Forecast bookmarks now 301 to the right city's detail page by exact display-name lookup (Austin otherwise), the Forecast page is gone, and the one-card page lives on only as a test URLconf route at /one-card/ enabled by a custom test runner.**

## Performance

- **Duration:** 7 min (2026-12-03T07:39:15Z to 07:46:25Z)
- **Tasks:** 3 of 3 (Task 1 a tracer)
- **Files:** 3 created, 10 modified, 1 deleted

## Accomplishments

- **Tracer (Task 1, cd2020f):** `redirects.py` plus the route swap, `frontend/testing.py` with `OneCardTestRunner`, and `TEST_RUNNER` in settings. 18 tests passed (`test_redirects` and `test_route_swap`). All four names redirect to their own slug under both URLs; junk, wrong case (`austin`, `AUSTIN`, `El paso`), padded names, script-like and URL-like values all land on exactly `/city/austin/` and the Location holds none of the request text. `Cache-Control` has `no-store`, the fetch mock is called 0 times, and `/one-card/` is 404 under `frontend.urls` and 200 (`history.html`) under the runner's URLconf.
- **Forecast retired (Task 2, 15e6081):** the forecast view, `_outlook_rows`, `FORECAST_ROW_LIMIT`, `forecast.html` and every import left unused are removed. The history view and `_city_page` stay, documented as the test vehicle. `ForecastTracerTests`, `ForecastStateTests` and the forecast test in `UnavailablePayloadTests` are removed, and `ViewsModuleTests` now asserts the forecast code is gone instead of the forecast answering 200. The `/history/` literals became `one_card_path(...)` and `ONE_CARD_URL`; `ONE_CARD_URL` is `/one-card/`. `python manage.py test homepage --exclude-tag browser`: 167 tests OK.
- **Shared dlrcore tests (Task 3, 968015e):** `ForecastExtremeTests` and its helpers, the forecast timing test, the forecast response generator and the forecast oracle and driver in `valuematch.py` are removed; the one-card page is reached through `ONE_CARD_URL` and `one_card_path`; the wording scan count is `15 + 15 + 14`.

## Task Commits

1. Task 1 (tracer): `cd2020f` feat(02-02): old /history/ and /forecast/ bookmarks 301 to the detail page, one-card page kept in the test URLconf only
2. Task 2: `15e6081` feat(02-02): retire the Forecast page and repoint the one-card vehicle to /one-card/
3. Task 3: `968015e` test(02-02): update the shared non-browser tests for the retired Forecast page and the /one-card/ route

## Tracer gate

Automated-only `<verify>` and `human_verify_mode` at its default (`end-of-phase`): the verify command was run after the tracer commit (18 tests OK) and the plan expanded. As the plan states, the full suite was red between Task 1 and Tasks 2 and 3 (forecast tests and `/history/` literals); it was not run in that window and is green after Task 3.

## Verification

- `python manage.py test homepage dlrcore citydetail --exclude-tag browser`: 1027 tests, failures=2, errors=0. The two failures are the documented Windows-only ones: `dlrcore.tests.test_no_secret_in_output.NoSecretInStaticFilesTests.test_no_served_static_file_carries_the_key_or_the_host` and `dlrcore.tests.test_supabase.WireErrorTests.test_closed_port_is_a_connection_error`.
- Source assertions: `grep -c TEST_RUNNER frontend/frontend/settings.py` 1; `grep -c redirects frontend/frontend/urls.py` 3; `def forecast`, `_outlook_rows` and `FORECAST_ROW_LIMIT` in `homepage/views.py` 0 each; `test vehicle` in `homepage/views.py` 2; `git ls-files --error-unmatch forecast.html` non-zero; `ONE_CARD_URL = "/one-card/"` 1; `/forecast/` across the four shared dlrcore files 0.
- Prohibitions: `git diff --name-only e86cf2a..HEAD` lists neither `homepage/static/css/style.css` nor `citydetail/views.py`; `reverse("history")` and `reverse("forecast")` are asserted in `test_redirects`.
- The browser-tagged tests were not run (plan 02-03 owns them).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] valuematch.py cannot import one_card_path**
- **Found during:** Task 3
- **Issue:** The plan says to visit the one-card page "through one_card_path", but `dlrcore.tests.test_valuematch.ValueMatchIndependenceTests` fails on any import from `dlrcore` in `valuematch.py` (D-09 oracle independence).
- **Fix:** Added `ONE_CARD_PATH = "/one-card/"` in `valuematch.py` with a comment that it mirrors `ONE_CARD_URL`; the visit uses it.
- **Files modified:** `frontend/dlrcore/tests/valuematch.py`
- **Commit:** 968015e

**2. [Rule 3 - Blocking] run_value_match keeps unused parameters**
- **Found during:** Task 3
- **Issue:** `dlrcore/management/commands/value_match.py` and the twin tests call `run_value_match(..., day_ahead_rows, ..., day_ahead_read_window=...)`, and neither file is in this plan.
- **Fix:** The two parameters stay in the signature and are ignored; the docstring says so.
- **Files modified:** `frontend/dlrcore/tests/valuematch.py`
- **Commit:** 968015e

**3. [Rule 1 - Bug] outlook_cells removed with the forecast tests**
- **Found during:** Task 2
- **Issue:** `homepage/tests.py` held `outlook_cells`, `future_row`, `answer_by_table`, `AUSTIN_OUTLOOK` and `NOT_FOR_AUSTIN`, used only by the forecast tests; `dlrcore/tests/test_extreme_values.py` imported `outlook_cells`. Removing the helper in Task 2 left that import broken until Task 3 removed its last user (the plan accepts red between tasks).
- **Fix:** Removed with the forecast tests in Task 2; Task 3 dropped the import.
- **Files modified:** `frontend/homepage/tests.py`, `frontend/dlrcore/tests/test_extreme_values.py`
- **Commit:** 15e6081, 968015e

**Total deviations:** 3 (2 Rule 1, 1 Rule 3). **Impact:** none on scope.

### Recorded plan-time deviation from D-27 (user decision 2026-12-03)

D-27 says the old views, templates and style.css rules are removed. Kept as decided: `homepage.views.history`, `_city_page` and `history.html` stay as a test vehicle mounted only by `frontend/testing.py`; `/forecast/` is fully retired; `style.css` is untouched.

## Deferred Issues

Logged in `deferred-items.md` (items 4 and 5):

- The live `value_match` management command serves the production URLconf, where `/one-card/` is 404, so its panel checks no longer work against it. One-line fix (enable `override_settings(ROOT_URLCONF="frontend.testing")` in the command) left to Aaron; listed for the 02-03 hand-off.
- `ValueMatchTwinTests` (browser) still expects `forecast (<city>)` result pages; plan 02-03 owns the browser shared tests.

## Notes for later plans

- Plan 02-03's hand-off should list every shared file edited here: `frontend/frontend/urls.py`, `frontend/frontend/settings.py`, `frontend/frontend/testing.py` (new), `frontend/dlrcore/tests/browser.py`, `frontend/homepage/views.py`, `frontend/homepage/templates/forecast.html` (deleted), `frontend/homepage/tests.py`, `frontend/homepage/test_overview.py`, `test_extreme_values.py`, `test_page_time_bound.py`, `test_wording.py`, `valuematch.py`.
- `/history/` and `/forecast/` carry no fragment (UI-SPEC Open Item 6 stays with Aaron).
- `history.html` still says "Rating history is not available on this page yet."; that note is now test-only.

## Known Stubs

None.

## Threat Flags

None. The only new surface is the two redirect endpoints, covered by T-02-04 and T-02-07 and tested; the test-only route is covered by T-02-05 (404 under `frontend.urls`, asserted).

## Self-Check: PASSED
