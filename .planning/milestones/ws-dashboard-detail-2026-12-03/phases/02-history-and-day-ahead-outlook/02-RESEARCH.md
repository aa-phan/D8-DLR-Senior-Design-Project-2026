# Phase 2: History and day-ahead outlook - Research

**Researched:** 2026-12-03
**Domain:** Server-rendered Django page work: inline-SVG line chart drawn by Python, a day-ahead table, two new cached reads, a 2-minute silent refresh that swaps server markup, and retirement of two old pages.
**Confidence:** HIGH on the code and data contract (read this session, baseline tests run); MEDIUM on browser behaviour of the SVG interaction (to be proven by Playwright tests); the largest risk is not technical, it is the blast radius of D-27 on shared tests (Pitfall 1).

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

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

### Deferred Ideas (OUT OF SCOPE)
- A next-hour forecast band at the right edge of the history chart (UI-10, optional): not in Phase 2 (D-19); revisit in the Phase 3 usability review.
- A small day-ahead chart beside the outlook table: possible later, not needed (D-20).
- A charting library for the overview (Q6): stays with software-dashboard.
- Announcing history or outlook updates to screen readers: still deferred (Phase 1 D-06); revisit if Phase 3 asks.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| DET-03 | History chart, 24 hours with a 7-day switch; points equal the city's `city_rating` rows for the window | Window slicing anchored on the newest row, chart model as a pure Python function, "Show as table" row-equals-point test, both windows rendered server-side (Patterns 1, 2, 3; Pitfalls 4, 5, 6) |
| DET-04 | Day-ahead outlook with band, percentage, Central Time, fixed label, "Outlook delayed" on `is_late` | Outlook composer, status read, the `is_late` flag from `day_ahead_status`, percentages from the newest row's normal rating (Pattern 4; Pitfalls 7, 8) |
| DATA-04 | Read `day_ahead_upcoming` and `day_ahead_status` on open and refresh | Two reads (one existing, one new) through the shared cache, stubbed until Aaron ships; 2-minute poll replaces "every 10 minutes" (D-26); hand-off list in Open Questions |
| UI-09 | Chart rules: solid rating line, labelled dashed normal line, shading, caution segments, gaps, "Settings changed", "Archive", hover facts | Mark-by-mark drawing rules and the verified algorithms in Code Examples; fixture list for the requirement's own "Done when" |
| UI-10 | History and outlook visually separate; no day-ahead value inside the chart | Different surface, border and form (UI-SPEC); a test that no outlook value appears inside the history section |
</phase_requirements>

## Summary

Phase 2 is almost entirely this workstream's own code: a new pure-Python chart model, two new template sections, an additive extension of the JSON endpoint, a small second script, and a redirect. The shared foundation supplies everything for numbers and times (`amps_display`, `whole_percent`, `headline_for_percent`, `central_time_display`, `central_datetime_display`, `parse_timestamp`, `decide_state`). Nothing needs a new package. The two new reads (`get_city_history`, `get_day_ahead_status`) do not exist on any branch, so Phase 1's pattern applies: build against stubs, guard the missing function, gate real wiring behind a checkpoint.

Three things the CONTEXT and UI-SPEC do not make visible would hurt a plan that follows them literally. First, removing `/history/` and `/forecast/` breaks about 120 references in 11 shared test files, because `/history/?category=X` is the "one card" page that the foundation's live-script, timing and wording tests all use (Pitfall 1). Second, `get_city_history(city_key, hours)` as written has a time-based `gte` start plus a per-city cache key, which produces false "No rating for N hours" gaps when the city is late and a wrong window if two callers pass different `hours` (Pitfall 2; a wall-clock-free request shape is recommended). Third, the UI-SPEC says "the Phase 1 sentence" for a city with no rows, but Phase 1 never implemented it (Pitfall 9).

UI-SPEC Open Items 1 and 2 (relaxing the `.focus(` ban for a new `chart.js`, and swapping server markup with `DOMParser`) are still marked as needing owner confirmation. Research supports both as the least-bad options; the plan should put them behind a `checkpoint:decision` before any code relies on them.

**Primary recommendation:** Build a pure `citydetail/history.py` (window slicing, per-hour state via `decide_state` with synthetic freshness, gaps, settings-change markers, axis, ticks, path strings) and a pure `outlook.py`; render both through autoescaped templates from those dicts; carry finished markup fragments in the existing schema-1 JSON; resolve Pitfall 1 and the D-24 request shape with Aaron before the plans are written.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| History window slicing, gap count, state per hour, settings-change markers | Frontend Server (Django) | none | DATA-07 and D-14: no calculation in the browser |
| Axis domain, ticks, x/y coordinates, SVG path strings, tooltip placement | Frontend Server (Django) | none | D-14: the browser computes no coordinate, scale, tick or path |
| Percent against normal, Central Time strings, amps strings | Frontend Server (Django) | none | Existing `dlrcore.formatting` helpers; script writes text only (D-04) |
| Window switch (24 h / 7 d) | Browser | Frontend Server | Script toggles `hidden`; without script the link reloads with `?window=`, server renders it (D-17) |
| Hover tooltip | Browser (CSS only) | Frontend Server | Server writes every tooltip into the SVG; CSS `:hover`/`:focus` shows it; no script |
| Roving keyboard focus on points | Browser (`chart.js`) | none | Needs `.focus()` in a key handler only (UI-SPEC Open Item 1) |
| Silent refresh and markup swap | Browser (`detail.js`) | Frontend Server | Server finishes the markup and the change values; script compares and swaps |
| Reads and cache for history, upcoming, status | API / Backend (`dlrcore.datalayer`, Aaron) | Database | Shared cache, back-off, single-flight lock; this workstream never builds a second cache (D-01) |
| Redirect of `/history/` and `/forecast/` | Frontend Server | none | Route-level 301 with a dictionary-looked-up target |
| Persistence of rows | Database / Storage (Supabase) | none | Read-only through the publishable key |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Django | 5.2.18 | Views, templates (autoescape), `JsonResponse`, test client | Pinned in `frontend/requirements.txt`; `python -c "import django"` printed 5.2.18 this session [VERIFIED: frontend/requirements.txt, ran `python -c`] |
| Python | 3.11.9 | Runtime | Printed by `python --version` this session [VERIFIED: ran] |
| `zoneinfo` + `tzdata` 2026.5 | stdlib + pin | Central Time conversion across CST/CDT | Already used by `dlrcore.formatting.CENTRAL`; Windows needs `tzdata` [VERIFIED: dlrcore/formatting.py:1-17, requirements.txt] |
| `requests` 2.34.2 | pin | Only inside `dlrcore.supabase` | Not touched by this workstream [VERIFIED: frontend/requirements.txt] |
| Plain JavaScript | none | `detail.js` (extended) and new `chart.js` | Locked by D-04, no build step |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| Playwright (Python) 1.65.2 + Chromium | pin, `chromium-1255` installed | Browser tests for switch, hover, keyboard, refresh swap, screenshots | `citydetail.tests.test_detail_browser` ran 20 tests OK in 16 s this session [VERIFIED: ran; requirements.txt] |
| `dlrcore.tests.test_contrast` helpers | in repo | `relative_luminance`, `contrast_ratio`, `root_colours` for a chart contrast test | Import from the `citydetail` test module (the Phase 1 way of reusing foundation guards) [VERIFIED: dlrcore/tests/test_contrast.py:94-133] |
| `dlrcore.tests.slow_db` | in repo | `use_slow_database` for a UI-18 timing test of `/city/<slug>/` | Pitfall 10 |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Server-drawn SVG | Chart.js, uPlot, d3 | Locked out by D-14 (no library, no build step); do not revisit |
| `DOMParser` markup swap (UI-SPEC OI-2) | Structured JSON turned into SVG nodes by `setAttribute` | Literal D-04 compliance, but the script then holds geometry and is much larger; use only if the owner rejects OI-2 |
| `decide_state` with synthetic freshness for the per-hour state | A second copy of the state rule in `citydetail` | A copy can drift from the card; the synthetic call was run and matches the card rule (Code Examples) |

