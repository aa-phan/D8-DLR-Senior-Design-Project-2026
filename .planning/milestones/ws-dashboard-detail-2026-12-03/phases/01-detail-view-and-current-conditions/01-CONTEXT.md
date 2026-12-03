# Phase 1: Detail view and current conditions - Context

**Gathered:** 2026-11-30
**Status:** Ready for planning

<domain>
## Phase Boundary

From a city card, the operator opens a page that explains why the rating is what it is, what the next hour looks like, and where the number comes from. Phase 1 delivers, for one city per page:

- the card's state, headline and freshness at the top, using the shared `dlrcore` state rules (not recomputed);
- the three weather drivers with their fixed explanations (DET-01);
- the next-hour forecast text by `forecast_status` (DET-02);
- "About this rating", the newest row's `rating_basis` character for character (DET-05);
- Technical details, collapsed on first open (DET-06), listing the **19** `city_rating` fields (see D-07);
- reads of the city's `city_rating` newest row through the shared data layer, refreshed in step with the overview (DATA-03, reworded, see D-05).

Requirements: DET-01, DET-02, DET-05, DET-06, DATA-03. It does not build the history chart or the day-ahead outlook (Phase 2: DET-03, DET-04, DATA-04, UI-09, UI-10), the four-card overview, or any change to `dlrcore` (software-dashboard owns that).

</domain>

<decisions>
## Implementation Decisions

### Carried forward (decided before this discussion; do not re-open)
- The detail view is its own Django app in `frontend/` (for example `frontend/citydetail/`), server-rendered, with its own views, templates, URL include, stylesheet and tests. It reuses `dlrcore` (data layer, state rules, `live.js`, `dlrcore/base.html`, `_city_panel.html`) and does not edit it (HANDOFF.md section 4; FOUNDATION-INTERFACE.md "Changing the foundation").
- Central Time labelled CST/CDT; whole amps labelled "per wire"; temperature in °F and wind in mph (Technical details may add °C and m/s); no "dynamic" or "static" wording outside Technical details; a missing value is a dash with the hidden words "No data", never a zero (DASHBOARD-REQUIREMENTS.md ch. 2.3, UI-06 to UI-08).
- State, headline and freshness at the top of the page come from the shared card (`_city_panel.html` with the `/api/ratings/` payload entry). State, banner and reason wording comes from the server; the page script holds none of its own.
- Database reads go through the shared cache and 60-second back-off (DATA-05); the browser never calls the database; the key is the publishable key only (DATA-01).
- Unknown city means the page without a card, never a 404 (FOUNDATION-INTERFACE.md, Python interface).
- DET-01 in the Normal rating in use state shows the plain reason (STA-03) first and the weather second; empty readings show "No weather reading" and no zeros.

### Data source for the page
- **D-01:** Aaron (software-dashboard) adds the `city_rating` reads to `dlrcore`; this workstream does not edit `dlrcore` and does not build a second cache. The exact spec below is the hand-off. Phase 1 plans build against the documented signature and stub it in tests (`mock.patch("dlrcore.datalayer.get_city_newest")`) until it lands; the first plan waits on it. — **Reversibility:** costly — the function names, columns and result shape become the interface both workstreams call, and `dlrcore`'s interface-doc test fails until the doc is updated.
- **D-02:** The reads are split by phase. Phase 1 needs `get_city_newest(city_key)`; `get_city_history(city_key, hours)` belongs to Phase 2 with its own narrower column list. `get_city_newest` asks for one row (`city=eq.<CITY>&order=valid_time.desc&limit=1`), uses a fixed per-city cache key and lock chosen from the four known city keys (no request input reaches a key or a parameter), and returns the same envelope as `LatestRatings` (`elapsed_s`, `db_ok`, `last_success_utc`, `never_had_data`, `timed_out`) with one `row` (or none) in place of `rows_by_city`. It never raises and never returns None. — **Reversibility:** costly — same interface as D-01.
- **D-03:** If only this read fails, the page keeps the last good values and shows an "as of <time>" line in each section; the ordinary database banner (from the shared `banner_for`) explains why. If the read has never succeeded in this process, the sections show "Details unavailable right now. This page updates automatically when they're back."

