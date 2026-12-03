---
phase: 02-history-and-day-ahead-outlook
plan: 03
subsystem: testing
tags: [django, playwright, redirects, browser-tests, cross-workstream-handoff, d-24, d-25, d-26, d-27]
requires:
  - phase: 02-history-and-day-ahead-outlook
    provides: "plan 02-02: citydetail/redirects.py (301 to /city/<slug>/), frontend/testing.py test URLconf, ONE_CARD_URL"
provides:
  - "citydetail/tests/test_redirect_browser.py: real-browser proof that /forecast/?category=Midland, /history/?category=El Paso and an unknown name land on the right detail page"
  - "Shared browser tests (test_live_browser, test_axe_vendor, test_polish_browser) no longer visit the retired Forecast page or the old one-card path"
  - "02-HANDOFF.md: 11-item specification and shared-file list for Aaron (get_city_history, get_day_ahead_status, band_source, DATA-04 wording)"
  - "DATA-04 wording in dashboard-detail REQUIREMENTS.md and ROADMAP.md matches D-26 (2-minute poll, no 10-minute timer)"
  - "Aaron's response on the branch: 22ed275 (reads, band_source, doc, README) and 569ea0c (nav is Overview only)"
affects: [02-04, 02-05, 02-06, 02-07, 02-08]
actuals:
  tokens: 10044
  tasks: 3
  commits: 4
plan_head_before: dd27ca1752a39a3fbceed22f8fc830114e7ec87c
plan_head_after: 549e0aae1ba794b430e18badfd6e8ad2f8169459
tech-stack:
  added: []
  patterns:
    - "Browser redirect tests drive the production redirects through the test URLconf, which contains every production route"
    - "Cross-workstream edits are never silent: every shared file touched is listed by path in a numbered hand-off"
key-files:
  created:
    - frontend/citydetail/tests/test_redirect_browser.py
    - .planning/workstreams/dashboard-detail/phases/02-history-and-day-ahead-outlook/02-HANDOFF.md
  modified:
    - frontend/dlrcore/tests/test_live_browser.py
    - frontend/dlrcore/tests/test_axe_vendor.py
    - frontend/homepage/test_polish_browser.py
    - frontend/dlrcore/tests/test_valuematch.py
    - .planning/workstreams/dashboard-detail/REQUIREMENTS.md
    - .planning/workstreams/dashboard-detail/ROADMAP.md
key-decisions:
  - "History and Forecast nav items: Aaron removed them (569ea0c, nav is Overview only) rather than renaming or keeping them; the route names still resolve so old bookmarks still redirect"
  - "The nav-History browser test in test_redirect_browser.py was removed by Aaron's 569ea0c because the link it clicked no longer exists; three redirect tests remain"
requirements-completed: [DET-03, DET-04, DATA-04]
coverage:
  - id: D1
    description: "A real browser following /forecast/?category=Midland, /history/?category=El Paso or /history/?category=Atlantis ends on /city/midland/, /city/el-paso/ or /city/austin/ showing that one city's card"
    requirement: DET-03
    verification:
      - kind: automated_ui
        ref: "citydetail.tests.test_redirect_browser.OldBookmarkBrowserTests"
        status: pass
    human_judgment: false
  - id: D2
    description: "The shared homepage and dlrcore browser suites no longer request the retired Forecast page or the old one-card path"
    requirement: DET-04
    verification:
      - kind: unit
        ref: "grep -c ForecastPageMixin frontend/homepage/test_polish_browser.py returns 0; grep -c -F /forecast/ frontend/dlrcore/tests/test_live_browser.py returns 0; grep -c one_card_path frontend/dlrcore/tests/test_axe_vendor.py returns 2"
        status: pass
    human_judgment: false
  - id: D3
    description: "02-HANDOFF.md gives Aaron the request shapes, envelopes, locks, the band_source change, the DATA-04 wording change and the shared-file list; the user sent it"
    requirement: DATA-04
    verification: []
    human_judgment: true
    rationale: "Sending the hand-off to Aaron is a human step; evidence is the file and the user's 'sent' reply, and Aaron's two commits answering it"
  - id: D4
    description: "dashboard-detail REQUIREMENTS.md DATA-04 row and ROADMAP.md note say the outlook refreshes with the detail page's 2-minute poll, not on a 10-minute timer"
    requirement: DATA-04
    verification:
      - kind: unit
        ref: "grep DATA-04 .planning/workstreams/dashboard-detail/REQUIREMENTS.md | grep -c 'every 10 minutes' returns 0"
        status: pass
    human_judgment: false
