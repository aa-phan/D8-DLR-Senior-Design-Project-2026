---
phase: 01-foundation-and-fail-safe
plan: 12
subsystem: ui
tags: [django, javascript, playwright, fail-safe, ui-18, wr-02, wr-04, in-04]

requires:
  - phase: 01-foundation-and-fail-safe
    provides: live.js, payload.py, the Home and History views, the shell template, the browser test base (plans 01-01 to 01-11)
provides:
  - dlr-unavailable-payload, the server's four data_unavailable entries embedded on every live page (context variable unavailable_payload)
  - live.js showUnavailable: a card whose first fetch fails shows the server's Data unavailable entry and the never-had-data banner, never the "last successful update" banner
  - a late-flip ticker that survives an exception (try/finally in scheduleTick and resume, per-city try/catch in tick and showAllLate)
  - one payload check (validPayload) for the initial payload and every answer, including an entry for every card on the page
  - dlrcore.payload.build_unavailable_payload(now_utc=None)
  - UI-18 refresh half tests (10 s) and the interface document corrected for plan 01-10 and IN-04
affects: [dashboard-detail workstream, phase 01 verification]

actuals:
  tokens: 9900
  tasks: 3
  commits: 5

plan_head_before: 977e68e013e6dedb6a6c26c05ec718306579b450
plan_head_after: 76c5030d3625e19067699c6b775f1767ce08bcc7

tech-stack:
  added: []
  patterns:
    - "A server-rendered fallback payload embedded next to the live one; the script shows the server's words and composes none"
    - "Reschedule a timer in finally so one exception cannot end it, and contain per-item failures with a try/catch that skips only that item"
    - "Timing tests assert immediately after a fixed jump (no auto-waiting expect) so a 12 s mutation of the 10 s abort fails them"

key-files:
  created: []
  modified:
    - frontend/dlrcore/static/dlrcore/live.js
    - frontend/dlrcore/payload.py
    - frontend/dlrcore/templates/dlrcore/base.html
    - frontend/homepage/views.py
    - frontend/dlrcore/tests/test_live_browser.py
    - frontend/dlrcore/tests/test_script_static.py
    - frontend/homepage/tests.py
    - .planning/workstreams/software-dashboard/docs/FOUNDATION-INTERFACE.md
    - .planning/workstreams/software-dashboard/REQUIREMENTS.md

key-decisions:
  - "A failed first fetch on a page that never showed a rating uses the existing never-had-data banner; no new banner copy, so UI-14 text and test_docs are unchanged"
  - "The unavailable payload is embedded on every live page (about 2 kB), not only Loading pages, so a rejected initial payload also has a server-worded fallback"
  - "validPayload now needs a numeric late_in_s, string label, late.state and an entry for every [data-city] panel; an initial payload that fails it is dropped and the start branch fetches at once"
  - "IN-04 closed by correcting the document to the code: the late variant is data_unavailable exactly when the city's own state is"
  - "WR-01 (sleep with a visible tab) is left alone for the owner: lateOnFail and resume keep the owner's conservative rule and SleepChoiceTests pass"

patterns-established:
  - "Playwright's fake clock hands an uncaught timer error to fast_forward, so a test that injects a throwing tick tolerates the error on that one jump and asserts on the later behaviour"

requirements-completed: [UI-18, UI-13, UI-14, FRESH-02, DATA-07, SW-NF1]

