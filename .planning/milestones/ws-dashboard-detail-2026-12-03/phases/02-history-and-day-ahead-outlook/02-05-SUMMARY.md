---
phase: 02-history-and-day-ahead-outlook
plan: 05
subsystem: ui
tags: [django, templates, css, day-ahead, outlook, technical-details, tdd, plain-language]
requires:
  - phase: 02-history-and-day-ahead-outlook
    provides: "plan 02-01 shared fixtures (upcoming_row, status_row, _fake_day_ahead, _fake_status) and the _read_* getattr guard pattern; plan 02-04 history section, the 960px column and detail.css history rules"
provides:
  - "citydetail/outlook.py: pure outlook model (build_outlook, caption, footer, time_line_issued, time_line_failed, compose_section) with no wall-clock filter"
  - "Tomorrow's outlook section on /city/<slug>/ between Rating history and About this rating: label, time line, notice slot, caption, table, footer, in every state"
  - "Refresh-ready split: _outlook.html shell plus _outlook_body.html (the body fragment plan 02-06 renders)"
  - "views._read_upcoming, _read_status (getattr guards), _compose_outlook, _day_ahead_group, _day_ahead_inputs"
  - "Day-ahead group of Technical details (Band source, Issued at, Missing targets) between Forecast and Provenance: 22 fields on the page and in the endpoint"
  - "detail.css outlook rules: dashed border on the page colour, divider-line text table, slots that keep their height; token-only"
affects: [02-06, 02-07, 02-08]
actuals:
  tokens: 15545
  tasks: 3
  commits: 5
plan_head_before: 028b1dce668cd451fd36c0551dd3fe05ec0da104
plan_head_after: 2b10ea87e22740bdbc9d7e4c1cac0f0353078fb4
tech-stack:
  added: []
  patterns:
    - "Pure compose function (outlook.compose_section) fed plain dict envelopes; views only gathers inputs"
    - "One city only: rows_by_city.get(key) for both day-ahead reads, status row by the same key (DATA-06)"
    - "Always-present slots (label, time line, notice) that are emptied or hidden, never removed, so a state change moves nothing"
key-files:
  created:
    - frontend/citydetail/outlook.py
    - frontend/citydetail/templates/citydetail/_outlook.html
    - frontend/citydetail/templates/citydetail/_outlook_body.html
    - frontend/citydetail/tests/test_outlook.py
  modified:
    - frontend/citydetail/views.py
    - frontend/citydetail/templates/citydetail/detail.html
    - frontend/citydetail/templates/citydetail/_technical.html
    - frontend/citydetail/static/citydetail/detail.css
    - frontend/citydetail/tests/test_view.py
    - frontend/citydetail/tests/test_endpoint.py
    - frontend/citydetail/tests/test_history_view.py
key-decisions:
  - "build_outlook sorts rows by their own valid_time (unreadable times last, order kept) instead of trusting the given order, so D-20 time order holds even for a stub that returns rows shuffled"
  - "Only the upcoming read gates the section's 'never succeeded' state; a status read that is absent or never succeeded only empties the notice and time line (no 'Outlook delayed', no 'Issued ...')"
  - "The outlook time line is a present, empty paragraph (not hidden) and the notice slot a fixed 48px wrapper holding a hidden p.note, so the reserved height survives; history's time line collapses when hidden, this one does not (D-13)"
  - "The footer and every Compared cell depend on one test: whole_percent(normal, normal) is not None, so 0, NaN, a bool or text all count as an unknown normal rating"
  - "A missing target that cannot be read as a time is shown as stored rather than dropped, so Missing targets never hides a value"
  - "Day-ahead group values come from the city's own envelope rows; reads that never succeeded are the only case forced to the dash, a failed refresh keeps the last good rows (owner's E6 answer)"
