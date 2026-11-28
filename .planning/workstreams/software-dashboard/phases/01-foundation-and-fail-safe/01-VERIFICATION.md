---
phase: 01-foundation-and-fail-safe
verified: 2026-11-28T19:10:00Z
status: passed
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
covered_digest: "v3:sha256:43de6844eb61aff4ac0822bb6b555c972b6e303d3acdb0a91ef26eed2faed21a"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: human_needed
  previous_score: 9/9
  gaps_closed: []
  gaps_remaining: []
  regressions: []
  note: "Re-run because live.js, test_live_browser.py and README.md changed after the prior report (WR-05, WR-06, IN-09 fixed; WR-01 accepted). The five prior human items are resolved in 01-UAT.md (5/5 pass)."
deferred: []
behavior_unverified_items: []
coincidental_reliance_items: []
---

# Phase 1: Foundation and fail-safe Verification Report (re-verification 2)

**Phase Goal:** Every page reads the database through one data layer that obeys the contract, decides each city's state by one set of rules, never crashes on a database error, and keeps ages and Data late correct in the browser between server responses.
**Verified:** 2026-11-28
**Status:** passed
**Re-verification:** Yes. The prior report (human_needed) predates the WR-05 and WR-06 fixes in `live.js`, the new `ApplyRobustnessTests` and `LayoutBackstopTests`, and the owner's WR-01 acceptance.

## Summary

Every truth holds against the current code. I re-read `live.js` in full (661 lines), ran the whole suite once, and checked what changed since the prior report with git.

