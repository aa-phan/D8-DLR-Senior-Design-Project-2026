---
phase: 01-foundation-and-fail-safe
plan: 07
subsystem: ui
tags: [javascript, playwright, performance-now, fail-safe, banners, visibility, accessibility, tdd]

requires:
  - phase: 01-foundation-and-fail-safe
    provides: "plan 01-05 DOM contract (data-slot hooks, json_script payload, banner templates, announcer); plan 01-04 schema 1 payload; plan 01-02 Playwright and Chromium; plan 01-03 owner sleep decision"
provides:
  - "dlrcore/static/dlrcore/live.js: the one browser script (monotonic ageing, Data late flip, 2-minute refresh in place, three banners, hidden-tab and return handling, owner's conservative sleep rule)"
  - "window.DLRLive.agePhrase / ageWords, read-only, matching Django's age phrases"
  - "dlrcore/tests/browser.py: PlaywrightTestCase base for both workstreams' browser tests"
  - "28 browser tests (D-10 cases 1 to 3) and 6 script source checks"
affects: [01-08, 01-09, dashboard-detail, phase-2, phase-3]

actuals:
  tokens: 12700
  tasks: 3
  commits: 5

tech-stack:
  added: []
  patterns:
    - "Script writes text and attributes only, and only when a value differs; wording comes from the payload and from server-rendered banner templates"
    - "Late decision from performance.now() elapsed against the server's relative late_in_s; the file never reads the wall clock"
    - "Chained timers (tick 15 s, refresh max(60, refresh_after_s) s), one request in flight, timers cleared while hidden"
    - "Browser tests: fake clock installed before goto, jump then wait for the page to settle, assert state; routes that hold a request to observe in-flight behaviour"

key-files:
  created:
    - frontend/dlrcore/static/dlrcore/live.js
    - frontend/dlrcore/tests/browser.py
    - frontend/dlrcore/tests/test_live_browser.py
    - frontend/dlrcore/tests/test_script_static.py
  modified: []

key-decisions:
  - "Owner's sleep decision (01-03, option-conservative) implemented: a failed refresh started by becoming visible or by pageshow (persisted) marks every card Data late until a refresh succeeds; covered by SleepChoiceTests"
  - "Cards flip only once per late moment and are restored only by an answer whose late_in_s is above 0; an answer that is still late changes no state and announces nothing"
  - "On return the script runs tick() before the refresh (as the plan says), so a card past its late moment by the local timer shows Data late until the answer arrives; the answer then restores it if the server says it is current"
  - "Scheduled refresh keeps a 60 s floor; a refresh on return is immediate and not subject to it (the server cache absorbs the upstream cost)"

patterns-established:
  - "Pattern: LiveTestCase helpers (load, poll, jump, banners, banner_text, ttl_zero, api_json, fulfill_json) on top of PlaywrightTestCase, reusable by dashboard-detail"

requirements-completed: [FRESH-02, UI-04, UI-14, UI-13, DATA-02, DATA-05, DATA-07]

