---
phase: 02-overview-page
plan: 05
subsystem: ui
tags: [javascript, live-script, overview, summary-recount, late-flip, browser-tests, d-08, d-14, d-15, fresh-01, sta-05, ui-12]

requires:
  - phase: 02-overview-page
    provides: plan 02-03 payload fields (headline_figure, headline_words, current_until_display, is_provisional, summary) and summary_vectors.json; plan 02-04 overview.html slots
provides:
  - live.js writes the split headline, Provisional and Current until slots on every refresh, flip and unavailable fallback
  - renderSummary, the recount of both summary lines from the cards' data-state, and window.DLRLive.summaryLines
  - test_script_static cap raised to 26 kB, dialogs and sound forbidden, the card's fixed phrases kept out of the script
  - homepage/test_overview_browser.py (14 browser tests) and test_every_slot_the_script_writes_is_named
  - FOUNDATION-INTERFACE.md sections for the card slots, the summary recount, the overview card and the reusable test helpers
affects: [02-06, 02-07, dashboard-detail]

actuals:
  tokens: 8500
  tasks: 2
  commits: 2

plan_head_before: bb8d373a5c6b6bb11d4247efc45f50b3c2f0a1d3
plan_head_after: 5b38dd22752fdbf35f63efcd6d0815b55fe5cd0b

tech-stack:
  added: []
  patterns:
    - "Every card slot write goes through the null-safe write-when-different helpers, so the one-card panel and the overview share one showVariant"
    - "The summary recount reads each card's data-state, never the payload's states, so the offline flip to Data late is counted with no extra bookkeeping"
    - "renderSummary wraps its whole body in try/catch and blanks both lines on error; it is called from the tick, not from scheduleTick's finally block"
    - "A doc-to-script test reads the slot names out of live.js and requires each to be named in the interface document"

key-files:
  created:
    - frontend/homepage/test_overview_browser.py
  modified:
    - frontend/dlrcore/static/dlrcore/live.js
    - frontend/dlrcore/tests/test_script_static.py
    - frontend/dlrcore/tests/test_interface_doc.py
    - .planning/workstreams/software-dashboard/docs/FOUNDATION-INTERFACE.md

key-decisions:
  - "A late card keeps its Provisional badge: showLate passes entry.is_provisional into the late variant (02-RESEARCH A7) and passes current_until_display as null so the until slot hides"
  - "summaryLines treats a summary item whose state or label is not a string as a malformed summary and returns two empty lines (the Python composer does not check types; no shared vector covers it)"
  - "The recount's state source is the DOM, the label and name source is the newest valid payload's summary, falling back to the unavailable payload's, else both lines blank"

patterns-established:
  - "OverviewLiveTestCase (load_overview, card_text, card_hidden, summary, card_order, boxes, open_loading) is the browser harness for overview tests"

requirements-completed: [OVR-02, FRESH-01, STA-05, HEAD-01, UI-12, UI-16]

status: complete
---

# Phase 2 Plan 05: Live overview updates Summary

**`live.js` now keeps the overview honest between server responses: it rewrites each card's split headline, "Current until" line and Provisional badge on every refresh and late flip, and recounts the summary from the cards' own states, so a card that turns Data late offline is counted late within one 15-second tick.**

## Accomplishments