- Changed since the prior report: `frontend/dlrcore/static/dlrcore/live.js`, `frontend/dlrcore/tests/test_live_browser.py`, `frontend/README.md`. Nothing else under `frontend/`, so the data layer, state rules, payload, supabase client, settings and views are the same as the ones the prior report probed (186-case no-raise probe; 3.0 to 3.5 s slow-database timings). I carried those results forward as regression checks, not re-measured.
- Full suite: `.venv/bin/python manage.py test dlrcore homepage` in `frontend/`: **427 tests OK** (224 s), including the real-Chromium browser tests. Matches the orchestrator's figure at d6f597c.
- The ages and Data late path (SC4, FRESH-02) is behavior-dependent. It is VERIFIED on behavioral evidence, not on symbol presence: `LateFlipOfflineTests.test_card_turns_late_offline`, `WrongClockTests` (two hours ahead and behind), `TickerRobustnessTests`, `ApplyRobustnessTests` (including the WR-06 double-failure test), `SleepChoiceTests` all pass inside the 427. I read the tests and they assert on rendered card text with a fake browser clock and the network cut, not on source strings.
- Human items from the prior report: all five resolved in `01-UAT.md` (status complete, 5 of 5 pass). WR-01 accepted by the owner (README line 139 and `ISO-9241-TRACEABILITY.md` Residual risks, both read). WR-05 fixed. Not re-listed.
- `01-SECURITY.md`: `threats_open: 0`, 34 of 34 closed. `01-REVIEW-DISPOSITION.md`: WR-01 skipped (accepted), WR-02 to WR-06 fixed, IN-04 and IN-09 fixed, the rest info and open.

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | SC1: key in `apikey` header only, from `SUPABASE_PUBLISHABLE_KEY`; no `Authorization`; missing key stops start-up with a clear message | VERIFIED | `supabase.py` line 52 sets `"apikey"`; grep for `Authorization` finds no header, only `apikey` lines; `session.trust_env = False` (line 47). `settings.py` raises `ImproperlyConfigured` naming the variable. Wire-level header and settings tests in the 427. |
| 2 | SC2: one function decides the state in ch. 5.2 order, with fixture tests per state including a fresh fallback row | VERIFIED | `states.decide_state` (states.py:221) is the only decider; its sole non-test caller is `payload._city_entry` (payload.py:61, 70). `test_states.py` and fixtures pass. |
| 3 | SC3: a database error or an absent city shows an explicit state, never a crash and never a fallback label | VERIFIED | Unchanged backend; failure matrix, extreme-row and slow-database tests pass. Carried-forward probe: 186 extreme inputs, 0 raises; silent or trickling database gives HTTP 200 with an explicit state in 3.0 to 3.5 s. |
| 4 | SC4: offline, a card past 90 minutes turns Data late within one minute; a wrong desktop clock changes nothing | VERIFIED (behavioral) | `live.js` has no `Date`, `Date.now` or `new Date` (grep clean; `performance.now()` only, lines 110, 133, 527). `TICK_MS = 15000`; the tick flips a card when `elapsed >= entry.late_in_s` (lines 304-306). `LateFlipOfflineTests` (85-minute card, network cut, flips after one 15 s tick past the boundary, announcer text correct, old 2,150 figure absent) and `WrongClockTests` (+2 h, -2 h) pass. WR-01 visible-tab sleep case is an owner-accepted residual, documented. |
| 5 | SC5: one shared server cache; at most one database request per endpoint per 60 s | VERIFIED (single process) | `datalayer.py` unchanged; TTL, back-off and single-flight tests pass; one-process assumption documented in the README. |
| 6 | SC6: History and Forecast crashes fixed, debug output gone, no committed secret | VERIFIED | No `print(` in non-test code (grep empty); `git ls-files frontend` shows no `db.sqlite3`, `.pyc` or `.env`; no `TBD`, `FIXME` or `XXX` in non-test code; hygiene and no-secret tests pass. |
| 7 | SC7: ISO 9241 traceability list exists; ch. 7 states the server-plus-script design (OD-2) | VERIFIED | `docs/ISO-9241-TRACEABILITY.md` present with the Residual risks section; `test_traceability.py` and `test_docs.py` pass. |
| 8 | Plan 01-04: `decide_state` decides every row the database can send and never raises for any dict input | VERIFIED | Backend unchanged since the 186-case probe; `test_extreme_values.py` passes. |
| 9 | UI-18: values or an explicit state within 5 s on a page, within 10 s on a refresh, proved by a slow-database test | VERIFIED | Page half: `SUPABASE_DEADLINE_S = 3.5`, tests named `test_ui_18_*` pass. Refresh half: `ABORT_MS = 10000` (live.js:16, 547-549) and `UI18RefreshTimeTests` pass. |
| 10 | Plan 01-12 (WR-04): a Loading card whose first browser fetch fails shows the server's Data unavailable entry and the never-had-data banner | VERIFIED | `showUnavailable()` (live.js 457-482) called from the `payload === null` branch of the failure handler (569-572); `LoadingFailureTests` pass. |
| 11 | Plan 01-12 (WR-02): one throw in a tick cannot stop the late flip; one payload check guards the initial payload and every answer | VERIFIED | `scheduleTick` reschedules in `finally` (344-356); `validPayload` (427-453); per-card `try/catch` inside `tick` (298-313) and `showAllLate` (331-339). `TickerRobustnessTests` and `PayloadCheckTests` pass. |
| 12 | WR-05 (fixed): one card that throws while an answer is applied cannot leave old text under fresh ages, and a throwing failure handler cannot end polling | VERIFIED (behavioral) | `applyPayload` (505-533) wraps each card in `try/catch`; `payload` and `baseline` are assigned after the card loop (527-528). The `fetchOnce` `.catch` body is wrapped in its own `try/catch` that returns false (566-582) and the cleanup `.then` (583-588) always runs. `ApplyRobustnessTests.test_one_card_that_throws_while_applying_does_not_stop_the_others` (a throwing Austin card shows Data late, Midland updates, no banner) and `test_a_failure_handler_that_throws_does_not_end_refreshing` (fetch count keeps growing after a throwing handler) pass. |
| 13 | WR-06 (fixed): a card whose apply and late fallback both fail is still turned late on the next tick | VERIFIED (behavioral) | `applyPayload` sets `entry.unapplied = true` before the fallback (518); `tick` flips on `entry.unapplied` (304-308) and clears it only after `showLate` succeeds. `test_a_card_that_fails_twice_while_applying_still_turns_late` throws twice in the card's label lookup, polls, jumps 15 s, asserts "Data late". IN-09 (`panel` reset per iteration, line 511) is also fixed. |

**Score:** 9/9 must-haves verified (the 7 ROADMAP success criteria plus the two gap-closure truths 8 and 9). Rows 10 to 13 are plan-level and fix-level truths, not in the denominator; all hold. 0 present, behavior-unverified.

