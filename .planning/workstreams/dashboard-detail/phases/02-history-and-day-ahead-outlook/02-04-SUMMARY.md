---
phase: 02-history-and-day-ahead-outlook
plan: 04
subsystem: ui
tags: [django, svg, templates, css, window-switch, edge-states, contrast, tdd]
requires:
  - phase: 02-history-and-day-ahead-outlook
    provides: "plan 02-01: citydetail/history.py chart model, views._read_history, _compose_history, shared Phase 2 fixtures"
provides:
  - "Rating history section drawn completely from the model: window switch that works without JavaScript, every UI-09 mark, tooltips, legend, Show as table disclosure and every edge state"
  - "Refresh-ready split: _history.html shell plus _history_body.html (body fragment) and _history_tables.html (tables fragment), with _history_chart.html drawing one window"
  - "views._selected_window (whitelist 24h/7d, default 24h, never printed) and views._compose_history(entry, result, *, loading, selected_window) returning state, time_line, notice, model, captions, switch_hidden, tables_hidden"
  - "detail.css history rules: 960px column with Phase 1 children kept at 640px, switch, chart paint, tooltip show rules, table wrapper; token-only"
  - "test_chart_contrast.py: chart colour pairs plus the no-hex / no-custom-property / no-motion guard on detail.css"
affects: [02-05, 02-06, 02-07, 02-08]
actuals:
  tokens: 14872
  tasks: 3
  commits: 5
plan_head_before: c139bfc1149730246a798dc12e9f6e95ff31f19a
plan_head_after: 2498b4c55dde719a0c1c9af48aecf303de7cacc2
tech-stack:
  added: []
  patterns:
    - "Server-finished SVG: every coordinate is a model string; the template does no arithmetic (tooltip placed with one translate, text lines at fixed baselines)"
    - "Refresh fragments as include templates: the state block (placeholder, notice or chart) is the fragment root, so a swap carries its own state"
    - "Window choice by whitelist comparison only; per-window blocks carry data-history-window so one rule can toggle them all"
key-files:
  created:
    - frontend/citydetail/templates/citydetail/_history_body.html
    - frontend/citydetail/templates/citydetail/_history_tables.html
    - frontend/citydetail/templates/citydetail/_history_chart.html
    - frontend/citydetail/tests/test_history_view.py
    - frontend/citydetail/tests/test_chart_contrast.py
  modified:
    - frontend/citydetail/views.py
    - frontend/citydetail/templates/citydetail/_history.html
    - frontend/citydetail/static/citydetail/detail.css
key-decisions:
  - "The 480px body-region height is carried by .history-state, the wrapper of the loading block and the two notices, not by .history-body: in the chart state the chart, gaps line and legend (424px) plus the disclosure make the same 480px box, so no blank gap sits above Show as table and nothing below moves between states"
  - "aria-busy=\"true\" sits on the .history-state wrapper inside the body fragment (not on [data-history-body]) so a refresh swap cannot leave a stale busy flag on the region"
  - "The hovered-chart rule is .history-chart:has([data-point]:hover) [data-point]:focus:not(:hover) [data-tip]: it hides a focused point's tooltip only while a different point is hovered, so the point under the pointer never loses its own tooltip"
  - "Each point group carries role=\"img\" with its aria-label, because an aria-label on a role-less group is not announced reliably (accessibility addition, Rule 2)"
  - "The Archive label carries a second class, chart-label-archive, so it can take --color-text (UI-SPEC) while the other in-chart labels stay muted"