**Installation:** none. This phase installs no package.

**Version verification:** versions above are the pins in `frontend/requirements.txt` and the values printed by `python --version`, `python -c "import django"` and `python -m playwright --version` (1.65.2) in this session. No registry query was needed because nothing new is installed.

## Package Legitimacy Audit

No external packages are installed or added by this phase (no chart library by D-14; no new test dependency). The `package-legitimacy` gate was therefore not run.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| none | | | | | | |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
Browser opens /city/<slug>/?window=24h|7d
        |
        v
citydetail.views.city_detail  (never_cache)
        |-- shared card read ------------------> dlrcore.datalayer.get_latest_ratings  (existing)
        |-- newest row (normal rating, Phase 1) -> get_city_newest(KEY)                (existing)
        |-- history rows (<=168) --------------> get_city_history(KEY, 168)            (Aaron, stub until shipped)
        |-- upcoming rows ---------------------> get_day_ahead_upcoming()              (existing; + band_source)
        |-- status row (is_late, issue time) --> get_day_ahead_status()                (Aaron, stub until shipped)
        |        each read: shared cache 120 s, 60 s back-off, last good kept, never raises
        v
one composer per section (shared by page AND /data/ endpoint)
   history.py: parse -> sort -> anchor on newest row -> slice 24 h / 7 d -> per-hour state
               -> gaps -> settings-change markers -> axis + ticks -> coordinates -> path strings
   outlook.py: rows -> time/predicted/range/percent strings; notice/label/time-line by state
        |
        v
Django templates (autoescape) -> _history.html (two SVGs, two tables, legend, switch)
                                 _outlook.html (label, notice slot, table, footer)
        |
        +--> full page (server-filled; no-JS works: switch is a ?window= link)
        |
        +--> /city/<slug>/data/  schema 1 + { history:{change, time_line, fragments}, outlook:{...} }
                      ^
                      | every 2 min (existing poller), only while tab visible
        detail.js: compare change value -> (defer if focus/hover in chart) -> DOMParser
                   -> replace fragment children; never touches <details>, switch, or window choice
        chart.js : window toggle, roving tabindex, arrow/Home/End/Escape  (only .focus() in key handler)
```

### Recommended Project Structure
```
frontend/citydetail/
├── history.py            # NEW, pure: chart model (no Django imports beyond none), unit-testable
├── outlook.py            # NEW, pure: outlook rows and notices
├── views.py              # extended: reads, composers, endpoint fragments, redirects (or split out)
├── redirects.py          # NEW (optional): history_redirect / forecast_redirect
├── templates/citydetail/
│   ├── _history.html     # NEW: section shell, switch, body region, disclosure
│   ├── _history_chart.html   # NEW: one window's <svg> (include twice)
│   ├── _history_table.html   # NEW: one window's table (include twice)
│   ├── _outlook.html     # NEW
│   └── _technical.html   # edited: Day-ahead group renders from the same group loop
├── static/citydetail/
│   ├── detail.js         # extended (fragment swap, change gate, deferral); stays under 20,000 B or the cap is raised deliberately
│   ├── chart.js          # NEW: switch, roving focus, own static guard
│   └── detail.css        # extended (960px column rule, section styles, SVG paint via var())
└── tests/
    ├── fixtures.py       # extended: history rows, upcoming rows, status row, fake envelopes
    ├── test_history.py, test_outlook.py, test_redirects.py, test_chart_script_static.py,
    ├── test_chart_contrast.py, test_history_browser.py   # NEW
    └── (existing modules extended: test_view, test_endpoint, test_wording, test_missing_reader,
         test_script_static, test_detail_browser, test_no_secret_in_output)
