---
phase: 01-foundation-and-fail-safe
plan: 06
subsystem: ui
tags: [django, forecast, central-time, fail-safe, security-guards, plain-language, ast, tdd]

requires:
  - phase: 01-foundation-and-fail-safe
    provides: "plan 01-01 get_day_ahead_upcoming (one all-cities request, cached, backed off); plan 01-03 formatting (central_datetime_display, lead_phrase, amps_display); plan 01-05 shared shell (base.html, _banner.html), table and missing-value styles, page-tree test helpers"
provides:
  - "Forecast page on the shared data layer and shell: one cached all-cities read, Central Time rows, label, caption, aged 'Time from now', four-row limit, empty and error copy with banners (V8, V9, X3)"
  - "Debug print (X6), get_upcoming_day and homepage/supabase_utils.py removed; dlrcore/supabase.py is the only application module importing requests"
  - "test_wording: Home, History and Forecast in 35 states carry no forbidden operator word, raw code, city key or None"
  - "test_no_secret_in_output: the key and upstream host are absent from pages, JSON, 404, 405 and every app static file"
  - "test_hygiene: no committed Django secret key, no print call in application code, one requests importer, no import of the removed module"
affects: [01-07, 01-08, 01-09, dashboard-detail]

actuals:
  tokens: 9800
  tasks: 3
  commits: 3

tech-stack:
  added: []
  patterns:
    - "Forecast view: validate category against the four display names, read get_day_ahead_upcoming once, pick the city in Python, age lead time by the server's holding time, round up to whole minutes"
    - "Guard tests share one page enumerator (every_page_response in test_wording) so wording and key-leak checks cover the same states"
    - "Hygiene checks use AST for code facts (print calls, imports) and a key-shaped pattern for committed secrets, with a self-test that the pattern matches a key and ignores prose"

key-files:
  created:
    - frontend/dlrcore/tests/test_wording.py
    - frontend/dlrcore/tests/test_no_secret_in_output.py
    - frontend/dlrcore/tests/test_hygiene.py
    - .planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-06-screenshots/ (2 PNGs, E6 backstop evidence)
  modified:
    - frontend/homepage/views.py
    - frontend/homepage/templates/forecast.html
    - frontend/homepage/tests.py
    - frontend/dlrcore/tests/test_supabase.py
  removed:
    - frontend/homepage/supabase_utils.py

key-decisions:
  - "The aged lead time is rounded UP to whole minutes before it is phrased. The database view rounds lead_minutes up, so flooring lead_minutes*60 - elapsed showed 'in 6 h 29 min' a millisecond after a load that reported 390 minutes"
  - "The committed-secret scan looks for the generated key shape (the insecure prefix followed by 20 or more key characters) in every tracked file, not for the bare prefix, because tracked planning documents and test_settings.py name the prefix in prose"
  - "The Forecast page shows the database banner when a snapshot exists but the last read failed, and the never-had-data banner when nothing was ever read; the loaded-at line appears with the table only"

patterns-established:
  - "Pattern: every operator-facing page gets a case in every_page_response, so the wording and key-leak guards cover it automatically"

requirements-completed: [SW-NF1, SW-NF6, STA-03]

