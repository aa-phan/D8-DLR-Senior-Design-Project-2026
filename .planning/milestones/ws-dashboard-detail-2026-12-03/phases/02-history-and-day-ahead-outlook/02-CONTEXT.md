# Phase 2: History and day-ahead outlook - Context

**Gathered:** 2026-12-02
**Status:** Ready for planning

<domain>
## Phase Boundary

The operator can see how the city's rating moved over the last day or week, and what the planning estimate for tomorrow is, without mistaking either for the current rating. Phase 2 adds to the existing detail page (`frontend/citydetail/`):

- a history chart of the city's `city_rating` rows for 24 hours, with a 7-day switch (DET-03, UI-09);
- a "Tomorrow's outlook" section from `day_ahead_upcoming` and `day_ahead_status`, with its fixed label and the "Outlook delayed" notice (DET-04);
- the reads and the refresh for both (DATA-04; the history read is the second half of DATA-03);
- visual separation of history and outlook (UI-10);
- the Day-ahead group (3 fields) of Technical details, moved here from Phase 1 by D-07;
- replacement of the old `/history/` and `/forecast/` pages (success criterion 5).

Requirements: DET-03, DET-04, DATA-04, UI-09, UI-10. It does not change `dlrcore` (software-dashboard owns it) or the four-card overview.

</domain>

<decisions>
## Implementation Decisions

### Carried forward (Phase 1 CONTEXT.md D-01 to D-13; do not re-open)
- Own Django app, server-rendered, plain JavaScript, no library and no build step; Django holds all wording and does all display arithmetic that is not DATA-07's named exceptions; the script writes text and attributes only (D-04).
- Aaron owns `dlrcore` reads; this workstream stubs them in tests with `mock.patch` until they land and never builds a second cache (D-01, D-02).
- Read failure keeps the last good values with an "as of" line; never-succeeded shows "Details unavailable right now. This page updates automatically when they're back." (D-03). Data-late labelling (D-08, D-09). Silent in-place updates, Technical details keeps its open state, nothing blinks (D-06). "Times in Central Time" with CST/CDT, UI-06 to UI-08 number and missing-value rules, no "dynamic" or "static" wording outside Technical details.
- Phase 2 inserts its two sections in ch. 5.6 order between the forecast and "About this rating" (D-13). Final order: forecast, history, outlook, About this rating, Technical details.

