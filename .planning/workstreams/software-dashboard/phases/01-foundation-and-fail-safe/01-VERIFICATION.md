---
phase: 01-foundation-and-fail-safe
verified: 2026-11-28T07:30:00Z
status: human_needed
score: 9/9 must-haves verified
covered_files:
  - .planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-01-PLAN.md
  - .planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-01-SUMMARY.md
  - .planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-02-PLAN.md
  - .planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-02-SUMMARY.md
  - .planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-03-PLAN.md
  - .planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-03-SUMMARY.md
  - .planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-04-PLAN.md
  - .planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-04-SUMMARY.md
  - .planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-05-PLAN.md
  - .planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-05-SUMMARY.md
  - .planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-06-PLAN.md
  - .planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-06-SUMMARY.md
  - .planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-07-PLAN.md
  - .planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-07-SUMMARY.md
  - .planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-08-PLAN.md
  - .planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-08-SUMMARY.md
  - .planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-09-PLAN.md
  - .planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-09-SUMMARY.md
  - .planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-10-PLAN.md
  - .planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-10-SUMMARY.md
  - .planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-11-PLAN.md
  - .planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-11-SUMMARY.md
  - .planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-12-PLAN.md
  - .planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-12-SUMMARY.md
  - frontend/README.md
  - frontend/dlrcore/datalayer.py
  - frontend/dlrcore/formatting.py
  - frontend/dlrcore/payload.py
  - frontend/dlrcore/states.py
  - frontend/dlrcore/static/dlrcore/live.js
  - frontend/dlrcore/supabase.py
  - frontend/dlrcore/templates/dlrcore/base.html
  - frontend/dlrcore/tests/slow_db.py
  - frontend/dlrcore/tests/test_extreme_values.py
  - frontend/dlrcore/tests/test_live_browser.py
  - frontend/dlrcore/tests/test_page_time_bound.py
  - frontend/dlrcore/views.py
  - frontend/frontend/settings.py
  - frontend/homepage/views.py
covered_digest: "v3:sha256:e9f3c0ca53e830c5c3751c9bdf99f5ee8e0906de8678c4e9ecdbb95f9eaf055e"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 7/9
  gaps_closed:
    - "decide_state decides every row the database can send and never raises for any dict input (truth 8; plan 01-10)"
    - "UI-18: a page shows values or an explicit state within 5 seconds, a refresh within 10 seconds, proved by tests with a slow database (truth 9; plans 01-11, 01-12)"
  gaps_remaining: []
  regressions: []
deferred: []
behavior_unverified_items: []
coincidental_reliance_items: []
human_verification:
  - test: "WR-01 owner decision: a computer that suspends with the tab still visible"
    expected: "A recorded choice next to the existing sleep decision: accept and document the visible-tab case in the README, or close it (treat every failed refresh as late, or treat a late 15 s tick as a wake signal)"
    why_human: "It trades a false Data late during an outage against a stale card that looks current. The owner chose the conservative sleep rule at plan 01-03; the visible-tab case is new and cannot be proved without a real suspend."
  - test: "WR-05: decide whether to fix now or accept (applyPayload / showUnavailable have no per-card containment; fetchOnce cleanup runs after .catch)"
    expected: "Either a small fix (set payload and baseline after the card loop with per-card try/catch; move the cleanup into .finally) or a recorded acceptance"
    why_human: "Not reachable with the server's current output. It is a robustness gap of the same class as the closed WR-02, so whether it is worth closing in Phase 1 is a scope decision."
  - test: "Layout backstops E1, E6, E7 (UI-SPEC): Home at 1366 by 768 and 768 wide with the database banner, Forecast at 390 by 844, a card with a three-line Reason block"
    expected: "Banner moves nothing at 1024 and wider; Forecast table scrolls inside its wrapper with vertical page scroll only; a third reason line extends the panel downward only"
    why_human: "Visual judgement. Screenshots exist in 01-05-screenshots/ and 01-06-screenshots/; layout-shift tests pass, the E7 three-line case and the 768 px banner were not judged by a person."
  - test: "DATA-06 and DATA-07 code review: read states.py, payload.py, homepage/views.py and live.js for any combination of two cities' values and any rating arithmetic beyond whole percent and amps display"
    expected: "None"
    why_human: "The AST and grep tests approximate the absence of arithmetic; they cannot prove it. This verifier's read found none."
  - test: "FOUNDATION-INTERFACE.md sufficiency: have someone from the dashboard-detail workstream build one call against the document without asking questions"
    expected: "Nothing is missing (IN-04 mismatch is now corrected in the document)"
    why_human: "Only a reader without the context can say whether it is enough."