- **Tracer (919aa30).** One refresh that changes every city's state rewrites every card (label, figure, words, Provisional, until and until-time all equal the answer's entry) and both summary lines (equal to Python's `summary_lines` over that answer), and the announcer speaks once per city in order.
- **Card slots.** `showVariant` writes `headline-figure` and `headline-words` (words hidden when null), `provisional` and `until`/`until-time`. On a page without a `headline-figure` slot (the one-card panel) the whole headline still goes into `headline`, so every Phase 1 browser test passes unchanged (44 of 44). The late variant carries the figure, the words and the row's `is_provisional`, and no until time.
- **Summary recount.** `summaryLines(summary, cards)` and `renderSummary()`; the script holds the separator only, labels come from the payload. It runs after every tick, applied answer, `showAllLate` and `showUnavailable`.
- **Gates.** `MAX_BYTES = 26 * 1000`; `alert(`, `confirm(`, `prompt(` and `new Audio` forbidden; "Current until", "Provisional" and "Model estimate" kept out of the script's code; `renderSummary` and `summaryLines` required.
- **Browser tests (5b38dd2).** Late flip offline with the 285 s / 315 s boundary (`04:45` then `00:30`), no dialog or sound, the sleep rule (4 data late), Loading (server text stays, then counts), failed first fetch (4 data unavailable plus the never banner), database banner keeps the counts, every shared vector through `DLRLive.summaryLines`, no card moves, a second identical answer writes nothing inside `main`, focus and scroll survive a refresh, fixed card order, and a recount that throws on every tick still lets the card flip.
- **Interface document.** Real script size (25,311 bytes against the 26 kB cap), the card-slot and summary-recount bullets, `summaryLines`, dialogs and sound in "What it never does", `### The overview card`, `ONE_CARD_URL`, `one_card_path`, `summary_vectors.json` tested from both sides. `test_every_slot_the_script_writes_is_named` fails if `live.js` writes a slot the document does not name.

## Task Commits

1. **Task 1 (tracer): live card slots and summary recount** - `919aa30` (feat)
2. **Task 2: late flip, Loading, shared vectors, stability and no-alarm tests** - `5b38dd2` (test)

## Verification

- `manage.py test homepage.test_overview_browser --tag browser`: 14 tests OK, none skipped.
- `manage.py test dlrcore.tests.test_script_static dlrcore.tests.test_interface_doc`: 29 tests OK.
- `manage.py test dlrcore.tests.test_live_browser --tag browser`: 44 tests OK, none skipped.
- `manage.py test` (full suite, end of wave 4): 524 tests OK (509 before plus 15 new), none skipped; it ran in about 91 s on this machine.
- Acceptance greps give the counts the plan names; `wc -c live.js` is 25,311 (689 bytes under the cap).
- Tracer gate: the tracer's three verify commands were re-run end to end after the commit's final state of `live.js` (Task 2 re-ran all of them inside the full suite) and passed before the expansion task.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Test fixture for the all-weather-based cases**
- **Found during:** Task 2
- **Issue:** My first sleep-rule and Loading tests used `rows_all_four()` as "four weather-based", but that fixture gives Corpus Christi 1,500 A (below normal), so the summary read "3 weather-based, 1 below normal".
- **Fix:** Added a local `weather_based_rows()` (one default row per city) and used it for both tests. No production change.
- **Files modified:** frontend/homepage/test_overview_browser.py
- **Commit:** 5b38dd2

**2. [Rule 2 - Missing critical functionality] The recount's slot lookups sit inside its try block**
- **Found during:** Task 2 (T-02-12)
- **Issue:** My first `renderSummary` looked up the two summary slots before the try block, so the plan's "wrap the whole body" was not true; a throwing lookup would have escaped into the tick (the ticker still survives through scheduleTick's finally block, but the lines would not have been blanked).
- **Fix:** Moved the lookups inside the try; the catch blanks whatever it found.
- **Files modified:** frontend/dlrcore/static/dlrcore/live.js
- **Commit:** 5b38dd2

**Other adjustments (not rule-driven):** I shortened four of my own comments in `live.js` to keep margin under the cap (25,311 of 26,000 bytes); added `test_a_malformed_summary_gives_two_empty_lines` and the throwing-recount test, which the plan's prohibitions call for but its task text does not list.

## Known Stubs

None.

## Threat Flags

None beyond the plan's threat model. T-02-10 (summary counting a late card as current) is mitigated and covered by the late-flip, sleep-rule and vector tests; T-02-11 (DOM writes) by `setText` and `setHidden` only, with `innerHTML` and relatives still forbidden by `test_script_static`; T-02-12 (recount stopping the ticker) by the try/catch and the throwing-recount test.

## Issues Encountered

- Headroom: `live.js` is 25,311 bytes of 26,000. Plan 02-06 or dashboard-detail should not add more to the script without raising the cap or trimming.
- The overview was proved in headless Chromium only; the 1366 by 768 layout, greyscale, keyboard-order and axe evidence stay with plan 02-07.

## Self-Check: PASSED

- Files exist: live.js, test_script_static.py, test_interface_doc.py, test_overview_browser.py, FOUNDATION-INTERFACE.md.
- Commits 919aa30 and 5b38dd2 are ancestors of HEAD.