requirements-completed: [DET-03, UI-09, UI-10]
coverage:
  - id: D1
    description: "?window=7d selects the 7-day chart, gaps line, caption and table with aria-current on its link; missing, junk and script-like values select 24 hours and are never printed; link hrefs are fixed literals"
    requirement: DET-03
    verification:
      - kind: integration
        ref: "citydetail.tests.test_history_view.WindowChoiceTests"
        status: pass
    human_judgment: false
  - id: D2
    description: "Every UI-09 mark renders from the model (rating paths that break at a gap, shading, below dot, Settings changed line and label, Archive strip, dashed normal line with its two-line label), each point has hit rect, crosshair, ring, hover dot and a four- or five-line tooltip; no svg title or id; legend of four keys in order"
    requirement: UI-09
    verification:
      - kind: integration
        ref: "citydetail.tests.test_history_view.ChartMarkTests"
        status: pass
    human_judgment: false
  - id: D3
    description: "History table lists exactly the window's rows newest first with time, rating, percentage and state, the dash and No data for a missing value, the second State line, and the labelled scrolling region; rows equal the chart's points plus rows with no rating"
    requirement: DET-03
    verification:
      - kind: integration
        ref: "citydetail.tests.test_history_view.HistoryTableTests"
        status: pass
    human_judgment: false
  - id: D4
    description: "Edge states: loading placeholder, unavailable sentence (absent reader, never succeeded, Data unavailable card), no-rows sentence naming the city, Up to / History as of / failed-refresh time lines, El Paso caption, and no forecast or day-ahead value inside the section"
    requirement: UI-10
    verification:
      - kind: integration
        ref: "citydetail.tests.test_history_view.HistoryStateTests"
        status: pass
    human_judgment: false
  - id: D5
    description: "Chart colour pairs meet 3:1 (4.5:1 for text pairs) and detail.css declares no hex, no custom property and no transition, animation or keyframes; 960px column, hit rect, tooltip show and hover-priority rules are present"
    requirement: UI-09
    verification:
      - kind: unit
        ref: "citydetail.tests.test_chart_contrast"
        status: pass
    human_judgment: false
duration: 13min
completed: 2026-12-03
status: complete
---

# Phase 2 Plan 04: Rating history drawn completely Summary

**The history section now renders every UI-09 mark, tooltip, legend, table and edge state from the 02-01 model, with a no-JavaScript window switch, refresh-ready include fragments and a token-only stylesheet on a 960px column that leaves every Phase 1 section at 640px.**

## Performance

- **Duration:** 13 min (2026-12-03T07:48Z to 08:01Z)
- **Tasks:** 3 of 3 (Task 1 a tracer; Tasks 2 and 3 TDD with a RED and a GREEN commit each)
- **Files:** 5 created, 3 modified (8 in all), none under `frontend/dlrcore/` or `frontend/homepage/`

## Accomplishments

- **Tracer (Task 1, 93a530b):** `?window=7d` selects the 7-day svg, gaps line, caption and table, and the 7d link carries `aria-current="true"`. `selected_window` is compared with `{"24h","7d"}` and never put in the context; `?window=30d`, an empty value, `24H`, a repeated parameter and script-like values all select 24 hours and the raw text is nowhere in the body. The section was split into the shell and two include fragments (`_history_body.html`, `_history_tables.html`).
- **Marks, tooltips, legend, table (Task 2, 6e4e6cb RED then 8790164 GREEN):** `_history_chart.html` draws one window in the UI-SPEC paint order: shading, gridlines with labels at x 56, Settings changed lines and labels, Archive strip and label, baseline and ticks at y 280 and 304, rating paths by role, dashed normal line with its "Normal" / "rating" label, dots, then one group per point (transparent hit rect over y 24 to 240, crosshair, focus ring r 10, hover dot, tooltip group of 200 by 112 or 136). The legend lists the four keys in order with `aria-hidden` swatches. The table has the caption, four headers, numeric columns, the dash with hidden "No data", the second State line, and a `role="region"`, `tabindex="0"` wrapper.
- **Edge states, time lines, CSS (Task 3, 3e49462 RED then 2498b4c GREEN):** `_compose_history` now returns the state (`loading`, `unavailable`, `empty`, `chart`) with time line, notice, captions, `switch_hidden` and `tables_hidden`. The failed-refresh sentence wins over Data late; the chart still ends at its newest row when late. `detail.css` widens the column to 960px and keeps every direct child at 640px except the history and outlook sections; chart paint, the switch, tooltip show rules (with the `:has()` hover priority rule), legend, disclosure and table wrapper all use existing tokens through `var()`.