coverage:
  - id: D1
    description: "WR-04: a Loading page whose first fetch fails (network error, 500, or no answer by 10 s) shows Data unavailable, Use normal rating, the Austin sentence and the never-had-data banner; a later good answer replaces it in place"
    requirement: "UI-13"
    verification:
      - kind: automated_ui
        ref: "frontend/dlrcore/tests/test_live_browser.py#LoadingFailureTests"
        status: pass
      - kind: automated_ui
        ref: "frontend/dlrcore/tests/test_live_browser.py#UI18RefreshTimeTests.test_ui_18_a_loading_page_whose_first_fetch_gets_no_answer_shows_data_unavailable_by_10_s"
        status: pass
    human_judgment: false
  - id: D2
    description: "WR-02: one exception in one tick does not stop the late flip, and the initial payload and every answer pass one check (missing page city or non-numeric late_in_s is a failed refresh; a bad initial payload is replaced at once or falls back to Data unavailable)"
    requirement: "FRESH-02"
    verification:
      - kind: automated_ui
        ref: "frontend/dlrcore/tests/test_live_browser.py#TickerRobustnessTests,PayloadCheckTests"
        status: pass
      - kind: unit
        ref: "frontend/dlrcore/tests/test_script_static.py#test_the_tick_timer_reschedules_in_a_finally_block"
        status: pass
    human_judgment: false
  - id: D3
    description: "UI-18 refresh half: no banner at 9 s and the server banner at 10 s on the fake clock; ABORT_MS pinned at 10000 or less"
    requirement: "UI-18"
    verification:
      - kind: automated_ui
        ref: "frontend/dlrcore/tests/test_live_browser.py#UI18RefreshTimeTests.test_ui_18_a_refresh_with_no_answer_shows_the_server_banner_by_10_s"
        status: pass
      - kind: unit
        ref: "frontend/dlrcore/tests/test_script_static.py#test_ui_18_the_refresh_abort_is_at_most_10_s"
        status: pass
    human_judgment: false
  - id: D4
    description: "Every live page embeds dlr-unavailable-payload equal to build_unavailable_payload()['cities']; the Loading panel text is still exactly 'Austin Loading'; the Forecast page embeds none; the schema 1 payload gains no key"
    requirement: "UI-14"
    verification:
      - kind: integration
        ref: "frontend/homepage/tests.py#UnavailablePayloadTests"
        status: pass
    human_judgment: false
  - id: D5
    description: "FOUNDATION-INTERFACE.md documents unavailable_payload, build_unavailable_payload, the Checks bullet, MAGNITUDE_LIMIT, per-city containment, the corrected late.state row and the current_until_display null condition"
    requirement: "SW-NF1"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_interface_doc.py"
        status: pass
    human_judgment: false
  - id: D6
    description: "The script still writes text and attributes only and composes no state wording (a code read confirms no rating arithmetic was added)"
    requirement: "DATA-07"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_script_static.py"
        status: pass
    human_judgment: true
    rationale: "The test forbids tokens and wording; that no rating arithmetic was added is a code read (01-VERIFICATION.md Human Verification item 2)"

duration: 11min
completed: 2026-11-28
status: complete
---

# Phase 1 Plan 12: Script fail-safe gap closure Summary

**A Loading card whose first fetch fails now shows the server's Data unavailable entry under the never-had-data banner, the late-flip ticker survives any exception, and one check guards every payload; UI-18's 10 s refresh half is proved and UI-18 is ticked.**

## Performance

