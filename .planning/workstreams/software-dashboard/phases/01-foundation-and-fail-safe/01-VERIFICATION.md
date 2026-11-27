---
phase: 01-foundation-and-fail-safe
verified: 2026-11-27T07:00:00Z
status: gaps_found
score: 7/9 must-haves verified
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
  - frontend/dlrcore/datalayer.py
  - frontend/dlrcore/formatting.py
  - frontend/dlrcore/payload.py
  - frontend/dlrcore/states.py
  - frontend/dlrcore/static/dlrcore/live.js
  - frontend/dlrcore/supabase.py
  - frontend/dlrcore/views.py
  - frontend/frontend/settings.py
  - frontend/homepage/views.py
covered_digest: "v3:sha256:4fe52f6c715fae1ff87311eded06be576229872b8aa98b61312945e22eccfb67"
behavior_unverified: 0
overrides_applied: 0
gaps:
  - truth: "decide_state decides every row the database can send and never raises for any dict input (plan 01-04 Task 2; states.py docstring; datalayer 'a read must never take a page down')"
    status: failed
    reason: "Reproduced in this verification: a numeric field of absurd magnitude or an out-of-range timestamp in ONE row raises out of decide_state / the formatting helpers. rating_amps=1e29 and static_rating_amps=1e29 raise decimal.InvalidOperation (amps_display / whole_percent call Decimal.quantize); age_minutes=1e308 raises OverflowError (age*60 -> inf -> math.floor); valid_time='9999-12-31T23:59:59Z' raises OverflowError (valid_time + timedelta). build_payload has no per-city containment, so the exception escapes the view: one bad row 500s /api/ratings/ and every city page, for all four cities. The forecast page has the same exposure through amps_display in _outlook_rows. This contradicts the phase goal clause 'never crashes on a database error' at its widest reading (a malformed row is a database fault) and the plan's own 'never raise for any dict input'. Realistic database errors (timeout, connection, HTTP, bad JSON, wrong shape, null, missing, non-numeric, NaN/inf fields) ARE contained and tested; only finite-but-extreme values and extreme timestamps escape. Likelihood is low (rating_amps is bounded by gate G4, age_minutes and valid_time are database-computed), blast radius is every city."
    artifacts:
      - path: "frontend/dlrcore/formatting.py"
        issue: "amps_display (line 45) and whole_percent (line 51) call Decimal.quantize with no bound on magnitude; central_time_display / _central can raise OverflowError for extreme years"
      - path: "frontend/dlrcore/states.py"
        issue: "_number accepts any finite float; age_minutes*60 can overflow to inf then math.floor(inf) raises (lines 220-223); valid_time + timedelta (line 252) can overflow"
      - path: "frontend/dlrcore/payload.py"
        issue: "_city_entry / build_payload (lines 50-73, 112-123) have no per-city try/except, so one city's failure takes down the whole payload and every page"
      - path: "frontend/homepage/views.py"
        issue: "_outlook_rows (lines 90-98) formats forecast values with no containment"
    missing:
      - "Bound _number to a sane magnitude (for example abs(value) < 1e9) so quantize and the age arithmetic cannot overflow"
      - "Guard valid_time + timedelta and central_time_display(until) against OverflowError"
      - "Contain failures per city in payload._city_entry (fall back to decide_state(key, None, ...) = Data late) and per row in _outlook_rows"
      - "Add tests with 1e300, 1e308 and 9999-12-31T23:59:59Z for the page, /api/ratings/ and the forecast page"
      - "Or accept as a documented residual risk with an override (see Gaps Summary)"
  - truth: "UI-18: a page shows its values or an explicit state within 5 seconds, and a refresh does the same within 10 seconds, proved by a test with a slow database (ROADMAP Phase 1 requirement; DASHBOARD-REQUIREMENTS.md ch. 6.8 'Done when')"
    status: partial
    reason: "No test names UI-18 or times a slow-database page against 5 s; REQUIREMENTS.md still has UI-18 unchecked and no plan frontmatter lists it, so it is an orphaned requirement. The 10 s refresh half is met: live.js aborts at ABORT_MS=10000 and test_no_answer_for_ten_seconds_shows_the_server_banner (test_live_browser.py:240) passes. The 5 s page half is not guaranteed: SUPABASE_TIMEOUT = (3.05, 5.0) is a connect timeout plus a PER-READ timeout, so the server render can wait up to about 8 s (3.05 s connect then 5.0 s read), and frontend/README.md line 138 itself says a slow trickle can take longer than 5 s in total. Measured here with a local server that delays its answer 7 s: datalayer.get_latest_ratings() returned after 5.00 s (timed_out=True), so the page response leaves at 5.00 s plus template time, not within 5 s. The Loading or Data unavailable state is the right one but arrives at or past the stated threshold, and nothing pins it."
    artifacts:
      - path: "frontend/frontend/settings.py"
        issue: "SUPABASE_TIMEOUT = (3.05, 5.0) bounds each wait, not the whole page render, so the 5 s page threshold is not enforced (worst case about 8 s)"
      - path: "frontend/dlrcore/tests/test_datalayer.py"
        issue: "no test names UI-18 or measures the page render against 5 s"
    missing:
      - "Make the page-render read finish under 5 s with margin (for example a (2.0, 3.5) timeout, or a total deadline), or change the stated page threshold with the owner"
      - "Add a test that names UI-18: a slow local database server, page response timed against 5 s, Loading or Data unavailable shown; and one that names UI-18 for the 10 s refresh abort"
      - "Tick UI-18 in REQUIREMENTS.md and add it to a plan's requirements frontmatter once proved"
