---
phase: 01-foundation-and-fail-safe
plan: 01
subsystem: api
tags: [django, supabase, requests, locmemcache, json-contract, settings-hygiene]

requires:
  - phase: none
    provides: first plan of the workstream
provides:
  - "dlrcore.supabase: fetch(table, params) and UpstreamError(kind); apikey-only client, the only module importing requests"
  - "dlrcore.datalayer: get_latest_ratings() and get_day_ahead_upcoming() with monotonic TTL 120 s, back-off 60 s, last-good copy, single-flight lock"
  - "dlrcore.states: CITIES, LATE_AFTER_S, LateVariant, CityState, decide_state (thin; 01-04 completes it)"
  - "dlrcore.formatting: amps_display, whole_percent, central_time_display (thin; 01-04 adds the age phrase)"
  - "dlrcore.payload: SCHEMA_VERSION 1 and build_payload() (the dashboard-detail interface)"
  - "GET /api/ratings/ (name ratings_json): GET only, no-store"
  - "settings: environment-driven SECRET_KEY, DEBUG, ALLOWED_HOSTS, start-up check for SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY, LocMemCache, TESTING fake key"
affects: [01-02, 01-03, 01-04, 01-05, 01-06, 01-07, 01-08, 01-09, dashboard-detail]

actuals:
  tokens: 15500
  tasks: 3
  commits: 5

tech-stack:
  added: []
  patterns:
    - "Result-returning data layer: never raises, never returns None, ages the copy on every read from the monotonic clock"
    - "Fixed cache keys and one lock per endpoint; no request input reaches a cache key or a request parameter"
    - "UpstreamError carries a kind only and is raised with from None, so no message holds a URL, header or key"
    - "Tests get a fake key and an unroutable URL from settings under the test runner; start-up checks are proved in a subprocess with an explicit environment"

key-files:
  created:
    - frontend/dlrcore/__init__.py
    - frontend/dlrcore/supabase.py
    - frontend/dlrcore/datalayer.py
    - frontend/dlrcore/states.py
    - frontend/dlrcore/formatting.py
    - frontend/dlrcore/payload.py
    - frontend/dlrcore/views.py
    - frontend/dlrcore/tests/__init__.py
    - frontend/dlrcore/tests/fixtures.py
    - frontend/dlrcore/tests/test_api.py
    - frontend/dlrcore/tests/test_supabase.py
    - frontend/dlrcore/tests/test_settings.py
    - frontend/dlrcore/tests/test_datalayer.py
  modified:
    - frontend/frontend/settings.py
    - frontend/frontend/urls.py
    - frontend/homepage/supabase_utils.py

key-decisions:
  - "timed_out is True only for the read that itself performed a request that timed out; a later read inside the back-off reports never_had_data with timed_out False (matches RESEARCH Open Question 1: first render Loading, the script's follow-up fetch Data unavailable)"
  - "Any exception from the upstream fetch, not only UpstreamError, is a failed read (back-off recorded, lock released, logged by exception type name only), so a page never raises"
  - "SUPABASE_KEY is no longer read anywhere; a host that sets only the old name now stops at start-up with a message naming SUPABASE_PUBLISHABLE_KEY"
  - "Freshness and back-off use _monotonic() readings and every cache entry is stored with timeout None, so a server wall-clock step changes neither caching nor ages"
  - "LATEST_SELECT and DAY_AHEAD_SELECT are single-line literals so a text search finds the whole column list"

patterns-established:
  - "Pattern: tests patch dlrcore.datalayer._monotonic, _utcnow and dlrcore.supabase.fetch; clocks are Clock objects starting at a non-zero value"
  - "Pattern: edited legacy files keep their CRLF line endings (settings.py, urls.py, supabase_utils.py); new dlrcore files use LF"

requirements-completed: [DATA-01, DATA-02, DATA-05, SW-NF1, SW-NF6]