```

### Pattern 1: Pure chart model, thin template
**What:** `history.build(rows, *, city_name, ...)` returns plain dicts and strings (coordinates already formatted to fixed precision, `d` strings built in Python). Templates only loop and print. **When to use:** always; it makes UI-09 testable without HTML. **Why:** the same function feeds the page and the endpoint (one composer), and `{{ x }}` of a float under localisation can print a comma decimal, so numbers reach the template as strings. [ASSUMED: Django float localisation behaviour; `LANGUAGE_CODE = 'en-us'` is set, VERIFIED settings.py:168, so the risk is low but the string rule costs nothing.]

### Pattern 2: Window anchored on the newest row (UI-SPEC "Time axis")
Right edge is the newest returned `valid_time`; left edge is 23 h (24-hour window) or 167 h (7-day window) earlier; a window has one slot per hour; a slot with no row, or a row with no usable rating, is a gap. Compute markers and states on the full read first, then slice, so the first point of the 24-hour window can still be compared with the row before it.

### Pattern 3: Fragments, not whole sections
The endpoint returns named fragments; the script replaces the children of the matching target and never the target itself. That keeps `<details class="chart-table">`, the window switch and Technical details stable by construction (UI-SPEC Refresh rule 3).

### Pattern 4: One composer for the page and the endpoint
Phase 1 does this with `_compose_sections` (views.py:392-411). Do the same for `_compose_history` and `_compose_outlook`, taking the card `entry`, the read result, and `loading`. Reuse `_card_is_late(entry)` (views.py:358-362).

### Anti-Patterns to Avoid
- **Calling `decide_state` on a raw history row.** History rows carry no `age_minutes` or `is_stale`, so it returns Data late. Use the synthetic-freshness call in Code Examples.
- **Using `strftime`, `%a`, `%-I`, or Django's `date` filter** for any label. `dlrcore.formatting` builds clock strings by hand because those fail or vary on Windows; weekday names need their own tuple.
- **Echoing request input.** `?window=` is compared with `{"24h","7d"}` and never printed; the redirect target comes from `slug_for_key`, never from request text.
- **Per-window duplicate element ids inside the two SVGs** (for example `clipPath` ids). Avoid ids in the SVG, or suffix them with the window.
- **An SVG `<title>` per point.** It adds a second native tooltip and its text is scanned by the wording guard.
- **Filtering outlook rows by the wall clock in the view** (fixtures have fixed 2026 timestamps and would all look past). See Pitfall 7.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Amps text | f-strings with commas | `dlrcore.formatting.amps_display` | Half-up rounding on `Decimal`, magnitude limit, None for junk [VERIFIED: formatting.py:58-63] |
| Percent against normal | `(a/b-1)*100` | `whole_percent(rating, normal)` then `headline_for_percent` | Zero and junk handling, ROUND_HALF_UP [VERIFIED: formatting.py:66-91] |
| Central Time text | `strftime` | `central_time_display`, `central_datetime_display`; `parse_timestamp` | Locale and Windows safe, correct CST/CDT [VERIFIED: formatting.py:110-156] |
| Per-hour state | a copy of the -1% rule | `decide_state` with synthetic freshness | One rule; verified equal to the card rule (Code Examples) |
| HTML escaping | string concatenation of markup | Django templates with autoescape | Server markup is later inserted into the live DOM (Pitfall 11) |
| Parsing the swap markup | regex or `innerHTML` | `DOMParser` (UI-SPEC OI-2) | `innerHTML` and friends are forbidden by the static guard [VERIFIED: dlrcore/tests/test_script_static.py:16-37] |
| Time zone arithmetic | fixed -6/-5 offsets | `zoneinfo` via `dlrcore.formatting.CENTRAL` | A local day can be 25 hours (verified below) |
| Redirect | manual `HttpResponse` with Location | `django.shortcuts.redirect(..., permanent=True)` | Standard 301 |

**Key insight:** the genuinely custom code here is small and deterministic: slicing, gaps, markers, a "nice" axis, tick selection and coordinate formatting. Keep it in pure functions with unit tests, because the browser tests cannot check geometry cheaply.

## Runtime State Inventory

Not a rename or migration phase for data, but D-27 retires two routes. Answered explicitly:

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | None. Nothing stores the strings `/history/` or `/forecast/` as data. | None |
| Live service config | None found in the repo. Bookmarks and any external links to `/history/?category=<City>` and `/forecast/?category=<City>` exist outside the repo. | The 301 redirect (D-27) is the whole mitigation |
| OS-registered state | None | None |
| Secrets/env vars | None. `.env` at the repo root holds the Supabase values; not read, not affected. | None |
| Build artifacts | `frontend/homepage/__pycache__` and staticfiles copies, if any, regenerate. `frontend/db.sqlite3` is unrelated. | None |
| In-code references | `dlrcore/templates/dlrcore/base.html:15-16` builds nav links with `{% url 'history' %}` and `{% url 'forecast' %}`; `frontend/frontend/urls.py:24-25` defines both routes; `citydetail/tests/urls.py:27-28` stubs them; about 120 test references in 11 shared files (counts in Pitfall 1). | Keep the route names; change what they point at; resolve the test question first |

## Common Pitfalls

### Pitfall 1: D-27 breaks about 120 references in shared tests (largest hidden cost)
**What goes wrong:** `/history/?category=Austin` is the "one-card page" every foundation test uses. `dlrcore/tests/browser.py:36` defines `ONE_CARD_URL = "/history/"` with the comment "When dashboard-detail replaces History, this is the one line to change." Turning the route into a 301 breaks them, and repointing the one line is not enough: the old page has a city `<select>` form and "Choose a city" empty state, and tests assert `fetch.call_count == 1` and `server.requests_seen == 1`, whereas `/city/<slug>/` renders a different page and makes up to five reads.
**Measured (grep this session, matches of `one_card_path|ONE_CARD_URL|/history/|/forecast/|history.html|forecast.html`):** `homepage/tests.py` 71, `homepage/test_overview.py` 3, `homepage/test_polish_browser.py` 9, `homepage/test_overview_browser.py` 4, `dlrcore/tests/browser.py` 3, `test_axe_vendor.py` 1, `test_extreme_values.py` 4, `test_live_browser.py` 8, `test_page_time_bound.py` 11, `test_wording.py` 4, `valuematch.py` 2. Also nav tests: `homepage/tests.py:682-683` and `homepage/test_overview.py:629-634` assert the nav reads Overview, History, Forecast.
**Why it happens:** the one-card page was kept as a test vehicle for the shared card and script, not as a product page.
**How to avoid (recommended split, needs Aaron and the user to confirm before planning):**
1. `/forecast/` has a self-contained test set (homepage/tests.py roughly lines 640-950, the forecast cases in `test_wording.py`, `test_extreme_values.py:319`, `test_live_browser.py:1008`, `test_page_time_bound.py:120`, `valuematch.py`). Retire it fully: replace those tests with one redirect test.
2. `/history/`: change only the public route to a redirect; keep `homepage.views._city_page` and the one-card template as the foundation's test vehicle behind a non-public route, or behind a test URLconf, so the ~100 foundation references keep working. This deviates from D-27's "views, templates ... removed" for the history view and must be a recorded decision.
3. The alternative (re-point everything at `/city/austin/` and rewrite assertions) is mechanical but large, touches Aaron's files, and loses the "one request" assertions.
**Warning signs:** `python manage.py test homepage dlrcore --exclude-tag browser` fails in bulk right after the route change.

### Pitfall 2: `get_city_history(city_key, hours)` as written has two traps
**What goes wrong (a):** with `valid_time=gte.<start>` and `start = now - hours`, a city whose newest row is 2 hours old (the card is Data late at 90 minutes) returns rows from `now-168h`, while the chart window is anchored on the newest row (left edge newest minus 167 h, which is earlier than `now-168h`). The oldest hours are missing from the read and the server reports false gaps ("No rating for 2 hours in this window.").
**What goes wrong (b):** the cache key is fixed per city (D-24). If one caller passes `hours=24` and another `168`, whoever is first fills the cache for 120 s.
**How to avoid:** ask Aaron for a wall-clock-free request that cannot miss rows: `city=eq.<KEY>&order=valid_time.desc&limit=168` (with the 8 chart columns), re-sorted ascending in Python. Any 7-day span holds at most 168 rows, and they are always among the newest 168, so nothing in the window can be missed, and the request has no clock in it (stable test assertion, like `get_city_newest`'s). If D-24's `gte` shape is kept, use a start at least 24 h earlier than 7 days (192 h, at most 193 rows) and let the view slice by the newest row. For (b), the view always passes 168 and the function should treat any other value as 168 (or reject it) and document that the cache is per city. Also validate `hours` as an int before it touches a request parameter. [VERIFIED: requests encodes `+` in a `gte.` timestamp as `%2B`, ran this session; so the timestamp form is safe if kept.]

### Pitfall 3: Calling `decide_state` on history rows returns Data late
**What goes wrong:** `decide_state` needs `age_minutes` and `is_stale` (states.py:255-266). A history row has neither, so every hour would be Data late.
**How to avoid:** `decide_state(key, {**row, "age_minutes": 0, "is_stale": False}, 0).code`, then map `normal_in_use`, `below_normal`, `weather_based`; any other code (`data_late`, `data_unavailable`) means "cannot be placed" (see Assumption A6). [VERIFIED: ran, outputs below.]

### Pitfall 4: A local day is not always 24 hours; ticks must be placed by instant
**What goes wrong:** around 2026-11-01 (fall back) a local day has 25 hours. Placing 7-day ticks every 24 h drifts; the 24-hour axis can show CDT and CST labels in one window.
**How to avoid:** choose ticks by converting each hourly instant with `astimezone(CENTRAL)` and testing `local.hour`; position by instant. Caption abbreviation is "CST", "CDT" or "CST and CDT" by scanning the window's tzname set. [VERIFIED: ran this session; the 7-day midnight ticks on the 2026-11-01 window are 25 hours apart, and the 24-hour tick list switches from CDT to CST.]

### Pitfall 5: "Points equal rows" depends on how the window is cut
**What goes wrong:** a 24-hour window is 24 points ending at the newest row, not the rows of the last 24 wall-clock hours. A test that filters fixtures by `now - 24h` will disagree.
**How to avoid:** one helper, `window_rows(rows, hours)`, used by the model and by the tests' expected value. Rows with an unparseable `valid_time` are not points and not table rows (state this in the test).

### Pitfall 6: Settings-changed markers need both context and NULL rules
**What goes wrong:** `forecast_model_sha256` is NULL for `naive`/`ewm` methods, cold start and failed forecasts; `anomaly_model_sha256` is NULL when no model loaded (city_rating_v1.md:84-85). A literal comparison flags false changes; and a marker for the first point of a window needs the row before the window.
**How to avoid:** the rule in UI-SPEC Open Item 5 (compare the two hashes only against the last known non-NULL value; `config_fingerprint` is never NULL, city_rating_v1.md:83) computed over the full read, then sliced. [VERIFIED: ran on a five-row example, output `[False, False, False, True, True]`.] Confirm Open Item 5 with the user; it is a one-line change either way.

### Pitfall 7: Outlook rows and the clock
**What goes wrong:** `day_ahead_upcoming` is "valid_time > now()" at request time (migration line 78), but the shared cache can serve it for up to 120 s, so a row whose target just passed can still appear. Filtering by wall clock in the view would drop every fixture row (fixtures use fixed 2026-11 timestamps).
**How to avoid:** use the same clock-independent rule the old Forecast page used: the aged lead `lead_minutes * 60 - elapsed_s <= 0` means used up (homepage/views.py:152-155). Keep rows whose `lead_minutes` is missing (the old page dropped them; D-20 says none dropped). Do not remove `lead_minutes` from the select. See Assumption A7.

### Pitfall 8: Day-ahead Technical fields come from three different sources
**What goes wrong:** `_TECHNICAL_GROUPS` reads `(label, column, kind)` from the one newest `city_rating` row (views.py:73-123). `band_source` comes from the upcoming rows, `issued_at` from the status row's `newest_issued_at`, `missing_targets` from the status row. Adding tuples to the table will not work.
**How to avoid:** build the Day-ahead group in its own function and splice it between "Forecast" and "Provenance"; keep the `column` names `band_source`, `issued_at`, `missing_targets` for the `data-detail-column` hook. Update the Phase 1 tests that count 19 fields to 22. `newest_issued_at` is "the newest `issued_at` of the city, past or future" (rest-api.md:238), which is close to, but not exactly, the issue time of the displayed rows; the label says `issued_at` (Assumption A8). The UI-SPEC's choice to widen `DAY_AHEAD_SELECT` by `band_source` only is sound because the status row already carries the issue time.

### Pitfall 9: The "no rows" sentence is not in Phase 1's code
**What goes wrong:** UI-SPEC says the history no-rows state uses "the Phase 1 sentence" ("There are no details to show yet because no rating has been received for Austin."). A grep of `frontend/` finds that sentence nowhere; Phase 1 treats `row is None` as never-succeeded and shows "Details unavailable..." (views.py:403). So it is new work, and the history section must separate three cases: `never_had_data` (unavailable text), a successful read with zero rows (the new sentence, city name from the card entry), and a failed refresh after success (last rows plus "History as of ... Can't refresh right now...").

### Pitfall 10: Five serial reads and the 5-second page rule (UI-18)
**What goes wrong:** each read can wait up to `SUPABASE_DEADLINE_S` = 3.5 s (settings.py:61). The page already makes two serial reads (card, newest); Phase 2 makes five. With a cold cache and a hung database the first request can take up to 5 x 3.5 s. There is no UI-18 timing test for `/city/<slug>/` today (grep of `test_page_time_bound.py` shows only the one-card and overview URLs).
**How to avoid (recommendation, Assumption A5):** run the card, newest, history, upcoming and status reads concurrently (`concurrent.futures.ThreadPoolExecutor`), since each endpoint has its own lock and the cache is process-shared; and add a slow-database timing test for `/city/austin/` using `dlrcore.tests.slow_db.use_slow_database`. If the user prefers not to add threads, record the worst case as a known risk for Phase 3.

### Pitfall 11: Markup swap is an XSS-relevant path
**What goes wrong:** MDN: the `DOMParser` document is inert, but "event handlers and scripts in its DOM will be able to run if they are inserted into the visible DOM." [CITED: developer.mozilla.org/en-US/docs/Web/API/DOMParser/parseFromString] Server markup is trusted only because Django autoescapes every value.
**How to avoid:** build the fragments only from templates (no string concatenation of values); in the script, refuse a fragment that contains `script`, `iframe`, `object`, `embed` or any attribute whose name starts with `on`; in tests, assert the endpoint's fragments contain none of those and no `javascript:`; test with a fixture whose text fields carry `<script>` (as Phase 1's `rating_basis` test does).

### Pitfall 12: Payload size of the endpoint
**What goes wrong:** 168 points each with a hit rect, focus ring, dot, crosshair and a five-line tooltip, plus two tables, is large. Rough estimate: 1 KB per point gives about 185 KB for the 7-day SVG plus 26 KB for the 24-hour one plus about 70 KB of tables, about 280 KB per 2-minute poll per open tab [ASSUMED: estimate, not measured].
**How to avoid:** measure it in a test (a budget assertion) once the markup exists. If it matters: send the history fragments only when the page's change value differs (the script passes the value it holds as a query parameter that the server only compares, never uses as a key or a request parameter), or ask Aaron about `GZipMiddleware` (settings.py:105-113 has none). Do not optimise before measuring.

### Pitfall 13: The shared stub helpers hide new reads
**What goes wrong:** `test_wording.detail_get`, `test_endpoint.data_get` and `test_view._both_reads` patch only `get_city_newest` (plus the card fetch). When Aaron's real functions land, unstubbed history, upcoming and status reads run against the mocked `supabase.fetch`, which returns the card rows, so older tests would silently show a one-row history.
**How to avoid:** extend those three helpers once, in Wave 0, to patch all three new reads with explicit envelopes, and add `_fake_history`, `_fake_day_ahead`, `_fake_status` to `fixtures.py` beside `_fake_newest`. The Phase 1 `getattr` guard (views.py:414-426) should be reused so an absent function means "never succeeded", not a 500.

### Pitfall 14: SVG interaction details that fail silently
- A hit rectangle with `fill="none"` ignores pointer events; use a transparent fill (or `pointer-events: all`). [ASSUMED: SVG pointer-events rules; proven by a Playwright hover test.]
- `<g tabindex>` focus and `:focus` styling on SVG elements and native scroll-into-view inside a horizontally scrolling wrapper: [ASSUMED] for all engines; the browser test must hover and Tab to a point and assert the tooltip is visible.
- The UI-SPEC "hover wins over focus" `:has()` rule needs a modern engine; Playwright's Chromium is fine, state the supported-browser assumption in the plan.
- `.chart-scroll` wrapper must not trap the page's vertical scroll.

### Pitfall 15: Redirect details
`redirect("city", slug=..., permanent=True)` is a 301, which browsers cache indefinitely unless a header says otherwise; `@never_cache` adds no-store style headers, which keeps the redirect revisable (Assumption A10). The target comes from `_KEY_BY_NAME`/`slug_for_key` after the same exact-name check as `homepage.views.overview` (views.py:86-89). The nav then sends every "History" and "Forecast" click to Austin; UI-SPEC Open Item 6 (fragments `#history` and `#outlook`, and whether the nav items stay) is Aaron's call, and the route names must keep resolving either way.