requirements-completed: [DET-04, DATA-04, UI-10]
coverage:
  - id: D1
    description: "Tomorrow's outlook section sits between Rating history and About this rating; every upcoming row for the city is listed in time order with time, predicted amps, range and percentage against the newest row's normal rating; none dropped except a row whose aged lead time is used up; no other city's value appears"
    requirement: DET-04
    verification:
      - kind: integration
        ref: "citydetail.tests.test_outlook.OutlookTracerTests"
        status: pass
      - kind: unit
        ref: "citydetail.tests.test_outlook.BuildOutlookTests"
        status: pass
    human_judgment: false
  - id: D2
    description: "Every outlook state shows its UI-SPEC text: label, issue time line, 'Outlook delayed' notice with the Clock icon, empty sentence, never-succeeded sentence, loading block with aria-busy, failed-after-success time line, caption (CST, CDT, CST and CDT, El Paso sentence) and footer"
    requirement: DET-04
    verification:
      - kind: integration
        ref: "citydetail.tests.test_outlook (NoticeAndTimeLineTests, BodyStateTests, CaptionAndFooterTests)"
        status: pass
    human_judgment: false
  - id: D3
    description: "History and outlook are visibly separate: dashed border on the page colour with a text table and no drawing against a solid border on white with the chart; no outlook value or label inside the history section; the outlook holds no svg but the Clock icon"
    requirement: UI-10
    verification:
      - kind: integration
        ref: "citydetail.tests.test_outlook.SeparateSurfaceTests"
        status: pass
      - kind: unit
        ref: "citydetail.tests.test_chart_contrast"
        status: pass
    human_judgment: true
    rationale: "The tests assert the markup and the stylesheet rules; that the two sections read as clearly different kinds of data at a glance is a visual judgment not yet made in a real browser (screenshots belong to plan 02-07)"
  - id: D4
    description: "Day-ahead group of Technical details: 22 fields on the page and in the endpoint, group between Forecast and Provenance, Band source / Issued at / Missing targets formats, None for an empty list, the dash for absent or never-succeeded, last good values kept after a failed refresh, database text escaped"
    requirement: DATA-04
    verification:
      - kind: integration
        ref: "citydetail.tests.test_outlook (DayAheadGroupTests, DayAheadEndpointTests)"
        status: pass
      - kind: integration
        ref: "citydetail.tests.test_view.DetailSectionsTests.test_technical_is_collapsed_and_lists_all_22_fields"
        status: pass
    human_judgment: false
duration: 15min
completed: 2026-12-03
status: complete
---

# Phase 2 Plan 05: Tomorrow's outlook and the Day-ahead Technical group Summary

**A pure-Python outlook model drawn as a labelled text table on a dashed, page-coloured section that cannot be mistaken for the history chart, with a Day-ahead group that brings Technical details to 22 fields on the page and the endpoint.**

## Performance

- **Duration:** 15 min (2026-12-03T13:15:12Z to 13:30Z)
- **Tasks:** 3 of 3 (Task 1 a tracer; Tasks 2 and 3 TDD, each a RED and a GREEN commit)
- **Files:** 4 created, 7 modified (11 in all), none under `frontend/dlrcore/` or `frontend/homepage/`

## Accomplishments

- **Tracer (Task 1, 6e83b14):** `get_day_ahead_upcoming` read to `outlook.build_outlook` to `_outlook.html` to the page. Four Austin rows give four `data-outlook-row` elements in ascending time even when the stub returns them reversed; two Midland rows put none of their values on the page; Compared uses the newest `city_rating` row's `static_rating_amps` (1,862 A against 1,825 A shows "+2% above normal"); a missing band number shows the dash in Range, never a partial range. The aged-lead rule is reused from the removed homepage helper: a row is dropped only when `lead_minutes * 60 - elapsed_s <= 0`, and a row with a missing or unreadable `lead_minutes` is kept (D-20). Nothing reads the wall clock, so fixtures with fixed 2026 times all show.
- **States and surface (Task 2, RED 26a5e82, GREEN 4536c8a):** `compose_section` returns loading, unavailable, empty or rows with `label_hidden`, `notice`, `time_line`, `caption` and `footer`. `_outlook.html` keeps the label, time line and notice slot in every state; `_outlook_body.html` renders the placeholder block (aria-busy), a sentence, or caption, table and footer. The "Outlook delayed" notice is the Phase 1 note box with the Clock icon and words. `detail.css` gives `.outlook-section` a 1px dashed `--color-border` on `--color-page`, a transparent table with a `--color-divider` line under the header and each row, no stripes, and 48px and 24px reserved slots.
- **Day-ahead group (Task 3, RED df6e6ff, GREEN 2b10ea8):** `_day_ahead_group` builds Band source (distinct values, ", "), Issued at (Central plus UTC) and Missing targets (each as Central plus UTC, "; "; an empty list is "None"; an absent status row or no list is the dash) and `_technical_groups` splices it between Forecast and Provenance. `_compose_sections` takes both reads, so the page and the endpoint build identical technical blocks (22 fields, 6 groups). Phase 1 tests were updated to 22 and 6, not loosened.

