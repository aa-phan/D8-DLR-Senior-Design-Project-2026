---
phase: 02-history-and-day-ahead-outlook
plan: 07
subsystem: ui
tags: [javascript, dom-parser, fragment-swap, roving-tabindex, playwright, a11y, d-17, d-18, d-26]
requires:
  - phase: 02-history-and-day-ahead-outlook
    provides: "plan 02-06 endpoint history and outlook blocks (change values, time lines, captions, fragments); 02-01 owner decisions OI-1 and OI-2 (both APPROVED)"
provides:
  - "detail.js refreshes history and outlook: DOMParser into an inert document, refusal check, replaceChildren on the three body regions only, gated on data-history-change / data-outlook-change"
  - "chart.js: window switch (no request, replaceState, aria-current), one Tab stop with arrow/Home/End/Escape, citydetail:history-swapped follow-up"
  - "test_chart_script_static.py guard and extended test_script_static.py"
  - "test_history_browser.py: 27 Chromium tests and six review screenshots under 02-screenshots/"
affects: [02-08]
actuals:
  tokens: 17000
  tasks: 3
  commits: 3
plan_head_before: ecfa9ef35c080dbeb6399373687a5b217d8599ab
plan_head_after: c1f3c77a30ada9a4c520aded698f86fd1c1beceb
tech-stack:
  added: []
  patterns:
    - "Build and check every fragment off-page before touching the page; one refused piece changes nothing and is retried next poll"
    - "Change-only setters (text and hidden) so an unchanged poll makes zero DOM mutations"
    - "Section-level custom event as the hand-off between the refresh script and the interaction script"
key-files:
  created:
    - frontend/citydetail/static/citydetail/chart.js
    - frontend/citydetail/tests/test_chart_script_static.py
    - frontend/citydetail/tests/test_history_browser.py
    - .planning/workstreams/dashboard-detail/phases/02-history-and-day-ahead-outlook/02-screenshots/ (6 PNG)
  modified:
    - frontend/citydetail/static/citydetail/detail.js
    - frontend/citydetail/templates/citydetail/detail.html
    - frontend/citydetail/tests/test_script_static.py
    - .planning/workstreams/dashboard-detail/phases/02-history-and-day-ahead-outlook/deferred-items.md
key-decisions:
  - "Captions live outside the swapped region, so detail.js writes their text, creates them (hidden, then chart.js applies the window) when the page was served without them and removes them when the server sends null; this makes a page that loaded without a chart pick one up on a later poll"
  - "The deferral also waits while the pointer is over the table region, not only the chart (a superset of the plan's rule; protects a table the reader is scrolling)"
  - "Horizontal scroll position of .chart-scroll and .table-scroll is restored after a swap (scrollLeft only; the shared forbidden table bans the other scroll names)"
  - "A malformed history or outlook block is skipped on its own and never rejects the answer, so the Phase 1 sections keep refreshing"
requirements-completed: [DET-03, DATA-04, UI-09, UI-10]
coverage:
  - id: D1
    description: "History and outlook swap in place only on a changed value, safely, without disturbing focus, scroll or disclosure state"
    requirement: DATA-04
    verification:
      - kind: integration
        ref: "citydetail.tests.test_history_browser (ChartSwapTracerTests, RefreshTests, RefusalTests, NothingMovesTests)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Window switch, one-stop keyboard reading and hover tooltip behave as the UI-SPEC says"
    requirement: UI-09
    verification:
      - kind: integration
        ref: "citydetail.tests.test_history_browser (HoverTests, KeyboardTests, WindowSwitchTests)"
        status: pass
    human_judgment: false
  - id: D3
    description: "Both scripts stay inside the shared forbidden table; chart.js has one focus call in moveTo, no request, no timer"
    requirement: UI-10
    verification:
      - kind: unit
        ref: "citydetail.tests.test_chart_script_static, citydetail.tests.test_script_static"
        status: pass
    human_judgment: false
  - id: D4
    description: "Layout backstops E1, E4, E5 (automated half) and the E6 and Data late screenshots"
    requirement: UI-10
    verification:
      - kind: integration
        ref: "citydetail.tests.test_history_browser.LayoutBackstopTests / ScreenshotTests"
        status: pass
    human_judgment: true
    rationale: "The screenshots are the review half of each backstop; they are for /gsd-ui-review"
duration: 55min
completed: 2026-12-03
status: complete
---

# Phase 2 Plan 07: Live history and outlook in the browser Summary

**The existing 2-minute poller now swaps the history chart, tables and outlook table in place when their change value moves (parsed into an inert document, refused if it holds script, frame, object, embed, on* attributes or javascript: URLs), and a 5 KB chart.js gives the window switch, a one-Tab-stop arrow-key chart and the swap follow-up, all proven in Chromium.**

## Accomplishments

