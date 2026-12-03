# Phase 1: Detail view and current conditions - Research

**Researched:** 2026-11-30
**Domain:** Django server-rendered page that reuses the `dlrcore` foundation (data layer, state rules, formatting, shell, card, browser script) to show one city's weather drivers, next-hour forecast, rating basis and technical fields, kept fresh by a small plain-JS poller.
**Confidence:** HIGH (the foundation is already built and was read verbatim this session; the open items are design choices, not unknowns)

## Summary

This is not a greenfield phase. The shared foundation (`frontend/dlrcore/`) already exists and is complete: a cached data layer, pure state rules, hand-built formatting, a page shell, a city card, a banner, and a 25,311-byte plain-JavaScript live script (post-merge; it was ~17 kB before software-dashboard Phase 2). The Phase 1 job is to add **one new Django app** (`frontend/citydetail/`) with its own views, templates, one stylesheet, one small JSON endpoint, one small script, and its own tests — reusing `dlrcore` wholesale and editing none of it (`[VERIFIED: FOUNDATION-INTERFACE.md:3,465-472]`).

The page has two halves. The **top** is the shared card, banner and freshness, rendered exactly as the worked `_city_page` view does today (`[VERIFIED: frontend/homepage/views.py:35-76]`; post-merge line numbers): read `get_latest_ratings()`, `build_payload(result)`, pass `live`, `loading`, `panel_cities`, the city entry, `payload`/`banner`/`unavailable_payload`, extend `dlrcore/base.html`, include `_city_panel.html`, and let `live.js` keep it fresh. The **bottom** is new: four sections (weather drivers, next-hour forecast, about-this-rating, technical details) fed by a **separate** read, `get_city_newest(city_key)`, that Aaron (software-dashboard) adds to `dlrcore.datalayer`, plus a separate detail JSON endpoint and a separate detail script that polls it and rewrites the sections in place.

The single largest grounding result: the anon publishable key has **`SELECT on public.city_rating` directly** plus a permissive read policy — not only the `latest_rating` view (`[VERIFIED: supabase/migrations/20261026195124_expose_latest_rating.sql:128-139]`). This is why `get_city_newest` must read `city_rating` and **not** `latest_rating`: the detail page needs 8 raw columns the view does not expose (`station_id`, `temp_source`, `wind_source`, `solar_source`, `wind_speed_ms`, `wind_direction_deg`, `air_temp_c`, `wind_perp_ms`) — the view's select list lacks all of them (`[VERIFIED: supabase/migrations/20261026195124_expose_latest_rating.sql:48-85]`).

**Primary recommendation:** Build `frontend/citydetail/` as a thin consumer that follows the `_city_page` pattern for the top and mirrors the `live.js` contract (poll, no-store, one-in-flight, stop-when-hidden, text-and-attributes-only, monotonic timer, no wall clock) for the bottom. The first plan **cannot** render real detail data until Aaron ships `get_city_newest`; plan against the D-02 signature and stub `dlrcore.datalayer.get_city_newest` in tests until it lands.

## Post-merge re-check (2026-11-30, after merging origin/feature/dashboard)

This file was first written against the pre-merge tree. The merge brought in software-dashboard Phases 2-3 (overview at `/`, shared slug map, split headline, summary recount, axe/contrast/value-match tooling). Re-verified against the merged tree; the findings below **override** any conflicting statement lower in this file.

**Unchanged (still true):** `get_city_newest` is **still absent** from `dlrcore/datalayer.py` (that file is untouched by the merge; `get_latest_ratings` at line 188, `get_day_ahead_upcoming` at line 197), so A1/Open Question 1 stand. The `_city_page` pattern, `payload.py` entry shape (adds keys only), `states.py` rules, `datalayer.py`, `supabase.py`, `city_rating` schema facts, and every D-0x decision are unchanged. `dlrcore/tests/fixtures.py` `row()` is still `latest_rating`-shaped; the merge only adds `rows_all_states()` after it.

**Changed — the planner must act on these:**

1. **The route `/city/<slug>/` already exists, and the overview cards already link to it.** `frontend/frontend/urls.py:23` is `path("city/<str:slug>/", views.city_redirect, name="city")`, a temporary 302 to `/history/?category=<Name>` (unknown slug: 302 to `/`). `homepage/views.py` uses `reverse("city", ...)` in two places (the card `href` at line 108 and the `?category=` redirect at line 90). Its docstring says "dashboard-detail takes this route over later", and `dlrcore/states.py:44-61` supplies the shared map: `CITY_SLUGS`, `slug_for_key`, `key_for_slug`. So:
   - **D-11/D-12 are partly obsolete.** There is no "Details link to add to `home.html`": `home.html` is no longer the landing page (only History/Forecast extend it), and the overview cards **are** the entry. The shared-file edit is a **replacement** of the existing `urls.py` line (point `city/<slug>/` at the detail view, add `city/<slug>/data/`), not an addition; plus `INSTALLED_APPS` (one line, `settings.py:94-103`).
   - **URL name.** D-11 locks `city_detail`, but `homepage/views.py:90,108` call `reverse("city")`. Either (a) register the detail view under the existing name `city` (no homepage edit, recommended), or (b) use `city_detail` and edit two `homepage/views.py` lines. Needs a decision before planning locks the URL task (see Open Question 6).
   - **Use `dlrcore.states.key_for_slug`**, not a new `KEY_BY_SLUG` dict (the Code Example below is superseded).
   - **`city_redirect` becomes dead code** and four existing foundation tests assert the old behavior (see Pitfall 7).