Reliance check: none flagged. The browser tests establish their preconditions (a stubbed API, a fake clock, an injected one-shot throw) through the same entry points a real page uses; no truth rests on an undeclared precondition or an order the code does not enforce.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `frontend/dlrcore/static/dlrcore/live.js` | Ticker, per-card containment, banners, payload check, unavailable fallback | VERIFIED | Read in full. No wall clock, no HTML sinks (`innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write`, `eval` all absent). |
| `frontend/dlrcore/tests/test_live_browser.py` | Real-browser proof of ageing, late flip, containment, layout | VERIFIED | Tests drive Chromium with a fake clock and assert on rendered text. |
| `frontend/README.md` | WR-01 acceptance and sleep rule documented | VERIFIED | Line 139 records the accepted visible-tab case. |
| `frontend/dlrcore/{datalayer,supabase,states,payload,formatting}.py`, `views.py`, `homepage/views.py`, `settings.py`, `base.html` | Data path, state rules, payload, page shell | VERIFIED | Unchanged since the prior verification; suite green. |
| `.planning/.../docs/ISO-9241-TRACEABILITY.md`, `FOUNDATION-INTERFACE.md` | Traceability list, interface contract | VERIFIED | Residual risks section records WR-01 acceptance; UAT cold reads passed. |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `datalayer` | `supabase.fetch` | module call under the 3.5 s deadline | WIRED | Unchanged. |
| `payload._city_entry` | `states.decide_state` | one call per city, contained | WIRED | payload.py:61, 70. |
| `base.html` | `live.js` | `dlr-initial-payload`, `dlr-unavailable-payload`, `data-api-url` | WIRED | `readJson` at live.js 642-649, both checked by `validPayload`. |
| `live.js` | `/api/ratings/` | `fetchOnce`, `ABORT_MS` | WIRED | live.js 537-590; abort and failure paths tested. |
| `applyPayload` | `tick` | `entry.unapplied` flag | WIRED | Set at 518, read at 304, cleared at 307 only after a successful `showLate`. |
| `homepage/views.py` | `datalayer.get_*` | direct import | WIRED | Only database path for pages. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| City panel | `city` entry | `get_latest_ratings` to `supabase.fetch` to `decide_state` | Yes | FLOWING |
| Script ages and late flip | `entry.age_s`, `entry.late_in_s`, `entry.late` | `/api/ratings/` or the embedded initial payload, then `performance.now()` deltas | Yes | FLOWING |
| Forecast table | `rows` | `get_day_ahead_upcoming` to `_outlook_rows` | Yes | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Full suite incl. Chromium | `.venv/bin/python manage.py test dlrcore homepage` (in `frontend/`) | Ran 427 tests, OK, 224 s | PASS |
| Offline late flip, wrong clock, containment, WR-06 | named tests inside the run above | all pass | PASS |
| No wall clock or HTML sink in the script | grep `new Date|Date.now|Date(|innerHTML|outerHTML|insertAdjacentHTML|document.write|eval(` on `live.js` | no matches | PASS |
| No debug output, no debt markers in app code | grep `print(`, `TBD|FIXME|XXX` outside tests | no matches | PASS |

### Probe Execution

Step 7c: SKIPPED. The plans declare no `probe-*.sh` scripts and none exist for this phase.

### Requirements Coverage

Every ID on the ROADMAP Phase 1 line (17 of 17) appears in the frontmatter of at least one plan in this phase (checked per plan). No orphans.