## Code Examples

All three were run in this session; the first uses the real `dlrcore.states.decide_state`.

### Per-hour state from one history row (shared rule, no copy)
```python
# Source: dlrcore/states.py:241-312 (decide_state); run this session
from dlrcore.states import decide_state

_PLACED = {"normal_in_use", "below_normal", "weather_based"}

def hour_state(city_key, row):
    synthetic = {**row, "age_minutes": 0, "is_stale": False}   # history rows carry neither
    code = decide_state(city_key, synthetic, 0).code
    return code if code in _PLACED else None                   # None = cannot be placed
```
Run output with `static_rating_amps` 1825: ok 2100 -> `weather_based`; ok 1806 (-1%) -> `below_normal`; ok 1825 -> `weather_based`; ok 1818 (-0.4%) -> `weather_based`; status fallback -> `normal_in_use`; ok with no normal -> `data_unavailable`; unknown status -> `data_late`; ok with no rating -> `data_late`.

### Clean amps axis (UI-SPEC "Amps axis", with the flat-series guard)
```python
# Source: UI-SPEC "Amps axis"; run this session
import math
STEPS = (50, 100, 200, 250, 500, 1000)
PLOT_H = 216                      # UI-SPEC plot height

def nice_axis(values, min_span=150):
    lo, hi = min(values), max(values)
    pad = 0.05 * (hi - lo)
    lo, hi = lo - pad, hi + pad
    if hi - lo < min_span:         # flat series would otherwise give 2 gridlines
        mid = (hi + lo) / 2
        lo, hi = mid - min_span / 2, mid + min_span / 2
    best = None
    for step in STEPS:
        a, b = math.floor(lo / step) * step, math.ceil(hi / step) * step
        n = round((b - a) / step) + 1
        if 4 <= n <= 6 and PLOT_H / (n - 1) >= 36:
            return a, b, step, n
        if best is None or abs(n - 5) < abs(best[3] - 5):
            best = (a, b, step, n)
    return best
```
Run output: ratings 1825 to 2400 -> (1600, 2600, step 200, 6 lines); flat 1825 -> (1750, 1900, 50, 4); 900 to 3100 -> (0, 4000, 1000, 5); 2100 to 2110 -> (2000, 2200, 50, 5). The `min_span` guard (150 A) is my addition, not in the UI-SPEC (Assumption A13).

