---
phase: 02-history-and-day-ahead-outlook
plan: 01
subsystem: ui
tags: [django, svg, chart-model, central-time, tdd, decide_state]
requires:
  - phase: 01-detail-view-and-current-conditions
    provides: "citydetail app, _read_newest getattr guard pattern, detail.html section order, fixtures.py, shared dlrcore formatting and state rule"
provides:
  - "citydetail/history.py: pure chart model (window_rows, hour_state, settings_changes, nice_axis, build_history) with the interface documented in its docstring"
  - "Rating history section on /city/<slug>/ between Next hour and About this rating, drawn as inline SVG by Django"
  - "views._read_history (getattr guard, always 168 hours) and views._compose_history"
  - "Shared Phase 2 fixtures: history_row(s), UI-09 Done-when window, backfill run, single row, clock-change window, upcoming_row, status_row, _fake_history, _fake_day_ahead, _fake_status"
  - "Owner decisions OI-1, OI-2 and E6 recorded"
affects: [02-02, 02-03, 02-04, 02-05, 02-06, 02-07, 02-08]
actuals:
  tokens: 18164
  tasks: 3
  commits: 3
plan_head_before: 73c5afe694023f16eb05041b690a20e6b6527f6d
plan_head_after: 94caf7543fbd7606daf5112cf02fc657c80605c5
tech-stack:
  added: []
  patterns:
    - "Pure Python chart model returning strings only; templates loop and print"
    - "Per-hour state from decide_state with synthetic freshness (age 0, not stale)"
    - "Ticks chosen by converting each hourly instant to Central Time, labels built by hand"
key-files:
  created:
    - frontend/citydetail/history.py
    - frontend/citydetail/templates/citydetail/_history.html
    - frontend/citydetail/tests/test_history.py
  modified:
    - frontend/citydetail/views.py
    - frontend/citydetail/templates/citydetail/detail.html
    - frontend/citydetail/tests/fixtures.py
    - frontend/citydetail/tests/test_view.py
    - frontend/citydetail/tests/test_detail_browser.py
key-decisions:
  - "A point gets at most one dot, the first kind that applies: isolated, then end, then below; one 8px mark serves a lone newest row"
  - "A NULL config_fingerprint is ignored like the two model hashes (kept as last known, no marker), a small generalisation of the rule that only names the hashes"
  - "An hour decide_state cannot place is drawn neutral, unshaded, with state text None (the template shows the dash and No data); its tooltip and aria-label say No data"
  - "The 7-day gaps count includes the slots before a short history (24 rows gives 144 hours), as the UI-SPEC gap rule counts every slot with no rating"
  - "history.py section comment uses a comment block tag; a multi-line single-brace comment prints as page text"
requirements-completed: [DET-03, UI-09]
coverage:
  - id: D1
    description: "Rating history section sits between Next hour and About this rating; in the 24-hour window one data-point per row with a rating and one table row per city_rating row, newest first, data-time equal to the fixture valid_time values"
    requirement: DET-03
    verification:
      - kind: integration
        ref: "citydetail.tests.test_view.HistoryTracerTests"
        status: pass
    human_judgment: false
  - id: D2
    description: "Pure chart model: window cut on the newest row, gaps never joined, states via the card rule, caution and neutral roles, shading, Below normal dots, dashed normal line, Settings changed markers with NULL-hash rule, Archive runs"
    requirement: UI-09
    verification:
      - kind: unit
        ref: "citydetail.tests.test_history"
        status: pass
    human_judgment: false
  - id: D3
    description: "Central Time ticks and captions across the 2026-11-01 clock change (midnight ticks 25 hours apart, CST and CDT), clean amps axis, tooltip placement and fixed-precision string coordinates"
    requirement: UI-09
    verification:
      - kind: unit
        ref: "citydetail.tests.test_history (TickTests, AxisTests, TooltipTests, StringTests)"
        status: pass
    human_judgment: false
  - id: D4
    description: "Owner decisions OI-1, OI-2 and E6 recorded before dependent plans run"
    verification: []
    human_judgment: true
    rationale: "A decision record, answered by the owner in session; evidence is the Owner decisions section below"
duration: 14min
completed: 2026-12-03
status: complete
---

# Phase 2 Plan 01: Rating history server side Summary

**Pure-Python history chart model (UI-09 rules, Central Time ticks, tooltip placement) drawn as server-side inline SVG on the city detail page, proven by a stubbed-read tracer and 79 model unit tests.**

## Performance

- **Duration:** 14 min (2026-12-03T07:23:11Z to 07:37:01Z)
- **Tasks:** 3 of 3 (Task 1 was a decision already answered by the owner; no code)
- **Files:** 3 created, 5 modified (8 in all), none under `frontend/dlrcore/` or `frontend/homepage/`

## Owner decisions

Task 1 (checkpoint:decision, blocking-human) was already answered by the owner in session. Recorded verbatim; no code change was made for Task 1.