---

# Phase 1: Foundation and fail-safe Verification Report (re-verification)

**Phase Goal:** Every page reads the database through one data layer that obeys the contract, decides each city's state by one set of rules, never crashes on a database error, and keeps ages and Data late correct in the browser between server responses.
**Verified:** 2026-11-28
**Status:** human_needed
**Re-verification:** Yes, after gap closure plans 01-10, 01-11 and 01-12

## Summary

Both gaps from the first verification are closed, and I confirmed that by running the code, not by reading the summaries.

- **Truth 8 (never raises):** a 186-case probe of `decide_state` with absurd numbers, NaN, infinities, tiny values, negative values and out-of-range or garbage timestamps, over an ok row, an exhausted-fallback row and a no-static fallback row, raised nothing. The page, `/api/ratings/` and Forecast level tests in `test_extreme_values.py` pass.
- **Truth 9 (UI-18):** I ran my own slow database (the repo's `SlowDatabase` helper, production timeouts, no test overrides) and timed the test client. Silent for 7 s: page 3.06 s, API 3.00 s. Trickling body: 3.51 s for both. Trickling headers: 3.51 s and 3.50 s. All HTTP 200 with the Loading or Data unavailable state, all under 5 s. The first verification measured 5.00 s on the same silent case. The 10 s refresh half is `ABORT_MS = 10000` in `live.js` plus `UI18RefreshTimeTests`.
- The full suite at HEAD: `manage.py test dlrcore homepage`, **421 tests OK in 58 s**, including the real-Chromium browser tests (matches the orchestrator's figure).

No truth fails. Status is `human_needed`, not `passed`, because the human-only checks from the first report are still open and the re-review adds two warnings that need an owner decision (WR-01, WR-05).

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | SC1: key in `apikey` header only, from `SUPABASE_PUBLISHABLE_KEY`; no `Authorization`; missing key stops start-up with a clear message | VERIFIED | Regression check. `settings.py` raises `ImproperlyConfigured` naming the variable (I hit it myself: "DJANGO_SECRET_KEY is not set..."); `supabase.py` unchanged in header handling; wire-level and subprocess tests pass in the 421. |
| 2 | SC2: one function decides the state in ch. 5.2 order, with fixture tests per state including a fresh fallback row | VERIFIED | `states.decide_state(key, row, elapsed_s, *, never_had_data)` is the only decider; `test_states.py` and `fixtures.py` pass. |
| 3 | SC3: a database error or an absent city shows an explicit state, never a crash and never a fallback label | VERIFIED | Failure matrix plus extreme-row tests; my timing probe shows silent and trickling databases give 200 with an explicit state. |
| 4 | SC4: offline, a card past 90 minutes turns Data late within one minute; a wrong desktop clock changes nothing | VERIFIED (sleep caveat, see WR-01) | `live.js` uses `performance.now()` only (no `new Date` or `Date.now` hit in my grep); `TICK_MS = 15000`; offline-flip and wrong-clock browser tests pass. The ticker is now rescheduled in `finally` (live.js 342-354). |
| 5 | SC5: one shared server cache; at most one database request per endpoint per 60 s | VERIFIED (single process) | `datalayer.py` unchanged by gap closure; its tests pass; one-process assumption documented in README. |
| 6 | SC6: History and Forecast crashes fixed, debug output gone, no committed secret | VERIFIED | No `print(` in non-test code (grep empty); `git ls-files` shows no `db.sqlite3`, `.pyc` or `.env` under `frontend`; hygiene and no-secret tests pass. |
| 7 | SC7: ISO 9241 traceability list exists and ch. 7 states the server-plus-script design (OD-2) | VERIFIED | Regression: `test_traceability.py` and `test_docs.py` pass. The earlier 4 != 1 ROADMAP mention failure noted in `deferred-items.md` is fixed (b575e12, counts on Requirements lines only); the suite is green. |
| 8 | Plan 01-04: `decide_state` decides every row the database can send and never raises for any dict input | VERIFIED (was FAILED) | `MAGNITUDE_LIMIT = 10**9` in `formatting.py`, applied in `_usable`, `_to_decimal`, `states._number` and `_outlook_rows`; `central_*_display` return None on `OverflowError`; `whole_percent` catches `ArithmeticError`; `payload._city_entry` contains one city's failure and falls back to `decide_state(key, None, ...)`. My probe: 186 cases, 0 raises (fields `rating_amps`, `static_rating_amps`, `age_minutes`, `normal_rating_amps`, `forecast_amps` x 11 bad numbers; `valid_time` x 7 bad times; 3 base rows). The five inputs that raised in the first verification now return safe states. |
| 9 | UI-18: page shows values or an explicit state within 5 s, a refresh within 10 s, proved by a slow-database test | VERIFIED (was FAILED, partial) | `SUPABASE_DEADLINE_S = 3.5` with `supabase.fetch` joining a daemon worker for the deadline (`supabase.py` 79-104); `SUPABASE_TIMEOUT = (3.05, 3.0)`. Independently measured: 3.00 to 3.51 s across silent, trickle-body and trickle-headers for the page and the API. Tests named `test_ui_18_*` in `test_page_time_bound.py` (page, API, Forecast, History, cached values, two viewers, back-off, configuration margin) and `UI18RefreshTimeTests` (10 s abort, both the banner and the first-fetch Data unavailable case) all pass. UI-18 is now in plan 01-11 and 01-12 frontmatter and ticked in REQUIREMENTS.md. |
| 10 | Plan 01-12 (WR-04): a Loading card whose first browser fetch fails shows the server's Data unavailable entry and the never-had-data banner | VERIFIED | `showUnavailable()` (live.js 455-476) called from the `payload === null` branch (546-549); `dlr-unavailable-payload` embedded by `base.html`; `LoadingFailureTests` pass. |
| 11 | Plan 01-12 (WR-02): one throw in a tick cannot stop the late flip, and one payload check guards the initial payload and every answer | VERIFIED | `scheduleTick` reschedules in `finally`; `validPayload` (425-451) requires numeric `late_in_s`, `late.state` and an entry for every `[data-city]` card; the browser tests that inject a throwing tick pass. Residual: WR-05, same class in other paths (warning below). |

**Score:** 9/9 must-haves verified. Rows 10 and 11 are plan-level truths added by the gap-closure plans and are not in the score denominator; both hold. (0 present, behavior-unverified.)

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `frontend/dlrcore/formatting.py` | Total formatters, magnitude bound | VERIFIED | Read in full: `_usable` chained comparison before any float call, `quantize` only on bounded Decimals. |
| `frontend/dlrcore/states.py` | One total state function | VERIFIED | Wired from `payload._city_entry`; probe clean. |
| `frontend/dlrcore/payload.py` | Per-city containment, `build_unavailable_payload` | VERIFIED | Used by `/api/ratings/`, every city page and the embedded fallback. |
| `frontend/dlrcore/supabase.py` | Total 3.5 s deadline | VERIFIED | Daemon worker joined for `SUPABASE_DEADLINE_S`; error re-raised as a fresh kind-only `UpstreamError`. |
| `frontend/dlrcore/static/dlrcore/live.js` | Ticker, banners, payload check, unavailable fallback | VERIFIED with warning | WR-01 and WR-05 below. |
| `frontend/dlrcore/tests/slow_db.py`, `test_page_time_bound.py`, `test_extreme_values.py` | Gap-proving tests | VERIFIED | Real: they drive a live local server and the Django client; I reproduced their timing independently. |
| `frontend/homepage/views.py` | Forecast contained per row | VERIFIED | `_outlook_rows` bounded and contained. |
| `FOUNDATION-INTERFACE.md`, `frontend/README.md` | State the 3.5 s wait, the corrected late variant | VERIFIED | README line 131 states 3.5 s and ties it to `SUPABASE_DEADLINE_S`; `test_docs.py` pins it. See IN-06 for one inaccurate sentence (README line 140). |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `datalayer` | `supabase.fetch` | module call, now bounded by the deadline | WIRED | Timeout kind raised at the deadline drives `timed_out` and the 60 s back-off. |
| `payload.build_payload` | `states.decide_state` | `_city_entry` with containment | WIRED | One call per city, failure falls back for that city only. |
| `base.html` | `live.js` | `dlr-unavailable-payload`, initial payload, `data-api-url` | WIRED | Script reads the embedded fallback and checks it with `validPayload`. |
| `live.js` | `/api/ratings/` | `fetchOnce`, `ABORT_MS = 10000` | WIRED | Abort tested at 10 s. |
| `homepage/views.py` | `datalayer.get_*` | direct import | WIRED | Only database path for pages. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| City panel | `city` entry | `get_latest_ratings` to `supabase.fetch` to `decide_state` | Yes | FLOWING |
| Forecast table | `rows` | `get_day_ahead_upcoming` to `_outlook_rows` | Yes | FLOWING |
| Script ages | `payload.cities[].age_s`, `late_in_s` | `/api/ratings/` or embedded payloads | Yes | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Full suite incl. Chromium | `.venv/bin/python manage.py test dlrcore homepage` (in `frontend/`) | 421 tests OK, 58.2 s | PASS |
| `decide_state` never raises | probe of 186 extreme or garbage inputs | 0 raises | PASS |
| Page/API time under a silent 7 s database | own probe, production timeouts | 3.06 s page, 3.00 s API, HTTP 200, explicit state | PASS (was 5.00 s) |
| Page/API time under a trickling body | same | 3.51 s, 3.51 s | PASS |
| Page/API time under trickling headers | same | 3.51 s, 3.50 s | PASS |

### Probe Execution

Step 7c: SKIPPED. The plans declare no `probe-*.sh` scripts and none exist for this phase.

### Requirements Coverage

Every ID on the ROADMAP Phase 1 line appears in at least one plan's `requirements:` frontmatter (checked per plan, not by text search). No orphans.

| Requirement | Source Plan | Status | Evidence |
|-------------|-------------|--------|----------|
| DATA-01 | 01-01, 01-09 | SATISFIED | `apikey` only; wire-level tests |
| DATA-02 | 01-01, 01-07, 01-08 | SATISFIED | ten columns, 120 s poll tests |
| DATA-05 | 01-01, 01-07, 01-08 | SATISFIED | 60 s back-off tests; no `assert_fresh` |
| DATA-06 | 01-04 | SATISFIED | single-row signature; `test_no_cross_city`; human review item |
| DATA-07 | 01-04, 01-07, 01-10, 01-12 | SATISFIED | `test_script_static`; human review item |
| DATA-08 | 01-04 | SATISFIED | unknown-column tests |
| STA-02 | 01-04, 01-05, 01-07, 01-10 | SATISFIED | late tests; extreme rating gives Data late with the normal rating |
| STA-03 | 01-04, 01-05, 01-06 | SATISFIED | fallback page and reason block tests |
| FRESH-02 | 01-03, 01-04, 01-07, 01-08, 01-10, 01-12 | SATISFIED (WR-01 caveat) | offline flip, wrong-clock tests; ticker survives exceptions |
| UI-04 | 01-05, 01-07 | SATISFIED | no-layout-shift tests |
| UI-13 | 01-05, 01-07, 01-08, 01-11, 01-12 | SATISFIED | Loading tests; Loading with failed first fetch now resolves to Data unavailable |
| UI-14 | 01-05, 01-07, 01-08, 01-12 | SATISFIED | database banner, ageing under banner |
| UI-15 | 01-04, 01-05, 01-08 | SATISFIED | missing-city tests |
| UI-18 | 01-11, 01-12 | SATISFIED | page 3.0 to 3.5 s measured, refresh abort at 10 s tested, tests named UI-18 |
| SW-F11 (PRD) | 01-03, 01-08 | SATISFIED | traceability list and consistency tests |
| SW-NF1 (PRD) | 01-01, 01-04 to 01-07, 01-10 to 01-12 | SATISFIED | failure matrix, extreme rows, deadline |
| SW-NF6 (PRD) | 01-01, 01-02, 01-06, 01-09 | SATISFIED | hygiene, settings, no-secret tests |

Bookkeeping note (not a code gap): in `REQUIREMENTS.md` the checkboxes for STA-03, UI-04, UI-15, DATA-01, DATA-02, DATA-05, DATA-06 and DATA-08 are still `[ ]`, and ROADMAP.md still shows Phase 1 as `[ ]`. The orchestrator should tick them at phase completion. Evidence above supports every one.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `frontend/dlrcore/static/dlrcore/live.js` | 479-512, 455-476 | `applyPayload` sets `baseline` and `payload` before writing any card and has no per-card containment; `showUnavailable` likewise | Warning (WR-05) | A throw on card N could pair new ages with old card text |
| `frontend/dlrcore/static/dlrcore/live.js` | 545-562 | `fetchOnce` cleanup (`clearTimeout`, `inFlight = null`, `lateOnFail = false`) is a `.then` after `.catch`; a throw inside the `.catch` skips it and leaves a rejected `inFlight`, ending refresh for good | Warning (WR-05) | Not reachable with the server's current output |
| `frontend/dlrcore/static/dlrcore/live.js` | 588-612 | `lateOnFail` set only in `resume()` | Warning (WR-01) | Visible-tab suspend not covered; owner decision pending |
| `frontend/dlrcore/supabase.py` / `README.md` | 79-104 / 140 | README says an abandoned worker ends when the database closes or "its own wait runs out"; a trickling server keeps it alive | Info (IN-06) | One thread and socket per endpoint per back-off while a database trickles |
| `frontend/dlrcore/states.py`, `formatting.py` | 249-258, 58-63 | rating at or below zero, or rounding to 0 A, shown as a normal figure | Info (IN-07) | Upstream gate G4 makes it unlikely |
| `frontend/dlrcore/static/dlrcore/live.js` | 425-451 | `validPayload` does not check the wording fields | Info (IN-08) | Only a future schema change or a rewriting proxy |
| IN-01, IN-02, IN-03, IN-05 | various | carried forward from the review | Info | see `01-REVIEW.md` |

No `TBD`, `FIXME` or `XXX` in non-test application code (grep over `dlrcore`, `homepage`, `frontend`), and no `print(` outside tests.

### Human Verification Required

See the `human_verification` list in the frontmatter. In short:

1. **WR-01 owner decision** (sleep with a visible tab).
2. **WR-05** fix-or-accept (JS containment in `applyPayload`, `showUnavailable`, `fetchOnce`).
3. **Layout backstops E1, E6, E7** (visual).
4. **DATA-06 and DATA-07 code review** (absence of cross-city and rating arithmetic).
5. **FOUNDATION-INTERFACE.md sufficiency** for the dashboard-detail reader.

### Gaps Summary

No gaps. The two previously failed truths now hold under independent reproduction: extreme rows no longer raise, and the page answers within 3.6 s even when the database is silent or trickles. WR-02, WR-03, WR-04 and IN-04 from the first report are resolved in code and in tests.

What remains is owner judgement, not missing implementation. The one item I would close before the dashboard-detail workstream builds on `live.js` is WR-05, because it is the same defect class as the closed WR-02 and the fix is a few lines (move the `payload` and `baseline` assignment after the per-card loop with a per-card `try/catch`, and make the `fetchOnce` cleanup a `.finally`). WR-01 needs the owner's recorded choice either way.

---

_Verified: 2026-11-28_
_Verifier: Claude (gsd-verifier)_