### Settings-changed markers (previous row; NULL hashes ignored)
```python
# Source: UI-SPEC "Marks" and Open Item 5; city_rating_v1.md:83-85; run this session
def markers(rows):
    out, cfg, fc, an = [], None, None, None
    for r in rows:                                   # rows ascending, full read
        changed = cfg is not None and r["config_fingerprint"] != cfg
        for col, last in (("forecast_model_sha256", fc), ("anomaly_model_sha256", an)):
            v = r[col]
            if v is not None and last is not None and v != last:
                changed = True
        cfg = r["config_fingerprint"]
        fc = r["forecast_model_sha256"] if r["forecast_model_sha256"] is not None else fc
        an = r["anomaly_model_sha256"] if r["anomaly_model_sha256"] is not None else an
        out.append(changed)
    return out
```
(The run used an equivalent loop; run output `[False, False, False, True, True]` for rows with one transient NULL hash, a model change, then a config change.)

### Central tick selection and weekday names (locale-proof)
```python
# Source: dlrcore/formatting.py:17 (CENTRAL); run this session
from datetime import timedelta
from dlrcore.formatting import CENTRAL
WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")   # no strftime("%a")

def ticks_24h(newest_utc):                 # indices into the 24 hourly slots
    start = newest_utc - timedelta(hours=23)
    ticks = []
    for k in range(24):
        local = (start + timedelta(hours=k)).astimezone(CENTRAL)
        if local.hour % 3 == 0:            # whole-hour instants only, so minute is 0
            ticks.append((k, local.hour, local.tzname()))
    return ticks
```