coverage:
  - id: D1
    description: "With the network cut a card 85 minutes old turns Data late within one minute of its late moment (Use normal rating, 1,825 A per wire, Last updated 1 h 30 min ago, spoken announcement); the weather-based figure is gone from the panel"
    requirement: "FRESH-02"
    verification:
      - kind: automated_ui
        ref: "frontend/dlrcore/tests/test_live_browser.py#LateFlipOfflineTests.test_card_turns_late_offline"
        status: pass
    human_judgment: false
  - id: D2
    description: "With the desktop clock two hours ahead or behind, every card shows the same state and age text as on a correct clock, before and after the late moment"
    requirement: "FRESH-02"
    verification:
      - kind: automated_ui
        ref: "frontend/dlrcore/tests/test_live_browser.py#WrongClockTests"
        status: pass
      - kind: unit
        ref: "frontend/dlrcore/tests/test_script_static.py#LiveScriptSourceTests.test_forbidden_tokens_are_absent"
        status: pass
    human_judgment: false
  - id: D3
    description: "One request every 2 minutes with a chained timer, never faster than 60 s, never two in flight, none while the tab is hidden; an immediate request on becoming visible or on a back-forward restore"
    requirement: "DATA-05"
    verification:
      - kind: automated_ui
        ref: "frontend/dlrcore/tests/test_live_browser.py#PollingTests, VisibilityTests"
        status: pass
    human_judgment: false
  - id: D4
    description: "Any failed refresh (network error, error status, bad payload, no answer in 10 s) shows the dashboard-server banner with the last good time, keeps values and keeps ageing; a database-down answer shows the database banner, a never-had-data answer the never banner, a healthy answer clears it, and at most one banner shows"
    requirement: "UI-14"
    verification:
      - kind: automated_ui
        ref: "frontend/dlrcore/tests/test_live_browser.py#ServerBannerTests, DatabaseBannerTests"
        status: pass
    human_judgment: false
  - id: D5
    description: "A refresh that changes a card's state moves nothing (boxes, scroll, focus, window marker); the same payload applied twice changes no node and makes no announcement; the 48px banner slot keeps panels still at 1366 by 768"
    requirement: "UI-04"
    verification:
      - kind: automated_ui
        ref: "frontend/dlrcore/tests/test_live_browser.py#InPlaceUpdateTests, DatabaseBannerTests.test_banner_appearing_moves_nothing_at_1366_by_768"
        status: pass
    human_judgment: false
  - id: D6
    description: "A page served in the Loading state fetches at once and fills its panel from the answer (Data unavailable plus the never banner after a back-off answer), removing aria-busy and the placeholders"
    requirement: "UI-13"
    verification:
      - kind: automated_ui
        ref: "frontend/dlrcore/tests/test_live_browser.py#LoadingFirstFetchTests"
        status: pass
    human_judgment: false
  - id: D7
    description: "The script reads no wall-clock time, writes only text and attributes, holds no state or banner wording, does arithmetic on seconds and minutes only, and is under 20 kB; its age phrases match every shared vector"
    requirement: "DATA-07"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_script_static.py#LiveScriptSourceTests"
        status: pass
      - kind: automated_ui
        ref: "frontend/dlrcore/tests/test_live_browser.py#PhraseParityTests"
        status: pass
    human_judgment: true
    rationale: "DATA-07's Done-when is a code review that the only arithmetic is on seconds and minutes; the source tokens and parity tests are its automated half. I reviewed live.js (the only arithmetic lines are the elapsed seconds, minute and day splits for age phrases, and the refresh delay) but a reviewer should confirm."
  - id: D8
    description: "Owner's sleep choice (option-conservative): after the page is seen again, a failed immediate refresh marks every card Data late with a fresh announcement until a refresh succeeds; a successful refresh on return, or a failed scheduled refresh alone, marks nothing late"
    requirement: "FRESH-02"
    verification:
      - kind: automated_ui
        ref: "frontend/dlrcore/tests/test_live_browser.py#SleepChoiceTests.test_a_failed_refresh_on_return_marks_every_card_late_until_one_succeeds"
        status: pass
    human_judgment: false

plan_head_before: 22ba28a5f3c9722e99201ac3831fa233051a46d1
plan_head_after: 3ad360936ddd4206c47c74621d4312952934c9c2

duration: 16min
completed: 2026-11-27
status: complete
---

# Phase 1 Plan 07: Browser script Summary

**One plain-JavaScript file keeps Django's values honest: cards age from performance.now and turn Data late at the server's late_in_s with the network cut, refresh in place every 2 minutes, show the right one of three outage banners, pause while hidden, and follow the owner's conservative sleep rule, all proved in headless Chromium**

## Performance

- **Duration:** 16 min
- **Started:** 2026-11-27T05:19:57Z
- **Completed:** 2026-11-27T05:35:21Z
- **Tasks:** 3 (5 task commits: 1 tracer, 2 RED/GREEN pairs, 1 combined RED/GREEN pair)
- **Files modified:** 4 created, 0 modified

## Accomplishments