- OI-1 (chart keyboard reading, D-18): APPROVE. Chart is one Tab stop with arrow-key movement in citydetail/static/citydetail/chart.js, with exactly one .focus( call allowed inside one moveTo function called only from the ArrowLeft/ArrowRight/Home/End key handler; Escape takes focus off the chart.
- OI-2 (refresh of the chart, D-04): APPROVE. The JSON endpoint carries server-finished markup (autoescaped templates only); detail.js parses it with DOMParser and replaces children of the fragment targets; the script refuses fragments containing script/iframe/object/embed, any on* attribute, or javascript: URLs.
- E6: follow Phase 1 (keep last good values after a failed refresh; dash with "No data" when never succeeded; no extra note inside the Day-ahead group).

Downstream impact: none; plans 02-05 to 02-07 run as written.

## Accomplishments

- **Tracer (Task 2, d05e181):** stubbed `get_city_history` read to the pure model to `_history.html` to the page. In the 24-hour block the count of `data-point` and of `data-history-row` both equal the fixture rows, and the table times equal the fixture `valid_time` values newest first. With `get_city_history` absent the section shows "Details unavailable right now..." and no SVG.
- **Chart model (Task 3, 4e6cce2 RED then 94caf75 GREEN):** every UI-09 feature is data in the model: per-run segments coloured by the later point's role, never joined across a gap; shading runs for Normal rating in use; caution segments plus 8px dots for Below normal; dashed normal line broken at gaps with its label; Settings changed markers (computed on the full read before slicing, NULL hashes ignored, overlapping labels dropped, labels flipped near the right edge); Archive runs for backfill; a clean amps axis; Central Time ticks chosen by instant; captions (El Paso sentence); tooltips with server placement.
- **Shared fixtures (Wave 0):** history, upcoming and status rows, three fake envelopes and the named variants; `_both_reads` in `test_view.py` now stubs all four detail reads with explicit envelopes.

## Task Commits

1. Task 1: decision, answered by the owner, no commit.
2. Task 2 (tracer): `d05e181` feat(02-01): tracer
3. Task 3 RED: `4e6cce2` test(02-01): failing tests for the full chart model and shared Phase 2 fixtures
4. Task 3 GREEN: `94caf75` feat(02-01): complete the pure chart model for every UI-09 rule
5. No REFACTOR commit (nothing to change after GREEN).

## Tracer gate

Automated-only `<verify>` and `human_verify_mode` at its default (`end-of-phase`): the verify command was re-run after the tracer commit (118 tests passed) and the plan expanded.

## Verification

- `python manage.py test citydetail.tests.test_history citydetail.tests.test_no_cross_city --exclude-tag browser`: 83 tests OK (DATA-06 scanner passes with `history.py` present).
- `python manage.py test citydetail --exclude-tag browser`: 197 tests OK.
- `python manage.py test citydetail.tests.test_detail_browser`: 20 tests OK (after the notice-count fix below).
- Source assertions: `get_city_history` in `views.py` (2), `_history.html` in `detail.html` (1), `def build_history` (1), `def _fake_history` (1).
- `git diff --name-only 73c5afe..HEAD -- frontend/dlrcore frontend/homepage` lists nothing.
- Prohibition check: `history.py` holds no `strftime`, no `%a` or `%-I` directive and no Django date filter (asserted in `test_history.ConstantsTests`); tick and caption text is asserted for fixed instants on this Windows machine.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Multi-line single-brace template comment printed as page text**
- **Found during:** Task 2
- **Issue:** The first `_history.html` opened with a multi-line comment in single-brace form. Django only treats that form as a comment on one line, so the text was printed into the page and its words (one was the city hook name) broke `test_detail_sections_never_use_data_city`.
- **Fix:** Used a comment block tag in `_history.html`.
- **Files modified:** `frontend/citydetail/templates/citydetail/_history.html`
- **Commit:** d05e181

**2. [Rule 1 - Bug] Two Phase 1 browser tests counted the new history section's notice**
- **Found during:** Task 3 (full browser run)
- **Issue:** `test_detail_browser` counted `.section-unavailable` as exactly 4 (the Phase 1 sections the refresh script fills). With `get_city_history` absent the new history section also carries one notice, and the script does not drive it until plans 02-06 and 02-07, so counts became 5 and the "fills in when the details return" case could never reach 0.
- **Fix:** The three locators now use `PHASE1_UNAVAILABLE`, a selector that leaves the history section out, with a comment pointing at plans 02-06 and 02-07 to widen it.
- **Files modified:** `frontend/citydetail/tests/test_detail_browser.py`
- **Commit:** 94caf75

**Total deviations:** 2 auto-fixed (2 Rule 1). **Impact:** none on scope; both were direct consequences of adding the section.

## Deferred Issues

Out of scope, logged in `deferred-items.md` in this phase directory:

- Phase 1 templates `_forecast.html`, `_about.html`, `_drivers.html`, `_technical.html`, `_note_slot.html` open with multi-line single-brace comments, which Django prints as visible page text (seen in the rendered page body). Not touched.
- `dlrcore.tests.test_no_secret_in_output.NoSecretInStaticFilesTests` fails on Windows (static file keys use backslashes, so the `css/style.css` lookup misses) and `dlrcore.tests.test_supabase.WireErrorTests.test_closed_port_is_a_connection_error` reports `timeout` instead of `connection` in this environment. Both are in files this plan did not touch; they appear in `python manage.py test --exclude-tag browser` (1,039 of 1,041 pass).

## Notes for later plans

- The model's key list is in the `history.py` docstring (plans 02-04, 02-06, 02-07). Extra keys beyond the plan's list: window `label`, point-line `missing`, marker `time` and `label`, tick `label_x`, `normal_label.lines[].y`, `archive_label`, model `city_key` and `city_name`.
- `_history.html` is a first, unstyled version (no legend, switch, shading, markers, ticks or crosshair drawn yet); plan 02-04 splits and completes it from the model.
- `get_city_history` does not exist on `dlrcore.datalayer` yet; the page shows the unavailable sentence until Aaron's function lands.

## Known Stubs

None. The unavailable sentence shown while `get_city_history` is absent is the specified never-succeeded state, not a placeholder.

## Threat Flags

None. No new endpoint, auth path or file access. Database text reaches markup only through autoescaped template variables; `status`, `origin` and the hashes are only compared, never printed (T-02-01). `history.py` reads one city's rows and passes the DATA-06 scanner (T-02-02).

## Self-Check: PASSED