### Chart drawing
- **D-14:** The history chart is drawn by Django as inline SVG: the server computes the paths, ticks, gaps and labels and writes them into the page. No chart library, no vendored file, no drawing or amps-to-pixel arithmetic in the browser (DATA-07). Q6 (charting library) stays open for the overview; this phase does not need it. — **Reversibility:** costly — the SVG markup and its `data-` hooks become what tests and the script depend on; swapping to a library later rewrites both.
- **D-15:** UI-09 features are all drawn by the server: solid rating line; labelled dashed normal-rating line; neutral shading for **Normal rating in use** hours; caution role for segments at -1% or lower; gaps (never joined) for missing hours; a thin vertical line labelled "Settings changed" at the first hour where `config_fingerprint`, `forecast_model_sha256` or `anomaly_model_sha256` differs from the previous hour; a labelled "Archive" strip for hours whose `origin` is `backfill` when the window includes them.
- **D-16:** Chart colours, line weights and type sizes reuse the shared design tokens (`dlrcore` and the detail app's existing `detail.css`). Any new chart token (for example the neutral shading or the dashed-line role) is requested through software-dashboard (Aaron), as in Phase 1; the detail app does not invent colour or type values.

### Window switch and reading the chart
- **D-17:** The server renders both windows (about 24 and 168 points) into the page; a two-button control shows one at a time. Switching needs no fetch and moves nothing (fixed chart height, UI-04). Without JavaScript the control still works as a plain link or query that re-renders the page with the chosen window. The chosen window survives the silent refresh (D-06 rule). The 24-hour window is the default.
- **D-18:** Reading exact values: every point is focusable and a hover or focus tooltip shows time (Central Time), amps, percentage against normal, and state (UI-09). A collapsed "Show as table" disclosure under the chart lists the same rows as real table text, for keyboard and screen-reader users and for the DET-03 "points equal rows" test. The table is collapsed on first open and keeps its state across refreshes.
- **D-19:** History only. The next-hour forecast band is **not** drawn at the right edge of the chart (UI-10 makes it optional); the forecast stays in its own Phase 1 section, and no forecast or day-ahead value appears inside the chart.

### Tomorrow's outlook
- **D-20:** The outlook is a table only, no chart: one row per upcoming `day_ahead_upcoming` row for the city, each with the time in Central Time, the predicted amps, the band as a range ("likely between X A and Y A"), and the percentage against the normal rating. A table looks different from the history chart, so the two are not mistaken for each other (UI-10). All upcoming rows are listed, none dropped (success criterion 2). — **Reversibility:** reversible — a chart can be added later beside the table.
- **D-21:** Placement and separation: its own bordered section after history. The heading is "Tomorrow's outlook", with the label "Planning estimate, not validated. Does not affect the current rating." directly under it on every state that shows rows. The section uses a different surface style from the history chart's section (exact style from the UI-SPEC, existing tokens).
- **D-22:** Percentages use the newest `city_rating` row's `static_rating_amps` (the same normal rating Phase 1 uses for the forecast percentages; DET-04 says "current normal rating"). The server computes them with the existing `whole_percent`.
- **D-23:** Edge states each show a plain notice, wording from the UI-SPEC and the server, checked against the wording guard: `is_late` true shows "Outlook delayed" above the rows (rows still shown if any); no upcoming rows shows "No outlook available right now."; read never succeeded shows the Phase 1 "Details unavailable..." text; read failed after success keeps the last rows with an "as of" line (D-03). The section never hides itself, so "none" is never confused with "broken". Notice and "as of" slots take their height empty or filled (D-13).

### Data reads and refresh
- **D-24:** Aaron adds to `dlrcore.datalayer`, following the D-01/D-02 pattern (documented signature, fixed per-city cache key and lock chosen from the four known keys, same envelope fields, never raises, never returns None): `get_city_history(city_key, hours)` for the window (`city=eq.<CITY>&valid_time=gte.<start>&order=valid_time.asc`, 168 rows maximum, inside the 1,000-row cap) with the chart's narrower column list (`valid_time`, `rating_amps`, `static_rating_amps`, `status`, `config_fingerprint`, `forecast_model_sha256`, `anomaly_model_sha256`, `origin`; ch. 4 table); and `get_day_ahead_status()` for `day_ahead_status` (four rows). `get_day_ahead_upcoming()` already exists. The researcher confirms every column name against `docs/integration/rest-api.md`, `supabase/migrations` and `docs/data-science/schema/city_rating_v1.md`. Plans build against the documented signatures and stub them in tests until they land; the first plan waits on them. The one 7-day read serves both windows (the 24-hour window is its last 24 hours). — **Reversibility:** costly — function names and result shapes become the interface both workstreams call, and the `dlrcore` interface-doc test fails until the doc is updated.
- **D-25:** `DAY_AHEAD_SELECT` currently omits `band_source` and `issued_at`, which Technical details needs (D-07). The researcher decides whether Aaron widens that select or the details take them from a second read, and flags it in the hand-off.
- **D-26:** Refresh: the existing 2-minute detail poller (Phase 1 D-05) also carries the history and outlook; the script redraws a section only when its opaque change value (the history window's newest `valid_time`, the outlook's issue time and status) changes, silently in place (D-06). This replaces DATA-04's "every 10 minutes": the day-ahead feed changes every 6 hours, so a 2-minute poll over the shared cache costs no extra database requests (DATA-05 still holds). Aaron edits DATA-04 in `DASHBOARD-REQUIREMENTS.md` and `REQUIREMENTS.md` to match; Allie edits `dashboard-detail/REQUIREMENTS.md` and `ROADMAP.md`. — **Reversibility:** costly — DATA-04 is a cross-workstream requirement and a Phase 3 review input.
- **D-27:** `/history/` and `/forecast/` redirect permanently to `/city/<slug>/` (the city from the old page's selection, defaulting to Austin), so old bookmarks keep working. The old views, templates and `style.css` rules are removed and their tests updated; the researcher checks that no overview card or nav link still points to them. Edits to `frontend/frontend/urls.py` and `homepage/` are one-line shared-file changes told to Aaron.

### Claude's Discretion
- SVG geometry (margins, tick spacing, 24-hour vs 7-day axis labels and tick density, how 168 points are labelled without crowding), tooltip placement and the exact `data-` hooks.
- The 7-day axis may label days rather than hours; Claude picks what reads best within UI-06/UI-07.
- Row wording and column order of the outlook table, and the exact notice texts, from the UI-SPEC.
- How the chart behaves when the card is Data late (default: draw what rows exist and keep the D-08 "as of" label; flag any risk for the UI-SPEC).
- The El Paso "Times in Central Time" note placement (UI-07).
- The Day-ahead Technical details group layout (3 fields), following Phase 1's grouping.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### This workstream
- `.planning/workstreams/dashboard-detail/ROADMAP.md` - Phase 2 goal and success criteria
- `.planning/workstreams/dashboard-detail/REQUIREMENTS.md` - requirements this workstream owns (DET-03, DET-04, DATA-04, UI-09, UI-10)
- `.planning/workstreams/dashboard-detail/HANDOFF.md` - ground rules, owned files, design tools
- `.planning/workstreams/dashboard-detail/phases/01-detail-view-and-current-conditions/01-CONTEXT.md` - D-01 to D-13 carried forward
- `.planning/workstreams/dashboard-detail/phases/01-detail-view-and-current-conditions/01-UI-SPEC.md` - wording, tokens and layout the new sections extend
- `.planning/workstreams/dashboard-detail/phases/01-detail-view-and-current-conditions/01-03-HANDOFF.md` and `deferred-items.md` - open items with Aaron, known Windows-only test failures

### Requirements and shared foundation
- `.planning/workstreams/software-dashboard/docs/DASHBOARD-REQUIREMENTS.md` - ch. 4 column selection (history chart row), ch. 5.6 DET-03/DET-04/DET-06, ch. 6.3 to 6.9 (UI-04, UI-06 to UI-09, UI-10, UI-11), ch. 7 DATA-03 to DATA-08, ch. 13 residual risks (do not mix outlook into history)
- `.planning/workstreams/software-dashboard/docs/FOUNDATION-INTERFACE.md` - interface and "Changing the foundation" rules
- `.planning/workstreams/software-dashboard/docs/COLUMN-GUIDE.md` - ch. 4 to 6 plain-language meaning of `city_rating` and day-ahead columns
- `.planning/workstreams/software-dashboard/docs/ISO-9241-TRACEABILITY.md` - items assigned to the detail view
- `.planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-UI-SPEC.md` - shared tokens

### Contract and data
- `docs/integration/rest-api.md` - normative contract: `city_rating` paging and 1,000-row cap, `day_ahead_upcoming` (26 columns), `day_ahead_status` (7 columns, `is_late`, `missing_targets`), "Day-ahead forecast" labels and late rule
- `docs/data-science/schema/city_rating_v1.md` - `city_rating` columns, "What produced each row" (fingerprint and model hashes behind the "Settings changed" marker), `origin`
- `supabase/migrations/` - which columns the publishable key can read, including `20261108120100_expose_day_ahead_forecast.sql`

### Existing code
- `frontend/dlrcore/datalayer.py` - `_cached_read`, `get_city_newest`, `get_day_ahead_upcoming`, `DAY_AHEAD_SELECT`, result dataclasses (the shape the new reads follow)
- `frontend/citydetail/` - `views.py`, `urls.py`, `formatting.py`, templates (`detail.html`, `_forecast.html`, `_technical.html`, ...), `static/citydetail/detail.js` and `detail.css`, `tests/`
- `frontend/frontend/urls.py` - the `/history/` and `/forecast/` routes to redirect
- `frontend/homepage/views.py`, `templates/history.html`, `forecast.html`, `static/css/style.css` - the old pages being replaced

## Skills
- `dataviz` (built-in skill) - chart colour and mark guidance for UI-09, usable when writing the UI-SPEC

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `citydetail.views` display helpers and `citydetail.formatting` (`fahrenheit_display`, `mph_display`, `utc_datetime_display`): add the chart and outlook strings in the same server-side style.
- `dlrcore.formatting` (`amps_display`, `central_time_display`, `central_datetime_display`, `whole_percent`, `parse_timestamp`): amps, Central Time and percentage text for tooltip, table and outlook rows.
- `dlrcore.datalayer.get_day_ahead_upcoming()` (already built) and the `CityNewest`/`DayAhead` envelope pattern for the new reads.
- `citydetail` tests (`fixtures.py`, wording, no-cross-city, no-secret, endpoint, browser): extend with history and day-ahead fixtures; the same foundation guards re-run against the new sections.
- `citydetail/static/citydetail/detail.js`: the poller, visibility handling and opaque-change gate to extend.

### Established Patterns
- Server renders the page already filled; the script keeps it fresh; the JSON endpoint carries display strings only; new sections add `data-` hooks on the detail app's own templates.
- One cached read per endpoint, fixed locks and keys, never raises, last good answer served in an outage.
- `never_cache` page views; every page extends `dlrcore/base.html`; no cross-city values combined (DATA-06, `test_no_cross_city.py`).

### Integration Points
- `dlrcore.datalayer`: where Aaron adds `get_city_history` and `get_day_ahead_status` (D-24).
- `frontend/frontend/urls.py`: `/history/` and `/forecast/` become redirects (D-27).
- `citydetail/templates/citydetail/detail.html`: new sections inserted between forecast and "About this rating".
- `citydetail/templates/citydetail/_technical.html`: the Day-ahead group of 3 fields (D-07).

</code_context>

<specifics>
## Specific Ideas

- The outlook is a table so it cannot be read as a second history line; the fixed label sits directly under its heading every time.
- "Points equal rows" (DET-03) is checked by the data table under the chart matching the fixture rows exactly.
- Run order from the handoff: this discussion, then `/gsd-ui-phase 2 --ws dashboard-detail`, then `/gsd-plan-phase 2 --ws dashboard-detail`.

</specifics>

<deferred>
## Deferred Ideas

- A next-hour forecast band at the right edge of the history chart (UI-10, optional): not in Phase 2 (D-19); revisit in the Phase 3 usability review.
- A small day-ahead chart beside the outlook table: possible later, not needed (D-20).
- A charting library for the overview (Q6): stays with software-dashboard.
- Announcing history or outlook updates to screen readers: still deferred (Phase 1 D-06); revisit if Phase 3 asks.

</deferred>

---

*Phase: 2-History and day-ahead outlook*
*Context gathered: 2026-12-02*