- **Tracer (Task 1, 83430d38):** OI-2 re-checked in 02-01-SUMMARY (APPROVED). detail.js builds and checks both history fragments before replacing the children of `[data-history-body]` and `[data-history-tables]`; the opened "Show as table" element stays the same node and open. The tracer gate re-ran the verify commands (static guard 19 OK, browser module and Phase 1 browser tests OK) before expanding. Because the swap, the text slots, the outlook path and the deferral all hang off two functions (`applyHistory`, `applyOutlook`), the whole detail.js change landed in this commit; Task 2 was then chart.js, the script tag and the guard.
- **chart.js (Task 2, ca4f5f7a):** one IIFE, no request, no timer. One `.focus(` call, in `moveTo`, called only from `onKeydown`. The address is set with `URL` and `searchParams`.
- **Browser proof (Task 3, c1f3c77a):** 27 Chromium tests (hover, keyboard, one tooltip, switch, window survives a swap, deferral by focus and by pointer, no swap without change, late outlook notice, new outlook issue, sideways scroll kept, ten refused-markup variants, partial refusal, malformed block, nothing-moves, E1/E4/E5). A mutation check (removing the `on*` rule) made ten of them fail, then was reverted.

## Verification

- `manage.py test dlrcore homepage citydetail --exclude-tag browser`: **1211 tests OK** (baseline 1196; +15 static-guard tests).
- `manage.py test dlrcore homepage citydetail --tag browser`: **185 tests OK** (baseline 158; +27).
- `manage.py test citydetail` (browser included): 425 OK.
- Source assertions: `grep -c DOMParser detail.js` 1 (at least 1); `grep -c chart.js detail.html` 1; `grep -c citydetail:history-swapped detail.js` 2; six PNGs in 02-screenshots.
- Sizes: detail.js 22,106 bytes (cap raised 20,000 to 24,000 as the plan allows), chart.js 5,091 bytes (cap 8,000).

## Screenshots for /gsd-ui-review (02-screenshots/)

`history-chart-1366.png`, `history-chart-1024.png`, `history-chart-390.png`, `history-seven-days-table-1366.png`, `loading-shell-technical-opened-1366.png`, `history-data-late-1366.png`.

- **Loading shell (E6):** the page shows Phase 1's "Details unavailable right now" sentence in place of the Technical details disclosure, so the Day-ahead group is not reachable while loading. The history and outlook sections do show their placeholder bars. Mismatch recorded for review (deferred-items.md item 6).
- **Data late:** the chart ends at 2:00 PM (its newest row); the card badge "Data late", the note slot and "History as of 2:00 PM CST" are all visible.
- **390 px:** the chart wrapper scrolls (the axis is cut at the wrapper edge by design); the outlook table wraps its first columns and scrolls for the rest; the page itself does not scroll sideways.
- Every screenshot shows the Phase 1 multi-line template comments as page text (deferred-items.md item 1, pre-existing).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] `scrollTop` tripped the shared forbidden table**
- **Found during:** Task 1. The scroll-restore helper used `scrollTop`, which contains the banned `scrollTo`.
- **Fix:** restore only `scrollLeft` (the case that matters: a chart slid sideways); added the pointer-over-table deferral to protect a table being scrolled vertically instead.
- **Commit:** 83430d38

**2. [Rule 3 - Blocking] Playwright hover refused by the crosshair line**
- **Issue:** the hovered point's own crosshair line "intercepts pointer events" in Playwright's actionability check; a real pointer is unaffected (the line is inside the same group).
- **Fix:** `hover(force=True)` in the tests; route handlers get an `unroute_all` cleanup so no pending-task warnings print.
- **Commit:** c1f3c77a

**3. [Interpretation] E1 at 1024 px**
- The plan expected the chart wrapper to scroll at 1024 px. Measured: at 1024 the column is still 910 px and the 904 px chart fits, so the wrapper has nothing to scroll; the page does not scroll either. The test asserts exactly that, and adds 683 px (200 percent zoom of 1366) and 390 px, where the wrapper does scroll. Screenshots exist at 1366, 1024 and 390.

**4. [Scope] Task 1 carried the Task 2 detail.js pieces** (text slots, outlook path, deferral), as explained above. No behaviour moved between tasks.

**Total deviations:** 4, none changing scope.

## Deferred Issues

Item 6 (loading-shell Technical details) added to deferred-items.md. Item 1 (Phase 1 template comments printing as page text) is unchanged and now visible in every review screenshot.

## Notes for 02-08

- Both scripts load on every city page (`detail.js` then `chart.js`, both `defer`). chart.js applies the visitor's window on load from `aria-current`, which the server sets from `?window=`.
- The history `data-history-change` / `data-outlook-change` attributes are rewritten by detail.js only after a successful swap; a refused answer keeps the old value.
- Captions are created and removed by detail.js (not part of any fragment); a page served without a chart gets them on the poll that brings the chart.
- `DLR_SCREENSHOT_DIR=<dir> manage.py test citydetail.tests.test_history_browser.ScreenshotTests` regenerates the PNGs; without the variable those tests only assert the page state.
- `test_history_browser.HistoryBrowserTestCase` (subclass of the Phase 1 `DetailBrowserTestCase`) stubs all five reads and is reusable for further browser tests.

## Known Stubs

None.

## Threat Flags

None. T-02-18 mitigated and proven (ten refused markup variants plus partial and outlook refusal, nothing executes, page and stored change value unchanged). T-02-19 mitigated (single focus call guarded statically; address built through `URLSearchParams`). T-02-20 mitigated (chart.js has no fetch or timer; poller untouched).

## Self-Check: PASSED

Files found: chart.js, test_chart_script_static.py, test_history_browser.py, six PNGs. Commits found: 83430d38, ca4f5f7a, c1f3c77a.