## Task Commits

1. Task 1 (tracer): `6e83b14` feat(02-05): tracer, upcoming day-ahead rows listed as a labelled table on the detail page
2. Task 2 RED: `26a5e82` test(02-05): failing tests for the outlook states, notice, time line, caption, footer and separate surface
3. Task 2 GREEN: `4536c8a` feat(02-05): outlook states, notice, time line, caption, footer and the separate outlook surface
4. Task 3 RED: `df6e6ff` test(02-05): failing tests for the Day-ahead Technical group, 22 fields on the page and the endpoint
5. Task 3 GREEN: `2b10ea8` feat(02-05): Day-ahead group of Technical details, 22 fields on the page and the endpoint

No REFACTOR commit (nothing to change after GREEN).

## Tracer gate

Automated-only `<verify>` and `human_verify_mode` at its default (`end-of-phase`), auto mode off: the verify command was re-run after the tracer commit (45 tests OK, then the whole citydetail suite, 275 tests OK) and the plan expanded.

## Verification

- `python manage.py test citydetail.tests.test_outlook citydetail.tests.test_view --exclude-tag browser`: 45 tests OK (Task 1).
- `python manage.py test citydetail.tests.test_outlook citydetail.tests.test_chart_contrast --exclude-tag browser`: 49 tests OK (Task 2).
- `python manage.py test citydetail.tests.test_outlook citydetail.tests.test_view citydetail.tests.test_endpoint --exclude-tag browser`: 110 tests OK (Task 3).
- `python manage.py test citydetail --exclude-tag browser`: 314 tests OK.
- `python manage.py test citydetail.tests.test_detail_browser`: 20 tests OK (Phase 1 browser behaviour unchanged by the new section).
- `python manage.py test homepage dlrcore citydetail --exclude-tag browser`: 1150 tests, failures=2, both the documented Windows-only ones (`NoSecretInStaticFilesTests.test_no_served_static_file_carries_the_key_or_the_host`, `WireErrorTests.test_closed_port_is_a_connection_error`), untouched by this plan.
- Source assertions: `grep -c "_outlook.html" detail.html` 1; `grep -c "get_day_ahead_status" views.py` 2 (at least 1); `grep -c "dashed" detail.css` 2; `grep -c "_outlook_body.html" _outlook.html` 1; `grep -c '"Day-ahead"' views.py` 1; `grep -c "get_day_ahead_status" test_endpoint.py` 2.
- `git diff --name-only 028b1dc..HEAD -- frontend/dlrcore frontend/homepage` lists nothing.
- The cross-city scanner (`test_no_cross_city`) covers `outlook.py` and passes (it scans every `citydetail` module).
- Not done: the section was not looked at in a real browser by eye (dashed border, table look, slot heights are asserted in the markup and stylesheet text only). Plan 02-07 owns the driven check and the screenshots.

## Plan stub guards against Aaron's real reads

Aaron's `get_city_history` and `get_day_ahead_status` (22ed275) are now on the branch. The `getattr` guards in `_read_upcoming` and `_read_status` were kept as the plan directs. Compared with the real functions, the shapes match: `get_day_ahead_upcoming()` returns `DayAhead(rows_by_city: city key -> tuple sorted by valid_time, plus the five envelope fields)` and `get_day_ahead_status()` returns `DayAheadStatus(rows_by_city: city key -> one row, same envelope)`; both take no argument, as the guards call them. The real `DAY_AHEAD_SELECT` carries `city, valid_time, forecast_amps, forecast_ci_lower_amps, forecast_ci_upper_amps, lead_minutes, band_source` and `DAY_AHEAD_STATUS_SELECT` carries the 7 status columns, which are exactly the columns the fixtures and the outlook use. No mismatch found; no `dlrcore` file was edited. Because the real functions now exist, any test that stubs only `get_city_newest` (for example `test_wording.detail_get` and `test_detail_browser`) now reaches the real day-ahead reads through the patched `supabase.fetch`; they still pass, but extending their stubs is plan 02-06's job (Pitfall 13).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Three Phase 2 history assertions treated the outlook as part of the history section**
- **Found during:** Task 1 (first full citydetail run)
- **Issue:** `test_history_view.py` (two helpers) and `test_view.py` (the absent-reader history test) sliced the history section from its marker to `data-detail-section="about"`. With the outlook inserted between them, the slice now included the outlook's heading, label, rows, values and Clock icon, so six history assertions failed (no `outlook` text, no day-ahead value, no `<svg` in the absent case).
- **Fix:** The three slices now end at `class="detail-section outlook-section"`, the first character of the outlook section's opening tag.
- **Files modified:** `frontend/citydetail/tests/test_history_view.py`, `frontend/citydetail/tests/test_view.py`
- **Commit:** 6e83b14