- **Duration:** about 11 min
- **Started:** about 2026-11-28T06:41:00Z (start time not captured at launch; estimated from the previous plan's close)
- **Completed:** 2026-11-28T06:52:05Z
- **Tasks:** 3
- **Files modified:** 9

## Accomplishments

- WR-04 closed: `unavailable_payload` (the payload itself on a Loading shell, `build_unavailable_payload()` otherwise) is written by `json_script` as `dlr-unavailable-payload` on live pages. `live.js` `showUnavailable()` swaps in the server's entries and the `never` banner when no good payload was ever applied. A later good answer replaces them in place and clears the banner.
- WR-02 closed: `scheduleTick` and `resume` reschedule in `finally`; `tick` and `showAllLate` skip one failing card instead of stopping; `validPayload` also requires a numeric `late_in_s`, string `label`, `late.state` and an entry for every card on the page. The initial payload goes through it, so a rejected one is not aged and triggers an immediate fetch.
- UI-18 refresh half proved by two `test_ui_18_*` browser tests and a static check pinning `ABORT_MS` at 10000 ms or less. Both browser tests fail when `ABORT_MS` is mutated to 12000.
- IN-04 closed by correcting `FOUNDATION-INTERFACE.md` to the code, and plan 01-10's `MAGNITUDE_LIMIT` and per-city containment are now documented.
- UI-18 ticked in REQUIREMENTS.md, only that line changed (1 added, 1 deleted).

## Task Commits

1. **Task 1: Tracer, a Loading page whose first fetch fails shows Data unavailable (WR-04)** - `177566f` (feat)
2. **Task 2: ticker survives an exception, one check guards every payload (WR-02)** - RED `22ec98a` (test), GREEN `40e5080` (feat)
3. **Task 3: UI-18 refresh-half tests, page-embed tests, interface document, UI-18 tick** - `80073c0` (test), `76c5030` (docs)

**Plan metadata:** the SUMMARY commit and the STATE, ROADMAP and REQUIREMENTS commit follow this file.

## TDD Gate Compliance

- **Task 2 (tdd):** RED commit `22ec98a` (five tests, each failing on its planned assertion: ticker stays "Weather-based rating"; no server banner for an answer without the page city; a "soon" `late_in_s` was applied; no immediate fetch for a broken initial payload; label stayed "Weather-based rating" instead of "Data unavailable"). One fixture fault was found and fixed before the commit: Playwright's fake clock re-raises a timer's uncaught error from `fast_forward`, so the ticker test tolerates that one error and asserts on the later flip. GREEN commit `40e5080`. No refactor commit.
- **Task 3 (tdd):** no RED phase was possible. Task 3's tests characterise behaviour that Tasks 1 and 2 had already built (embedded payload, 10 s abort, `finally` in `scheduleTick`), so they passed on first run (unexpected GREEN, investigated: the feature exists by design of the plan order). As a substitute the tests were mutation-checked: setting `ABORT_MS` to 12000 made the static test and both `test_ui_18_*` browser tests fail. The first draft used auto-waiting `expect` for the 10 s check, which hid the mutation (the fake clock keeps flowing in real time); it was changed to an immediate assertion 250 ms after the jump before committing. The mutation was reverted, no mutation reached a commit.
- Task 1 is `type="tracer"`, committed once with its tests (failing first: the embed was absent).

## Files Created/Modified

- `frontend/dlrcore/static/dlrcore/live.js` - `readJson`, `showUnavailable`, extended `validPayload`, `finally` rescheduling, per-city containment, checked initial payload (18,970 bytes, cap 20,000)
- `frontend/dlrcore/payload.py` - public `build_unavailable_payload(now_utc=None)`
- `frontend/dlrcore/templates/dlrcore/base.html` - `dlr-unavailable-payload` json_script on live pages
- `frontend/homepage/views.py` - `unavailable_payload` on every live render
- `frontend/dlrcore/tests/test_live_browser.py` - `LoadingFailureTests`, `TickerRobustnessTests`, `PayloadCheckTests`, `UI18RefreshTimeTests`
- `frontend/dlrcore/tests/test_script_static.py` - two static checks
- `frontend/homepage/tests.py` - `UnavailablePayloadTests`
- `.planning/workstreams/software-dashboard/docs/FOUNDATION-INTERFACE.md` - shell variable, Python interface, script behaviour, opt-in step, 01-10 behaviour and the IN-04 row
- `.planning/workstreams/software-dashboard/REQUIREMENTS.md` - UI-18 ticked

## Decisions Made

- Banner for a failed first fetch is the existing never-had-data banner (true for that page, claims no earlier update); no new copy.
- The unavailable payload is embedded on every live page, so a rejected initial payload also has a server-worded fallback.
- The document is corrected to the code for IN-04, because the code's behaviour is the safe one.
- WR-01 stays open for the owner; no task touched `lateOnFail` or `resume`'s sleep rule.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Ticker test hit an uncaught-timer-error from the fake clock**
- **Found during:** Task 2 (RED run)
- **Issue:** Playwright's `clock.fast_forward` re-raises an exception thrown inside a timer callback, so the first jump of `test_a_tick_that_throws_does_not_stop_the_late_flip` errored before reaching the planned assertion.
- **Fix:** Tolerate `playwright.sync_api.Error` on that one jump; the later flip is the assertion.
- **Files modified:** `frontend/dlrcore/tests/test_live_browser.py`
- **Verification:** the test failed on `'Weather-based rating' != 'Data late'` before the fix and passes after.
- **Committed in:** `22ec98a`

**2. [Rule 1 - Bug] UI-18 10 s tests used auto-waiting expect, so they could not detect a slower abort**
- **Found during:** Task 3 (mutation check)
- **Issue:** with `ABORT_MS` at 12000 the first draft still passed, because `expect` retries for up to 5 real seconds while the fake clock runs.
- **Fix:** assert immediately after the 250 ms settle that follows the 10 s jump.
- **Files modified:** `frontend/dlrcore/tests/test_live_browser.py`
- **Verification:** both tests fail with `ABORT_MS` 12000, pass with 10000, three repeat runs green.
- **Committed in:** `80073c0`

---

**Total deviations:** 2 auto-fixed (2 Rule 1, both in test code)
**Impact on plan:** none on production behaviour; both make the tests able to fail for the intended reason.

## Issues Encountered

- Known pre-existing failure, not caused by this plan and not fixed (the orchestrator handles it): `test_traceability ...test_approved_gaps_are_on_the_roadmap_requirements_line_of_their_phase (requirement='UI-18')`, `4 != 1`, because the gap-plan list in ROADMAP.md names UI-18. Full suite result: 421 tests run (browser tests included, no skips), 1 failure, that one. Quick suite: 383 tests, the same single failure. Because of it the full suite cannot print a bare OK; UI-18 was ticked on the basis that this is the only failure, as the orchestrator instructed.

## Known Stubs

None.

## Threat Flags

None. The new embedded element carries only the server's own text through `json_script`, and the script writes it with `textContent` and attributes (T-01-33).

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Gap-closure set 01-10 to 01-12 is complete; Phase 01 is ready for re-verification.
- WR-01 (sleep with a visible tab) still waits on the owner (01-VERIFICATION.md Human Verification item 4). A code read of `live.js` for DATA-07 (no rating arithmetic added) is carried over as Human Verification item 2.

## Self-Check: PASSED

- Files: all nine key files found on disk.
- Commits: `177566f`, `22ec98a`, `40e5080`, `80073c0`, `76c5030` are ancestors of HEAD.
- Acceptance criteria re-run per task (greps, counts, `git diff --numstat` of REQUIREMENTS.md at 1 and 1): all pass.

---
*Phase: 01-foundation-and-fail-safe*
*Completed: 2026-11-28*
