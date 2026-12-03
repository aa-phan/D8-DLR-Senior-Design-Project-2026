---
phase: 02-history-and-day-ahead-outlook
verified: 2026-12-03T19:00:00Z
status: passed
score: 5/5 must-haves verified
covered_files:
  - ".planning/workstreams/dashboard-detail/phases/02-history-and-day-ahead-outlook/02-01-PLAN.md"
  - ".planning/workstreams/dashboard-detail/phases/02-history-and-day-ahead-outlook/02-01-SUMMARY.md"
  - ".planning/workstreams/dashboard-detail/phases/02-history-and-day-ahead-outlook/02-02-PLAN.md"
  - ".planning/workstreams/dashboard-detail/phases/02-history-and-day-ahead-outlook/02-02-SUMMARY.md"
  - ".planning/workstreams/dashboard-detail/phases/02-history-and-day-ahead-outlook/02-03-PLAN.md"
  - ".planning/workstreams/dashboard-detail/phases/02-history-and-day-ahead-outlook/02-03-SUMMARY.md"
  - ".planning/workstreams/dashboard-detail/phases/02-history-and-day-ahead-outlook/02-04-PLAN.md"
  - ".planning/workstreams/dashboard-detail/phases/02-history-and-day-ahead-outlook/02-04-SUMMARY.md"
  - ".planning/workstreams/dashboard-detail/phases/02-history-and-day-ahead-outlook/02-05-PLAN.md"
  - ".planning/workstreams/dashboard-detail/phases/02-history-and-day-ahead-outlook/02-05-SUMMARY.md"
  - ".planning/workstreams/dashboard-detail/phases/02-history-and-day-ahead-outlook/02-06-PLAN.md"
  - ".planning/workstreams/dashboard-detail/phases/02-history-and-day-ahead-outlook/02-06-SUMMARY.md"
  - ".planning/workstreams/dashboard-detail/phases/02-history-and-day-ahead-outlook/02-07-PLAN.md"
  - ".planning/workstreams/dashboard-detail/phases/02-history-and-day-ahead-outlook/02-07-SUMMARY.md"
  - ".planning/workstreams/dashboard-detail/phases/02-history-and-day-ahead-outlook/02-08-PLAN.md"
  - ".planning/workstreams/dashboard-detail/phases/02-history-and-day-ahead-outlook/02-08-SUMMARY.md"
  - "frontend/citydetail/history.py"
  - "frontend/citydetail/outlook.py"
  - "frontend/citydetail/redirects.py"
  - "frontend/citydetail/static/citydetail/chart.js"
  - "frontend/citydetail/static/citydetail/detail.css"
  - "frontend/citydetail/static/citydetail/detail.js"
  - "frontend/citydetail/urls.py"
  - "frontend/citydetail/views.py"
  - "frontend/dlrcore/datalayer.py"
covered_digest: "v3:sha256:d0d5ee52bcdf5f024d1f72664b9b4c2c0c5aed27bf494fc84b451598877e158e"
behavior_unverified: 0
overrides_applied: 0
human_verification:
  - test: "Open /city/austin/ against the live database (real Supabase reads, real 168-row history, real day_ahead_status) and look at the history chart and Tomorrow's outlook"
    expected: "Chart points match the city's last 24 hours and 7 days of city_rating rows; the outlook lists the real upcoming rows with the label; Outlook delayed shows only when the status row is late"
    why_human: "Every automated check stubs the database client (dlrcore.supabase.fetch). The real Supabase service was never called in this verification, so a column or row-shape difference between the stub and production cannot be ruled out by grep or tests."
  - test: "Retake the review screenshots in 02-screenshots/ and look at them (1366, 1024 and 390 wide, 24 hours and 7 days, tooltip open)"
    expected: "History and Tomorrow's outlook read as two separate sections (solid card with chart versus dashed text table); no comment text on the page"
    why_human: "Visual separation (success criterion 4) is a judgment about appearance. The saved screenshots were taken at c1f3c77a, before the comment-text fix e2d9690f, so they still show raw template comment text; they do not show the current page."