coverage:
  - id: D1
    description: "GET /api/ratings/ answers 200 with the schema 1 payload for four cities in fixed order, Cache-Control no-store, POST 405, ?city= ignored"
    requirement: "SW-NF1"
    verification:
      - kind: integration
        ref: "frontend/dlrcore/tests/test_api.py#ApiTracerTests (4 tests)"
        status: pass
    human_judgment: false
  - id: D2
    description: "The database client sends the key in the apikey header only (no Authorization, key not in URL or messages), proved on the wire against a local HTTP server, with netrc ignored"
    requirement: "DATA-01"
    verification:
      - kind: integration
        ref: "frontend/dlrcore/tests/test_supabase.py#WireHeaderTests, WireErrorTests"
        status: pass
    human_judgment: false
  - id: D3
    description: "Start-up stops with a clear message when the key, URL or secret is missing; DEBUG false by default; no committed secret literal; old SUPABASE_KEY name removed"
    requirement: "SW-NF6"
    verification:
      - kind: integration
        ref: "frontend/dlrcore/tests/test_settings.py (subprocess manage.py check and shell)"
        status: pass
    human_judgment: false
  - id: D4
    description: "Data layer reads latest_rating with exactly the ten columns in one all-cities request, reuses a 119 s old answer, refetches at 120 s, backs off 60 s, serves last-good aged on every read, and sends one request for ten simultaneous readers"
    requirement: "DATA-02"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_datalayer.py#TtlTests, BackoffTests, LastGoodTests, SingleFlightTests, RequestShapeTests"
        status: pass
    human_judgment: false
  - id: D5
    description: "Day-ahead outlook read for all cities in one request, grouped per city in Python, under its own cache, back-off and lock; no application file names the rpc/assert_fresh call"
    requirement: "DATA-05"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_datalayer.py#DayAheadTests, NoAssertFreshTests"
        status: pass
    human_judgment: false
  - id: D6
    description: "The schema 1 key names are the interface dashboard-detail builds against; the owner of that workstream should read them before building"
    verification: []
    human_judgment: true
    rationale: "A costly-to-reverse contract; tests prove the keys exist, only a reader of dashboard-detail can say whether they are sufficient"

plan_head_before: 639964a8aaad1a64e5b3404b7349fb08da646e00
plan_head_after: 81887a2691e726c479e055fa9e4038fb7615d552

duration: 8min
completed: 2026-11-26
status: complete
---

# Phase 1 Plan 01: Server foundation (client, data layer, JSON contract, settings) Summary

**apikey-only Supabase client, a monotonic-clock cached data layer (120 s TTL, 60 s back-off, last-good copy, single-flight lock), the schema 1 JSON endpoint GET /api/ratings/, and settings that stop at start-up instead of carrying a committed secret**

## Performance

- **Duration:** 8 min
- **Started:** 2026-11-26T08:06:15Z
- **Completed:** 2026-11-26T08:13:43Z
- **Tasks:** 3 (5 task commits: 1 tracer, 2 TDD pairs)
- **Files modified:** 16 (13 created, 3 modified)

## Accomplishments

- One database path for every later plan: `dlrcore.supabase.fetch` sends `apikey` and `Accept` only, never `Authorization`, with `trust_env` off so a netrc entry cannot add one. The wire test runs against a local HTTP server and includes a control showing a default session would add the header.
- `get_latest_ratings()` and `get_day_ahead_upcoming()` read all cities in one request, reuse an answer for under 120 s, back off 60 s after a failure, keep the last good answer for outages and age it from the monotonic clock on every read. Ten threads on an empty cache cause one request.
- `GET /api/ratings/` returns the schema 1 payload (four cities in the order AUSTIN, CORPUS_CHRISTI, MIDLAND, EL_PASO), `Cache-Control: no-store`, POST answers 405, and the query string changes nothing.
- Settings: `DEBUG` false unless `DJANGO_DEBUG` is 1, true or yes; `SECRET_KEY` and `ALLOWED_HOSTS` from the environment; start-up stops naming `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` or `DJANGO_SECRET_KEY` (never a value). Under the test runner the key is `TEST-KEY-NOT-REAL` and the URL `https://supabase.invalid`.
- The old pages still work: `homepage.supabase_utils.fetch_from_supabase` delegates to the new client and keeps raising `requests.RequestException`.

## Task Commits