- **Sleep option implemented: option-conservative.** On `visibilitychange` to visible (and on `pageshow` with `persisted`) the script recomputes ages, fetches at once, and if that fetch fails marks every card Data late (with its announcement) until a refresh succeeds. Late timing still uses `performance.now()` only; the static test forbids any wall-clock read. Covered by `SleepChoiceTests.test_a_failed_refresh_on_return_marks_every_card_late_until_one_succeeds` (plus a test that a successful return and a failed scheduled refresh alone mark nothing late).
- **Tracer.** A card with an 85-minute age reads "Weather-based rating" at 290 s and "Data late / Use normal rating / 1,825 A per wire / Last updated 1 h 30 min ago" at 315 s offline, with the spoken sentence "Austin, data late, use normal rating, last updated 1 hour 30 minutes ago". Desktop clock at plus or minus two hours changes nothing.
- **Refresh in place.** `fetchOnce` (one in flight, `no-store`, manual 10 s abort, shape check) and `applyPayload` (text and attributes only, write-only-if-different, announce only when the label changes). Server banner on any failure with the last good time; database and never banners from the payload; at most one banner; a healthy answer clears it.
- **Fail-safe ordering.** A card flips once, and only an answer with `late_in_s` above 0 puts a fresh state back; the same-tick flips of two cards are announced in the fixed city order.
- **Loading page.** A page served without a payload fetches at once; the answer clears `aria-busy` and the placeholders.
- **Source checks.** `test_script_static.py` forbids `Date`, `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write`, `location.reload`, `scrollTo`, `scrollIntoView`, `.focus(`, `setInterval`, `localStorage`, `sessionStorage`, `eval(`, `new Function`, `rating_amps` and `static_rating_amps`; requires `performance.now`, `textContent`, `AbortController`, `visibilitychange`, `pageshow`; checks no state or banner wording is in the code; size 16.6 kB against the 20 kB limit.
- Full suite `manage.py test`: 334 tests OK (306 quick plus 28 browser, none skipped). Quick suite with `--exclude-tag browser`: 306 OK (300 before this plan plus 6 source checks).

## Task Commits

1. **Task 1: Tracer, a card ages from performance.now and turns Data late offline** - `adb0b5a` (feat)
2. **Task 2: Refresh in place, banners and source checks** - `0291533` (test, RED: 17 of 19 failed), `a72d801` (feat, GREEN)
3. **Task 3: Hidden tab, back-forward restore, sleep rule and phrase parity** - `e89f891` (test, RED: 4 of 9 failed, the other 5 are parity, in-flight and ordinary-pageshow guards that hold against the old script by design), `3ad3609` (feat, GREEN)

**Plan metadata:** recorded by the docs commit that follows this file.

## Files Created/Modified

- `frontend/dlrcore/static/dlrcore/live.js` - the browser script
- `frontend/dlrcore/tests/browser.py` - `PlaywrightTestCase` (async-unsafe flag, skip message, `new_page`, `stub_fetch`, `panel_text`)
- `frontend/dlrcore/tests/test_live_browser.py` - `LiveTestCase` helpers and the classes LateFlipOfflineTests, WrongClockTests, PollingTests, ServerBannerTests, DatabaseBannerTests, InPlaceUpdateTests, LoadingFirstFetchTests, VisibilityTests, PhraseParityTests, SleepChoiceTests
- `frontend/dlrcore/tests/test_script_static.py` - source checks

## Decisions Made

See `key-decisions`. The sleep option is **option-conservative** and its test is named above. Residual cost (accepted by the owner in 01-03): during a server outage, switching tabs and back marks every card Data late even when its rating is under 90 minutes old.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug avoided] WrongClockTests go offline before the late jump**
- **Found during:** Task 1 (designing the wrong-clock test) and confirmed in Task 2 once polling existed
- **Issue:** the plan's test jumps past the late moment with the network up. With polling in place, the poll due in that jump is answered by a server that has held the row for milliseconds, which restores the weather-based state and makes the read racy.
- **Fix:** both pages call `set_offline(True)` after loading, so the late flip is the only thing that can happen. The test still proves what it was written to prove (same state and age text on a correct and a wrong clock, before and after the late moment).
- **Files modified:** `frontend/dlrcore/tests/test_live_browser.py`
- **Committed in:** `adb0b5a`