### Additive endpoint shape (schema stays 1)
```python
# Source: citydetail/views.py:515-540 (_detail_json) extended; sketch, not run
body["history"] = {
    "change": "<newest valid_time>|<finished time line>",   # opaque, only compared
    "time_line": "Up to 2:00 PM CST",
    "fragments": {"chart": "<markup>", "table": "<markup>"},  # None when unavailable
}
body["outlook"] = {
    "change": "<issue time>|<is_late>|<row count>|<first row valid_time>",
    "time_line": "Issued 6:00 AM CST",
    "notice": "Outlook delayed. Some expected values have not arrived yet.",
    "fragments": {"body": "<markup>"},
}
```
The Phase 1 contract test `KEYS` (test_endpoint.py:32-45, exact set equality) and the "only numbers are schema and refresh_after_s" test (test_endpoint.py:120-133) must be updated, not loosened.

### Redirect view
```python
# Source: homepage/views.py:86-89 pattern; sketch, not run
from django.shortcuts import redirect
from django.views.decorators.cache import never_cache
from homepage.views import _KEY_BY_NAME           # exact four display names only
from dlrcore.states import slug_for_key

def _old_page(fragment):
    @never_cache
    def view(request):
        key = _KEY_BY_NAME.get(request.GET.get("category")) or "AUSTIN"
        return redirect(f"{reverse('city', args=[slug_for_key(key)])}{fragment}", permanent=True)
    return view
```
(`reverse` import omitted in the sketch; `request.GET.get` may return a non-string, so keep the `isinstance` check the overview uses.)

### Request shapes for the Aaron hand-off
```
# D-24 as written
GET city_rating?select=<8 columns>&city=eq.AUSTIN&valid_time=gte.<start>&order=valid_time.asc
# Recommended (wall-clock-free, cannot miss window rows, <=168 rows)
GET city_rating?select=<8 columns>&city=eq.AUSTIN&order=valid_time.desc&limit=168     # re-sort ascending in Python
GET day_ahead_status?select=city,checked_at,next_target_time,upcoming_count,newest_issued_at,missing_targets,is_late&order=city
```
8 columns, verbatim from the requirement table [VERIFIED: DASHBOARD-REQUIREMENTS.md:134]: `valid_time`, `rating_amps`, `static_rating_amps`, `status`, `config_fingerprint`, `forecast_model_sha256`, `anomaly_model_sha256`, `origin`. All exist in the table (city_rating_v1.md:44-86), and the anon role has table-wide SELECT with a `using (true)` policy (20261026195124_expose_latest_rating.sql:130,139), so no column is withheld. `origin` is `live` or `backfill` (city_rating_v1.md:86); `status` is `ok` or `fallback` (city_rating_v1.md:53).

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Foundation "one-card" page at `/history/` | `/city/<slug>/` detail page (Phase 1 route swap) | 2026-12 (23141e9) | Old page survives only as a test vehicle (Pitfall 1) |
| DATA-04 "every 10 minutes" | Shared 2-minute detail poll over a 120 s cache | D-26 | Requirement text must be edited in both workstreams |
| Hex values and 16/20/28/44 type in `01-UI-SPEC.md` | Tokens by name, macOS revision values in `style.css` | software-dashboard Phase 4 | Use token names only; the UI-SPEC's contrast figures were recomputed and match (below) |

**Deprecated/outdated:** `homepage.views._outlook_rows` and `FORECAST_ROW_LIMIT` (the four-row forecast page); `forecast.html`; `history.html`'s "not available on this page yet" note. The Phase 1 `_read_newest` guard docstring is stale (01-03-HANDOFF.md:22-23) and can be tidied while editing it.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Nodes imported from a `DOMParser` document keep SVG rendering and CSS `:hover`/`:focus` behaviour once inserted | Pattern 3, Pitfall 11 | Chart swap renders blank or loses tooltips; a Playwright refresh test is the check |
| A2 | `<g tabindex>` in inline SVG is focusable, `.focus()` works on it, and focus scrolls it into view inside the horizontal wrapper, in the engines operators use | Pitfall 14 | Keyboard reading of the chart fails; the table disclosure remains the full alternative |
| A3 | A transparent-filled `<rect>` receives pointer events while `fill="none"` does not | Pitfall 14 | Hover never shows the tooltip |
| A4 | Django would print a localised comma decimal for a float in a template under another locale | Pattern 1 | None if coordinates are strings anyway |
| A5 | Running the five reads concurrently with `ThreadPoolExecutor` is safe (per-endpoint locks, process-shared cache) and is acceptable to the owner | Pitfall 10 | Thread-safety surprise in tests that patch module state; fall back to serial and record the UI-18 risk |
| A6 | An hour whose state cannot be placed (`decide_state` returns Data late or unavailable: unknown status, no normal rating) is drawn in `--neutral-edge` without shading, with state text a dash and "No data" | Pitfall 3 | Mismatch with what the owner expects; UI-SPEC is silent |
| A7 | Outlook rows with a missing `lead_minutes` are kept; only rows whose aged lead has run out are dropped | Pitfall 7 | A row the old page would hide is shown; D-20 says none dropped, so this follows D-20 |
| A8 | Labelling the status row's `newest_issued_at` as "Issued at (`issued_at`)" is acceptable | Pitfall 8 | Slight semantic difference (newest issue, past or future) |
| A9 | `get_city_history` ignoring or clamping any `hours` other than 168 is acceptable to Aaron | Pitfall 2 | Cache served for the wrong window |
| A10 | `@never_cache` keeps a 301 revisable in browsers | Pitfall 15 | A later change of redirect target is cached by old bookmarks |
| A11 | The 7-day hit areas (about 4.6 px wide, UI-SPEC) are usable with a mouse | Chart contract | Phase 3 usability finding; spec-locked, so only flag |
| A12 | Rendering the "Show as table" `<details>` always and marking it `hidden` when there are no rows is acceptable instead of "not rendered" | Fragments | A test written to the UI-SPEC wording ("not rendered") must be adapted |
| A13 | A 150 A minimum axis span for flat series | Code Examples | Cosmetic only |
| A14 | The endpoint payload is about 280 KB per poll | Pitfall 12 | Measure before optimising |
| A15 | D-24's "the first plan waits on them" means the real-wiring step waits, since everything else is stubbed (Phase 1 plan 01-03 Task 1 pattern) | Open Questions | If it means nothing starts, Phase 2 stalls on Aaron |

## Open Questions

1. **D-27 and the foundation's one-card page (decision needed before planning).**
   - What we know: about 120 references in 11 shared files depend on `/history/` as the one-card vehicle (Pitfall 1); `/forecast/`'s tests are self-contained.
   - What's unclear: whether Aaron prefers a retained non-public one-card route or a rewrite of his tests, and whether the user accepts keeping the history view code despite D-27's "removed".
   - Recommendation: retire `/forecast/` fully, redirect `/history/`, and keep the one-card page as a test-only route/URLconf. Put it behind a `checkpoint:decision` with Aaron as the first task of the retirement plan.