coverage:
  - id: D1
    description: "Forecast page reads the day-ahead outlook through the shared cached data layer (one request for three views) and shows each row's Central Time target, predicted amps, range low and high, and aged 'Time from now', under the planning-estimate label and caption"
    requirement: "SW-NF1"
    verification:
      - kind: integration
        ref: "frontend/homepage/tests.py#ForecastTracerTests, ForecastStateTests"
        status: pass
    human_judgment: false
  - id: D2
    description: "Every day-ahead outcome shows its documented copy and never a crash: empty, failure with nothing cached (never banner), failure with cache (database banner and loaded-at time), missing values, unreadable time, passed targets, four-row limit, tampered input, five failure kinds"
    requirement: "SW-NF1"
    verification:
      - kind: integration
        ref: "frontend/homepage/tests.py#ForecastStateTests"
        status: pass
    human_judgment: false
  - id: D3
    description: "The debug print is gone and an AST test finds no print call in application code; homepage/supabase_utils.py no longer exists and dlrcore/supabase.py is the only requests importer"
    requirement: "SW-NF6"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_hygiene.py#NoPrintTests, SingleClientTests"
        status: pass
    human_judgment: false
  - id: D4
    description: "Home, History and Forecast in 35 states show none of the forbidden operator words, raw codes, city keys or None"
    requirement: "STA-03"
    verification:
      - kind: integration
        ref: "frontend/dlrcore/tests/test_wording.py#WordingTests"
        status: pass
    human_judgment: false
  - id: D5
    description: "The publishable key and the upstream host appear in no response body or header (pages, JSON healthy and failing, 405, 404) and in no static file the app serves; no tracked file holds a committed Django secret key"
    requirement: "SW-NF6"
    verification:
      - kind: integration
        ref: "frontend/dlrcore/tests/test_no_secret_in_output.py, frontend/dlrcore/tests/test_hygiene.py#TrackedSecretTests"
        status: pass
    human_judgment: false
  - id: D6
    description: "E6 overflow: the Forecast table sits in an overflow-x auto wrapper below 768px and the page scrolls vertically only at 390 by 844"
    requirement: "SW-NF1"
    verification:
      - kind: other
        ref: "Playwright headless Chromium: 01-06-screenshots/forecast-390x844.png (wrapper 429 px content in 326 px box, overflow-x auto; page scrollWidth 390 equals clientWidth 390)"
        status: pass
    human_judgment: true
    rationale: "The plan names this a human backstop; the measurement and screenshot are evidence for the verifier, not a sign-off. The caption is wider than the 390 px wrapper and is clipped until the table is scrolled (see Flagged)"

plan_head_before: 29e9febaba70e4d5097f990e3c56ed54ddca9d7d
plan_head_after: 37a6dd9733c7bbf07654252319a357f6960cfa24

duration: 8min
completed: 2026-11-27
status: complete
---

# Phase 1 Plan 06: Forecast page on the shared data layer, plus page-wide guards Summary

**The Forecast page now reads the day-ahead outlook through the cached all-cities data layer and renders Central Time rows with an aged "Time from now" under the planning-estimate label, never crashing on a failed read; three guard test modules keep engineering wording, the publishable key, committed secrets, debug prints and a second database client out of the app**

## Performance

- **Duration:** 8 min
- **Started:** 2026-11-27T01:15:30Z
- **Completed:** 2026-11-27T01:23:00Z
- **Tasks:** 3 (3 task commits: 1 tracer, 1 TDD feature, 1 guard test commit)
- **Files modified:** 9 (3 created, 5 modified, 1 removed), plus 2 screenshots

## Accomplishments

- A tracer slice first: `/forecast/?category=Austin` shows "Nov 27, 3:00 PM CST", "2,100 A", "1,950 A", "2,250 A" and "in 6 h 30 min" under "Planning estimate, not validated. Does not affect the current rating." and the caption "Day-ahead outlook for Austin. Times in Central Time."; three page views make one database request, and that request is `day_ahead_upcoming` ordered `city.asc,valid_time.asc`.
- Every outcome is a named state with HTTP 200: empty copy when the city has no remaining rows, "Can't load the day-ahead outlook for Austin right now." under the never-had-data banner, cached rows under the database banner with "Outlook loaded at 2:05 PM CST." after an outage, the dash with "No data" for a missing band value or an unreadable time, rows dropped once the server has held them past their target, and at most the earliest four rows. Five upstream error kinds and an empty answer were checked on both Forecast URLs.
- Debug `print`, `get_upcoming_day`, the `requests` and `parse_datetime` imports and the whole `homepage/supabase_utils.py` module are gone (X3, X6, V8, V9). The three legacy-wrapper tests went with the module.
- Guards: wording over 35 page states (visible text, template text, hidden text, title element, title and aria-label attributes), key and host leaks over pages, JSON healthy and failing, 405, 404 and every app static file, and repository hygiene (tracked secret key, print calls via AST, `requests` importers via AST). Each check has a self-test, and a temporary mutation (a forbidden word and the key added to the Forecast template) made the wording and leak tests fail before the file was restored.
- Quick suite: 300 tests (was 264), OK, none skipped.