| Requirement | Source Plan | Status | Evidence |
|-------------|-------------|--------|----------|
| DATA-01 | 01-01, 01-09 | SATISFIED | `apikey` only; wire-level tests |
| DATA-02 | 01-01, 01-07, 01-08 | SATISFIED | selected columns, 120 s poll tests |
| DATA-05 | 01-01, 01-07, 01-08, 01-11 | SATISFIED | 60 s floor in script and back-off; no `assert_fresh` |
| DATA-06 | 01-04 | SATISFIED | single-row `decide_state`; UAT item 4 code review pass |
| DATA-07 | 01-04, 01-07, 01-12 | SATISFIED | only arithmetic is whole-percent and seconds/minutes (live.js read); UAT item 4 |
| DATA-08 | 01-04 | SATISFIED | unknown-column tests |
| STA-02 | 01-04, 01-05, 01-07, 01-10 | SATISFIED | late variant carries the normal rating; offline flip test |
| STA-03 | 01-04, 01-05, 01-06 | SATISFIED | fallback page and reason block tests |
| FRESH-02 | 01-04, 01-07, 01-08, 01-12 | SATISFIED | offline flip, wrong clock, ticker and apply robustness; WR-01 accepted residual |
| UI-04 | 01-05, 01-07 | SATISFIED | no-layout-shift tests; `LayoutBackstopTests` E1, E6, E7 |
| UI-13 | 01-05, 01-07, 01-08, 01-11, 01-12 | SATISFIED | Loading tests; failed first fetch resolves to Data unavailable |
| UI-14 | 01-05, 01-07, 01-08, 01-12 | SATISFIED | database banner, ageing under banner |
| UI-15 | 01-04, 01-05 | SATISFIED | missing-city tests |
| UI-18 | 01-11, 01-12 | SATISFIED | 3.0 to 3.5 s page times, 10 s refresh abort, `test_ui_18_*` |
| SW-F11 (PRD) | 01-03, 01-08 | SATISFIED | traceability list and consistency tests |
| SW-NF1 (PRD) | 01-01, 01-04 to 01-07, 01-10 to 01-12 | SATISFIED | failure matrix, extreme rows, deadline, containment |
| SW-NF6 (PRD) | 01-01, 01-02, 01-06, 01-09 | SATISFIED | hygiene, settings, no-secret tests |

Bookkeeping note (not a code gap): in `REQUIREMENTS.md` the checkboxes for STA-03, UI-04, UI-15, DATA-01, DATA-02, DATA-05, DATA-06 and DATA-08 are still `[ ]`, and ROADMAP.md still shows Phase 1 as `[ ]` in the summary list. STA-02, FRESH-02, UI-13, UI-14, UI-18 and DATA-07 are ticked. The orchestrator should tick the rest at phase completion; the evidence above supports every one.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `frontend/dlrcore/static/dlrcore/live.js` | 529-532 | `bannerForPayload` and the `lastGenerated` update run outside per-card containment (IN-10) | Info | A banner failure reports a successful apply as a failed refresh; fails in the safe direction (server banner, and all cards late if the refresh followed a wake). Open in the disposition. |
| `frontend/dlrcore/static/dlrcore/live.js` | 604-623 | `lateOnFail` set only in `resume()` (WR-01) | Accepted | Owner accepted 2026-11-28; documented in the README and the traceability residual risks. |
| `frontend/dlrcore/static/dlrcore/live.js` | 304-306 | Late flip waits up to one 15 s tick past `late_in_s`, and `baseline` is taken when the answer is applied, not when the server built it (IN-01) | Info | Late detection can be optimistic by about 25 s at the 90-minute boundary; SC4's one-minute bound still holds. Open, recorded. |
| `frontend/dlrcore/supabase.py`, `README.md` | 79-104, 140 | README sentence about an abandoned worker ending on its own is inaccurate for a trickling server (IN-06) | Info | Bounded by the 60 s back-off; accepted risk AR-01. |
| `frontend/dlrcore/states.py`, `formatting.py` | 249-258, 58-63 | rating at or below zero shown as a normal figure (IN-07) | Info | Upstream gate makes it unlikely. |
| IN-02, IN-03, IN-05, IN-08 | various | carried forward from the review | Info | see `01-REVIEW.md`; none touches a success criterion. |

No Warning-level or Blocker findings. No `TBD`, `FIXME` or `XXX` in non-test application code, and no `print(` outside tests.

### Human Verification Required

None. The five items from the first report are resolved in `01-UAT.md` (5 of 5 pass). Nothing new in this run needs a person: every behavior-dependent truth has a passing behavioral test, and the open items are info-level review notes with recorded owner or reviewer disposition.

### Gaps Summary

No gaps. The WR-05 and WR-06 fixes are present, wired and proved by tests that were written to fail first. The goal sentence holds: pages read through one data layer (`datalayer` to `supabase.fetch`), one function decides state (`decide_state`), no database error or extreme row crashes a page, and the browser keeps ages counting from a monotonic timer and flips cards to Data late on time even offline, with one failing card unable to stop the others, the ticker, or polling.

---

_Verified: 2026-11-28_
_Verifier: Claude (gsd-verifier)_