#### Spec for Aaron: `get_city_newest(city_key)`
Select list (35 columns, one line so a text search finds it): the 19 Technical details fields (`station_id`, `observation_time`, `temp_source`, `wind_source`, `solar_source`, `wind_speed_ms`, `wind_direction_deg`, `alerts`, `detector_signal`, `rating_mw`, `static_rating_mw`, `line_voltage_kv`, `power_factor`, `forecast_method`, `forecast_horizon_min`, `config_version`, `run_id`, `pipeline_version`, `computed_at`), the three weather drivers (`air_temp_c`, `wind_perp_ms`, `solar_radiation_wm2`), the forecast (`forecast_status`, `forecast_amps`, `forecast_ci_lower_amps`, `forecast_ci_upper_amps`), `rating_basis`, and `city`, `valid_time`, `status`, `rating_amps`, `static_rating_amps` (these last five let the page label the details by their own hour and compute the forecast percentages). Researcher confirms every name against `supabase/migrations` and `docs/data-science/schema/city_rating_v1.md` before it goes to Aaron.

### Keeping the page fresh
- **D-04:** The page has its own small JSON endpoint and its own script (plain JavaScript, no library, no build step), both in the detail app, for example `/city/<slug>/data/`. The endpoint carries finished display strings and whole seconds only (same rule as `/api/ratings/`): the script writes text and attributes, composes no wording and does no rating arithmetic (DATA-07). `live.js` keeps the card, banner and announcer fresh; the detail script keeps the sections below fresh.
- **D-05:** The detail script polls its endpoint every `refresh_after_s` (2 minutes, never below 60), one request at a time, stopped while the tab is hidden and fetching at once when it is visible again (same rules as `live.js`, DATA-05). The answer carries the newest row's `valid_time` as an opaque value; the script rewrites the sections only when it changes. This replaces DATA-03's "every 10 minutes and as soon as the overview sees a newer hour": a 2-minute poll in step with the overview meets its "done when" (new hour's weather within one overview refresh). Aaron edits DATA-03 in `DASHBOARD-REQUIREMENTS.md` and `REQUIREMENTS.md` to match. — **Reversibility:** costly — DATA-03 is a requirement both workstreams and the Phase 3 review cite.
- **D-06:** When a new hour arrives while the page is open, the sections update silently in place: numbers and the "as of" time change, Technical details keeps its open or closed state, no announcement beyond the card's own state announcement, no reload, nothing blinks (UI-04, UI-11).

### Technical details
- **D-07:** Phase 1 lists the **19** `city_rating` fields. `band_source` and `issued_at` come from `day_ahead_upcoming` and `missing_targets` from `day_ahead_status` (COLUMN-GUIDE ch. 5 and 6), not from `city_rating`, so the "Day-ahead" group moves to Phase 2 with DATA-04. Success criterion 4 and DET-06's "done when" change from "all 22 fields" to "all 19 fields" for Phase 1; Phase 2 adds the 3. Allie edits `dashboard-detail/ROADMAP.md` and `REQUIREMENTS.md`; Aaron edits DET-06 in `DASHBOARD-REQUIREMENTS.md`. — **Reversibility:** costly — DET-06 is a cross-workstream requirement and a Phase 3 review input.

### When the rating is late
- **D-08:** While the card says Data late (or the details row is older than the card's current window), every section stays visible, each labelled "as of <time>" with a plain late note (wording by the UI-SPEC, from the server). Data unavailable and a city with no row at all show the plain notice, since there is nothing to show. The researcher flags the risk that a late card sits beside weather that is 90 minutes or more old; the label and note are the mitigation.
- **D-09:** The details are labelled by their own hour: each section carries "Details for <time>" taken from the details row's own `valid_time`. At the hour boundary the card and the details can show different hours for up to about two minutes; the label discloses it and the next refresh resolves it. No hold state and no mismatch notice.
- **D-10:** The forecast line names its hour only when the card is Data late: "For 1:00 PM CST: likely between 1,950 A and 2,250 A (most likely 2,100 A)". In every other state keep the DET-02 wording "Next hour: ...". The hour is the row's `valid_time` plus `forecast_horizon_min`, in Central Time. `cold_start` and `failed` or empty lines are unchanged and carry no number. Known residual risk, accepted: a current but old row (60 to 90 minutes, not yet late) still says "Next hour".

### Page address and entry point
- **D-11:** The page is `/city/<slug>/` with slugs `austin`, `corpus-christi`, `midland`, `el-paso`; URL name `city` with one argument (amended 2026-11-30 by the owner: `homepage/views.py` already reverses `city`, so the name stays and no homepage edit is needed); the detail endpoint is `/city/<slug>/data/`. An unknown slug renders the page without a card and answers 200. The internal city key never appears in an address or on screen. Aaron's overview cards already link to `city`; tell him the slugs. — **Reversibility:** costly — published URL name and slugs that the overview cards and any bookmarks depend on.
- **D-12:** Phase 1 adds a "Details" link to the Home panel in `homepage/templates/home.html`, pointing at `city` for the selected city (amended 2026-11-30: obsolete after the merge, the overview cards already link to `/city/<slug>/`, so this edit is not made). It was a one-line edit to a shared template, told to Aaron when made; the overview's cards replace it later. The page also takes one-line additions to `INSTALLED_APPS` and `frontend/frontend/urls.py`, told to Aaron.
- **D-13:** The "as of" lines and the late-note slot always take their height, empty or filled, so a state change moves nothing (UI-04). There is no placeholder for Phase 2's chart or outlook; Phase 2 inserts them in ch. 5.6 order, between the forecast and "About this rating".

### Claude's Discretion
- Module layout inside the detail app, the exact JSON field names of the detail endpoint (documented for the plan), and how the script finds its sections (a documented set of `data-` hooks on the detail app's own templates).
- Grouping, order and plain-language labels of the 19 Technical details fields, and whether UTC is shown beside Central Time (allowed by DET-06), following the plain-language rule's one exception for Technical details.
- Which normal rating the forecast percentages use (the details row's `static_rating_amps`); the exact wording of the late note and the "Details unavailable" text, from the UI-SPEC and checked against the wording guard's engineering-word list.
- Your own tests: because Aaron's wording guard, cross-city scan and secret-leak check are foundation tests the detail workstream does not edit, run the same checks against this app's pages and states in its own tests until Aaron adds them (FOUNDATION-INTERFACE.md "Tests you can reuse").

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### This workstream
- `.planning/workstreams/dashboard-detail/ROADMAP.md` - Phase 1 goal and success criteria (criterion 4 changes per D-07)
- `.planning/workstreams/dashboard-detail/REQUIREMENTS.md` - which requirements this workstream owns
- `.planning/workstreams/dashboard-detail/HANDOFF.md` - ground rules, files this workstream owns, recommended design tools, run order (discuss, ui-phase, plan)

### Requirements and the shared foundation
- `.planning/workstreams/software-dashboard/docs/DASHBOARD-REQUIREMENTS.md` - ch. 2.3 plain-language rule, ch. 4 column selection, ch. 5.6 detail view (DET-01 to DET-06), ch. 6.3 to 6.9 UI rules (UI-04, UI-06 to UI-08, UI-11, UI-13 to UI-16, UI-18), ch. 7 data access (DATA-01 to DATA-08)
- `.planning/workstreams/software-dashboard/docs/FOUNDATION-INTERFACE.md` - the JSON endpoint, `dlrcore` Python interface, templates, hooks, browser script and "Changing the foundation" rules; the worked example view is the pattern for the detail view
- `.planning/workstreams/software-dashboard/docs/COLUMN-GUIDE.md` - every column in plain language; ch. 4 `city_rating`, ch. 5 and 6 day-ahead (D-07)
- `.planning/workstreams/software-dashboard/docs/ISO-9241-TRACEABILITY.md` - the items assigned to the detail view; each phase must pass them
- `.planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-CONTEXT.md` - decisions this phase inherits (D-01 to D-14)
- `.planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-UI-SPEC.md` - wording and design tokens the detail view reuses
- `.planning/workstreams/software-dashboard/grounding/findings.md` and `coverage.md` - known defects and requirement status in the current code

### Contract and data
- `docs/integration/rest-api.md` - the database contract (normative; the contract wins over the code)
- `docs/data-science/schema/city_rating_v1.md` - `city_rating` columns and what fallback means (confirms the select list in D-02)
- `supabase/migrations/20261026195124_expose_latest_rating.sql` - `latest_rating` view; the migrations define which `city_rating` columns the publishable key can read

### Existing code
- `frontend/dlrcore/datalayer.py` - `_cached_read`, fixed per-endpoint locks and cache keys, result dataclasses (the shape `get_city_newest` follows)
- `frontend/dlrcore/payload.py`, `states.py`, `formatting.py` - state rules and formatting helpers the detail view reuses
- `frontend/dlrcore/static/dlrcore/live.js` and `templates/dlrcore/_city_panel.html`, `base.html` - the card, banner and shell
- `frontend/homepage/views.py` (`_city_page`), `templates/home.html` - worked example and the Home panel that gets the "Details" link
- `frontend/frontend/urls.py`, `settings.py` - where the app and its URL include are added

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `dlrcore.datalayer.get_latest_ratings()`, `dlrcore.payload.build_payload` / `banner_for` / `build_unavailable_payload`, `dlrcore.states.CITIES`: the card, banner and Loading shell for the top of the page; the worked `_city_page` view is the pattern.
- `dlrcore/templates/dlrcore/base.html` and `_city_panel.html`: the shell and the card; the detail app adds its own templates and stylesheet beside them and adds no colour, type size or spacing value of its own (new tokens go through software-dashboard).
- `dlrcore.formatting` (`amps_display`, `central_time_display`, `whole_percent`, `age_phrase`): the units and times the detail sections need; `window.DLRLive.agePhrase` for any age text in the script.
- `dlrcore/tests/` (`PlaywrightTestCase`, `fixtures.row()`, `age_phrase_vectors.json`): fixtures and browser-test helpers to reuse; add `city_rating`-shaped fixtures in the detail app's own tests.

### Established Patterns
- Server renders each page already filled with current values; a small script keeps them fresh; one JSON endpoint carries display strings only; the script composes no wording and measures time with `performance.now()`.
- One cached read per endpoint with a fixed lock and fixed cache keys; nothing raises to the caller; the last good answer is served during an outage.
- Page views use `never_cache`; every page extends `dlrcore/base.html`.

### Integration Points
- `frontend/frontend/urls.py`: add `path("city/", include(...))` for the detail app.
- `frontend/frontend/settings.py`: add the app to `INSTALLED_APPS`.
- `frontend/homepage/templates/home.html`: the "Details" link (D-12).
- `dlrcore.datalayer`: where Aaron adds `get_city_newest` (D-01, D-02).

</code_context>

<specifics>
## Specific Ideas

- The "as of" and "Details for <time>" labels are the main protection against reading old weather as current; wording comes from the UI-SPEC and the server, never the script.
- Run order from the handoff: this discussion, then `/gsd-ui-phase 1 --ws dashboard-detail` (UI design contract), then `/gsd-plan-phase 1 --ws dashboard-detail`.

</specifics>

<deferred>
## Deferred Ideas

- The Day-ahead group of Technical details (`band_source`, `issued_at`, `missing_targets`): Phase 2, with DATA-04 and the day-ahead reads (D-07).
- `get_city_history(city_key, hours)`: Phase 2, with the chart's own narrower column list (D-02).
- A `live.js` hook or a `valid_time` key in the `/api/ratings/` payload, if the 2-minute poll in D-05 proves too heavy: raise with Aaron later; not needed for Phase 1.
- Announcing detail updates to screen readers (rejected for Phase 1, D-06): revisit if the Phase 3 usability review asks for it.
- Whether the 60-to-90-minute "current but old" case should also name its forecast hour (accepted residual risk in D-10): revisit in the Phase 3 review.

</deferred>

---

*Phase: 1-Detail view and current conditions*
*Context gathered: 2026-11-30*