**2. [Rule 3 - Blocking] aria-busy placed on the loading wrapper inside the body fragment, not on `[data-outlook-body]`**
- **Found during:** Task 2
- **Issue:** The plan puts `aria-busy="true"` "on the body region". Plan 02-07 replaces only the region's children, so an attribute on the region would stay `true` after the placeholder is swapped out (the same reasoning as plan 02-04 deviation 4).
- **Fix:** `aria-busy="true"` is on `.outlook-state` inside `_outlook_body.html`; the test asserts it inside the body region.
- **Files modified:** `frontend/citydetail/templates/citydetail/_outlook_body.html`
- **Commit:** 4536c8a

**Total deviations:** 2 auto-fixed (1 Rule 1, 1 Rule 3). **Impact:** none on scope; both follow from adding the section and keep the UI-SPEC's intent.

## Deferred Issues

None new. The two Windows-only failures above and the items already in `deferred-items.md` are unchanged. One note for the roadmap owner: ROADMAP Phase 1 success criterion 4 still says Technical details lists "all 19 fields (changed from 22 per D-07; the 3 day-ahead fields move to Phase 2)". With this plan the page lists 22; the wording is Phase 1's historical statement and was not edited here.

## Notes for later plans

- **Fragment (02-06):** render `citydetail/_outlook_body.html` with the same context key the page uses: `outlook` (from `views._compose_outlook`), with `state`, `unavailable_text`, `empty_text`, `caption`, `model.rows` and `footer`. The shell keeps the label (`data-detail-slot="outlook-label"`, `hidden` when `label_hidden`), the time line (`outlook-time`, a present paragraph with no `hidden`), and the notice slot (`outlook-notice` div with `role="status"` holding `p.note`, hidden when empty, and `span[data-detail-slot="outlook-notice-text"]`). `data-outlook-change` is not on the section yet (02-06 adds it). For the change value, `outlook.compose_section` already exposes what is needed: `state`, the notice, the time line and `model.rows` (each row's `time` is the opaque `valid_time`).
- **Reads (02-06):** `city_detail` and `city_detail_data` now each call `_read_upcoming()` and `_read_status()` once and feed both `_compose_sections` and `_compose_outlook` (the page only); making all five reads concurrent is still 02-06.
- **Wording guard (02-06):** the new states have no standing wording scan yet. The plain-language words in `outlook.py` and the two templates were chosen to avoid the guard list ("planning estimate", "not validated", "Outlook delayed", "expected values", "target"); the scan in `test_wording` passes with the page's incidental outlook rows.
- **Hooks defined:** `data-detail-section="outlook"`, `data-outlook-body`, `data-outlook-row` (with `data-time`), `data-detail-slot="outlook-label|outlook-time|outlook-notice|outlook-notice-text|outlook-caption|outlook-footer"`. The caption slot (`outlook-caption`) is new beyond the plan's list and lives inside the body fragment.

## Known Stubs

None. The unavailable sentence while a reader is absent or never succeeded is the specified never-succeeded state.

## Threat Flags

None. T-02-12 (stored XSS through `band_source` or a target string) is mitigated and tested: autoescape only, no `|safe`, script-like `band_source` and a script-like missing target are asserted escaped on the page, and the endpoint carries them as plain strings. T-02-13 (cross-city mixing) is mitigated and tested: `rows_by_city.get(key)` and the status row for the same key only, and a test asserts no Midland value reaches the outlook or the Day-ahead group.

## Self-Check: PASSED