2. **D-24 request shape and `hours` semantics (hand-off to Aaron).**
   - Recommendation: `order=valid_time.desc&limit=168`, re-sorted in Python; `hours` always 168 (other values treated as 168); locks keyed `history:<KEY>` and `daystatus`, registered in `_locks`; the new function names, dataclass shapes and the `DAY_AHEAD_SELECT` + `band_source` change documented in `FOUNDATION-INTERFACE.md` (lines 281-286) in the same change, because `test_interface_doc.py` ties the doc to the code.
   - Widening `DAY_AHEAD_SELECT` also requires updating `dlrcore/tests/test_datalayer.py:28-31` and `:382-386`, `dlrcore/tests/fixtures.py:22-31` (`day_ahead_row`) and the doc sentence at FOUNDATION-INTERFACE.md:284. Aaron's work, not this workstream's.
   - Stub shapes to build against (mirroring `CityNewest` and `DayAhead`, datalayer.py:72-89): `CityHistory(rows: tuple, elapsed_s, db_ok, last_success_utc, never_had_data, timed_out)` and `DayAheadStatus(rows_by_city: dict, elapsed_s, db_ok, last_success_utc, never_had_data, timed_out)`.

3. **UI-SPEC Open Items 1 and 2 still need owner confirmation.** OI-1 relaxes the `\.focus\(` ban (a new `chart.js` with its own guard: exactly one `.focus(` call, inside one `moveTo` function, called only from the keydown handler; every other token in the shared `FORBIDDEN` table, including `scrollIntoView` and `innerHTML`, stays banned). OI-2 clarifies D-04 so the script may swap server-finished markup. Recommendation: a single `checkpoint:decision` task up front; the rest of the plan does not depend on the answer except the script plan.

4. **Concurrency of reads (Pitfall 10).** Decide with the user: parallel reads plus a timing test, or accept and record the worst case.

5. **Day-ahead Technical group when only the day-ahead read fails (UI-SPEC E6 "unresolved").** Recommend following Phase 1: keep the last good values, dash with "No data" when never succeeded, no extra note beyond the outlook section's own line.

6. **Edits to requirement text (D-26).** Aaron edits DATA-04 in `DASHBOARD-REQUIREMENTS.md` (line 392) and `software-dashboard/REQUIREMENTS.md`; Allie edits `dashboard-detail/REQUIREMENTS.md` (row DATA-04) and `ROADMAP.md`. Plan it as a small docs task with the hand-off note, not as code.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | everything | yes | 3.11.9 | none needed |
| Django | views, tests | yes | 5.2.18 | none needed |
| Playwright + Chromium | browser tests, screenshots | yes | Playwright 1.65.2, `chromium-1255` and headless shell in `%LOCALAPPDATA%\ms-playwright`; 20 browser tests passed | Edge at `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe` (used in Phase 1) |
| Live Supabase read-only key | manual check of real values | not read (the repo `.env` exists; HANDOFF forbids Claude reading it) | n/a | Fixtures and stubs; manual live comparison left to Allie, as in Phase 1 |
| graphify graph | optional context | no (`exists: false`) | n/a | none needed |