2. **`base.html` still has no head or script block.** FOUNDATION-INTERFACE.md ("Changing the foundation") says a head block for a second stylesheet is "the one template change the detail workstream is known to need" and is made in software-dashboard. Until then `detail.html` can only add its stylesheet/script from inside `{% block content %}` (a `<link rel="stylesheet">` is valid in body; `<script defer>` works), or Aaron adds the block. See Pitfall 8.
3. **`live.js` owns the attribute `data-city`.** `validPayload` (line 606) and `renderSummary` (line 379) query every `[data-city]` element in `main`, and `validPayload` rejects the whole payload if any such element's key is not a city in the payload. The detail sections must **not** use `data-city` (use another hook, e.g. `data-detail-city` or none). See Pitfall 9.
4. **`live.js` size/contract changed.** 25,311 bytes (cap `MAX_BYTES = 26 * 1000` in `test_script_static.py`), `window.DLRLive` frozen at line 822; fetch/poll lifecycle at lines 699-820; `showVariant` (194-240) falls back to the old `headline` slot when the page has no `headline-figure` slot, so the existing `_city_panel.html` still works unchanged on the detail page. `test_script_static.py` FORBIDDEN list gained `alert(`, `confirm(`, `prompt(`, `new Audio` (no pop-up/sound on a state change); the detail script's own static test should carry the same list.
5. **The panel no longer matches the overview card.** The overview card (`overview.html`) is its own markup with `headline-figure`/`headline-words`, `provisional`, `until`, and an estimate label; `_city_panel.html` (which the detail page includes) has only the plain `headline`, no Provisional badge, no "Current until", no estimate label. The detail page's top therefore matches the card's state, headline and freshness (success criterion 1) but **not** these three extras. Flag to the owner: should the detail top show "Provisional" / "Current until" / the estimate label? (Open Question 7). The panel now includes `_state_badge.html` (shared by both).
6. **Wording guard gained an `allow=` parameter** (`violations(text, allow=())`, `test_wording.py`): exact, case-sensitive phrase replacement, used for the capitalised STA-05 "Provisional" badge only. It does **not** cover `rating_basis` text (lower-case "provisional", "static", "UTC"), so Pitfall 2's scope-by-selector rule still applies. `every_page_response` now yields the overview instead of Home; the guard still only covers `dlrcore`/`homepage` pages, so the detail workstream's own copy of the check is still needed.
7. **Foundation tests that mention `/city/...`** and will change when the route is taken over (all are Aaron's files; detail does not edit them): `homepage/test_overview.py` (lines ~139-170), `dlrcore/tests/test_no_secret_in_output.py` (line 69), `dlrcore/tests/test_page_time_bound.py` (line 193), `homepage/test_overview_browser.py` (`CardNavigationTests`, written to accept either `/history/` or `/city/` landing).
8. **`ONE_CARD_URL` in `dlrcore/tests/browser.py` is `/history/`.** History is Phase 2 territory (replace/redirect), so Phase 1 does not change it; the detail app's own browser tests load their own URL by subclassing `PlaywrightTestCase`/`LiveTestCase`.
9. **`test_hygiene.py` `SCANNED = ("dlrcore", "homepage", "frontend")`** (no `print`, no secret literal, `requests` only in `dlrcore.supabase`) does not cover `citydetail`; `test_no_cross_city.py` `SCANNED` (line 15) is still `("dlrcore", "homepage")`. Both are foundation files; run the same checks in the detail app's own tests (already planned for the cross-city scan; add hygiene).
10. **Citation drift (do not trust old line numbers):** `_city_page` is `homepage/views.py:35-76`; `formatting.py`: `amps_display` 58, `whole_percent` 66, `headline_for_percent` 85, `parse_timestamp` 110, `central_time_display` 136, `central_datetime_display` 147 (hand-built clock helpers 125-157; a new `split_headline` at 94 is the only addition, no °F/mph/UTC helper); `payload.py`: entry `reasons` 110, `banner_for` 224; `states.py`: `CITIES` 31, `decide_state` 241; `test_wording.py` word list ~35-58; `test_no_secret_in_output.py` static-file scan ~103-119; `live.js` panel/age/banner/poll code is at the line numbers named above. FOUNDATION-INTERFACE.md grew by 91 lines, so every `FOUNDATION-INTERFACE.md:NNN` cite in this file is stale: find the passage by its section heading ("Changing the foundation", "Test helpers", "The page script").
11. **No new constraint from software-dashboard Phases 2-3 on the detail page itself.** Phase 3's dependency on the detail workstream is waived (03-CONTEXT D-01); TEST-RESULTS.md lists the detail view's share as pending; the README Pages table row for `/city/<slug>/` says "temporary redirect to History ... until the detail view ships" and will need a one-line update when the route is taken over (tell Aaron). The UI-SPEC's stylesheet rule stands (FOUNDATION-INTERFACE.md "Stylesheet ownership": link `style.css`, own file for detail-only rules, no new tokens).

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Carried forward (do not re-open):**
- The detail view is its own Django app in `frontend/` (e.g. `frontend/citydetail/`), server-rendered, with its own views, templates, URL include, stylesheet and tests. It reuses `dlrcore` (data layer, state rules, `live.js`, `dlrcore/base.html`, `_city_panel.html`) and does not edit it.
- Central Time labelled CST/CDT; whole amps labelled "per wire"; temperature in °F and wind in mph (Technical details may add °C and m/s); no "dynamic" or "static" wording outside Technical details; a missing value is a dash with hidden words "No data", never a zero.
- State, headline and freshness at the top come from the shared card (`_city_panel.html` with the `/api/ratings/` payload entry). State/banner/reason wording comes from the server; the page script holds none of its own.
- Database reads go through the shared cache and 60-second back-off (DATA-05); the browser never calls the database; the key is the publishable key only (DATA-01).
- Unknown city means the page without a card, never a 404.
- DET-01 in the Normal rating in use state shows the plain reason (STA-03) first and the weather second; empty readings show "No weather reading" and no zeros.

**Data source (D-01, D-02, D-03):**
- **D-01:** Aaron adds the `city_rating` reads to `dlrcore`; this workstream does not edit `dlrcore` and does not build a second cache. Phase 1 plans build against the documented signature and stub it in tests (`mock.patch("dlrcore.datalayer.get_city_newest")`) until it lands; the first plan waits on it.
- **D-02:** Phase 1 needs `get_city_newest(city_key)`. It asks for one row (`city=eq.<CITY>&order=valid_time.desc&limit=1`), uses a fixed per-city cache key and lock chosen from the four known city keys (no request input reaches a key or a parameter), and returns the same envelope as `LatestRatings` (`elapsed_s`, `db_ok`, `last_success_utc`, `never_had_data`, `timed_out`) with one `row` (or none) in place of `rows_by_city`. It never raises and never returns None.
- **D-03:** If only this read fails, the page keeps the last good values and shows an "as of <time>" line in each section; the ordinary database banner (from `banner_for`) explains why. If the read has never succeeded in this process, the sections show "Details unavailable right now. This page updates automatically when they're back."

**Keeping the page fresh (D-04, D-05, D-06):**
- **D-04:** The page has its own small JSON endpoint and its own script (plain JavaScript, no library, no build step), both in the detail app, e.g. `/city/<slug>/data/`. The endpoint carries finished display strings and whole seconds only; the script writes text and attributes, composes no wording and does no rating arithmetic (DATA-07).
- **D-05:** The detail script polls every `refresh_after_s` (2 minutes, never below 60), one request at a time, stopped while the tab is hidden, fetching at once when visible again. The answer carries the newest row's `valid_time` as an opaque value; the script rewrites the sections only when it changes. This replaces DATA-03's "every 10 minutes and on a newer hour".
- **D-06:** When a new hour arrives while the page is open, the sections update silently in place: numbers and the "as of" time change, Technical details keeps its open/closed state, no announcement beyond the card's own, no reload, nothing blinks.

**Technical details (D-07):**
- **D-07:** Phase 1 lists the **19** `city_rating` fields. `band_source`/`issued_at`/`missing_targets` come from day-ahead tables, so the "Day-ahead" group moves to Phase 2. Success criterion 4 and DET-06 change from "22 fields" to "19 fields" for Phase 1.

**When the rating is late (D-08, D-09, D-10):**
- **D-08:** While the card says Data late (or the details row is older than the card's window), every section stays visible, each labelled "as of <time>" with a plain late note. Data unavailable and a city with no row show the plain notice.
- **D-09:** Each section carries "Details for <time>" from the details row's own `valid_time`. At the hour boundary the card and details can show different hours for ~2 minutes; the label discloses it.
- **D-10:** The forecast line names its hour only when the card is Data late. The hour is `valid_time` + `forecast_horizon_min`, Central Time. `cold_start`/`failed`/empty lines carry no number. Residual risk accepted: a current-but-old row (60–90 min) still says "Next hour".

**Address and entry (D-11, D-12, D-13):**
- **D-11:** The page is `/city/<slug>/` with slugs `austin`, `corpus-christi`, `midland`, `el-paso`; URL name `city_detail` with one argument; detail endpoint `/city/<slug>/data/`. An unknown slug renders the page without a card and answers 200. The internal city key never appears in an address or on screen.
- **D-12:** Phase 1 adds a "Details" link to the Home panel in `homepage/templates/home.html`, pointing at `city_detail`. One-line additions to `INSTALLED_APPS` and `frontend/frontend/urls.py`, told to Aaron.
- **D-13:** The "as of" lines and the late-note slot always take their height, empty or filled. No placeholder for Phase 2's chart or outlook.

### Claude's Discretion
- Module layout inside the detail app, the exact JSON field names of the detail endpoint (documented for the plan), and how the script finds its sections (a documented set of `data-` hooks on the detail app's own templates).
- Grouping, order and plain-language labels of the 19 Technical details fields, and whether UTC is shown beside Central Time.
- Which normal rating the forecast percentages use (the details row's `static_rating_amps`); the exact wording of the late note and "Details unavailable" text, from the UI-SPEC and checked against the wording guard's engineering-word list.
- Your own tests: run the same checks (wording guard, cross-city scan, secret-leak) against this app's pages and states in its own tests until Aaron adds them.

### Deferred Ideas (OUT OF SCOPE)
- The Day-ahead group of Technical details (`band_source`, `issued_at`, `missing_targets`): Phase 2, with DATA-04.
- `get_city_history(city_key, hours)`: Phase 2, with the chart's narrower column list.
- A `live.js` hook or a `valid_time` key in `/api/ratings/`, if the 2-minute poll proves too heavy: raise with Aaron later.
- Announcing detail updates to screen readers: rejected for Phase 1, revisit in Phase 3.
- Whether the 60–90-minute "current but old" case should name its forecast hour: revisit in Phase 3.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| DET-01 | Why the rating is what it is: three weather drivers with fixed explanations | `air_temp_c`, `wind_perp_ms`, `solar_radiation_wm2` all exist in `city_rating` `[VERIFIED: docs/data-science/schema/city_rating_v1.md:61-65]`. Conversions: °C→°F and m/s→mph must be done server-side (no `dlrcore` helper exists for these; see Don't Hand-Roll and Open Question 3). Normal-in-use reason block reuses `city.reasons` from the payload entry `[VERIFIED: frontend/dlrcore/payload.py:92]`. |
| DET-02 | Next-hour forecast text by `forecast_status` | `forecast_status` values are exactly `ok`, `cold_start`, `failed`, or NULL (empty) `[VERIFIED: docs/data-science/schema/city_rating_v1.md:70,147]`. Forecast amps/band columns exist `[VERIFIED: docs/data-science/schema/city_rating_v1.md:71-74]`. Percentage wording reuses `whole_percent` + `headline_for_percent` phrasing `[VERIFIED: frontend/dlrcore/formatting.py:66-91]`. |
| DET-05 | About this rating: the full `rating_basis` | `rating_basis` is `text`, never NULL on live rows `[VERIFIED: docs/data-science/schema/city_rating_v1.md:81]`. Must be HTML-escaped, `white-space: pre-wrap`, never truncated. Must be exempt from the wording guard by selector (it contains "provisional"). |
| DET-06 | Technical details, collapsed, 19 fields (D-07) | All 19 field columns exist in `city_rating` and are confirmed by name `[VERIFIED: docs/data-science/schema/city_rating_v1.md:42-93]`. Native `<details>`/`<summary>`, collapsed on first load. UTC allowed beside Central Time here only. |
| DATA-03 | Read `city_rating` through the shared data layer; refresh on a newer hour | Reworded by D-05 to a 2-minute poll keyed on `valid_time` change. Read is `get_city_newest(city_key)` on `dlrcore.datalayer` (Aaron's, D-01/D-02). Browser never touches the DB; the Django endpoint does, via the shared cache. |
</phase_requirements>

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Read `city_rating` newest row | API/Backend (Django view + `dlrcore.datalayer`) | Database (Supabase REST) | DATA-01: the browser never calls the DB; the key stays server-side. The read goes through `dlrcore`'s shared cache + back-off, not a second cache. |
| Compose all display strings (°F, mph, W/m², times, forecast sentence, percentages) | API/Backend (detail view + detail endpoint) | — | DATA-07: the endpoint carries finished strings; the script composes no wording and does no rating arithmetic `[VERIFIED: FOUNDATION-INTERFACE.md:9,432]`. |
| Decide city state, headline, freshness, banner | API/Backend (reuse `dlrcore.states`/`payload`) | — | Locked: the top of the page uses the shared card, not a recomputation. `decide_state` takes one row and is pure `[VERIFIED: frontend/dlrcore/states.py:221]`. |
| Keep the card fresh (age tick, late flip, banner) | Browser (`dlrcore/live.js`, unchanged) | — | The shared script already owns the panel, banner and announcer `[VERIFIED: frontend/dlrcore/static/dlrcore/live.js:20-21,413-533]`. |
| Keep the detail sections fresh (poll, rewrite on `valid_time` change) | Browser (new detail script) | API/Backend (detail JSON endpoint) | D-04/D-05: the detail script is separate from `live.js` and polls its own endpoint. |
| URL/slug routing, unknown-city handling | API/Backend (detail app `urls.py` + view) | — | D-11: `/city/<slug>/`, unknown slug → 200 without a card. |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Django | 5.2.18 | The web framework; the detail app is a standard Django app | Already the project framework `[VERIFIED: frontend/requirements.txt:3]` |
| Python stdlib `zoneinfo` + `tzdata` | tzdata 2026.5 | Central Time conversion (CST/CDT) | `dlrcore.formatting` already uses `ZoneInfo("America/Chicago")`; Windows needs the pinned `tzdata` `[VERIFIED: frontend/dlrcore/formatting.py:14-17; frontend/requirements.txt:11]` |
| Python stdlib `decimal` | — | ROUND_HALF_UP rounding for amps/percent/conversions | `dlrcore.formatting` establishes this as the house rule `[VERIFIED: frontend/dlrcore/formatting.py:11,58-63]` |
| Plain JavaScript (no library, no build step) | — | The detail script that polls the detail endpoint | Locked (D-04); mirrors `live.js`, which is hand-written plain JS `[VERIFIED: frontend/dlrcore/static/dlrcore/live.js:1-11]` |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| Playwright | 1.65.2 | Headless-Chromium browser tests for the detail script and layout | Reuse `PlaywrightTestCase`/`LiveTestCase` for the detail script and visual-stability tests `[VERIFIED: frontend/requirements.txt:9; FOUNDATION-INTERFACE.md:458-460]` |
| `requests` | 2.34.2 | Only `dlrcore.supabase` imports it; the detail app does not | The detail app reads via `get_city_newest`, never `requests` directly (hygiene test forbids it elsewhere) `[VERIFIED: frontend/dlrcore/supabase.py:18; FOUNDATION-INTERFACE.md:229]` |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| A separate detail script + endpoint (D-04) | Extend `live.js` with a detail hook | Rejected by D-04/Deferred: editing `live.js` means editing `dlrcore`, which this workstream must not do. Revisit only if the 2-minute poll proves too heavy. |
| Reading `latest_rating` view | Reading `city_rating` table | **Must read `city_rating`**: the view omits 8 raw columns the page needs (see Pitfall 1). `city_rating` is directly readable by the anon key `[VERIFIED: supabase/migrations/20261026195124_expose_latest_rating.sql:48-85,130]`. |
| A fresh JS date for "as of" | Server-composed display strings + opaque `valid_time` | DATA-07 forbids script-composed wording and wall-clock reads; `live.js` never uses `Date` `[VERIFIED: FOUNDATION-INTERFACE.md:432]`. |

**Installation:** No new packages. The detail app is created with `python manage.py startapp citydetail` from `frontend/` and added to `INSTALLED_APPS` + `urls.py` (one line each, D-12).

**Version verification:** All libraries are already pinned in `frontend/requirements.txt` and in use by `dlrcore`; no new dependency is introduced, so no registry lookup is required for this phase.

## Package Legitimacy Audit

> This phase installs **no** external packages. It creates a Django app from the stdlib `startapp` command and depends only on libraries already pinned and in use by `dlrcore` (Django 5.2.18, playwright 1.65.2, requests 2.34.2, tzdata 2026.5).

| Package | Registry | Verdict | Disposition |
|---------|----------|---------|-------------|
| (none) | — | — | No installs in this phase |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
  Operator clicks a city card on the overview (overview.html already links /city/<slug>/)
        |
        v
  GET /city/<slug>/   (replaces the temporary city_redirect; URL name city or city_detail, see Post-merge re-check)
        |
        v
  +-------------------------- detail view (citydetail/views.py) --------------------------+
  | slug -> city_key (fixed map of 4; unknown slug -> page, no card, HTTP 200, D-11)      |
  |                                                                                       |
  |  TOP HALF (shared card):               BOTTOM HALF (new sections):                    |
  |   get_latest_ratings()  --> dlrcore     get_city_newest(city_key) --> dlrcore         |
  |   build_payload(result)      shared       (Aaron, D-01/D-02)            shared cache   |
  |   banner_for(payload)        cache        -> one city_rating row (or none)  + backoff  |
  |   -> city entry                           -> compose §display strings server-side      |
  +----------------------------------------+----------------------------------------------+
        |                                           |
        v                                           v
  render detail.html extends dlrcore/base.html, includes _city_panel.html,
  then 4 sections (drivers / forecast / about / technical) filled by the server
        |
        v
  Browser:  dlrcore/live.js keeps card+banner+announcer fresh (unchanged)
            citydetail/detail.js polls GET /city/<slug>/data/ every refresh_after_s,
            rewrites sections only when the opaque valid_time changes (D-05/D-06)
        |
        v
  GET /city/<slug>/data/  (detail JSON endpoint) --> get_city_newest(city_key)
     --> { valid_time (opaque), finished display strings, whole seconds } (DATA-07)
```

Data flow for the primary use case (operator opens a city page and watches it refresh) traces top to bottom. The two reads (`get_latest_ratings` for the card, `get_city_newest` for the sections) are independent; a failure in only the detail read keeps the card and shows a per-section "as of" note (D-03).

### Recommended Project Structure
```
frontend/citydetail/                      # new app (startapp)
├── __init__.py
├── apps.py
├── urls.py                               # city_detail + the data endpoint, included at "city/"
├── views.py                              # the page view + the JSON endpoint view
├── formatting.py                         # detail-only composers (°F, mph, forecast sentence, UTC)  [discretion]
├── templates/citydetail/
│   ├── detail.html                       # extends dlrcore/base.html
│   └── _*.html                           # section partials (discretion)
├── static/citydetail/
│   ├── detail.css                        # ONE stylesheet, tokens only from style.css
│   └── detail.js                         # the poller; mirrors live.js rules
└── tests/
    ├── fixtures.py                       # city_rating-shaped rows (new; row() in dlrcore is latest_rating-shaped)
    ├── test_view.py                      # unknown slug, each state, each forecast_status
    ├── test_endpoint.py                  # JSON shape, finished strings, whole seconds
    ├── test_wording.py                   # the guard re-run against this app's pages (discretion)
    ├── test_no_cross_city.py             # the scan re-run against citydetail
    ├── test_no_secret_in_output.py       # key/host leak re-run against this app
    └── test_detail_browser.py            # Playwright: poll, refresh-in-place, collapse persists
```

### Pattern 1: The worked city-page view (`_city_page`)
**What:** Read through the data layer, build the payload, hand the payload + one entry to the templates; never raise on bad input; treat an unknown city as no city, not a 404.
**When to use:** The top half of the detail page follows this exactly.
**Example:**
```python
# Source: frontend/homepage/views.py:35-76 (the worked example; FOUNDATION-INTERFACE.md "A new page")
from dlrcore.states import key_for_slug
@never_cache
def city_detail(request, slug):
    key = key_for_slug(slug)               # shared slug map, exact and case sensitive; None = no city (D-11)
    context = {"nav": "", "city": None, ...}
    if key is None:
        return render(request, "citydetail/detail.html", context)  # page, no card, 200

    result = get_latest_ratings()          # never raises, never None
    payload = build_payload(result)
    loading = result.never_had_data and result.timed_out
    context.update(
        live=True, loading=loading, panel_cities=[key],
        city=next(e for e in payload["cities"] if e["key"] == key),
        generated_display=payload["generated_display"],
    )
    if loading:
        context["unavailable_payload"] = payload
    else:
        context["payload"] = payload
        context["banner"] = banner_for(payload)
        context["unavailable_payload"] = build_unavailable_payload()
    # ...then read get_city_newest(key) and compose the four sections...
    return render(request, "citydetail/detail.html", context)
```

### Pattern 2: `get_city_newest` envelope (Aaron's, D-01/D-02) — the shape to plan against
**What:** A cached single-city read returning the same six envelope fields as `LatestRatings`, with one `row` (or none) in place of `rows_by_city`.
**When to use:** The detail view and the detail endpoint call it; tests stub it until it ships.
**Example:**
```python
# Source: D-02 (CONTEXT) + dlrcore.datalayer.LatestRatings shape (frontend/dlrcore/datalayer.py:56-64)
# EXPECTED signature to plan/stub against (NOT yet in the codebase — see Open Question 1):
#   get_city_newest(city_key) -> object with:
#     row: dict | None            # one city_rating row, raw columns, or None
#     elapsed_s: float            # seconds since the answer was read (monotonic)
#     db_ok: bool
#     last_success_utc: datetime | None
#     never_had_data: bool
#     timed_out: bool
# Reads: city_rating, params {"city": "eq.<CITY>", "order": "valid_time.desc", "limit": "1",
#                             "select": "<the 32-column list of D-02>"}
# Fixed per-city cache key + lock (one of 4 known keys); no request input reaches a key/param.
# Never raises, never returns None.

# Until it lands, tests stub it:
with mock.patch("dlrcore.datalayer.get_city_newest") as m:
    m.return_value = _fake_newest(row=city_rating_fixture())
```

### Pattern 3: The detail poller (mirror `live.js`, do not edit it)
**What:** A plain-JS script on the detail page that polls the detail endpoint, rewrites the four sections only when the opaque `valid_time` changes, and obeys the same lifecycle rules as `live.js`.
**When to use:** The bottom-half freshness (D-05/D-06).
**Rules to copy from `live.js` verbatim** `[VERIFIED: frontend/dlrcore/static/dlrcore/live.js:537-658]`:
- One request at a time (`inFlight` guard); `fetch(url, {cache: 'no-store', credentials: 'same-origin'})`.
- `setTimeout`-chained poll at `refresh_after_s`, floor 60 s (`MIN_REFRESH_S = 60`); abort a request after ~10 s.
- Stop both timers while `document.visibilityState === 'hidden'`; fetch at once on `visibilitychange` back and on `pageshow` persisted.
- Use `performance.now()` only; never read `Date`/the wall clock.
- Set `textContent` and attributes only; never `innerHTML`, `location.reload`, `scrollTo`, `.focus(`, `localStorage`; no rating arithmetic.
- Rewrite the `<details>` element's **contents** but never replace the element, so its open/closed state survives (D-06).

### Anti-Patterns to Avoid
- **Reading `latest_rating` for the sections:** it omits 8 raw columns the page needs (Pitfall 1). Read `city_rating` via `get_city_newest`.
- **Recomputing state/headline/freshness in the detail app:** the top half must come from the shared payload entry; `decide_state` is the one place state lives `[VERIFIED: frontend/dlrcore/states.py:1-17]`.
- **Letting the detail script compose any wording, time, or percentage:** DATA-07 forbids it; send finished strings from the server.
- **Building a second cache or calling `requests` from the detail app:** D-01 forbids a second cache; `get_city_newest` uses the shared cache + back-off.
- **Editing `live.js`, `dlrcore/base.html`, `_city_panel.html`, or `style.css`'s token block:** these are `dlrcore`/shell-owned; request changes through software-dashboard `[VERIFIED: FOUNDATION-INTERFACE.md:465-472]`.
- **Showing a date-format directive (`strftime` `%p`/`%-d`):** locale-dependent and broken on Windows; build clock strings by hand like `dlrcore.formatting` does `[VERIFIED: frontend/dlrcore/formatting.py:5-10,115-140]`.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Central Time display ("2:00 PM CST", "Nov 27, 3:00 PM CST") | A custom `strftime` formatter | `dlrcore.formatting.central_time_display` / `central_datetime_display` | Already handle naive-as-UTC, OverflowError→None, and the Windows locale problem `[VERIFIED: frontend/dlrcore/formatting.py:120-140]` |
| Whole amps with separator ("2,150 A") | `format(x, ",.0f")` | `dlrcore.formatting.amps_display` | House rounding is ROUND_HALF_UP, not half-even; `amps_display` enforces it `[VERIFIED: frontend/dlrcore/formatting.py:58-63]` |
| Percent vs normal ("+18% above normal") | Custom percentage math | `whole_percent` + `headline_for_percent` | Handles zero-normal, extreme magnitudes, and the exact phrasing `[VERIFIED: frontend/dlrcore/formatting.py:66-91]` |
| ISO timestamp parsing | `datetime.fromisoformat` directly | `dlrcore.formatting.parse_timestamp` | `fromisoformat` rejects `Z`/odd fractions on older Python; the helper accepts them and returns None on failure `[VERIFIED: frontend/dlrcore/formatting.py:94-106; docs/integration/rest-api.md:116]` |
| Age phrase in the detail script | A second age algorithm | `window.DLRLive.agePhrase` / `ageWords` | `live.js` exposes them frozen; both are tested against `age_phrase_vectors.json` `[VERIFIED: frontend/dlrcore/static/dlrcore/live.js:660; FOUNDATION-INTERFACE.md:462]` |
| The single-city cached read | A new cache + lock in the detail app | `get_city_newest` on `dlrcore.datalayer` (Aaron's) | D-01: no second cache; the shared layer owns TTL/back-off/single-flight `[VERIFIED: frontend/dlrcore/datalayer.py:95-131]` |
| The whole live-refresh lifecycle | A novel poller | Copy `live.js`'s structure (visibility, in-flight, abort, floor-60) | Battle-tested and covered by `test_script_static.py`/`LiveTestCase` `[VERIFIED: FOUNDATION-INTERFACE.md:432,460]` |
| Missing-value dash | Ad-hoc HTML | The shared `&mdash;` + `.sr-only "No data"` pattern | Matches `_city_panel.html` exactly `[VERIFIED: frontend/dlrcore/templates/dlrcore/_city_panel.html:14]` |

**Key insight:** Almost every string the page shows already has a tested composer in `dlrcore.formatting`. The ONLY display primitives this phase must add are (a) °C→°F and m/s→mph conversions and (b) a UTC datetime string — because `dlrcore.formatting` has no helper for either (see Open Question 3). Everything else is reuse.

## Runtime State Inventory

> This phase is additive (a new app), not a rename/refactor/migration. The checklist below is included because the phase touches shared project files and depends on an upstream data-layer function.

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | None — the detail app stores nothing; the browser stores nothing (`localStorage` is forbidden) `[VERIFIED: FOUNDATION-INTERFACE.md:432]`. Collapse state of `<details>` is deliberately NOT persisted (D-06: a full load returns to collapsed). | None |
| Live service config | None new. The read uses the existing Supabase publishable key via `dlrcore` (DATA-01); no new service, tag, or dashboard. | None |
| OS-registered state | None. No scheduled task, no process registration. | None |
| Secrets/env vars | None new. `SUPABASE_URL`/`SUPABASE_PUBLISHABLE_KEY` are read by `dlrcore.settings`/`supabase` only; the detail app never touches them `[VERIFIED: frontend/frontend/settings.py:30-31; frontend/dlrcore/supabase.py:51-55]`. | None |
| Build artifacts | Shared-file edits to flag to Aaron (post-merge, D-12 revised): `frontend/frontend/urls.py` (**replace** line 23, the `city_redirect` route, with the detail include; do not add a second `city/<slug>/` route or the first match wins), `frontend/frontend/settings.py` `INSTALLED_APPS` (add `citydetail`, currently `['dlrcore','homepage']` `[VERIFIED: frontend/frontend/settings.py:94-103]`), `frontend/homepage/views.py` (`city_redirect`, lines 126-139, becomes dead; removal and the four foundation tests listed in Pitfall 7 are Aaron's), `frontend/README.md` Pages table row for `/city/<slug>/` (says "temporary redirect"). **No `home.html` edit**: the overview cards already link to `/city/<slug>/`. | Plan each as its own small, reversible edit; tell Aaron. |

## Common Pitfalls

### Pitfall 1: Reading `latest_rating` instead of `city_rating`
**What goes wrong:** The 8 columns `station_id`, `temp_source`, `wind_source`, `solar_source`, `wind_speed_ms`, `wind_direction_deg`, `air_temp_c`, `wind_perp_ms` come back missing, so the weather drivers and half of Technical details render as "No data".
**Why it happens:** The `latest_rating` view's select list stops at the 31 published columns and omits the raw weather inputs `[VERIFIED: supabase/migrations/20261026195124_expose_latest_rating.sql:48-85]`. The view is a convenience over the table, not the table.
**How to avoid:** `get_city_newest` reads `city_rating` directly (the anon key can — `grant select on public.city_rating ... to anon` + a permissive read policy `[VERIFIED: supabase/migrations/20261026195124_expose_latest_rating.sql:130,139]`), with the full 32-column `select` of D-02. This is Aaron's function, but the plan must state the table so the hand-off is unambiguous.

### Pitfall 2: The wording guard trips on the detail page's own legitimate text
**What goes wrong:** The detail page legitimately shows `UTC`, `static_rating_mw` (a column name), and the `rating_basis` text (which contains "provisional"). The shared wording guard forbids `UTC`, `static`, `provisional`, and uppercase city keys `[VERIFIED: frontend/dlrcore/tests/test_wording.py:34-57]`. A naive re-run of the guard over the whole page fails.
**Why it happens:** Technical details and the verbatim `rating_basis` are the two documented exceptions to the plain-language rule (ch. 2.3); the guard must exempt them **by selector**, not by loosening the word list (UI-SPEC Copywriting Contract, DET-05).
**How to avoid:** When the detail workstream re-runs its own wording guard, scope it to the plain-language regions (everything except the `<details>` block and the `rating_basis` body). Keep the full word list; exclude by element. The UI-SPEC already calls this out as an Open Item for Aaron's foundation guard too.

### Pitfall 3: The card and the details show different hours at the top of the hour
**What goes wrong:** For ~2 minutes at an hour boundary the shared card (from `/api/ratings/` → `latest_rating`) can show a newer hour than the detail sections (from the last detail poll), or vice-versa.
**Why it happens:** Two independent reads with two independent caches/polls; the detail poll is up to 2 minutes behind.
**How to avoid:** This is accepted (D-09). The mitigation is the per-section "Details for <time>" / "Details as of <time>" label taken from the detail row's own `valid_time`. Do not add a hold state or a mismatch notice. Show the label; the next poll resolves it.

### Pitfall 4: A late card beside 90-minute-old weather
**What goes wrong:** The card says "Data late" but the detail sections still show weather numbers that are 90+ minutes stale, reading as current.
**Why it happens:** The detail row keeps its last good values during an outage (D-03/D-08).
**How to avoid:** The "as of <time>" line and the Caution late note in the note slot are the mitigation (D-08). Every section stays visible, each labelled; the forecast line names its hour when the card is late (D-10). Flag this as a known residual risk, accepted by the owner.

### Pitfall 5: `forecast_status` empty is NULL, not a string
**What goes wrong:** Branching only on `"ok"`/`"cold_start"`/`"failed"` strings misses the NULL case and shows a blank or crashes.
**Why it happens:** `forecast_status` is NULL on backfill rows and can be absent `[VERIFIED: docs/data-science/schema/city_rating_v1.md:70,147]`.
**How to avoid:** Treat NULL/missing as the "empty" case, which UI-SPEC maps to the same line as `failed` ("Next-hour forecast not available this hour."). Also: an `ok` row with any of the three forecast numbers missing shows the `failed` line, never a partial range (UI-SPEC decision; DET-02 silent — confirm, Open Question 2).

### Pitfall 6: `age_minutes`/`is_stale` are NOT on `city_rating` — they are computed on the view
**What goes wrong:** Trying to label detail freshness with `age_minutes` or `is_stale` on the detail row fails: those columns exist only on `latest_rating`, not `city_rating` `[VERIFIED: supabase/migrations/20261026195124_expose_latest_rating.sql:80-83]`.
**Why it happens:** `age_minutes`/`is_stale`/`is_provisional` are computed-at-request-time columns of the view, not stored on the table.
**How to avoid:** The detail sections label by the row's own `valid_time` (D-09), not by an age column. Freshness for the top half still comes from the card (which reads the view). The detail "as of" uses `central_time_display(parse_timestamp(row["valid_time"]))`.

### Pitfall 7: Taking over `/city/<slug>/` breaks four foundation tests that assert the temporary redirect
**What goes wrong:** Replacing `city_redirect` makes these existing tests fail: `homepage/test_overview.py` `test_each_slug_redirects_to_history_for_its_city` and `test_an_unknown_slug_redirects_to_the_overview` (302s), `test_following_a_city_link_ends_on_history_with_that_panel` (redirect chain), the `/city/austin/` and `/city/atlantis/` 302 assertions in `dlrcore/tests/test_no_secret_in_output.py:69` and `dlrcore/tests/test_page_time_bound.py:193`. D-11 also directly contradicts the old unknown-slug behavior (302 to `/`) by requiring 200 with no card.
**Why it happens:** The overview phase built the route as a placeholder and wrote tests against it; the detail workstream is told not to edit foundation tests (FOUNDATION-INTERFACE.md "Changing the foundation").
**How to avoid:** Plan a coordination task: the detail plan that swaps the route is paired with a note to Aaron (software-dashboard) to update or retire those tests in the same merge, and adds the detail page states to `every_page_response` and `citydetail` to the two `SCANNED` tuples. Until then the detail workstream runs the equivalent checks in its own tests. The browser tests (`CardNavigationTests`) already accept either landing and need no change. A plan task that edits the foundation tests itself would contradict the locked ground rule, so make it a checkpoint, not a silent edit.

### Pitfall 8: No place to add the detail stylesheet or script
**What goes wrong:** `dlrcore/base.html` has `{% block title %}`, `heading`, `nav` and `content` only: there is no `<head>` block and no scripts block, so `detail.css` and `detail.js` cannot be linked through the normal extension points.
**Why it happens:** The shell was built for one stylesheet and one script; FOUNDATION-INTERFACE.md says the second-stylesheet head block is "the one template change the detail workstream is known to need" and is made by software-dashboard.
**How to avoid:** Pick one in the plan and say so: (a) ask Aaron to add `{% block head %}` and `{% block scripts %}` (additive) before the first template task; or (b) link `<link rel="stylesheet">` and `<script src defer>` from inside `{% block content %}` of `detail.html` (valid HTML, no foundation edit; the detail script and `live.js` are independent, so their load order does not matter). Do not edit `base.html` from this workstream.

### Pitfall 9: `data-city` on any detail element can reject the whole live payload
**What goes wrong:** `live.js` `validPayload` rejects an answer (and the page falls to its unavailable handling) when any `[data-city]` element in `main` carries a key that is not in the payload; `renderSummary` counts every `[data-city]` as a card. A detail section marked `data-city="austin"` (slug, lower case) is not a city key and would trip it.
**Why it happens:** `data-city` is the foundation's panel hook (`FOUNDATION-INTERFACE.md` hook table, `live.js:182,379,606`).
**How to avoid:** Use `data-city` only on the one included `_city_panel.html` section (its value is the city **key**, e.g. `AUSTIN`). Give the detail sections different hooks (e.g. `data-detail-section="drivers"`) and add a view test that exactly one `[data-city]` exists on a known-city page and none on the unknown-slug page.

## Code Examples

### Slug ↔ city-key mapping (D-11) — use the shared map
```python
# Source: frontend/dlrcore/states.py:44-61 (CITY_SLUGS, slug_for_key, key_for_slug), added by software-dashboard Phase 2.
# The four slugs are austin, corpus-christi, midland, el-paso. The internal key never appears in a URL or on screen.
from dlrcore.states import key_for_slug, slug_for_key     # do NOT define a second dict
# URL (replaces frontend/frontend/urls.py:23, the temporary city_redirect):
#      path("city/", include("citydetail.urls"))  with  "<str:slug>/" -> city_detail  and  "<str:slug>/data/" -> city_detail_data
#      (use <str:slug>, not <slug:slug>: unknown or odd slugs must reach the view and render the no-card page, D-11)
# The URL name must stay resolvable as reverse("city", args=[slug]) for homepage/views.py:90,108,
# or those two lines change with it (Open Question 6).
```

### Composing a detail section's "Details for" / "as of" line
```python
# Source: dlrcore.formatting.central_time_display + parse_timestamp (frontend/dlrcore/formatting.py:94-128)
from dlrcore.formatting import central_time_display, parse_timestamp

vt = parse_timestamp(row.get("valid_time"))            # aware datetime or None
details_time = central_time_display(vt) if vt else None # "2:00 PM CST" or None
# "Details for <details_time>" normally; "Details as of <details_time>" when card late / refresh failed
```

### Technical-details UTC-beside-Central datetime (the one new formatter)
```python
# dlrcore.formatting has central_datetime_display (Central only) but NO UTC helper
# [VERIFIED: frontend/dlrcore/formatting.py:131-140]. The detail app adds its own, by hand,
# to match the no-strftime rule. UI-SPEC wants: "Nov 27, 3:00 PM CST (Nov 27, 9:00 PM UTC)".
# Build the UTC side the same hand-built way central_datetime_display builds the Central side.
```

### The detail endpoint: finished strings + opaque valid_time + whole seconds (DATA-07)
```python
# Source: FOUNDATION-INTERFACE.md:9,21 (display strings and whole seconds only)
# Return shape (field names at Claude's discretion, documented for the plan):
{
    "schema": 1,
    "refresh_after_s": 120,                 # from DLR_REFRESH_S [VERIFIED: settings.py:65]
    "valid_time": "2026-11-26T19:00:00+00:00",  # OPAQUE; script rewrites sections only when it changes
    "available": True,                       # False -> "Details unavailable right now..." (D-03)
    "note": None,                            # or the Caution late/refresh note text (server-worded)
    "drivers": {...},                        # finished "86 °F", "11 mph", "612 W/m2" or "No weather reading"
    "forecast": {...},                       # the finished sentence + percentage line (or cold_start/failed line)
    "about": "...",                          # rating_basis, escaped
    "technical": {...},                      # 19 finished label/value pairs
    "details_time": "2:00 PM CST",           # the "Details for"/"as of" line
}
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| DATA-03 "every 10 minutes and on a newer hour" | 2-minute poll keyed on opaque `valid_time` change (D-05) | This phase's discussion (2026-11-30) | Aaron edits DATA-03 in both REQUIREMENTS files; the detail poll meets DATA-03's "done when" via the overview cadence |
| DET-06 "22 fields" | DET-06 "19 fields" for Phase 1; +3 day-ahead in Phase 2 (D-07) | This phase's discussion | Success criterion 4 and DET-06 change; ROADMAP/REQUIREMENTS edits pending (see Assumptions Log) |

**Deprecated/outdated:**
- The existing `/history/` and `/forecast/` pages (`frontend/homepage/views.py`) are **Phase 2** territory (replace/redirect to the detail view). Phase 1 does not touch them.
- ROADMAP success criterion 4 still says "22 fields" `[VERIFIED: .planning/workstreams/dashboard-detail/ROADMAP.md:40]` and REQUIREMENTS.md still says "22 fields" `[VERIFIED: .planning/workstreams/dashboard-detail/REQUIREMENTS.md:13]` — both are superseded by D-07's "19 fields" but not yet edited. The planner should plan to 19 and note the pending doc edits.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `get_city_newest(city_key)` does not yet exist in `dlrcore.datalayer`; its signature/shape is per D-02 and must be stubbed until Aaron ships it. | Pattern 2, Open Question 1 | If Aaron's shipped signature differs (e.g. attribute names, select list), the first real-data plan and its tests must be reworked. Mitigation: D-01 says the first plan waits on it; plan against D-02 and stub. `[ASSUMED]` — verified absent from current `datalayer.py` `[VERIFIED: frontend/dlrcore/datalayer.py:188-206]`, but the final shape is Aaron's to confirm. |
| A2 | D-02 says the select list is "35 columns" but the enumerated list contains **32** distinct columns (19 technical + 3 drivers + 4 forecast + `rating_basis` + 5 labeling: `city,valid_time,status,rating_amps,static_rating_amps`). | User Constraints (D-02), Phase Requirements | A miscount could mean a column was intended but omitted. Risk: a field the plan expects is absent. Mitigation: all 32 enumerated names are verified present in the schema `[VERIFIED: docs/data-science/schema/city_rating_v1.md:42-93]`; confirm with Aaron whether 3 more were intended (perhaps the Phase-2 day-ahead trio counted early). `[ASSUMED]` that 32 is the correct Phase-1 count. |
| A3 | The detail endpoint `schema`/field names (shown in Code Examples) are a proposal; the exact names are Claude's discretion, to be documented in the plan. | Code Examples | Low — explicitly a discretion area in CONTEXT. `[ASSUMED]` |
| A4 | Nyquist validation is enabled (config has no `workflow.nyquist_validation` key; absent = enabled). | Validation Architecture | If the owner intended it off, the Validation Architecture section is extra work, not wrong. `[VERIFIED: .planning/config.json]` shows the key absent. |
| A5 | `security_enforcement` is enabled (key absent = enabled). | Security Domain | If off, the Security Domain section is informational. `[VERIFIED: .planning/config.json]` shows the key absent. |

**If this table is empty:** it is not — A1 and A2 in particular need confirmation before the first real-data plan locks.

## Open Questions (RESOLVED)

1. **Exact `get_city_newest` signature/shape (A1).**
   - What we know: D-02 fixes the read (`city_rating`, `city=eq.<CITY>&order=valid_time.desc&limit=1`, fixed per-city cache key/lock, `LatestRatings`-shaped envelope with one `row`, never raises/None) and the 32-column select list.
   - What's unclear: the exact Python attribute names (`.row` vs `.row_by_city`?), whether `elapsed_s` ages the detail "as of", and whether the 32-vs-35 count is resolved.
   - Recommendation: the first plan is a stub-and-shape plan (D-01: it waits on Aaron). Plan every downstream task against the D-02 shape; add a `checkpoint:human-verify` against Aaron's shipped signature before the real-data plan runs.
   - **RESOLVED:** the shape is NOT known — it is gated by the `checkpoint:human-verify` in 01-03 Task 1, which confirms the real shipped signature against the D-02 stub before any stub is removed from a real-data path (D-01). Downstream tasks plan against the D-02 stub.

2. **Partial `ok` forecast (UI-SPEC Open Item 3).**
   - What we know: UI-SPEC decides an `ok` row with any of the three forecast numbers missing shows the `failed` line (no partial range). DET-02 is silent.
   - Recommendation: implement the UI-SPEC decision; flag for owner confirmation. Low risk — the safe line is shown.
   - **RESOLVED:** implemented per the UI-SPEC decision (partial-ok → failed line, no partial range) in 01-01 Task 3 and 01-02 Task 1; flagged as a documented assumption in 01-01 must_haves.

3. **°C→°F and m/s→mph conversion + UTC datetime have no `dlrcore` helper.**
   - What we know: `dlrcore.formatting` has amps/percent/time helpers but none for temperature, wind-speed, or UTC display `[VERIFIED: frontend/dlrcore/formatting.py:1-200]`. UI-SPEC: 30 °C → "86 °F", 5 m/s → "11 mph", round half up.
   - Recommendation: the detail app adds its own small `formatting.py` using `Decimal`/ROUND_HALF_UP to match the house rounding. Keep it in the detail app (don't ask Aaron for Phase 1); Aaron may add a `dlrcore` UTC helper later (UI-SPEC Open Item 4). Unit-test the conversions against the UI-SPEC vectors.
   - **RESOLVED:** the detail app owns `citydetail/formatting.py` with `fahrenheit_display`/`mph_display`/`watts_display`/`utc_datetime_display` (Decimal + ROUND_HALF_UP, no strftime), built and unit-tested against the UI-SPEC vectors in 01-01 Task 2.

4. **"Reason shown twice" (UI-SPEC Open Item 2).**
   - What we know: In Normal-rating-in-use, both the shared card and the DET-01 section show the plain reason lines.
   - Recommendation: implement as UI-SPEC says (repeat), flag to owner; the alternative (a one-line pointer) is a trivial later change.
   - **RESOLVED:** implemented as UI-SPEC says (reason shown in both the card and the DET-01 section) in 01-01 Task 3; the reason-first ordering is in that plan's must_haves. Owner may swap to a one-line pointer later (trivial).

5. **D-03 banner correction (UI-SPEC Open Item 1).**
   - What we know: `banner_for` reads only the card's read status, so it will NOT fire when only `get_city_newest` fails `[VERIFIED: frontend/dlrcore/payload.py:147-163]`. UI-SPEC moves that case to the note slot.
   - Recommendation: implement the note-slot handling (UI-SPEC); the plan should treat the detail-read failure as a per-section state, independent of the shared banner. Flag the D-03 wording amendment to the owner.
   - **RESOLVED:** the detail-read failure is handled in the note slot as a per-section state (banner_for is NOT relied on for it) in 01-01 Task 3 and 01-02 Task 1, per D-03; the D-03 wording amendment is flagged to the owner in those plans' must_haves.

6. **URL name for the detail route (post-merge).**
   - What we know: D-11 says `city_detail`; the existing name `city` is used by `homepage/views.py:90,108` (`reverse("city", ...)`) and by the overview tests.
   - Recommendation: register the detail view as `name="city"` (zero edits in `homepage`) and drop the `city_detail` name, or keep `city_detail` and ask Aaron for the two-line `reverse` change. Owner/Aaron decision; flag in the first plan.
   - **RESOLVED:** registered as `name="city"` (zero homepage edits) in 01-01 Task 1 and kept at the route swap in 01-03 Task 3, per D-11/D-12.

7. **Provisional badge, "Current until" and estimate label on the detail top (post-merge).**
   - What we know: the overview card shows them; `_city_panel.html` (used by the detail page) does not. Success criterion 1 asks only for state, headline and freshness.
   - Recommendation: plan to the criterion (panel as is); flag to the owner that the detail top will not show those three extras unless Aaron adds them to the shared panel.
   - **RESOLVED:** planned to the criterion (panel reused as is, no extras) — documented as a non-blocking assumption in 01-01 must_haves; handed to Aaron as an optional addition in 01-03 Task 4.

8. **Foundation-test updates when the route is taken over (post-merge, Pitfall 7).**
   - Recommendation: a `checkpoint:human-action` in the route-swap plan; Aaron updates or retires the four redirect tests and extends `SCANNED`/`every_page_response`.
   - **RESOLVED:** handed to Aaron via the `checkpoint:human-action` in 01-03 Task 4 (the six-item foundation-file hand-off); this workstream edits no foundation test.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Django | The app | ✓ | 5.2.18 | — |
| Python + `zoneinfo`/`tzdata` | Central Time | ✓ | tzdata 2026.5 | — |
| Playwright + Chromium | Browser tests | ✓ (installed) | 1.65.2 | `PlaywrightTestCase` skips with an install message if Chromium missing `[VERIFIED: FOUNDATION-INTERFACE.md:458]`; `--exclude-tag browser` for non-browser runs |
| `get_city_newest` (dlrcore) | Real detail data | ✗ (not yet shipped) | — | Stub via `mock.patch("dlrcore.datalayer.get_city_newest")` (D-01); first real-data plan waits on Aaron |
| Live Supabase + anon key | Real rows in dev | reads via env `.env` at repo root `[VERIFIED: frontend/frontend/settings.py:19-20]`; under tests the key/host are fakes `[VERIFIED: frontend/frontend/settings.py:34-36]` | — | Tests never hit the real DB; `mock.patch("dlrcore.supabase.fetch")` |

**Missing dependencies with no fallback:** none (the one missing piece, `get_city_newest`, has an explicit stub-and-wait fallback via D-01).
**Missing dependencies with fallback:** `get_city_newest` (stub); Chromium (skip browser tests).

## Validation Architecture

> Nyquist validation is enabled (config key absent = enabled, A4).

### Test Framework
| Property | Value |
|----------|-------|
| Framework | Django test runner (`unittest`-based) + Playwright for browser tests |
| Config file | none — Django discovers `<app>/tests/` modules; run from `frontend/` `[VERIFIED: FOUNDATION-INTERFACE.md:459]` |
| Quick run command | `python manage.py test citydetail --exclude-tag browser` (run from `frontend/`) |
| Full suite command | `python manage.py test` (from `frontend/`; includes Playwright `@tag("browser")` classes) |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| DET-01 | 3 drivers in °F/mph/W/m² with fixed explanations; missing → "No weather reading", no zero; all-3-missing → one line; normal-in-use shows reason first | unit | `python manage.py test citydetail.tests.test_view` | ❌ Wave 0 |
| DET-01 | °C→°F / m/s→mph conversion vectors (30°C→86°F, 5 m/s→11 mph, round half up) | unit | `python manage.py test citydetail.tests.test_formatting` | ❌ Wave 0 |
| DET-02 | Each `forecast_status` (`ok` not-late, `ok` late, `cold_start`, `failed`, NULL/empty) → correct line; no number for cold_start/failed; partial-ok → failed line | unit | `python manage.py test citydetail.tests.test_view` | ❌ Wave 0 |
| DET-05 | "About this rating" equals `rating_basis` char-for-char, escaped; missing → dash+"No data" | unit | `python manage.py test citydetail.tests.test_view` | ❌ Wave 0 |
| DET-06 | Collapsed on load; opened lists all 19 fields in groups; missing field → dash+"No data" | unit + browser | `python manage.py test citydetail.tests.test_view` / `...test_detail_browser` | ❌ Wave 0 |
| DATA-03 | Endpoint returns finished strings + whole seconds + opaque `valid_time`; poll rewrites only on `valid_time` change; collapse survives; stop-when-hidden | integration + browser | `python manage.py test citydetail.tests.test_endpoint` / `...test_detail_browser` | ❌ Wave 0 |
| (cross-cut) | Unknown slug → page, no card, HTTP 200 | unit | `python manage.py test citydetail.tests.test_view` | ❌ Wave 0 |
| (cross-cut) | Wording guard (plain-language regions), cross-city scan, key/host leak | unit | `python manage.py test citydetail.tests.test_wording` / `test_no_cross_city` / `test_no_secret_in_output` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `python manage.py test citydetail --exclude-tag browser` (fast; no Chromium)
- **Per wave merge:** `python manage.py test citydetail` (includes browser tests)
- **Phase gate:** `python manage.py test` (whole suite green) before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `citydetail/tests/fixtures.py` — `city_rating`-shaped rows (the existing `dlrcore` `row()` is `latest_rating`-shaped with only 10 columns `[VERIFIED: frontend/dlrcore/tests/fixtures.py:4-19]`; the detail app needs rows carrying all 32 D-02 columns, plus missing-field, cold_start, failed, NULL-forecast, and late variants)
- [ ] `citydetail/tests/test_view.py` — states, slugs, forecast statuses, missing values
- [ ] `citydetail/tests/test_endpoint.py` — JSON shape, finished strings, whole seconds, opaque `valid_time`
- [ ] `citydetail/tests/test_formatting.py` — °F/mph/UTC conversion vectors
- [ ] `citydetail/tests/test_detail_browser.py` — Playwright: poll-in-place, collapse persists, stop-when-hidden, no blink/scroll/focus-move
- [ ] `citydetail/tests/test_wording.py` / `test_no_cross_city.py` / `test_no_secret_in_output.py` — the three guards re-run against this app until Aaron adds its states/app to the foundation tests (CONTEXT discretion; `test_no_cross_city.SCANNED` is currently `("dlrcore","homepage")` `[VERIFIED: frontend/dlrcore/tests/test_no_cross_city.py:15]`)
- [ ] Stub helper for `get_city_newest` (`mock.patch("dlrcore.datalayer.get_city_newest")`) until Aaron ships it
- [ ] Hygiene checks for `citydetail` (no `print`, no secret literal, no `requests` import) — `test_hygiene.py` `SCANNED` is `("dlrcore", "homepage", "frontend")` and does not cover the new app
- [ ] A static test for `detail.js` mirroring `test_script_static.py` (FORBIDDEN list now includes `alert(`, `confirm(`, `prompt(`, `new Audio` as well as `innerHTML`, `Date`, `localStorage`, `location.reload`)
- [ ] View test: exactly one `[data-city]` element on a known-city page, none on the unknown-slug page (Pitfall 9)
- [ ] Reuse `dlrcore.tests.fixtures.rows_all_states()` (one row per city in a different state) for the card half; build `city_rating`-shaped rows only for the detail half
- [ ] Route-takeover coordination with Aaron: four foundation tests assert the old 302 (Pitfall 7)

## Security Domain

> `security_enforcement` enabled (key absent = enabled, A5). This is a read-only, server-rendered page reading a public, provisional dataset with a publishable (read-only `anon`) key; the attack surface is small.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | No auth; the dashboard is read-only and public by owner decision (OD-6) `[VERIFIED: docs/data-science/schema/city_rating_v1.md:16]` |
| V3 Session Management | no | No sessions used by the page; `never_cache` on views |
| V4 Access Control | yes (data layer) | The anon key is read-only (`SELECT` on `city_rating`/`latest_rating` only; writes refused by privilege) `[VERIFIED: supabase/migrations/20261026195124_expose_latest_rating.sql:128-139]` |
| V5 Input Validation | yes | The only request input is the slug; map it against a fixed 4-slug table and treat anything else as no city (D-11). No request input reaches a DB key or parameter (D-02). |
| V6 Cryptography | no | No crypto in this phase; the key is handled only by `dlrcore.supabase` |
| V7 Error Handling / Logging | yes | Never leak the key/host/row values in logs or responses; `dlrcore` already logs only exception type + city key, and `UpstreamError` carries only a kind `[VERIFIED: frontend/dlrcore/supabase.py:25-33; frontend/dlrcore/payload.py:68-69]` |

### Known Threat Patterns for Django server-rendered page + REST read

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Reflected XSS via `rating_basis` / `alerts` raw text | Tampering | Django auto-escaping on; `rating_basis` and `alerts` are HTML-escaped (UI-SPEC: escaped, `white-space: pre-wrap`); the detail script sets `textContent` only, never `innerHTML` `[VERIFIED: FOUNDATION-INTERFACE.md:432]` |
| Publishable key / Supabase host leaking into a page or static file | Information disclosure | The key never reaches the browser (DATA-01); re-run `test_no_secret_in_output` against the detail app's pages and static files (the test already checks every static file under `frontend/`) `[VERIFIED: frontend/dlrcore/tests/test_no_secret_in_output.py:1-5,93-109]` |
| Slug used to build a DB query (injection) | Tampering | No request input reaches a key or parameter (D-02); slug maps to a fixed city key or to "no city" (D-11) |
| Cross-city data bleed (one city's row shown for another) | Tampering | Re-run the cross-city scan against `citydetail`; `get_city_newest` is single-city by construction (fixed per-city key/lock) `[VERIFIED: frontend/dlrcore/tests/test_no_cross_city.py:15]` |
| Stale/old data read as current (safety) | Repudiation/Info | The "as of <time>" labels and the Caution late note (D-08/D-09/D-10) disclose staleness; provisional label (`rating_basis`) always shown (DET-05, OD-5) |

## Sources

### Primary (HIGH confidence) — read verbatim this session
- `frontend/dlrcore/datalayer.py` — data-layer shape (`LatestRatings`, `_cached_read`, locks, cache keys)
- `frontend/dlrcore/payload.py` — payload build, `banner_for`, per-city failure containment
- `frontend/dlrcore/states.py` — `decide_state`, `CITIES`, `LATE_AFTER_S`, reasons
- `frontend/dlrcore/formatting.py` — every display helper and the no-strftime/ROUND_HALF_UP rules
- `frontend/dlrcore/supabase.py` — the only DB client; `UpstreamError` kinds; deadline mechanics
- `frontend/dlrcore/static/dlrcore/live.js` — the live-script contract to mirror
- `frontend/dlrcore/templates/dlrcore/{base.html,_city_panel.html}` — shell, blocks, hooks, missing-value dash
- `frontend/homepage/views.py` — the worked `_city_page` pattern
- `frontend/dlrcore/tests/{fixtures.py,test_wording.py,test_no_cross_city.py,test_no_secret_in_output.py}` — reusable test helpers and the guards' word lists/scan scope
- `supabase/migrations/20261026195124_expose_latest_rating.sql` — anon grants, the read policy, and the `latest_rating` select list (what the view omits)
- `docs/data-science/schema/city_rating_v1.md` — every `city_rating` column; all 32 D-02 names verified
- `docs/integration/rest-api.md` — the consumer contract (city_rating readable, paging, timestamps)
- `.planning/.../01-CONTEXT.md`, `01-UI-SPEC.md`, `REQUIREMENTS.md`, `ROADMAP.md`, `STATE.md`, `FOUNDATION-INTERFACE.md`, `ISO-9241-TRACEABILITY.md` — decisions and the design contract

### Secondary (MEDIUM confidence)
- none required — the phase is fully grounded in the repository and its planning docs

### Tertiary (LOW confidence)
- none

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — no new packages; all libraries already pinned and in use by `dlrcore`
- Architecture: HIGH — the worked `_city_page` + `live.js` contracts were read verbatim; the detail app is a thin, documented consumer
- Pitfalls: HIGH — each is tied to a verified file/line (view omissions, wording word list, NULL forecast status, computed-only columns)
- Open questions: the only genuine unknown is Aaron's final `get_city_newest` signature (A1), which D-01 explicitly gates the first real-data plan behind

**Post-merge re-check:** 2026-11-30 (see the section after the Summary). Sources re-read after the merge: `homepage/views.py`, `homepage/templates/{home,overview}.html`, `frontend/urls.py`, `dlrcore/{payload,states,formatting}.py` diffs, `dlrcore/static/dlrcore/live.js` (selectors, size), `dlrcore/templates/dlrcore/{base,_city_panel,_state_badge}.html`, the test-file diffs for wording, secret, script-static and fixtures, `test_hygiene.py`, `test_no_cross_city.py`, `homepage/test_overview*.py`, `README.md`, FOUNDATION-INTERFACE.md "Changing the foundation", HANDOFF.md (only its setup text changed).

**Research date:** 2026-11-30
**Valid until:** 2026-12-30 (stable repo; re-check once `get_city_newest` ships and the DATA-03/DET-06 doc edits land)