---

# Phase 2: History and day-ahead outlook Verification Report

**Phase Goal:** The operator can see how the city's rating moved over the last day or week, and what the planning estimate for tomorrow is, without mistaking either for the current rating.
**Verified:** 2026-12-03
**Status:** passed (both human checks resolved 2026-12-03, see below)
**Re-verification:** No, initial verification
**Code under test:** `feature/dashboard` at cc53a0f8 (HEAD), working tree clean apart from the four untracked files that must not be committed.

## Goal Achievement

### Observable Truths (ROADMAP success criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | History chart points equal the `city_rating` rows for the city and window (24 h or 7 d), following the UI-09 chart rules | VERIFIED | `citydetail/history.py` `build_history` makes one point per row with a rating (`_window`, `points`), windows end at the newest row (`window_rows`, no wall clock). `datalayer.get_city_history` (`dlrcore/datalayer.py:291-321`) reads `city_rating` with `city=eq.<KEY>`, `order=valid_time.desc`, `limit=168`, no time key, drops rows of another city, sorts ascending. `test_real_reads` proves 24 ascending points through the real data layer with only `supabase.fetch` stubbed. My own fixture run (script in the scratchpad) with a gap, a fallback hour, a below-normal hour, a settings change and a backfill hour produced: 10 points for 10 rows; segments split at the gap (never joined) in roles info/neutral/info; one dashed normal-rating segment per run plus a "Normal rating" label; one neutral shading rect for the Normal-rating-in-use hour; two "Settings changed" markers (second label dropped for overlap); one Archive strip with the "Archive" label; the below-normal hour typed `below_normal`; tooltip lines carry time, amps, percent and state. Both windows are server-rendered and `chart.js` only toggles `hidden`/`aria-current` (no fetch, no coordinates). |
| 2 | Outlook lists every upcoming row for the city with band, percentage against normal, Central Time, and the label "Planning estimate, not validated. Does not affect the current rating." | VERIFIED | `citydetail/outlook.py` `LABEL` is the exact sentence; `build_outlook` emits one row per upcoming row in time order with `time_text` (Central Time), `predicted`, `range` ("Likely between X A and Y A") and `compared` (`whole_percent` against the newest row's `static_rating_amps`, D-22). Rows are dropped only when their own aged `lead_minutes` has run out (documented Pitfall 7 rule, same as the retired Forecast page); a missing `lead_minutes` keeps the row. `_outlook_body.html` renders them. `test_real_reads` shows four rows in time order and no Midland row on the Austin page. The label is shown in every state except "unavailable" (read never succeeded). |
| 3 | "Outlook delayed" appears when `day_ahead_status.is_late` is true | VERIFIED | `outlook.compose_section` sets `NOTICE_LATE = "Outlook delayed. Some expected values have not arrived yet."` when `status_row["is_late"] is True`; `_outlook.html` has a `role="status"` notice slot. `test_real_reads` shows the notice with a late Austin status row, no notice when on time, and no notice from a late Midland status row. The notice is not shown when the status read itself never succeeded (rows still show, no false claim). |
| 4 | History and outlook are visually separate | VERIFIED (code) / human check for appearance | Separate `<section>`s (`data-detail-section="history"` and `outlook`) with different surfaces: history is a solid card with an SVG chart, the outlook is a dashed-border text table with no chart. No outlook, forecast or day-ahead token appears in any `_history*.html` template (grep empty); the history model is built only from `city_rating` rows, so no day-ahead value can enter the chart (UI-10, D-19). Appearance is listed under human verification because the saved screenshots are stale. |
| 5 | `/history/` and `/forecast/` are replaced by the detail view or redirect to it | VERIFIED | `frontend/frontend/urls.py:25-26` route both to `citydetail.redirects`, which answer 301 to `/city/<slug>/` (exact display name only, Austin otherwise, `never_cache`). Test `test_redirects`/`test_redirect_browser` pass. `homepage.views.forecast` and `forecast.html` are gone; the one-card `history` view is reachable only through the test URLconf `frontend/testing.py` (`/one-card/`), a recorded deviation from D-27 (user decision 2026-12-03). The nav in `base.html` shows Overview only, so no link points at either URL. |

**Score:** 5/5 truths verified. 0 behavior-unverified.

### Requirements Coverage

| Requirement | Description | Status | Evidence |
|-------------|-------------|--------|----------|
| DET-03 | History chart, 24 h with 7-day switch | SATISFIED | Truth 1; no-JS `?window=` link (whitelisted in `views._selected_window`) plus `chart.js` in-place switch |
| DET-04 | Day-ahead outlook with band, label, "Outlook delayed" | SATISFIED | Truths 2 and 3 |
| DATA-04 | Reads `day_ahead_upcoming` and `day_ahead_status` on open and with the 2-minute refresh (D-26) | SATISFIED | `views._detail_reads` runs the five reads concurrently through the shared data layer; the refresh endpoint carries `history`/`outlook` fragments and opaque change values; wording in `DASHBOARD-REQUIREMENTS.md:392`, `software-dashboard/REQUIREMENTS.md:97` and `dashboard-detail/REQUIREMENTS.md` matches D-26 |
| UI-09 | Chart rules | SATISFIED | Truth 1 fixture run covers solid line, labelled dashed normal line, neutral shading, caution role, gaps, Settings changed marker, Archive label, hover/focus tooltip |
| UI-10 | History and outlook kept visually separate | SATISFIED (appearance: human check) | Truth 4; next-hour band deliberately not drawn (optional per UI-10) |

No orphaned requirements: the five IDs mapped to Phase 2 in `REQUIREMENTS.md` all appear in the plans.

### Required Artifacts and Wiring

| Artifact | Status | Details |
|----------|--------|---------|
| `frontend/citydetail/history.py` (608 lines) | VERIFIED | Pure chart model, called by `views._history_context` |
| `frontend/citydetail/outlook.py` (260 lines) | VERIFIED | Pure outlook composer, called by `views._compose_outlook` |
| `frontend/citydetail/redirects.py`, `urls.py`, `frontend/frontend/urls.py` | VERIFIED | Wired at lines 24-26 |
| `templates/citydetail/_history*.html`, `_outlook*.html`, `detail.html` | VERIFIED | Included in order: forecast, history, outlook, about, technical |
| `static/citydetail/chart.js`, `detail.js`, `detail.css` | VERIFIED | Loaded from `detail.html`; `detail.js` swaps fragments only when the change value differs |
| `dlrcore/datalayer.py` `get_city_history`, `get_day_ahead_status`, `DAY_AHEAD_SELECT` + `band_source` | VERIFIED | Present at lines 37, 291, 324; views call them with the documented signatures (`views.py` `_read_history`, `_read_status`) |

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
|----------|------|--------|-----------|--------|
| History chart/table | `model.windows[*].points` | `get_city_history` -> `supabase.fetch("city_rating", ...)` | Yes, through the real data layer in `test_real_reads` (fetch stubbed) | FLOWING |
| Outlook table | `model.rows` | `get_day_ahead_upcoming` + `get_day_ahead_status` | Yes (same test) | FLOWING |
| Day-ahead Technical group | 3 fields (band source, issued at, missing targets) | upcoming `band_source`, status `newest_issued_at`, `missing_targets` | Yes | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Whole suite | `cd frontend && .venv/bin/python manage.py test` | Ran 1416 tests, OK (230 s), system check clean | PASS |
| UI-09 feature fixture | scratchpad `probe.py` calling `history.build_history` | Gap, fallback, below-normal, fingerprint change, archive all drawn as listed under truth 1 | PASS |
| Template comment text on page | `grep -rn "{#" frontend/citydetail/templates` | No matches; `test_template_comments` guards it | PASS |

### Probe Execution

SKIPPED: the phase declares no `probe-*.sh` scripts and `scripts/*/tests/` holds none for this phase.

### Hand-off items (02-HANDOFF.md) checked in code

| Item | Status in code |
|------|----------------|
| 1-3 reads and `band_source` | Landed (commit 22ed275c), match the stubs (plan 02-08 comparison, spot re-read above) |
| 4 DATA-04 wording | Done in both software-dashboard files |
| 5 shared-file edits told to Aaron | Listed in the hand-off |
| 6 nav after redirects | Done: `base.html` nav is Overview only (569ea0c3) |
| 7 `_DETAIL_EXEMPT` | Done: narrowed to `details.technical` (`dlrcore/tests/test_wording.py:213-220`) |
| 8 chart contrast pairs in shared `test_contrast.py` | Still open, optional; pinned in `citydetail/tests/test_chart_contrast.py` |
| 9 `head`/`scripts` blocks in `base.html` | Still open (`base.html` has only title, heading, nav, content blocks); Phase 1 carry-over, `detail.html` works around it |
| 10 `value_match` command URLconf | Done: `value_match.py:149` enables `ROOT_URLCONF="frontend.testing"` |
| README rows | Done: `frontend/README.md:9,15,16` say "redirects" |

The 02-08 summary's "items 4 to 11 remain open" is out of date; only 8 and 9 (and cosmetic ones below) are open.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (phase files) | - | TBD/FIXME/XXX | none found in the checked source files | - |
| `homepage/static/css/style.css` | 730 | Stale comment "Data table (Forecast)" | Info | Cosmetic, Aaron's file |
| `deferred-items.md` item 6 | - | Loading shell shows Phase 1's "Details unavailable" instead of the Technical disclosure, so the Day-ahead group is not reachable while loading | Info | Recorded for `/gsd-ui-review`; not a success-criterion failure |
| `deferred-items.md` items 2 and 3 | - | Two Windows-only foundation tests | Info | Pass on this machine (suite is 1416 OK) |

### Human Verification Required

1. **Live read check.** Open `/city/austin/` against the real database. Expected: chart points equal the real `city_rating` rows for each window; the outlook lists real upcoming rows; "Outlook delayed" matches the real `day_ahead_status.is_late`. Why human: all tests stub `supabase.fetch`; the live service was not called here.
2. **Look at the current page.** Retake `02-screenshots/` (the saved ones predate fix e2d9690f and show raw template comment text) and confirm History and Tomorrow's outlook read as two different things at 1366, 1024 and 390 wide.

### Human Verification Resolved (2026-12-03, Aaron's assistant on Aaron's instruction)

1. **Live read check: done.** A dev server on this branch (f21b605b) read the real Supabase database, and `/city/<slug>/data/` was fetched for all four cities. Each history block was in the chart state ending at the newest row (18:00 UTC, "Up to 12:00 PM CST"). Austin carried 24 points in the 24-hour window and 168 in the 7-day window (192 `data-point` marks; 192 table rows plus 2 headers), and the table values were real (for example 12:00 PM CST 1,746 A, 4% below normal). Each outlook listed the real upcoming rows: issued 12:06 PM CST, first target Dec 3 6:00 PM CST, Austin 1,456 A likely between 1,210 A and 1,731 A, 20% below normal. The El Paso row carried the Mountain Time note. No city was late, so no "Outlook delayed" notice appeared, consistent with `is_late`. Page load was 0.34 s.
2. **Screenshots: retaken.** `02-screenshots/` was regenerated after e2d9690f with `DLR_SCREENSHOT_DIR=... manage.py test citydetail.tests.test_history_browser.ScreenshotTests` (4 OK). No template comment text appears. At 1366 and 390 px, History (a solid card with a chart) and Tomorrow's outlook (a dashed card with a table and the "Planning estimate, not validated" label) read as separate. At 390 px the outlook table's "Compared with normal" column sits off to the right; this is cosmetic and logged for `/gsd-ui-review`.

### Gaps Summary

No gaps. All five success criteria are met in the code, the full suite passes (1416 OK), and the UI-09 features were exercised on an independent fixture. Status is `human_needed` only because the data path was proven with a stubbed database client and the review screenshots are stale.

---

_Verified: 2026-12-03_
_Verifier: Claude (gsd-verifier)_