**2. [Rule 2 - Missing critical] Source test also forbids banner sentences and state wording in the code**
- **Found during:** Task 2
- **Issue:** the plan's token list does not stop the script from carrying copy of its own; the UI-SPEC and the must-haves say it holds none.
- **Fix:** added two checks (no "Can't reach" or "Ratings below"; no state labels in code outside comments).
- **Files modified:** `frontend/dlrcore/tests/test_script_static.py`
- **Committed in:** `0291533`

**3. [Rule 2 - Missing critical] A fresh-looking entry with late_in_s of 0 is shown late**
- **Found during:** Task 2 (the must-have "restores only when late_in_s is above 0")
- **Issue:** the plan states the restore rule but a payload carrying a fresh state with `late_in_s` 0 would have put the fresh state back.
- **Fix:** `applyPayload` shows the late variant for any non-late state whose `late_in_s` is not above 0.
- **Files modified:** `frontend/dlrcore/static/dlrcore/live.js`
- **Committed in:** `a72d801`

**4. [Process] TDD red proof reconstructed**
- Task 2 and Task 3 tests were written alongside the code and passed first time, so the RED commits were produced by restoring the previous script version (`git checkout -- live.js`), running the new tests to show them fail, committing the tests, then restoring the new script. Mutation checks on Task 2 (an unconditional `setText` and a 1000 times longer abort delay) failed the idempotency and 10-second tests as expected, so the tests are sensitive.

---

**Total deviations:** 3 auto-fixed (1 test design, 2 missing critical), 1 process note
**Impact on plan:** none on scope; all three strengthen the plan's own must-haves.

## Issues Encountered

- **Compound shell commands refused.** The tool refused compound git commands and git commands with a computed directory, so the pin guard was run as split commands: `git rev-parse --show-toplevel` equalled the pinned path before the first write and before every commit; branch `feature/dashboard`. The commit ledger was held by hand in `$GIT_DIR/gsd-plan-head-before-01-07` (base `22ba28a`); `commits: 5` equals `git rev-list --count 22ba28a..HEAD`.
- **Fake clock and fetches.** `fast_forward` jumps the clock and fires each due timer once; a response needs real time to arrive. Tests therefore jump, then wait 250 ms of real time (`jump` and `poll` helpers) before asserting; a held route (never answered) is used to observe in-flight and abort behaviour. Test runs that only prove absence use that wait so a broken script cannot pass by being too slow to emit its request.
- **Data layer back-off in a test.** A failed read sets a 60 s back-off in the cache, so the test that returns to healthy deletes `dlr:latest:backoff_until` to read the healthy stub at once.
- **Duplicate-time artifact.** After a fake-clock jump of 2 minutes the first answer rewrites the age from the server's age (a few real seconds), so ages can step back at a poll; the idempotency test uses a payload with a missing age so the tick and the poll cannot disagree.

## Known Stubs

None. The script has no placeholder data; hidden slots and placeholder bars are the documented DOM contract.

## Threat Flags

None. T-01-19 (text and attributes only, banners cloned from server templates, forbidden tokens tested), T-01-20 (no wall-clock read, wrong-clock tests), T-01-21 (chained timer, 60 s floor, one in flight, no polling while hidden) and T-01-22 (the owner's conservative sleep rule, now implemented and tested) are mitigated. No new endpoint or schema.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Plans 01-08 and 01-09 can record the sleep decision as implemented: option-conservative, tested by `SleepChoiceTests`; `frontend/README.md` should state the outage cost (tab switch during a server outage marks every card Data late) and how to run the browser tests (`manage.py test dlrcore.tests.test_live_browser --tag browser`, Chromium via `python -m playwright install chromium`).
- UI-18 (refresh shows values or an explicit state within 10 s) stays compatible: the abort is 10 s and a failure shows the server banner at once.
- DATA-07 still needs its human code review of `live.js`.
- Browser tests need Chromium installed; without it they skip with the install command rather than fail.

## Self-Check: PASSED

- Created files exist: `live.js`, `browser.py`, `test_live_browser.py`, `test_script_static.py`.
- Commits `adb0b5a`, `0291533`, `a72d801`, `e89f891`, `3ad3609` are ancestors of HEAD.
- `manage.py test` (full, browser included): 334 tests OK, none skipped. Quick suite: 306 OK.

---
*Phase: 01-foundation-and-fail-safe*
*Completed: 2026-11-27*