## Task Commits

1. Task 1 (tracer): `93a530b` feat(02-04): ?window=7d selects the 7-day chart and table end to end, section split into refreshable includes
2. Task 2 RED: `6e4e6cb` test(02-04): failing tests for the UI-09 marks, tooltips, legend, history table and chart contrast pairs
3. Task 2 GREEN: `8790164` feat(02-04): draw every UI-09 mark, tooltips, legend and the four-column history table from the model
4. Task 3 RED: `3e49462` test(02-04): failing tests for the history edge states, time lines and the history stylesheet rules
5. Task 3 GREEN: `2498b4c` feat(02-04): history edge states, time lines and the token-only history stylesheet

No REFACTOR commit (nothing to change after GREEN).

## Tracer gate

Automated-only `<verify>` and `human_verify_mode` at its default (`end-of-phase`): the verify command was re-run after the tracer commit (36 tests OK, including `HistoryTracerTests` after the split) and the plan expanded.

## Verification

- `python manage.py test citydetail --exclude-tag browser`: 259 tests OK.
- `python manage.py test citydetail.tests.test_history_view citydetail.tests.test_chart_contrast --exclude-tag browser`: 49 tests OK.
- `python manage.py test citydetail.tests.test_detail_browser`: 20 tests OK (Phase 1 browser behaviour unchanged by the new section and the 960px column).
- `python manage.py test homepage dlrcore citydetail --exclude-tag browser`: 1076 tests, failures=2, both the documented Windows-only ones (`NoSecretInStaticFilesTests.test_no_served_static_file_carries_the_key_or_the_host` and `WireErrorTests.test_closed_port_is_a_connection_error`), untouched by this plan.
- Source assertions: `grep -c "_history_body.html" _history.html` 1; `grep -c "data-window-link" _history.html` 2; `grep -c "_history_chart.html" _history_body.html` 1; `grep -c "max-width: 960px" detail.css` 1; `|safe` in the history templates 0.
- `git diff --name-only c139bfc..HEAD -- frontend/dlrcore frontend/homepage` lists nothing.
- A throwaway probe ran the foundation wording guard over the El Paso page with the UI-09, backfill and 168-row fixtures in both windows: no violations (SVG text, `aria-label` and `title` included).
- Not done: the chart was not looked at in a real browser by eye. Hover, focus and the `:has()` rule are asserted in the stylesheet text only; plan 02-05 (browser tests) and 02-07 (script) are where a driven check belongs.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing critical functionality] role="img" on each point group**
- **Found during:** Task 2
- **Issue:** The UI-SPEC point is a `<g tabindex aria-label>` with no role. An `aria-label` on a generic group is not reliably announced, so a focused point could read as nothing.
- **Fix:** Each point group carries `role="img"` with its existing `aria-label`; the chart svg is still `role="group"`.
- **Files modified:** `frontend/citydetail/templates/citydetail/_history_chart.html`
- **Commit:** 8790164

**2. [Rule 1 - Bug] Hover-priority rule would have hidden the hovered point's own tooltip**
- **Found during:** Task 3
- **Issue:** The UI-SPEC rule "while any point is hovered, a focused point's tooltip is hidden" written literally (`:has([data-point]:hover) [data-point]:focus [data-tip]`) also hides the tooltip of a point that is both hovered and focused (for example after a click), leaving no tooltip at all.
- **Fix:** The rule is `.history-chart:has([data-point]:hover) [data-point]:focus:not(:hover) [data-tip]`, so only a focused point that is not the hovered one loses its tooltip. A hovered-only point also hides its ring (the ring belongs to focus).
- **Files modified:** `frontend/citydetail/static/citydetail/detail.css`, `frontend/citydetail/tests/test_chart_contrast.py`
- **Commit:** 2498b4c