## Task Commits

1. **Task 1: Tracer, Forecast shows a city's day-ahead rows from the cached all-cities read, in Central Time** - `7c3b067` (feat)
2. **Task 2: Forecast states, empty, error, partial, passed targets, four-row limit** - `487af26` (feat; tests written first and run, 16 of 18 passed against the tracer implementation, the 2 clock-jitter failures drove the rounding fix, so no separate RED commit)
3. **Task 3: Page-wide guards** - `37a6dd9` (test)

**Plan metadata:** recorded by the docs commit that follows this file.

## Files Created/Modified

- `frontend/homepage/views.py` - `forecast` on `get_day_ahead_upcoming`, `_outlook_rows`, never_cache; old helper, print and unused imports removed
- `frontend/homepage/templates/forecast.html` - rebuilt on `dlrcore/base.html` with the city form, label, table, loaded-at line, empty and error copy
- `frontend/homepage/tests.py` - `ForecastTracerTests` (3), `ForecastStateTests` (18); the views-module test now stubs the data layer
- `frontend/dlrcore/tests/test_supabase.py` - the legacy-wrapper test class removed with the module
- `frontend/dlrcore/tests/test_wording.py`, `test_no_secret_in_output.py`, `test_hygiene.py` - the guards
- `frontend/homepage/supabase_utils.py` - deleted
- `.planning/.../01-06-screenshots/` - E6 backstop screenshots at 390 and 1366 px

## Decisions Made

See `key-decisions`. The rounding choice is the one that changes visible behaviour: with the plan's literal floor, a freshly loaded row showed one minute less than the database's own `lead_minutes`.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Aged lead time rounded up to whole minutes**
- **Found during:** Task 2 (clock-dependent tests failed with "in 6 h 29 min" and "in 1 h 59 min")
- **Issue:** `lead_phrase(lead_minutes * 60 - elapsed_s)` floors to whole minutes. The database view rounds `lead_minutes` up, so any sub-second holding time turned "6 h 30 min" into "6 h 29 min" on a page that had just loaded.
- **Fix:** the phrase is built from `ceil(lead_s / 60) * 60`. Rows whose `lead_s` is 0 or less are still dropped as the plan says; "in under 1 min" can no longer appear (the last minute reads "in 1 min").
- **Files modified:** `frontend/homepage/views.py`, `frontend/homepage/tests.py` (the tracer test runs on the real clock; one test pins a 0.25 s hold)
- **Verification:** `ForecastStateTests.test_a_few_seconds_of_holding_do_not_change_the_whole_minutes_shown`, the 1,800 s case ("in 6 h") and the 200 s drop case
- **Committed in:** `487af26`

**2. [Rule 3 - Blocking] Legacy wrapper tests removed with the module**
- **Found during:** Task 1
- **Issue:** `dlrcore/tests/test_supabase.py` imported `homepage.supabase_utils` and tested it (`LegacyWrapperTests`, 3 tests). Deleting the module, as the plan requires, made that file fail to import.
- **Fix:** removed the import and the class; the rest of the file (wire-level client tests) is unchanged. The file is not in the plan's `files_modified`.
- **Files modified:** `frontend/dlrcore/tests/test_supabase.py`
- **Verification:** quick suite OK; `test_hygiene` asserts nothing imports the module
- **Committed in:** `7c3b067`