**Missing dependencies with no fallback:** none for building and testing.
**Missing dependencies with fallback:** live-data comparison (manual, as Phase 1).

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | Django test runner (unittest-based), `SimpleTestCase`; Playwright for `@tag("browser")` classes |
| Config file | none; run from `frontend/` (`pytest.ini` at the repo root belongs to the backend) |
| Quick run command | `python manage.py test citydetail --exclude-tag browser` (113 tests OK in 0.57 s at baseline, this session) |
| Full suite command | `python manage.py test` (Phase 1 recorded 957 tests excluding browser with 2 known Windows-only failures: `test_no_served_static_file_carries_the_key_or_the_host` and `test_closed_port_is_a_connection_error`, see deferred-items.md; not re-run here) |
| Browser command | `python manage.py test citydetail.tests.test_detail_browser` (20 tests OK in 16 s at baseline) |

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| DET-03 | Window slicing: 24 points / 168 points ending at the newest row; rows with no rating are table rows but not points | unit | `python manage.py test citydetail.tests.test_history --exclude-tag browser` | Wave 0 |
| DET-03 | "Points equal rows": `[data-history-row]` times equal fixture rows for each window; `[data-point]` count equals rows with a rating | integration | `python manage.py test citydetail.tests.test_view --exclude-tag browser` | extend |
| DET-03 | `?window=7d` renders the 7-day block selected; junk value renders 24h; value never echoed | integration | same | extend |
| UI-09 | Fixture with a two-hour gap, a fallback hour, a below-normal hour and a fingerprint change shows each mark (the requirement's own "Done when"); hash NULL rule; first-point marker uses the prior row | unit + integration | `... test_history` | Wave 0 |
| UI-09 | Axis, ticks (including the 2026-11-01 25-hour day), caption "CST and CDT", El Paso sentence | unit | `... test_history` | Wave 0 |
| UI-09 | Hover shows time, amps, percent, state; keyboard roving; tooltip hover-over-focus | browser | `python manage.py test citydetail.tests.test_history_browser` | Wave 0 |
| DET-04 | Rows, band range, percent against the newest row's normal rating, label under the heading in every state with rows, "Outlook delayed" on `is_late`, empty and unavailable sentences, missing-cell dash | unit + integration | `... test_outlook`, `test_view` | Wave 0 |
| UI-10 | No outlook amps or label text appear inside `[data-detail-section="history"]`; the two sections differ in tag classes and form | integration | `... test_view` | extend |
| DATA-04 | Endpoint carries `history` and `outlook` with change values; unchanged data keeps change values equal; schema stays 1 | integration | `... test_endpoint` | extend |
| DATA-04 | Poll swaps only on a changed value, defers while focus or hover is in the chart, keeps the table `<details>` open state and the chosen window, makes no extra request | browser | `... test_history_browser` | Wave 0 |
| D-27 | `/history/` and `/forecast/` return 301 to `/city/<slug>/`; `?category=` exact-name rule; junk goes to Austin; route names still reverse | integration | `python manage.py test citydetail.tests.test_redirects` | Wave 0 |
| guards | Wording guard over every new state (SVG text, `title`, `aria-label` included); no-secret; no-cross-city (auto-scans new modules); `chart.js` static guard; detail.js size and forbidden tokens | unit | `test_wording`, `test_no_secret_in_output`, `test_no_cross_city`, `test_chart_script_static`, `test_script_static` | extend / Wave 0 |
| UI-05 | Chart contrast pairs (three role colours and the muted dashed line on white, neutral line on the shading, border on white) | unit | `python manage.py test citydetail.tests.test_chart_contrast` | Wave 0 |
| UI-18 | `/city/austin/` answers within 5 s with a slow database | integration | a new test using `dlrcore.tests.slow_db` | Wave 0 (if Pitfall 10 is accepted) |

### Sampling Rate
- **Per task commit:** `python manage.py test citydetail --exclude-tag browser`
- **Per wave merge:** `python manage.py test citydetail` (includes browser) plus `python manage.py test homepage dlrcore --exclude-tag browser` after any redirect or shared-test change
- **Phase gate:** `python manage.py test` green except the two documented Windows failures, before `/gsd-verify-work`; screenshots at 1366, 1024 and 390 px plus a Data late fixture (UI-SPEC Open Item 9)

### Wave 0 Gaps
- [ ] `citydetail/tests/fixtures.py`: `city_history_rows(...)` (24 and 168 rows, gap, fallback, below-normal, fingerprint and hash change, backfill rows), `upcoming_rows`, `status_row`, `_fake_history`, `_fake_day_ahead`, `_fake_status`
- [ ] Extend the three shared stub helpers (`test_view._both_reads`, `test_wording.detail_get`, `test_endpoint.data_get`) to patch all new reads (Pitfall 13)
- [ ] New modules: `test_history.py`, `test_outlook.py`, `test_redirects.py`, `test_chart_script_static.py`, `test_chart_contrast.py`, `test_history_browser.py`
- [ ] Update the Phase 1 tests that pin 19 Technical fields and the exact endpoint key set
- [ ] Decision on the one-card vehicle before any shared test is touched (Open Question 1)
- Framework install: none

## Security Domain

`security_enforcement` is not set to false in `.planning/config.json`, so this section applies.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | The page is public read-only; the dashboard uses only the publishable key |
| V3 Session Management | no | No session use added |
| V4 Access Control | no | Read-only views through the `anon` role with a `using (true)` read policy and no write policy |
| V5 Input Validation | yes | `?window=` whitelist; `?category=` exact-name dictionary; `city_key` only from the four fixed keys; `hours` validated as an int before any request parameter |
| V6 Cryptography | no | None added; the key is never rendered (existing no-secret test re-run over the new sections) |
| V8/V14 Output encoding and config | yes | Django autoescape for every value in the SVG and tables; no `|safe`; fragment guard in the script and in tests |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Reflected input in the page or redirect | Spoofing / Tampering | Never print or build a URL from request text; redirect target from `slug_for_key` only (homepage/views.py:86-89 pattern) |
| PostgREST parameter injection through `city_key` or `hours` | Tampering | `f"eq.{city_key}"` only after the fixed-key check (datalayer.py:232-234); int-check `hours` |
| Stored XSS via a database text field reaching the swap path | Tampering / Elevation | Templates autoescape; script rejects script, iframe, object, embed and `on*` attributes; test with `<script>` in fixture text |
| Key or host leak in new markup or JSON | Information disclosure | Existing `leaks_in` scan extended to the new sections and fragments |
| Request amplification from the 168-row read | Denial of service | Shared 120 s cache and 60 s back-off; no request input reaches a cache key |
| Clickjacking | Tampering | `XFrameOptionsMiddleware` already in MIDDLEWARE (settings.py:105-113) |
| Cross-city mixing | Information disclosure | Single-city reads; `test_no_cross_city` scans the new modules; no `min`/`max`/`sum` across cities (axis uses one city's rows only) |

## Sources

### Primary (HIGH confidence)
- Repository files read in full or in the cited ranges this session: `02-CONTEXT.md`, `02-UI-SPEC.md`, `REQUIREMENTS.md`, `STATE.md`, `HANDOFF.md` (ground rules), `01-03-HANDOFF.md`, `deferred-items.md`, `01-VALIDATION.md`; `frontend/dlrcore/datalayer.py`, `formatting.py`, `states.py`, `supabase.py`; `frontend/citydetail/views.py`, `urls.py`, templates, `detail.js`, `detail.css`, tests (`fixtures`, `test_view`, `test_wording`, `test_endpoint`, `test_script_static`, `test_missing_reader`, `test_no_cross_city`, `urls`); `frontend/homepage/views.py`, `templates/history.html`, `forecast.html`, `style.css` token block; `frontend/frontend/urls.py`, `settings.py` (reads and settings lines); `dlrcore/tests/test_wording.py`, `test_contrast.py`, `test_city_newest.py`, `test_datalayer.py` (lines 1-60), `browser.py`
- `docs/integration/rest-api.md` (endpoints, `city_rating` paging, `day_ahead_upcoming` and `day_ahead_status` columns, late rule), `docs/data-science/schema/city_rating_v1.md` (columns, identity columns, backfill), `supabase/migrations/20261108120100_expose_day_ahead_forecast.sql` (views and grants), `20261026195124_expose_latest_rating.sql` (grants and read policy via grep lines)
- `DASHBOARD-REQUIREMENTS.md` lines 134, 266-268, 335-353, 364-398 (DET-03/04, UI-06 to UI-10, UI-13, UI-15, UI-18, DATA-04, DATA-07)
- Commands run: `python manage.py test citydetail --exclude-tag browser` (113 OK), `python manage.py test citydetail.tests.test_detail_browser` (20 OK), contrast ratios via `dlrcore.tests.test_contrast` helpers (UI-SPEC figures reproduced: 5.78, 5.36, 5.99, 4.99, 3.62, 3.02, 3.24, 5.57, 8.29; the Archive strip label measures 13.76 against the UI-SPEC's 14.0, immaterial), `requests` URL encoding of a `gte.` timestamp, the three algorithm prototypes above

### Secondary (MEDIUM confidence)
- MDN `DOMParser.parseFromString` (script elements non-executable in the parsed document, executable once inserted into the visible DOM): developer.mozilla.org/en-US/docs/Web/API/DOMParser/parseFromString

### Tertiary (LOW confidence)
- None used as authority. Context7 and the research-plan seam were not needed: no third-party library is involved, and the browser-behaviour claims are listed as assumptions with Playwright tests as the check.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH, nothing new; pins and versions read and printed this session.
- Architecture: HIGH for server model, endpoint and redirect (code read); MEDIUM for SVG interaction and the DOMParser swap (browser tests decide).
- Pitfalls: HIGH for 1 to 3, 7 to 9, 13 (read from code and run); MEDIUM for 10, 12, 14 (estimates and engine behaviour).

**Research date:** 2026-12-03
**Valid until:** 2026-12-17 (the shared foundation and Aaron's pending reads are moving; recheck `git grep get_city_history` and the one-card decision before planning)