deferred: []
behavior_unverified_items: []
coincidental_reliance_items: []
---

# Phase 1: Foundation and fail-safe Verification Report

**Phase Goal:** Every page reads the database through one data layer that obeys the contract, decides each city's state by one set of rules, never crashes on a database error, and keeps ages and Data late correct in the browser between server responses.
**Verified:** 2026-11-27
**Status:** gaps_found
**Re-verification:** No, initial verification

## Summary

The foundation is real and well tested. The quick suite runs 335 tests green and the 28 browser tests run green here (the orchestrator reports 363 for the full run). One data layer, one state function and one script are in place and wired, and the contract rules (apikey only, 60 s back-off, one request per endpoint) hold at wire level.

Two gaps stop a clean pass:

1. **UI-18 is not proved.** The requirement is orphaned (in no plan's frontmatter, unchecked, no test naming it) and the 5 s page bound is not enforced.
2. **"Never crashes" is false for extreme values** in one row. I reproduced it independently. It is a real defect and it is cheap to fix, but it is a low-likelihood input.

I judged review findings WR-01, WR-02 and WR-04 as warnings, not failed truths. See the section below.

## Goal Achievement

### Observable Truths

ROADMAP Phase 1 success criteria (the contract), then plan-level and requirement-level truths that add scope.

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | SC1: key in `apikey` header only, from `SUPABASE_PUBLISHABLE_KEY`; no `Authorization`; missing key stops start-up with a clear message | VERIFIED | `supabase.py:41-45` builds only `apikey` and `Accept`, `trust_env = False` (no netrc). `settings.py:25-47` raises `ImproperlyConfigured` naming the variable, never its value. No `Authorization`, `SUPABASE_KEY` or `django-insecure` literal in non-test code (grep). Wire-level tests in `test_supabase.py`, subprocess tests in `test_settings.py`, all green. |
| 2 | SC2: one function decides the state in ch. 5.2 order, with fixture tests for each state including a fallback row that is not stale | VERIFIED | `states.decide_state` (single row signature, so DATA-06 is structural) orders never_had_data, no row, stale/late, fallback, ok. `test_states.py` and `fixtures.py` cover each state and the fresh fallback; green. |
| 3 | SC3: a database error or an absent city shows an explicit state, never a crash and never a fallback label | VERIFIED (for database errors and absent cities) | `FailureMatrixTests` (timeout, connection, HTTP, bad JSON, non-list, empty, missing city) all return 200 with Data unavailable or Data late. History and Forecast have their own never-crash tests. Extreme-value rows are the separate failed truth below. |
| 4 | SC4: offline, a card past 90 minutes turns Data late within one minute; a wrong desktop clock changes no state or age | VERIFIED | `live.js` uses `performance.now()` only (no `Date`; `test_script_static`). `test_card_turns_late_offline`, `test_two_hours_ahead`, `test_two_hours_behind` pass in real Chromium here. 15 s tick gives flip within one minute. Sleep residual risk is a warning (WR-01). |
| 5 | SC5: one shared server cache; at most one database request per endpoint per 60 s however many tabs | VERIFIED (single process) | `datalayer._cached_read`: 120 s TTL, per-endpoint lock, 60 s back-off after failure; tests for 10 simultaneous readers, back-off at 59/60 s, independent endpoints. Cache is `LocMemCache`, per process; README line 131 documents the one-process assumption and the open hosting question. |
| 6 | SC6: History and Forecast crashes fixed, debug output gone, no committed secret | VERIFIED | No `print(` in non-test code (grep); `db.sqlite3` and `.pyc` untracked (`git ls-files` empty for them); old `supabase_utils` and `functional_tests` gone; settings read key and secret from the environment and `DEBUG` defaults false. `test_hygiene`, `test_settings`, `test_no_secret_in_output` green. |
| 7 | SC7: ISO 9241 traceability list exists and ch. 7 states the server-plus-script design (OD-2) | VERIFIED | `docs/ISO-9241-TRACEABILITY.md` (173 lines) with owner decisions recorded; DASHBOARD-REQUIREMENTS.md OD-2 row and ch. 7 describe Django plus shared cache plus 2-minute script refresh; `test_traceability.py` and `test_docs.py` tie the text to the code and pass. |
| 8 | Plan 01-04: `decide_state` decides every row the database can send and never raises for any dict input | FAILED | See Gaps: reproduced `InvalidOperation` and `OverflowError` for `rating_amps=1e29`, `static_rating_amps=1e29`, `age_minutes=1e308`, `valid_time=9999-12-31T23:59:59Z`. Probe output: `rating 1e29 RAISES InvalidOperation`, `age 1e308 RAISES OverflowError`, `valid 9999 RAISES OverflowError`, `normal 1e29 RAISES InvalidOperation`, `normal 1e29 fallback RAISES InvalidOperation`. |
| 9 | UI-18: page shows values or an explicit state within 5 s, a refresh within 10 s | FAILED (partial) | Refresh half met and tested (10 s abort). Page half is not enforced (worst case about 8 s) and no test names UI-18; measured 5.00 s against a 7 s slow server. See Gaps. |

**Score:** 7/9 truths verified (0 present, behavior-unverified)

### How I weighed the review findings

| Finding | Judgement | Reasoning |
|---------|-----------|-----------|
| WR-03 (extreme values 500 the pages) | GAP (truth 8, failed) | I reproduced it. It contradicts the plan's own "never raise for any dict input" and the module docstring, and one row takes down all four cities. Low likelihood (G4 bounds `rating_amps`; the database computes `age_minutes` and `valid_time`), small fix. The owner can instead accept it with an override. |
| WR-01 (sleep with a visible tab) | WARNING, owner decision requested | The owner chose the conservative sleep rule at plan 01-03, and the traceability list's Residual risks section already admits a Mac that sleeps and wakes with no network can show a stale age until the network returns. SC4 as written (offline flip, wrong clock) is proved. What is new in WR-01 is the specific case of a wake with the tab still visible and no `visibilitychange`; the README documents only the hidden-then-visible case. The code could not be proved or disproved without a real suspend, so this is not a failed truth. Cheap mitigation: treat any failed refresh as late, or add the case to the README and the owner decision record. |
| WR-02 (`tick()` exception stops the ticker; initial payload not validated) | WARNING | Not reachable with the current server, which always emits four well-formed entries. It is a robustness gap in the script that implements the first safety rule; the `try/finally` fix is two lines. |
| WR-04 (Loading card stays Loading when the first browser fetch fails) | WARNING | Needs a compound failure (the server's first read timed out, then the browser cannot reach Django). No number is shown, so nothing looks current, and UI-13 (Loading with no numbers) holds. But the card never resolves to an explicit state, and the banner says "Ratings below are from the last successful update" when none was shown. That partly misses SC3's spirit and UI-14's wording. Fix with the `payload === null` branch. |
| IN-01 to IN-05 | INFO, no effect on the verdict | IN-04 (document says `data_unavailable`, code returns `data_late`) is a documentation or code mismatch worth closing together with the FOUNDATION-INTERFACE.md check below. |

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `frontend/dlrcore/supabase.py` | One client, apikey only | VERIFIED | 66 lines; the only module importing `requests`; errors carry a kind only |
| `frontend/dlrcore/datalayer.py` | Cached reads, back-off, single flight | VERIFIED | 205 lines, wired from `views.py` and `homepage/views.py` |
| `frontend/dlrcore/states.py` | One state function | VERIFIED with gap | Wired from `payload.py`; fails for extreme values (truth 8) |
| `frontend/dlrcore/formatting.py` | Display formatting | VERIFIED with gap | Used by states, payload, forecast; unbounded `quantize` |
| `frontend/dlrcore/payload.py` | Schema 1 payload | VERIFIED with gap | Used by `/api/ratings/` and every city page; no per-city containment |
| `frontend/dlrcore/static/dlrcore/live.js` | Script for age, Data late, refresh | VERIFIED | 558 lines; loaded by `base.html`; 28 browser tests pass |
| `frontend/dlrcore/templates/dlrcore/_city_panel.html`, `_banner.html`, `base.html` | Shared shell, banners | VERIFIED | Rendered by home, history; asserted by page tests |
| `frontend/homepage/views.py` | Home, History, Forecast pages | VERIFIED | All three read through the data layer; every failure answers 200 |
| `.planning/workstreams/software-dashboard/docs/ISO-9241-TRACEABILITY.md` | Traceability list | VERIFIED | 173 lines, consistency test passes |
| `.planning/workstreams/software-dashboard/docs/FOUNDATION-INTERFACE.md` | Interface contract for dashboard-detail | VERIFIED (exists, tested) | 428 lines; `test_interface_doc.py` passes. Sufficiency for a new reader is a human judgement (below) |
| `frontend/README.md`, `docs/integration/software-team-handoff.md` | README, key handling | VERIFIED | Process model, timeouts and sleep limitation documented honestly |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `homepage/views.py` | `datalayer.get_latest_ratings` / `get_day_ahead_upcoming` | direct import | WIRED | the only database path for pages |
| `datalayer` | `supabase.fetch` | `supabase.fetch(...)` call through the module | WIRED | patched by tests through the module attribute |
| `payload.build_payload` | `states.decide_state` | `_city_entry` | WIRED | one call per city |
| `dlrcore/views.ratings_json` | `build_payload(get_latest_ratings())` | `/api/ratings/` route in `frontend/urls.py` | WIRED | GET only, `never_cache` |
| `live.js` | `/api/ratings/` | `data-api-url` on `main[data-live-root]` | WIRED | fetch, abort at 10 s, chained 120 s timer, 60 s floor |
| `live.js` | page cards | `data-city`, `data-slot` hooks | WIRED | panel hooks asserted in `LiveHooksTests` |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| City panel | `city` (state, headline, amps, age) | `get_latest_ratings` to `supabase.fetch` to `decide_state` | Yes (database rows through one cache; fixtures stand in under test) | FLOWING |
| Forecast table | `rows` | `get_day_ahead_upcoming` to `_outlook_rows` | Yes | FLOWING |
| Script ages | `payload.cities[].age_s`, `late_in_s` | `/api/ratings/` or the embedded initial payload | Yes | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Quick suite | `manage.py test dlrcore homepage --exclude-tag browser` | 335 tests OK | PASS |
| Browser suite (real Chromium) | `manage.py test dlrcore --tag browser` | 28 tests OK | PASS |
| `decide_state` with extreme values | read-only probe, five inputs | all five raise (`InvalidOperation` or `OverflowError`) | FAIL (gap) |
| Page wait on a 7 s slow database | local delaying server, `get_latest_ratings()` | returned at 5.00 s, `timed_out=True` | FAIL against the 5 s page threshold (gap) |

### Probe Execution

Step 7c: SKIPPED. The plans declare no `probe-*.sh` scripts and none exist for this phase.

### Requirements Coverage

Every ID on the ROADMAP Phase 1 line was cross-checked against the plan frontmatter and REQUIREMENTS.md.

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| DATA-01 | 01-01, 01-09 | Publishable key, `apikey` header | SATISFIED | `supabase.py`; wire-level tests |
| DATA-02 | 01-01, 01-07, 01-08 | Ten columns, 2 minute reads | SATISFIED | `LATEST_SELECT`; `test_latest_request_is_exactly_the_ten_columns_ordered_by_city`; 120 s poll test |
| DATA-05 | 01-01, 01-07, 01-08 | 60 s floor, no `assert_fresh` | SATISFIED | back-off tests; `test_no_application_file_names_the_rpc_call` |
| DATA-06 | 01-04 | No cross-city combination | SATISFIED | single-row signature; `test_no_cross_city` (AST); human code review item below |
| DATA-07 | 01-04, 01-07 | No rating arithmetic beyond display | SATISFIED | `test_script_static`; human code review item below |
| DATA-08 | 01-04 | Unknown columns ignored | SATISFIED | `UnknownColumnTests`, `test_states` |
| STA-02 | 01-04, 01-05 | Data late shows the normal rating only | SATISFIED | 91-minute and no-row tests; `test_card_turns_late_offline` asserts the weather value is absent |
| STA-03 | 01-04, 01-05, 01-06 | Normal rating in use with reasons, neutral style | SATISFIED | `FallbackPageTests`, `ReasonBlockTests` |
| FRESH-02 | 01-04, 01-07, 01-08 | Age counts without the desktop clock; Data late on time offline | SATISFIED (sleep caveat, WR-01) | `LateFlipOfflineTests`, `WrongClockTests` |
| UI-04 | 01-05, 01-07 | In place; no layout shift or counting animation | SATISFIED | `test_a_refresh_that_changes_state_moves_nothing`, `test_banner_appearing_moves_nothing_at_1366_by_768` |
| UI-13 | 01-05, 01-07, 01-08 | Loading with no numbers | SATISFIED (WR-04 caveat) | `LoadingStateTests`, `test_a_loading_page_fetches_at_once` |
| UI-14 | 01-05, 01-07, 01-08 | Unreachable banner; cards keep ageing | SATISFIED (WR-04 caveat) | `DatabaseBannerTests`, `test_ages_keep_counting_under_the_server_banner` |
| UI-15 | 01-04, 01-05, 01-07 | No row shows Data late, "No rating received yet" | SATISFIED | `MissingCityTests` |
| UI-18 | none | Page within 5 s, refresh within 10 s | **BLOCKED / ORPHANED** | In no plan's `requirements:` frontmatter; REQUIREMENTS.md line 86 unchecked; no test names it; page bound not enforced |
| SW-F11 (PRD) | 01-03, 01-08 | ISO 9241 traceability list | SATISFIED | `ISO-9241-TRACEABILITY.md`; `test_traceability.py` |
| SW-NF1 (PRD) | 01-01, 01-04, 01-05, 01-06 | Fail-safe display | SATISFIED except extreme values (truth 8) | failure matrix tests on every page |
| SW-NF6 (PRD) | 01-01, 01-02, 01-06, 01-09 | Secrets and hygiene | SATISFIED | `test_hygiene`, `test_settings`, `test_no_secret_in_output` |

No requirement outside the Phase 1 ROADMAP line is mapped to Phase 1 and missing from the plans, other than UI-18 above.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `frontend/dlrcore/formatting.py` | 45, 51 | Unbounded `Decimal.quantize` | Blocker (gap, truth 8) | `InvalidOperation` on extreme values |
| `frontend/dlrcore/states.py` | 220-223, 252 | `age*60` overflow, `valid_time + timedelta` overflow | Blocker (gap, truth 8) | `OverflowError` |
| `frontend/frontend/settings.py` | 53 | `SUPABASE_TIMEOUT = (3.05, 5.0)` per-wait, not total | Blocker (gap, UI-18) | page bound not enforced |
| `frontend/dlrcore/static/dlrcore/live.js` | 336-339 | `tick(); scheduleTick();` not in `try/finally` | Warning (WR-02) | one throw stops the late flip |
| `frontend/dlrcore/static/dlrcore/live.js` | 482-495, 509-527 | `lateOnFail` set only in `resume()` | Warning (WR-01) | visible-tab suspend not covered |
| `frontend/dlrcore/static/dlrcore/live.js` | 484-489, 546-554 | failed first fetch with `payload === null` shows only the server banner | Warning (WR-04) | card stays Loading |
| `frontend/frontend/settings.py` | 22 | `TESTING = "test" in sys.argv` | Info (IN-05) | fragile test guard |
| `frontend/dlrcore/states.py` | 109-117 | `_late_variant` never returns `data_unavailable` | Info (IN-04) | disagrees with FOUNDATION-INTERFACE.md line 152 |

No `TBD`, `FIXME` or `XXX` debt markers in the files this phase changed (scan run on application code), and no `print(` in application code.

### Human Verification Required

These are genuinely human-only. They are recorded here, not in frontmatter, because `gaps_found` takes precedence over `human_needed`. Run them after the gaps are closed, or alongside.

1. **Layout backstops E1, E6, E7 (UI-SPEC)**
   - **Test:** open the Home page at 1366 by 768 and 768 wide with the database banner, the Forecast page at 390 by 844, and a card with a three-line Reason block.
   - **Expected:** banner moves nothing at 1024 and wider; Forecast table scrolls inside its wrapper with vertical page scroll only; a third reason line extends the panel downward only.
   - **Why human:** visual judgement. Screenshots exist in `01-05-screenshots/` and `01-06-screenshots/`. I opened `home-database-banner-1366.png` (one-line banner, panel intact) and `forecast-390x844.png` (table clipped at the right edge inside its wrapper, as designed). The E7 three-line case and the 768 px banner I did not judge.
2. **DATA-06 and DATA-07 code review**
   - **Test:** read `states.py`, `payload.py`, `homepage/views.py` and `live.js` for any combination of two cities' values and any rating arithmetic beyond whole percent and amps display.
   - **Expected:** none. The AST and grep tests pass, but they cannot prove the absence of every form of combination.
   - **Why human:** the absence of arithmetic is a judgement the tests only approximate. My read found none.
3. **FOUNDATION-INTERFACE.md sufficiency**
   - **Test:** have someone from the dashboard-detail workstream build one call against the document without asking questions.
   - **Expected:** nothing is missing. Note IN-04: the document says `late.state` is `data_unavailable` when the normal rating is unknown, and the code returns `data_late`.
   - **Why human:** only a reader without the context can say whether it is enough.
4. **WR-01 owner decision**
   - **Test:** decide whether the visible-tab suspend with no `visibilitychange` is acceptable, document-only, or must be closed (treat every failed refresh as late).
   - **Expected:** a recorded choice next to the existing sleep decision.
   - **Why human:** it trades a false Data late during an outage against a stale card that looks current.

## Gaps Summary

Two gaps block a pass.

**1. "Never crashes" has a hole at extreme values (truth 8).** Realistic database failures are well covered. A single finite-but-absurd number or an out-of-range timestamp in any row raises out of `decide_state` or the formatters and turns every city page and `/api/ratings/` into a 500. I reproduced five cases. The fix is small: bound the numeric helper, guard the two date additions, and wrap each city's entry (and each forecast row) so a failure falls back to Data late for that city only. Add the three named tests. Alternative: accept as a documented residual risk with an override, since the inputs cannot be produced by the pipeline as designed.

```yaml
overrides:
  - must_have: "decide_state decides every row the database can send and never raises for any dict input"
    reason: "Extreme magnitudes cannot come from the pipeline (G4 bounds rating_amps; age_minutes and valid_time are database-computed)"
    accepted_by: "{owner}"
    accepted_at: "{ISO timestamp}"
```

I do not recommend the override. The fix is a few lines and one bad row currently takes down all four cities.

**2. UI-18 is not proved (truth 9).** The requirement was added by the owner after planning, so no plan claims it and no test names it. The refresh half is already met by the 10 s abort. The page half is not: the database client bounds each wait (3.05 s connect plus 5 s per read), so a page can take up to about 8 s to answer, and a measured 7 s slow server held the render for 5.00 s. Either tighten the page read (for example `(2.0, 3.5)` or a total deadline) or restate the page threshold with the owner, then add the two tests that name UI-18 and tick it in REQUIREMENTS.md.

A small gap-closure plan can close both, and it could take WR-02 and WR-04 in the same pass because they touch the same files. WR-01 needs the owner's decision first.

---

_Verified: 2026-11-27_
_Verifier: Claude (gsd-verifier)_