**3. [Rule 1 - Bug] Committed-secret scan matches key shape, not the bare prefix**
- **Found during:** Task 3
- **Issue:** the plan scans every tracked file for the bytes `django-insecure`. Five tracked files contain that text in prose (this plan, 01-01-PLAN, 01-RESEARCH, 01-VALIDATION, and `test_settings.py`'s own assertion), none a secret, so a bare-prefix scan fails on a clean repository, and this test file would match itself.
- **Fix:** the scan searches every tracked file (all of `git ls-files -z`, no exclusions) for the prefix followed by 20 or more non-space, non-quote characters, which is what Django's generated key looks like. The prefix is assembled from two byte strings, and a self-test shows the pattern matches a generated key and ignores the prose forms. `test_settings.py` still asserts the bare prefix is absent from `settings.py`.
- **Files modified:** `frontend/dlrcore/tests/test_hygiene.py`
- **Verification:** `TrackedSecretTests` (both tests), no skip on this machine
- **Committed in:** `37a6dd9`

---

**Total deviations:** 3 auto-fixed (2 bugs, 1 blocking)
**Impact on plan:** none on scope. The first changes one visible phrase boundary to match the database's rounding; the other two keep the plan's checks honest on a real repository.

## Issues Encountered

- **Pin guard run as split commands.** The tool refuses the compound guard script and any compound git command, so `git rev-parse --show-toplevel` was compared with the pinned path before the first write and before every commit (always equal); branch is `feature/dashboard`.
- **Commit ledger.** The ledger file under the git dir could not be written (compound git refused, and a write there is outside the worktree). The base was held by hand: `29e9febaba70e4d5097f990e3c56ed54ddca9d7d` (the 01-05 docs commit); `commits: 3` is measured with `git rev-list --count 29e9feb..HEAD`.
- **Tracer gate.** The tracer's `<verify>` is automated only; it was re-run after the commit and in every later run, and passed, so expansion continued without a checkpoint.
- **Task 2 was not a clean RED/GREEN.** The tracer view already satisfied most behaviours, so the new tests were written and run, two failed on real-clock jitter, and the fix and tests went in one commit.
- **Window ledger.** Nothing appended to `.planning/WINDOWS.md`: no stubs, no skipped tests, no unrun verification (the E6 human check has evidence below).

## Flagged for the owner and the verifier

- **E6 backstop (human check).** Headless Chromium against a stubbed database, screenshots in `01-06-screenshots/`: at 390 by 844 the wrapper is `overflow-x: auto` with 429 px of table in a 326 px box and the page's scroll width equals its client width (390), so the page scrolls vertically only. At 1366 px the table fits and the wrapper is not scrolling.
- **Caption clipped at 390 px.** The caption is inside the table, so "Times in Central Time." is cut off at the wrapper edge until the table is scrolled sideways. It meets the plan's contract (visible caption, table scrolls in its wrapper) but a person may want the caption outside the scroll area; a one-rule CSS change in a later plan.
- **Banner wording on this page.** The never-had-data banner reads "Can't reach the rating database. No ratings have been received yet." and appears above the Forecast error copy, as UI-SPEC specifies; "ratings" is slightly off for an outlook page. It is shared copy and was left as written.
- **Secret scan reads key shape.** See deviation 3; the owner may prefer a bare-prefix scan with the planning documents excluded.

## User Setup Required

None - no external service configuration required.

## Known Stubs

None. The Forecast context is filled from the data layer on every request; the only hard-coded values are copy.

## Threat Flags

None. T-01-16 (key and host absent from every response and served static file), T-01-17 (print removed, AST test) and T-01-18 (tracked-file scan for a committed secret key) are mitigated and tested; no new endpoint, auth path or schema.

## Next Phase Readiness

- Plan 01-07 (the refresh script) is unaffected: Forecast is `live` False and has no payload or hooks. Its page will appear automatically in the wording and key-leak guards if it adds a new page state through `every_page_response`.
- Quick suite: `cd frontend && DJANGO_DEBUG=1 .venv/bin/python manage.py test dlrcore homepage --exclude-tag browser` runs 300 tests, OK.

## Self-Check: PASSED

Created files exist on disk (`test_wording.py`, `test_no_secret_in_output.py`, `test_hygiene.py`, two screenshots); `homepage/supabase_utils.py` is absent; commits 7c3b067, 487af26 and 37a6dd9 are ancestors of HEAD; the quick suite prints OK.

---
*Phase: 01-foundation-and-fail-safe*
*Completed: 2026-11-27*