1. **Task 1: Tracer, database answer to GET /api/ratings/** - `53c54c4` (feat)
2. **Task 2: Client headers, start-up key check, settings hygiene** - `e034bbf` (test, RED), `31368d2` (feat, GREEN)
3. **Task 3: Data layer** - `e4a96e1` (test, RED), `81887a2` (feat, GREEN)

**Plan metadata:** recorded by the docs commit that follows this file.

## Files Created/Modified

- `frontend/dlrcore/supabase.py` - `fetch`, `UpstreamError(kind)`; the only importer of `requests`
- `frontend/dlrcore/datalayer.py` - cached reads, back-off, lock, `LATEST_SELECT`, `DAY_AHEAD_SELECT`, result types
- `frontend/dlrcore/states.py` - thin `decide_state`, `CITIES`, `CityState`, `LateVariant`
- `frontend/dlrcore/formatting.py` - `amps_display`, `whole_percent`, `central_time_display` (Decimal ROUND_HALF_UP, hand-built 12-hour string)
- `frontend/dlrcore/payload.py` - `SCHEMA_VERSION`, `build_payload`
- `frontend/dlrcore/views.py` - `ratings_json` (`require_GET`, `never_cache`)
- `frontend/frontend/settings.py` - environment-driven security settings, start-up checks, cache, budgets
- `frontend/frontend/urls.py` - `api/ratings/` route
- `frontend/homepage/supabase_utils.py` - delegates to `dlrcore.supabase.fetch`
- `frontend/dlrcore/tests/` - `fixtures.py`, `test_api.py`, `test_supabase.py`, `test_settings.py`, `test_datalayer.py`

## Decisions Made

- `timed_out` is set only on the read that itself waited on a timed-out request. A read inside the back-off reports `never_had_data` with `timed_out` False. Plan 01-06 should therefore treat `timed_out` as "render the Loading shell for this response" and everything else with `never_had_data` as Data unavailable.
- Any exception from the upstream fetch counts as a failed read (back-off recorded, lock released, logged by exception type name only). The contract that pages never raise outranks surfacing a programming error as a 500.
- `SUPABASE_KEY` is removed rather than kept as an alias (findings D4).
- Wall-clock independence: freshness and back-off compare `_monotonic()` readings; entries are stored without cache expiry.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Select-list constants moved onto one line**
- **Found during:** Task 3 acceptance check
- **Issue:** `grep -c` of the full ten-column string in `datalayer.py` printed 0 because the literal was split across two source lines
- **Fix:** `LATEST_SELECT` and `DAY_AHEAD_SELECT` are single-line literals
- **Files modified:** `frontend/dlrcore/datalayer.py`
- **Verification:** the grep prints 1; `test_datalayer` still passes
- **Committed in:** `81887a2`

**2. [Rule 1 - Bug] Edited legacy files keep CRLF endings**
- **Found during:** Task 1
- **Issue:** a text-mode rewrite turned `settings.py` and `urls.py` from CRLF to LF, making the whole file show as changed
- **Fix:** restored CRLF before committing; later edits to `settings.py` and `supabase_utils.py` were byte-safe
- **Verification:** `git ls-files --eol` shows `w/crlf`; the diffs show only the real changes
- **Committed in:** `53c54c4`, `31368d2`

---

**Total deviations:** 2 auto-fixed (1 blocking, 1 bug)
**Impact on plan:** none on scope; both keep the stated acceptance criteria and a readable diff.

## Issues Encountered

- **TDD RED for Task 2 was partly green by design.** The client was built in the tracer, so the wire tests already passed at RED. The RED evidence for Task 2 is the settings tests (start-up check, DEBUG, hosts, source scan, 11 failures) and the `supabase_utils` delegation tests (3 failures or errors): each failed on the planned assertion, none on an import or syntax fault.
- **Plan commit ledger not persisted.** The sandbox refused writes into the git directory (`gsd-plan-head-before-01-01`), so the base was held by hand: `639964a8aaad1a64e5b3404b7349fb08da646e00`. `commits: 5` is measured with `git rev-list --count` from that base to `81887a2`.
- **Pin guard run as split commands.** The tool refused the compound guard script, so the root pin was checked by comparing `git rev-parse --show-toplevel` with the pinned path before every write batch and commit (always equal). The branch is `feature/dashboard`, as dispatched for sequential execution; the `agent-*` branch rule for isolated parallel worktrees was not applied.
- **Behaviour change for developers.** `manage.py runserver` now needs `DJANGO_DEBUG=1` or `DJANGO_SECRET_KEY` (and the repo-root `.env` must hold `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY`). The README that explains this is plan 01-09.

## Flagged for the owner (from the plan)

- Check the deployed host's environment before deploying: a host that sets only `SUPABASE_KEY` now stops at start-up.
- The cache and lock are per process: correct for one worker with several threads; several workers multiply database requests by the worker count (documented in plan 01-09).
- `requests` timeouts bound each socket wait, not the total time; a slow-drip answer can exceed about 5 s. A runserver auto-reload empties the cache.

## User Setup Required

None - no external service configuration required.

## Known Stubs

None that block this plan's goal. `states.py` and `formatting.py` are intentionally thin and are completed by plan 01-04 (reasons, malformed rows, age phrase, `current_until_display`, `announce` wording). In the payload, `current_until_display` is `None` and `announce` is a plain sentence until then.

## Threat Flags

None. The new endpoint `GET /api/ratings/` and the start-up checks are the surfaces named in the plan's threat model (T-01-01 to T-01-06); no package was installed.

## Next Phase Readiness

- Plans 01-03 onward can import `dlrcore.datalayer`, `dlrcore.states`, `dlrcore.formatting`, `dlrcore.payload` and call `/api/ratings/`.
- Plan 01-04 completes `states.py`, `formatting.py` and the payload strings; the `Plan 01-02` wave-1 work (requirements, untracked build files) is untouched.
- Quick suite: `cd frontend && .venv/bin/python manage.py test dlrcore homepage --exclude-tag browser` runs 69 tests, OK.

## Self-Check: PASSED

All 16 files exist on disk; commits 53c54c4, e034bbf, 31368d2, e4a96e1 and 81887a2 are ancestors of HEAD.

---
*Phase: 01-foundation-and-fail-safe*
*Completed: 2026-11-26*