duration: ~5min of task commits (02:03 to 02:08 CST) plus the Aaron checkpoint wait
completed: 2026-12-03
status: complete
---

# Phase 2 Plan 03: Old Bookmarks in a Real Browser and the Aaron Hand-off Summary

**Real-browser proof that old History and Forecast bookmarks land on the right city detail page, shared browser tests cut loose from the retired pages, and an 11-item hand-off that Aaron has already answered with the history and day-ahead reads.**

## Performance

- **Duration:** about 5 min between the first and last task commit (02:03 to 02:08 CST), plus the human checkpoint wait
- **Completed:** 2026-12-03
- **Tasks:** 3 (1 tracer, 1 auto, 1 human-action checkpoint) plus one follow-up commit
- **Files modified:** 8 (6 in this plan's four commits, plus REQUIREMENTS.md and ROADMAP.md edits in the hand-off commit; see list below)

## Accomplishments

- A real Chromium run follows old Forecast and History bookmarks through the production 301s to `/city/midland/`, `/city/el-paso/` and `/city/austin/` (unknown name), each showing exactly one `[data-city]` card for that city and the "Rating details" heading.
- The three Aaron-owned browser test files no longer request the retired Forecast page or the old one-card literal path; the nav href and Tab-order assertions were kept.
- `ValueMatchTwinTests` in `test_valuematch.py` no longer expects `forecast (<city>)` pages (a follow-up the plan did not list, see Deviations).
- `02-HANDOFF.md` carries 11 numbered items with exact files: `get_city_history` (`limit=168`, no clock in the request), `get_day_ahead_status`, the `band_source` widening of `DAY_AHEAD_SELECT` with its four Aaron-owned files, the DATA-04 wording change, the D-27 shared-file list, and the nav, wording-guard, contrast-pair, head/scripts-block and `value_match` follow-ups.
- DATA-04 in this workstream's REQUIREMENTS.md and ROADMAP.md now reads as the 2-minute refresh over the shared cache (D-26).
- The prohibition held: `git diff --name-only dd27ca1..549e0aa` lists none of `datalayer.py`, `test_datalayer.py`, `fixtures.py` or `FOUNDATION-INTERFACE.md`.

## Task Commits

1. **Task 1 (tracer): old bookmarks in a real browser** - `2ba876f` (test)
2. **Task 2: shared browser tests drop the retired pages** - `0506fda` (test)
3. **Follow-up: value-match twin tests drop the retired Forecast pages** - `5306c90` (test)
4. **Task 3: Aaron hand-off and DATA-04 wording (D-26)** - `549e0aa` (docs)

Task 3 then paused at its `checkpoint:human-action`; the user replied "sent".

**Plan metadata:** recorded in the docs commit that carries this SUMMARY.

## Aaron's response (on the branch, not audited here)

After the hand-off was sent, Aaron pushed two commits that the user pulled into `feature/dashboard`. They are recorded here as his response. This plan does not audit them against the spec; plan 02-08 does that.

- `22ed275` feat(software-dashboard): history and day-ahead status reads for detail Phase 2. Touches `dlrcore/datalayer.py` (`get_city_history`, `get_day_ahead_status`), `dlrcore/tests/test_city_history.py` (new), `dlrcore/tests/fixtures.py`, `dlrcore/tests/test_datalayer.py`, `dlrcore/tests/test_wording.py`, `dlrcore/management/commands/value_match.py`, `citydetail/tests/test_view.py`, `frontend/README.md`, `FOUNDATION-INTERFACE.md`, software-dashboard `REQUIREMENTS.md` and `DASHBOARD-REQUIREMENTS.md`. This corresponds to hand-off items 1 to 5, 7, 10 and the DATA-04 wording on his side.
- `569ea0c` feat(software-dashboard): nav is Overview only. Touches `dlrcore/templates/dlrcore/base.html`, `homepage/tests.py`, `homepage/test_overview.py`, `homepage/test_overview_browser.py`, `homepage/test_polish_browser.py` and `citydetail/tests/test_redirect_browser.py` (removed the nav-History click test, since the link is gone). This answers hand-off item 6 (UI-SPEC Open Item 6).

## Files Created/Modified

- `frontend/citydetail/tests/test_redirect_browser.py` - browser redirect tests for old History and Forecast bookmarks
- `frontend/dlrcore/tests/test_live_browser.py` - removed the forecast-table scroll test that requested the retired page
- `frontend/dlrcore/tests/test_axe_vendor.py` - opens `one_card_path("Austin")` instead of the literal old path
- `frontend/homepage/test_polish_browser.py` - dropped the forecast path from PAGES and every visit list, removed `ForecastPageMixin`
- `frontend/dlrcore/tests/test_valuematch.py` - twin tests no longer expect Forecast pages
- `.planning/workstreams/dashboard-detail/phases/02-history-and-day-ahead-outlook/02-HANDOFF.md` - the 11-item hand-off to Aaron
- `.planning/workstreams/dashboard-detail/REQUIREMENTS.md` - DATA-04 row reworded (D-26)
- `.planning/workstreams/dashboard-detail/ROADMAP.md` - one D-26 note under Phase 2's Requirements line

## Decisions Made

- The nav items History and Forecast were removed by Aaron instead of kept or renamed (UI-SPEC Open Item 6). The redirect routes and names stay.
- The test for the nav History click was dropped (by Aaron's commit) rather than rewritten, because the link no longer exists.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Value-match twin tests still expected Forecast pages**
- **Found during:** Task 2 (browser test cleanup)
- **Issue:** `ValueMatchTwinTests` in `frontend/dlrcore/tests/test_valuematch.py` expected `forecast (<city>)` pages that plan 02-02 retired, so the twin tests would fail. The file was not in the plan's `files_modified`.
- **Fix:** Dropped the Forecast page expectations from the twin tests. Listed in hand-off item 11.
- **Files modified:** `frontend/dlrcore/tests/test_valuematch.py`
- **Committed in:** `5306c90`

**2. [Documentation] Hand-off grew from 9 to 11 items**
- **Issue:** Two follow-ups found during plan 02-02 and Task 2 (the `value_match` command cannot reach the one-card page; the twin-test edit) belong in the hand-off so no shared-file edit is silent. Added as items 10 and 11 in `549e0aa`.

---

**Total deviations:** 1 auto-fixed (1 blocking), 1 documentation extension
**Impact on plan:** Both stay inside the plan's purpose (retire the old pages, keep every shared-file edit visible to its owner). No scope creep.

## Issues Encountered

- The `commits` count measured from the ledger (`rev-list dd27ca1..HEAD`) is 6, because Aaron's two commits (`22ed275`, `569ea0c`) landed on the branch after this plan's last commit. The plan's own commits are 4 and `plan_head_after` is set to the plan's last commit (`549e0aa`), so `rev-list plan_head_before..plan_head_after` is 4.
- Non-browser regression run: `python manage.py test citydetail dlrcore homepage --exclude-tag browser` ran 1095 tests with 2 failures, both already logged in `deferred-items.md` (items 2 and 3) as Windows or machine specific foundation tests (Aaron's): `NoSecretInStaticFilesTests.test_no_served_static_file_carries_the_key_or_the_host` (backslash keys in the static file listing) and `WireErrorTests.test_closed_port_is_a_connection_error` (`timeout` instead of `connection`). Neither touches code in this plan.

## Known Stubs

None. No stub patterns in the files created or modified by this plan.

## Threat Flags

None. This plan adds tests and planning documents only. Threat T-02-08 (silent shared-file edits) is mitigated by `02-HANDOFF.md` listing every shared file by path and the user sending it; T-02-09 (request parameters to PostgREST) is mitigated in the hand-off by fixed `CITIES` keys, an int-checked `hours` clamped to 168 and no request input in the cache key.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Aaron's reads are on the branch, so plan 02-08 (checkpoint on the real reads) can start once the intervening plans are done. Hand-off items 3 (`band_source` in DAY_AHEAD_SELECT) and 1 to 2 (envelopes, locks, `limit=168` request) are to be audited by plan 02-08, not here.
- Open follow-ups from the hand-off that depend on Aaron: items 7 (wording-guard narrowing), 8 (contrast pairs, optional) and 9 (head/scripts blocks in `base.html`).

---
*Phase: 02-history-and-day-ahead-outlook*
*Completed: 2026-12-03*

## Self-Check: PASSED

- FOUND: frontend/citydetail/tests/test_redirect_browser.py
- FOUND: .planning/workstreams/dashboard-detail/phases/02-history-and-day-ahead-outlook/02-HANDOFF.md
- FOUND commits: 2ba876f, 0506fda, 5306c90, 549e0aa (all ancestors of HEAD)