**3. [Rule 1 - Bug] 480px region height would have left a blank gap in the chart state**
- **Found during:** Task 3
- **Issue:** The plan says the body region has `min-height: 480px`. The UI-SPEC computes 480 as chart, gaps line, legend and the disclosure together. With the disclosure outside `[data-history-body]`, a 480px body region plus the disclosure is 56px taller than the spec box and leaves blank space above "Show as table".
- **Fix:** The 480px minimum sits on `.history-state`, the wrapper of the loading block and the two notices (disclosure hidden there), while the chart state is its natural 424px plus the 56px disclosure. The total is 480px in every state.
- **Files modified:** `frontend/citydetail/static/citydetail/detail.css`, `frontend/citydetail/templates/citydetail/_history_body.html`
- **Commit:** 2498b4c

**4. [Rule 3 - Blocking] aria-busy placed on the loading wrapper, not on [data-history-body]**
- **Found during:** Task 3
- **Issue:** The plan puts `aria-busy` "on the body region". Plan 02-06 swaps only the region's children, so an attribute on the region would stay `true` after the loading shell is replaced.
- **Fix:** `aria-busy="true"` is on `.history-state` inside the body fragment; the test asserts it inside the body region.
- **Files modified:** `frontend/citydetail/templates/citydetail/_history_body.html`
- **Commit:** 2498b4c

**Total deviations:** 4 (2 Rule 1, 1 Rule 2, 1 Rule 3). **Impact:** none on scope; each keeps the UI-SPEC's intent.

## Deferred Issues

None new. The two Windows-only failures listed under Verification and the items already in `deferred-items.md` are unchanged.

## Notes for later plans

- **Fragments (02-06):** render `citydetail/_history_body.html` and `citydetail/_history_tables.html` with the same context keys the page uses (`history`, with `state`, `notice`, `model`, `selected_window`; `sections` is no longer read by the history templates). The `time_line` text, `switch_hidden` and `tables_hidden` live in the shell, outside the fragments. The caption paragraphs (`data-detail-slot="history-caption"`) are in the shell too and need their own refresh or a fragment of their own.
- **Script (02-07):** the server renders every point with `tabindex="0"`; the script is meant to set all but the newest to `-1`. The window switch needs only `hidden` and `aria-current` toggling: every per-window element (svg, gaps line, caption, table) carries `data-history-window`. `<details class="chart-table">` is rendered with `hidden` when there is nothing to show and is never part of a fragment. `[data-history-body]` keeps no state attribute; the state lives in the fragment's own `.history-state` wrapper.
- **Hooks defined:** `data-detail-section="history"`, `data-history-body`, `data-history-tables`, `data-history-window`, `data-history-table`, `data-window-link`, `data-point` (with `data-time`, `data-state`), `data-tip`, `data-marker="settings"`, `data-archive`, `data-dot` (with `data-kind`, `data-role`), `data-shading`, `data-normal-line`, `data-history-row`, `data-history-switch`, `data-history-legend`, `data-detail-slot="history-time|history-caption|history-gaps"`.
- **Wording guard (02-05):** `citydetail/tests/test_wording.py` does not stub `get_city_history`, so its page scans still see the unavailable sentence. The chart states passed a one-off probe (see Verification) but have no standing test.
- `get_city_history` still does not exist on `dlrcore.datalayer`; the page shows the unavailable sentence until it lands.

## Known Stubs

None. The unavailable sentence while `get_city_history` is absent is the specified never-succeeded state.

## Threat Flags

None. T-02-10 (`?window=` reflected input) and T-02-11 (stored XSS through database text) are mitigated and tested: a whitelist with a default and no printing, fixed link hrefs, autoescape only, no `|safe`, no svg `title`, coordinates as model strings, and a script-like value in `status`, `origin` and the hash columns reaches the page nowhere.

## Self-Check: PASSED
