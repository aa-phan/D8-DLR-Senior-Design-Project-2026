# Phase 2: Overview page - Research

**Researched:** 2026-11-28
**Domain:** Django 5.2 server-rendered overview (four cards, summary line) on the Phase 1 shared foundation; plain JavaScript; Playwright (Python) browser verification
**Confidence:** HIGH for what the code does today and for the test-suite constraints (read and run this session); MEDIUM for card height estimates (base pieces measured, new rows computed)

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Carried forward (decided before this discussion; do not re-open)
- Django 5.2, server-rendered, plain JavaScript with no build step; the shared data layer, `decide_state`, the schema 1 JSON at `/api/ratings/` and `live.js` come from Phase 1 (01-CONTEXT.md D-01 to D-07; FOUNDATION-INTERFACE.md).
- Design tokens, the four type sizes, spacing, the four status roles with their colours, the five icons, the state badge, the banner and the age phrases are locked in 01-UI-SPEC.md. Phase 2 adds layout and component rules only, with no new colour, type size or spacing value (UI-SPEC "Reuse Notes").
- State wording, headline strings, amps lines, reasons and Data late versions come from the server; the script holds no state wording (01-UI-SPEC Interaction Contract 4).
- Card width at 1366px is about 307px (four cards, three 24px gaps); the headline reserves two lines (2 x 44 x 1.2) so a state change does not resize a card (01-UI-SPEC Typography).
- Normal rating in use shows its plain reasons on the card (STA-03) and is never styled as caution or error.

#### Card click target (OVR-03)
- **D-01:** Each card links to a fixed URL `/city/<slug>/` (slugs `austin`, `corpus-christi`, `midland`, `el-paso`). Until the `dashboard-detail` app exists, Phase 2 adds that route as a redirect to `/history/?category=<display name>`. The detail workstream takes the route over later and the overview's links do not change. An unknown slug is treated as no city, never an error page (FOUNDATION-INTERFACE.md). - **Reversibility:** costly - the URL shape is a contract with the `dashboard-detail` workstream; changing it later touches both workstreams' links and routes.
- **D-02:** The whole card is one link (a single `<a>` wrapping the card). Its accessible name is the state sentence already used by the announcer ("Austin, weather-based rating, 18% above normal, updated 12 minutes ago"). Click anywhere, or Tab and Enter.
- **D-03:** The back control is an "Overview" link in the shared header nav, pointing to `/`, so every page (the detail view included) has the way back. Browser Back also works. The detail view does not need its own back link.
- **D-04:** A card is always a link, in every state, Loading and Data unavailable included. The detail view shows its own state.

#### Overview and the old Home page
- **D-05:** The overview replaces Home at `/`. The city dropdown and single-panel Home page are removed. An old `/?category=<display name>` link redirects to that city's `/city/<slug>/`; an unknown or empty `category` shows the overview.
- **D-06:** The header nav becomes "Overview · History · Forecast" ("Ratings" is renamed "Overview"). History and Forecast stay until `dashboard-detail` Phase 2 replaces or redirects them.
- **D-07:** The page title and h1 stay "Line ratings".

#### Card contents and fit
- **D-08:** Headline layout: for percentage states the figure ("+18%", "12%" with "below normal") is set at Headline 44px with the words ("above normal", "below normal") at Heading 20px beneath it. Word-only headlines ("Same as normal", "At normal rating", "Use normal rating") are set at 44px inside the same reserved two-line height. The split must come from server-supplied strings, not from the script cutting a phrase. The planner decides whether that needs an additive payload field.
- **D-09:** State colour reaches the badge (as in Phase 1) plus a 4px band along the top edge of the card in the role's edge colour. No tinted card background, and no new hue.
- **D-10:** LBL-01 is built as written: the fixed label "Model estimate · not a verified line limit" on every card, held in one constant. Open question Q1 (Data Science owner) is recorded as an open dependency, not a blocker. If the answer is no, the fallback is the expandable full text of ch. 5.5, with no layout redesign.
- **D-11:** Hover: the card's 1px border changes from Border `#7C8696` to `#1F2933` and the cursor becomes a pointer. Keyboard focus gets the 3px Accent ring with a 2px offset. No shadow, no transition, no extra "Details" text.

#### Summary line (OVR-02)
- **D-12:** The count line lists only the states that have at least one city, in the ch. 5.2 order, using the state labels: "2 weather-based · 1 normal rating in use · 1 data late". When all four are the same it reads "4 weather-based". It never shows a rating or capacity value.
- **D-13:** The named cities go on a second line, for example "Data late: Midland · Below normal: El Paso". The second line's height is always reserved, even when empty, so the card row never moves when it appears (UI-04).
- **D-14:** Django renders the summary on page load. The JSON carries the label words the summary needs, and `live.js` recounts from the cards' current states whenever a card's state changes, including the offline turn to Data late, so the summary can never say "weather-based" for a card that shows Data late. This is an additive change to `live.js` and, if needed, the payload. The schema stays 1, and FOUNDATION-INTERFACE.md is updated with it. - **Reversibility:** costly - the payload and the `live.js` hooks are the shared interface the `dashboard-detail` workstream builds against.
- **D-15:** The summary line is not an `aria-live` region. Phase 1's per-card announcer already speaks each state change, and a live summary would say every change twice. The summary is read as normal text on page load.

### Claude's Discretion
- Names, view and template layout of the overview inside `homepage` (or a new app), and where the slug-to-city map lives (one place, shared with the redirect).
- The wording and look of the summary line in the Loading and never-had-data states, within the plain-language rule (no digits while Loading, UI-13).
- Card stacking below 768px (one column in the fixed order, UI-01) and the order of rows inside a card, following UI-02's hierarchy: state and headline, amps, freshness, label.
- Where "Updated N min ago" and "Current until 3:30 PM CST" sit inside the freshness group, and where the Provisional badge sits beside the state label (STA-05 text and tooltip are fixed).
- Whether the redirect in D-01 is a Django `RedirectView` or a small view, and the HTTP status (temporary redirect expected, since the target changes later).
- How the page-wide guards (`every_page_response`, cross-city scan) are extended to cover the overview's states.

### Deferred Ideas (OUT OF SCOPE)
- Open question Q1 (fixed short label vs full `rating_basis`) awaits the Data Science owner; tracked in DASHBOARD-REQUIREMENTS.md ch. 11, not a Phase 2 task (D-10).
- Open question Q9 (store the percentage as a column) awaits the Data Science owner; Phase 2 keeps the named SW-NF4 exception of ch. 5.3.

None of the discussion went outside the phase scope.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| OVR-01 | Four city cards, side by side, fixed order, no selector and no combined card | Grid of four `_city_card` includes in `CITIES` order; no `<select>`; bounding-box order and no-scroll test at 1366x768; height budget table (Architecture Patterns) |
| OVR-02 | Summary line counts cities per state, names late and below-normal cities, never combines ratings | `summary` payload block + one pure composer in Python and one in `live.js`, tied by a shared vectors file; `Counter`, never `sum`/`min`/`max` (cross-city scan, Pitfall 5) |
| OVR-03 | A card opens its city's detail view by mouse and keyboard | `/city/<slug>/` route and fixed href; single `<a>` per card; `expect_request` pattern for click and Enter; D-02 accessible-name finding (Pitfall 1) |
| STA-01 | State in words and an icon, not colour alone | Reuse the shared badge (extract `_state_badge.html`); greyscale check via CDP vision-deficiency emulation plus distinct (label, icon) test |
| STA-04 | Below normal visibly distinct, caution style | `data-role="caution"` drives badge and 4px band; fixture 1500/1825 and 1824/1825 |
| STA-05 | "Provisional" badge when `is_provisional` is true | `data-slot="provisional"` badge with the fixed tooltip; wording guard needs one exemption (Pitfall 4); script must carry `is_provisional` through the late flip |
| HEAD-01 | Headline percentage, amps beneath, "per wire" with tooltip | Additive `headline_figure` / `headline_words` fields; amps line and tooltip already in the panel markup |
| FRESH-01 | "Updated N min ago" and, unless late, "Current until" | `current_until_display` is in the payload but `live.js` does not write it; additive `until` slot writes (Pitfall 3) |
| LBL-01 | Fixed estimate label on every card | One constant `ESTIMATE_LABEL`, rendered in every state including Loading; test counts the literal once in sources |
| UI-01 | Fits 1366x768 without scrolling; stacks when narrow | Measured card heights and a worst-case budget; assert last card bottom <= viewport height, not `scrollHeight` (Pitfall 2); breakpoint recommendation |
| UI-02 | Hierarchy: state and headline, amps, freshness, label; headline largest, >= 40px at 1920x1080; body >= 16px | Computed-font-size and y-order browser test |
| UI-05 | Four status roles, WCAG AA contrast | Existing tokens verified (contrast.py run); pure-Python contrast test over `:root` tokens plus axe `color-contrast` per state |
| UI-06 | Number and unit formatting | Already produced by `formatting.py`; page-level fixtures 2150.4 A and 18.6% |
| UI-07 | Central Time, CST or CDT; relative ages | `central_time_display` already used for `current_until_display`; fixtures for 2026-11-11 and 2026-07-15 |
| UI-08 | Missing values show a dash, never 0 | Existing `amps-missing` / `age-missing` pair reused in the card |
| UI-11 | Nothing blinks or flashes; reduced motion | Existing `StylesheetTests.test_nothing_animates` scans the whole stylesheet; no `transition` on hover (D-11) |
| UI-12 | No sound, pop-ups or acknowledgement | No-dialog browser assertion; add `alert(`, `new Audio` to the script's forbidden tokens |
| UI-16 | WCAG 2.1 AA, keyboard, screen-reader announcements | Vendored axe-core run on every state; keyboard walk; announcer unchanged; D-02 finding |
</phase_requirements>

## Summary

The Phase 1 payload already carries almost everything a card needs: state code, role, label, headline, amps line, reasons, age line, `late_in_s`, `current_until_display`, `is_provisional`, the announcer sentence and a complete Data late variant [VERIFIED: frontend/dlrcore/payload.py:76-106]. Three things are missing and all can be added without leaving schema 1: (a) the headline split into a figure and words (D-08), (b) a `summary` block carrying the label words and orders the summary line needs (D-12 to D-14), and (c) script writes for `current_until_display` and `is_provisional`, which exist in the payload but which `live.js` never touches. `live.js` also writes the headline as one string into one slot, so a card that shows figure and words in two slots needs a small branch in `showVariant`.

The largest risks are not in the card design. They are: (1) `live.js` is 19,730 bytes against a test cap of under 20,000, so any addition fails `test_script_static` until the cap is raised; (2) D-02 as written (an `aria-label` holding the announcer sentence on the card link) fails axe-core 4.14.1 with a serious `label-content-name-mismatch` violation, which is a WCAG 2.1 A rule, so UI-16's "no level A or AA failures" cannot pass with it (spike below); (3) about 87 existing tests load `/?category=Austin` and expect a 200 one-city panel, and D-05 turns that URL into a redirect; (4) the existing wording guard forbids the word "provisional" on every page, and STA-05 requires it on the badge; (5) the worst-case card height at 1366x768 is within about 20 px of the viewport, and a Provisional badge that wraps onto its own row breaks the fit.

**Primary recommendation:** Keep the overview inside `homepage` (every cross-city, hygiene and README scan already covers it), render cards from a new overview-owned `_city_card.html` that shares an extracted `_state_badge.html` with `_city_panel.html`, add the three additive payload keys and the matching `live.js` branches in one early plan together with the cap raise and the `FOUNDATION-INTERFACE.md` update, retarget the old one-card tests to `/history/?category=...` in a mechanical first step, and resolve D-02 by letting the link take its name from its content (no `aria-label`), flagged to the owner as a reinterpretation.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Decide each city's state, headline, figure/words split | API / Backend (`dlrcore.states`, `payload`) | none | One rule set; the script holds no state wording (D-08, 01-UI-SPEC Interaction Contract 4) |
| Summary label words and orders | API / Backend (payload `summary` block) | none | D-14: the JSON carries the label words; the script holds no state wording |
| Summary first render (counts and names) | Frontend Server (Django view and template) | none | D-14: Django renders it on page load; works with the script absent |
| Summary recount on state change, including offline Data late | Browser (`live.js`) | none | D-14; only the browser knows when a card flipped offline (FRESH-02) |
| Card age tick, Data late flip, in-place value writes | Browser (`live.js`) | Frontend Server (first render) | Unchanged from Phase 1 |
| Card link target `/city/<slug>/` and old `/?category=` redirect | Frontend Server (URLconf, small view) | none | D-01, D-05; slug map is server data, never user input |
| Estimate label text | Frontend Server (one constant in the view context) | none | D-10: one constant; constant text, not from the database |
| Layout, band colour, hover and focus styling | CDN / Static (`style.css` rules over `data-role`) | Browser (`data-role` swaps in place) | Colour follows `data-role`, which the script already updates, so the band changes with no extra JS |
| Database read | Database / Storage via the shared cache (`get_latest_ratings`) | none | One request per endpoint however many cards or tabs |

## Standard Stack

### Core (all already pinned and installed in Phase 1)

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Django | 5.2.18 | Views, templates, URL routing, test client | Pinned [VERIFIED: frontend/requirements.txt] |
| Playwright (Python, sync API) | 1.65.2 | Browser tests: layout, keyboard, greyscale, axe host | Pinned; D-10 made it the single browser tool [VERIFIED: frontend/requirements.txt; STATE.md 01-02 decision]; baseline run: 44 browser tests pass in 30 s |
| Python 3.12 venv | 3.12 | Test and server runtime | [VERIFIED: frontend/.venv/lib/python3.12] |

### Supporting

| Asset | Version | Purpose | When to Use |
|-------|---------|---------|-------------|
| axe-core `axe.min.js` (single file, vendored test-only) | 4.14.1, MPL-2.0, 653,780 bytes | The automated accessibility scan UI-16 names | Loaded with `page.add_script_tag(path=...)` in browser tests; not served, not an npm or pip dependency |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Vendored `axe.min.js` | `axe-playwright-python` or `axe-core-python` from PyPI | Both returned SUS from the legitimacy check (new, no downloads data, no repository for the first); each adds a package for a one-file job. Not recommended |
| Vendored `axe.min.js` | Hand-written WCAG checks only | Cannot honestly claim "an automated accessibility scan reports no level A or AA failures" (UI-16 Done-when). Keep the hand-written contrast test as a complement, not a replacement |
| New Django app `overview` | Keep it in `homepage` | A new app must be added to `SCANNED` in `test_no_cross_city.py` and `test_hygiene.py`, `INSTALLED_APPS`, and the README test commands; `homepage` already has all of that. Recommend `homepage` |

**Installation:** none for the application. Test-only asset (after the checkpoint in the Package Legitimacy Audit):

```bash
# obtain once, outside the repo, from the authoritative package; no install, no scripts run
npm pack axe-core@4.14.1 --ignore-scripts      # then extract package/axe.min.js and package/LICENSE
# commit as frontend/dlrcore/tests/vendor/axe.min.js  (+ LICENSE-axe-core.txt beside it)
```

**Version verification:** `npm view axe-core version license` returned `4.14.1` and `MPL-2.0`. The legitimacy seam reports `publishedAt: 2026-11-16T11:56:28.504Z`, `weeklyDownloads: 111837191`, `repoUrl: https://github.com/dequelabs/axe-core.git`, `postinstall: null`. The packed `axe.min.js` hashes to `sha256-KTSJmUUM3yhJqOcLeRL8LahahJ2jnA0NU5T1HUqe2Vw=`, which matches the entry for 4.14.1 in the same package's own `sri-history.json` (self-consistency only; the checkpoint should compare it with the GitHub release or a CDN SRI value).

## Package Legitimacy Audit

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| axe-core | npm | latest version 12 days old (package long-established) | 111,837,191 / week | github.com/dequelabs/axe-core | SUS (`too-new`, a version-age signal only) | Flagged: planner adds `checkpoint:human-verify` before committing the vendored file. Test asset only, no install, no postinstall |
| axe-playwright-python | PyPI | 5 days | unknown | none | SUS (`too-new`, `unknown-downloads`, `no-repository`) | Not recommended; do not install |
| axe-core-python | PyPI | 2022 | unknown | github.com/ruslan-rv-ua/axe-core-python | SUS (`unknown-downloads`) | Not recommended; do not install |
| playwright, greenlet | PyPI | already installed | n/a | n/a | cleared at the Phase 1 checkpoint (2026-11-26) | Approved, unchanged |

**Packages removed due to SLOP verdict:** none.
**Packages flagged as suspicious (SUS):** `axe-core` (vendored file, one human-verify checkpoint), and the two PyPI wrappers (not used).

axe-core is `[CITED: github.com/dequelabs/axe-core doc/API.md]` (tags `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`; `violations` and `incomplete` arrays) and by Deque Systems' own header in the file. It is not `[VERIFIED: npm registry]` because the seam returned SUS.

## Architecture Patterns

### System Architecture Diagram

```
Browser GET /            Browser GET /?category=Austin       Browser GET /city/<slug>/
      |                            |                                   |
      v                            v                                   v
overview view  <---- category valid? ----yes---> 302 /city/austin/   city route (temporary 302)
(never_cache)            no / empty -> overview                          |  unknown slug -> overview (302 to /)
      |                                                                  v
      |  get_latest_ratings()  (shared cache, one request / 2 min, never raises)
      |        |
      |        v
      |  build_payload(result)  -> 4 city entries + database block + NEW summary block
      |        |                      (each entry: NEW headline_figure, headline_words)
      v        v
render overview.html  (extends dlrcore/base.html, live=True, panel_cities = all four keys)
   |- summary lines   <- summary_lines(payload.summary, [(name, state)...])   (Django, D-14)
   |- 4 x _city_card.html  (one <a href="/city/<slug>/"> per card; data-city / data-state / data-role on the section)
   |- json_script payload + unavailable payload (as Phase 1)
      |
      v
live.js (existing)  --- tick every 15 s, refresh every 120 s, late flip, showAllLate, showUnavailable
      |   writes: label, headline figure/words (NEW), amps, age, reasons, until (NEW), provisional (NEW)
      v
renderSummary() (NEW)  <- reads data-state of every [data-city] + payload.summary labels
      |   called after tick, applyPayload, showAllLate, showUnavailable (idempotent setText)
      v
summary count line + named line  (plain text, not aria-live, height reserved)
```

### Recommended Project Structure

```
frontend/
├── dlrcore/
│   ├── formatting.py                      # + split_headline(headline) -> (figure, words)
│   ├── payload.py                         # + headline_figure/headline_words in _entry and late; + summary block; + summary_lines()
│   ├── states.py                          # + CITY_SLUGS and slug helpers (one place; shared with dashboard-detail)
│   ├── static/dlrcore/live.js             # + renderSummary, until/provisional/headline-split writes, DLRLive.summaryLines
│   ├── templates/dlrcore/
│   │   ├── _state_badge.html              # NEW: extracted from _city_panel.html, included by panel and card
│   │   └── base.html                      # nav: Ratings -> Overview
│   └── tests/
│       ├── summary_vectors.json           # NEW: shared Python and script vectors
│       ├── test_summary.py                # NEW: Python half of the vectors, key/doc tests
│       ├── test_contrast.py               # NEW: UI-05 pure-Python contrast over :root tokens
│       └── vendor/axe.min.js (+ license)  # NEW: test-only, after checkpoint
├── homepage/
│   ├── views.py                           # overview view, city redirect view, ESTIMATE_LABEL
│   ├── templates/overview.html            # NEW
│   ├── templates/homepage/_city_card.html # NEW
│   ├── templates/home.html                # kept for History's base (history.html extends it), or renamed
│   ├── static/css/style.css               # + card grid, band, hover rules over existing tokens
│   ├── test_overview.py                   # NEW: server-render tests
│   └── test_overview_browser.py           # NEW: @tag("browser")
└── frontend/urls.py                       # "" -> overview, "city/<str:slug>/" -> redirect, name "city"
```

### Pattern 1: Additive payload fields, schema stays 1

**What:** Add keys, never rename. The document tests fail until `FOUNDATION-INTERFACE.md` names each new key and table row (`test_every_payload_key_is_named_in_backticks`, `test_each_field_table_matches_the_payload_exactly`) [VERIFIED: frontend/dlrcore/tests/test_interface_doc.py:84-105].

**Recommended keys:**

- Per city and in `late`: `headline_figure` (string) and `headline_words` (string or null). Values for the five headlines: `+18% above normal` gives `+18%` and `above normal`; `12% below normal` gives `12%` and `below normal`; `Same as normal`, `At normal rating`, `Use normal rating` give the whole string and null. Implement as a pure `split_headline(headline)` in `formatting.py` (and keep `headline_for_percent` as the one place that writes the wording), so `states.py`, `CityState` and `LateVariant` are untouched; `test_states.py:209` compares a `LateVariant` literally, so changing that dataclass would break it [VERIFIED: frontend/dlrcore/tests/test_states.py:209-214].
- Top level `summary`: two ordered arrays of `{state, label}`: `count` (count-line labels in display order) and `named` (labels for the second line, in its order). Proposed content:

```json
"summary": {
  "count": [
    {"state": "weather_based",    "label": "weather-based"},
    {"state": "below_normal",     "label": "below normal"},
    {"state": "normal_in_use",    "label": "normal rating in use"},
    {"state": "data_late",        "label": "data late"},
    {"state": "data_unavailable", "label": "data unavailable"}
  ],
  "named": [
    {"state": "data_late",    "label": "Data late"},
    {"state": "below_normal", "label": "Below normal"}
  ]
}
```

Arrays of objects, not dicts keyed by state, keep every JSON key already documented (`state`, `label`) so the doc test needs only `summary`, `count` and `named` added.

**Why two orders:** D-12's example count line ("2 weather-based · 1 normal rating in use · 1 data late") runs weather-based first and late last, while D-13's example named line ("Data late: Midland · Below normal: El Paso") runs late first. No single order produces both examples; see Open Question 1.

### Pattern 2: One composer in each language, tied by shared vectors

The age phrase already works this way: `age_phrase` in Python, `agePhrase` in `live.js`, both tested against `age_phrase_vectors.json` [VERIFIED: FOUNDATION-INTERFACE.md "Tests you can reuse"]. Do the same for the summary: `summary_lines(summary, cards)` in `payload.py` (used by the view) and `summaryLines(summary, cards)` in `live.js` (exposed on the frozen `window.DLRLive`), both tested against `summary_vectors.json`. Joining rules, identical in both: count line parts joined with `" · "` (U+00B7); named line groups joined with `" · "`; city names inside a group joined with `", "`; a label followed by `": "`; a state with zero cities is omitted; cities within a group in card order.

Vectors to include (cards are Austin, Corpus Christi, Midland, El Paso in that order):

| Case | Count line | Named line |
|------|-----------|-----------|
| four weather-based | `4 weather-based` | empty |
| Austin weather, Corpus Christi weather, Midland data_late, El Paso normal_in_use (D-12's example) | `2 weather-based · 1 normal rating in use · 1 data late` | `Data late: Midland` |
| weather, below, normal_in_use, data_late (late El Paso, below Corpus Christi) | `1 weather-based · 1 below normal · 1 normal rating in use · 1 data late` | `Data late: El Paso · Below normal: Corpus Christi` |
| two late (Midland, El Paso), two weather | `2 weather-based · 2 data late` | `Data late: Midland, El Paso` |
| four data_unavailable | `4 data unavailable` | empty |

### Pattern 3: The card is a new partial; the panel stays as it is

`_city_panel.html` is the Phase 1 contract that `dashboard-detail` reuses, and about 70 tests and the interface document describe it [VERIFIED: FOUNDATION-INTERFACE.md "_city_panel.html"]. Do not change its output. Add `homepage/templates/homepage/_city_card.html` that:

- wraps everything in `<section class="city-card" data-city data-state data-role aria-busy-when-loading>` with exactly one `<a class="city-link" href="{% url 'city' slug %}">` inside, holding the h2 name, badge, headline, amps, age, until, reasons and estimate label (D-02, D-04);
- reuses the same `data-slot` names as the panel (`badge`, `label`, `amps`, `amps-missing`, `age`, `age-missing`, `reasons`, `reasons-label`, `reason-list`, `reason`, `placeholder`) so `showVariant` and `writeAge` work unchanged;
- adds `headline-figure` and `headline-words` slots inside a `<p class="headline" data-slot="headline">` wrapper, `until` and `until-time` for the "Current until" row, and `provisional` for the badge;
- includes an extracted `dlrcore/_state_badge.html` (the four SVG icons and the label span), used by both panel and card. This is justified by the traceability row "Consistency (internal and external)": "Shared-component tests: one badge, one banner, one age algorithm and one clock for every page" [VERIFIED: ISO-9241-TRACEABILITY.md]. A test should assert the badge element is byte-identical between panel and card for the same state.

The card href is not in the payload: the view builds a list of `{city entry, href}` from the slug map. No payload key is needed for it.

### Pattern 4: Slug map in one place

Put `CITY_SLUGS` (key to slug: `AUSTIN` to `austin`, `CORPUS_CHRISTI` to `corpus-christi`, `MIDLAND` to `midland`, `EL_PASO` to `el-paso`) and two lookup helpers next to `CITIES` in `dlrcore/states.py`. `dashboard-detail` may import but not edit `dlrcore`, and it takes over the route (D-01), so the map belongs to the foundation. Name the helpers in `FOUNDATION-INTERFACE.md` in backticks (`test_every_public_function_and_class_is_named` covers public names in `states.py`) [VERIFIED: test_interface_doc.py:177-188].

### Pattern 5: Redirect view that can never be an error page

```python
# homepage/views.py (sketch; names are the planner's)
from urllib.parse import urlencode
from django.shortcuts import redirect
from django.urls import reverse

@never_cache
def city_redirect(request, slug):
    key = key_for_slug(slug)                       # dict lookup, None when unknown
    if key is None:
        return redirect("home")                    # 302 to the overview: "no city", never a 404
    name = dict(CITIES)[key]
    return redirect(f"{reverse('history')}?{urlencode({'category': name})}")   # 302, temporary

@never_cache
def overview(request):
    name = request.GET.get("category")
    key = KEY_BY_NAME.get(name) if isinstance(name, str) else None
    if key is not None:
        return redirect("city", slug=slug_for_key(key))     # D-05: old link goes to the detail URL
    ...  # build payload for all four cities and render overview.html
```

`redirect()` without `permanent=True` returns 302 [CITED: docs.djangoproject.com/en/5.2/ref/class-based-views/base/#redirectview, same status rule]. Prefer a function view to `RedirectView`: a `RedirectView` whose `get_redirect_url` returns `None` answers 410 Gone, which would be the error page D-01 forbids [CITED: same page]. The target is built only from the fixed four-name map, never from the request, so there is no open redirect. Use `path("city/<str:slug>/", ...)` so any non-empty single segment reaches the view; an empty `/city/` segment is still a 404 from the resolver, which is outside D-01's "unknown slug".

### Pattern 6: Summary recount in `live.js`

`renderSummary()` reads `data-state` from every `[data-city]` panel (not from the payload), skips and leaves the server text when any panel is `loading`, takes label words from the newest valid payload's `summary` (the answer, the initial payload, or the unavailable payload), and writes two text nodes with the existing `setText` (only writes when different, so the idempotency test of UI-04 holds). Call it at the end of `tick()`, `applyPayload()`, `showAllLate()` and `showUnavailable()`. Because `tick()` runs every 15 s and recomputes from the DOM, a missed call heals within one tick. Wrap it in try/catch with the same discipline as the card loop (FRESH-02: one failure must never stop the ticker), and on failure blank the summary text rather than leave counts that may contradict a card.

```js
// sketch; ES5 style like the file; no state wording, only separators
function summaryLines(summary, cards) {          // cards: [{name, state}] in card order
  var counts = {}, parts = [], groups = [], i, j, item, names;
  for (i = 0; i < cards.length; i += 1) { counts[cards[i].state] = (counts[cards[i].state] || 0) + 1; }
  for (i = 0; i < summary.count.length; i += 1) {
    item = summary.count[i];
    if (counts[item.state]) { parts.push(counts[item.state] + ' ' + item.label); }
  }
  for (i = 0; i < summary.named.length; i += 1) {
    item = summary.named[i]; names = [];
    for (j = 0; j < cards.length; j += 1) { if (cards[j].state === item.state) { names.push(cards[j].name); } }
    if (names.length) { groups.push(item.label + ': ' + names.join(', ')); }
  }
  return { count: parts.join(' · '), named: groups.join(' · ') };
}
```

Comments in the file must avoid the tokens `test_script_static` scans for even in comments (`Date`, `innerHTML`, `scrollTo`, `setInterval`, `localStorage`, and so on) and the state phrases must not appear in code [VERIFIED: frontend/dlrcore/tests/test_script_static.py:16-33, 88-95].

### Pattern 7: Headline split, until and provisional in `showVariant`

```js
// inside showVariant(panel, v), replacing the single headline write
var figure = slot(panel, 'headline-figure');
var words = slot(panel, 'headline-words');
if (figure) {
  setText(figure, typeof v.headline_figure === 'string' ? v.headline_figure : v.headline);
  setPair(words, null, typeof v.headline_words === 'string' ? v.headline_words : '');   // setPair needs a null-safe missing arg
} else {
  setText(slot(panel, 'headline'), v.headline);          // the Phase 1 panel keeps working
}
setHidden(slot(panel, 'provisional'), v.is_provisional !== true);
setText(slot(panel, 'until-time'), typeof v.current_until_display === 'string' ? v.current_until_display : '');
setHidden(slot(panel, 'until'), typeof v.current_until_display !== 'string');
```

`showLate` builds a variant object by hand and must now pass `is_provisional: entry.is_provisional` and `headline_figure`/`headline_words` from `entry.late`, and no `current_until_display` (so the row hides on the flip, FRESH-01). `setPair` currently calls `setHidden(missingEl, has)` and `setHidden` already tolerates a null element, so passing null is safe [VERIFIED: live.js:162-180].

### Anti-Patterns to Avoid

- **`aria-label` on the card link holding the announcer sentence.** Fails axe (Pitfall 1), and its age words go stale between refreshes.
- **Cutting the headline in JavaScript.** Forbidden by D-08; the script would also hold wording.
- **Editing `_city_panel.html` markup or the `.city-panel` max-width.** `StylesheetTests.test_layout_locks` asserts `.city-panel` max-width 640px; style the card with `.city-card` rules [VERIFIED: homepage/tests.py:1049-1146 class StylesheetTests].
- **Using `--error-*` tokens or any `state-badge` neutral rule with other role tokens** in card rules: two tests forbid it (`test_error_tokens_are_used_only_by_banner_rules`, `test_neutral_badge_rules_use_only_neutral_tokens`).
- **`sum()`, `min()`, `max()` over anything that mentions `cities`, `amps`, `rows_by_city`** in application code (Pitfall 5).
- **A `transition` or `animation` declaration outside the reduced-motion block** (D-11, UI-11; `test_nothing_animates`).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Accessibility scan | A bespoke WCAG rule checker | Vendored axe-core `axe.min.js` run through Playwright | UI-16 Done-when names "an automated accessibility scan"; the spike shows axe already catches the D-02 problem |
| Greyscale screenshot | Pixel conversion code (no Pillow in the venv) | Chromium vision-deficiency emulation through a CDP session | Verified in the spike: `Emulation.setEmulatedVisionDeficiency` with `achromatopsia` produced a true greyscale page screenshot |
| Age phrases | A second age algorithm for the card | `age_line` from the payload and the existing `agePhrase` | Phase 1 already has both halves and 12 shared vectors |
| State wording, orders and joins | Strings in the template or script | Payload `summary` block and one composer per language tied by vectors | The script holds no state wording; a drifted separator is a silent bug |
| Central Time strings | `strftime` or browser date formatting | `current_until_display` from `central_time_display` | Locale-dependent formats are banned in this codebase (formatting.py docstring) |
| Sizing a headline split | A CSS trick or JS measurement | Two spans filled from `headline_figure` and `headline_words` | D-08 |

**Key insight:** almost nothing in this phase is new logic. The risk is in the contracts around the existing logic: the payload shape, the document tests, the script's static checks and the number of existing tests tied to the old Home page.

## Runtime State Inventory

Not a rename or migration phase. One adjacent fact: the URL `/` changes meaning and `/?category=<name>` becomes a redirect. Stored data, live service config, OS-registered state, secrets and build artifacts: none are keyed to these URLs. [VERIFIED by grep of `/?category=` over `frontend/` source and tests: only tests and the README reference it; `docs/integration/software-team-handoff.md` and `.planning/workstreams/dashboard-detail/HANDOFF.md` tell people to open `http://127.0.0.1:8000/?category=Austin`, which will now redirect to the History page until detail ships; update those two sentences.]

## Common Pitfalls

### Pitfall 1: D-02's accessible name fails the accessibility scan

**What goes wrong:** With `<a href aria-label="Austin, weather-based rating, 18% above normal, updated 12 minutes ago">` wrapping a card whose visible text is the full card, axe-core 4.14.1 reports a serious `label-content-name-mismatch` violation (visible text must be part of the accessible name; WCAG 2.5.3, Level A in 2.1).
**Evidence:** spike on a Phase 1 panel wrapped in a link, 1366x768, run tags `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`:

```
aria-label sentence (D-02)         {"violations": [{"id": "label-content-name-mismatch", "nodes": 1}], "incomplete": []}
no aria-label (name from content)  {"violations": [], "incomplete": []}
aria-labelledby on the h2 only     {"violations": [{"id": "label-content-name-mismatch", "nodes": 1}], "incomplete": []}
sr-only sentence, pieces aria-hidden {"violations": [], "incomplete": []}
```

The rule in the shipped file is `id: 'label-content-name-mismatch'` with `tags: [ 'cat.semantics', 'wcag21a', 'wcag253', ... ]`, so it is not experimental in 4.14.1 [VERIFIED: axe.min.js 4.14.1 source, axe.js line 37605-37608, packed this session]. UI-16's Done-when is "an automated accessibility scan reports no level A or AA failures" [VERIFIED: DASHBOARD-REQUIREMENTS.md ch. 6.9].
**Second problem:** the sentence's age words ("12 minutes ago") are fixed when the page or payload is built. Offline, the card would keep announcing a young age while the visible age keeps counting and the card turns Data late. The sentence also omits "Provisional".
**How to avoid:** give the link no `aria-label`. Its name then comes from its content, always matches what is on screen, includes the Provisional badge, and stays current as `live.js` rewrites the text. Order the content so it reads as the sentence: city name, state label, headline figure, headline words, amps, age, until, estimate label. This keeps D-02's intent (the name carries city, state, headline and age) but not its literal string. The announcer paragraph keeps speaking the exact sentence on every state change (Phase 1, unchanged). Record this as a reinterpretation of D-02 for the owner to confirm (Open Question 2). The fourth variant (sr-only sentence with the visible pieces `aria-hidden`) also passes axe but hides visible text from the accessibility tree and is a worse reading of 2.5.3; not recommended.
**Warning signs:** `axe.run` violation id `label-content-name-mismatch`; `get_by_role("link", name=...)` finding a name that lacks "Updated".

### Pitfall 2: "Without scrolling" and the page's bottom padding

**What goes wrong:** `.page` has `padding: 24px 32px 64px` [VERIFIED: style.css:83-87]. Even when all four cards fit, `document.documentElement.scrollHeight` exceeds the viewport by about 64 px, so a test written as `scrollHeight <= innerHeight` fails or, worse, gets "fixed" by cutting the cards.
**How to avoid:** assert what OVR-01 and the roadmap say: each card's bounding box lies inside the viewport (`y + height <= 768`, `x >= 0`, `x + width <= 1366`), and there is no horizontal overflow (`scrollWidth <= clientWidth`). A vertical scrollbar that appears only because of empty padding is acceptable; if the owner wants none, reduce the overview page's bottom padding to an existing token (`--space-lg`) rather than adding a value.

Measured and computed budget at 1366x768 (this machine's `system-ui`; the font stack differs on Windows and Linux, so re-measure in CI):

| Item | Height (px) | Source |
|------|------------|--------|
| Header | 98.6 | measured |
| Main top padding | 24 | measured |
| Banner slot plus its margin | 48 + 16 | measured |
| Summary: count line and named line (two reserved lines) plus gap | 24 + 24 + 16 | computed |
| Cards start at | about 250.6 | computed |
| Phase 1 panel as measured (3 states without reasons) | 379 | measured |
| Phase 1 panel, Normal rating in use with a two-line reason | 403 | measured |
| Add: 4px band instead of 1px top border | +3 | computed |
| Add: "Current until" row plus 4px gap | +28 | computed |
| Add: estimate label plus 16px gap (282 px wide at 16px, wider than the 258 px inner width, so two lines) | +64 | measured width, computed height |
| Card without Provisional wrap | about 474 (498 with a two-line reason) | computed |
| Card bottom without wrap | 724.6 (748.6 with a two-line reason) | computed, fits in 768 |
| If the Provisional badge wraps onto its own row (+34 +8) | about 516 (540 with a two-line reason) | computed |
| Card bottom with Provisional wrap | 766.6 (790.6 with a two-line reason) | computed, the second case does not fit |

Measured inner width of a card is 258 px; the "Weather-based rating" badge is already 251 px wide and the Provisional badge is about 83 px wide at 16px semibold, so it cannot sit on the same line as the badge in a card [VERIFIED: spike measurements; the widths are canvas-measured on macOS `system-ui`]. To keep the worst case in budget, place the Provisional badge in the city-name row (name left, badge right) or reserve no extra row for it. STA-05 says "beside the state label"; the name row is "beside" in spirit but not literally, so confirm with the owner (Open Question 5). Other levers that need no new value: do not reserve the 48px reasons block on a card with no reasons if the grid row height allows it, and keep the amps line to one line (it measured 238 px, which fits).

### Pitfall 3: The payload has `current_until_display` and `is_provisional`, the script writes neither

**What goes wrong:** `FOUNDATION-INTERFACE.md` says a detail field outside the panel "is rendered once by the server and is not refreshed in place" [VERIFIED: FOUNDATION-INTERFACE.md "_city_panel.html"]. On the overview these two fields are inside the card, so after a refresh or a late flip the server-rendered "Current until" and Provisional badge would stay on screen. A card that turns Data late would keep showing "Current until 2:30 PM CST", which contradicts ch. 5.4 ("unless late") and the project's first safety rule.
**How to avoid:** the writes in Pattern 7, plus tests: flip a card offline and assert the until row is hidden, then poll a fresh answer and assert it returns; assert the Provisional badge survives a late flip and appears or disappears with a refreshed row.

### Pitfall 4: The wording guard forbids the word "provisional"

**What goes wrong:** `FORBIDDEN_WORDS` contains `"provisional"` and the guard scans visible text, `title` and `aria-label` of every page [VERIFIED: frontend/dlrcore/tests/test_wording.py:34-48, 63]. The required badge text "Provisional" and its tooltip would fail `WordingTests` for every overview state with a provisional row. The requirement itself carves the exception: "provisional (except the badge in STA-05)" [VERIFIED: DASHBOARD-REQUIREMENTS.md ch. 2.3 table].
**How to avoid:** let `violations(text, allow=())` remove an exact, case-sensitive allow-list before matching, and pass `allow=("Provisional",)` only for overview responses. Keep the checker tests that prove lower-case "provisional" and "Provisional" on other pages are still flagged. The tooltip text "Calculated before the latest re-check of the rating method." contains no forbidden word.

### Pitfall 5: The cross-city scan flags the obvious way to count

**What goes wrong:** `test_no_cross_city` fails any call to `sum`, `min`, `max`, `mean` and the other COMBINERS whose argument text mentions any of `rating_amps`, `static_rating_amps`, `amps`, `rows_by_city`, `cities`, `CITIES` [VERIFIED: frontend/dlrcore/tests/test_no_cross_city.py:18-23, 39-46]. `sum(1 for e in payload["cities"] if e["state"] == "data_late")` is flagged.
**How to avoid:** count with `collections.Counter(entry["state"] for entry in payload["cities"])` (the call name `Counter` is not in the list) or a plain loop. `SCANNED = ("dlrcore", "homepage")` already covers the overview if it lives in `homepage`; a new app would have to be added there, in `test_hygiene.py` (`SCANNED = ("dlrcore", "homepage", "frontend")`, and `test_the_scan_covers_the_three_packages` asserts exactly that set) and in the README commands. The script is not covered by this scan (it is Python AST only); keep the script's counting to states.

### Pitfall 6: `live.js` is 270 bytes under its size cap

**What goes wrong:** `live.js` is 19,730 bytes [VERIFIED: wc -c] and `MAX_BYTES = 20 * 1000` with `assertLess` [VERIFIED: test_script_static.py:43, 68]. The summary composer, the three slot writes and the vectors hook add roughly 2 kB.
**How to avoid:** raise `MAX_BYTES` deliberately in the same plan (about 26 kB keeps the "small plain script" intent) and fix the stale "about 17 kB (a test caps it at 20 kB)" sentence in `FOUNDATION-INTERFACE.md` ("Browser script"). No test reads that sentence, so it can silently stay wrong.

### Pitfall 7: About 87 existing tests load `/?category=...` and expect a 200 one-city panel

**What goes wrong:** D-05 makes `/?category=Austin` a 302 to `/city/austin/`, which D-01 redirects to `/history/?category=Austin`. `PageTestCase.render` asserts status 200, so those tests fail at the first assertion; Playwright `goto` would follow both redirects and land on History, so browser tests might pass for the wrong reason.

Counts, `rg` over the test sources [VERIFIED this session]: `homepage/tests.py` 67 uses, `dlrcore/tests/test_page_time_bound.py` 10, `dlrcore/tests/test_live_browser.py` 7 (`LiveTestCase.load` at line 76 plus six direct `goto` calls), `dlrcore/tests/test_wording.py` 1 generator (`city_page_responses(client, "/")`, lines 151-167 and 188), and `dlrcore/tests/test_extreme_values.py` 2 (`self.client.get("/", {"category": display})`, lines 101 and 438). The `homepage/tests.py` count of 67 includes 3 uses of bare `"/"` (lines 189, 503, 703). Total about 87.

**How to avoid:** step 1 of the phase, before any new code: retarget these to `/history/?category=<name>`, which renders the same `_city_panel.html` through `home.html`. Introduce one constant in `dlrcore/tests/browser.py` for the one-card test URL so the next retarget (when `dashboard-detail` replaces `/history/`) is a one-line change. Keep `home.html` (History's `history.html` does `{% extends "home.html" %}`, so deleting it breaks History) or rename it and update `history.html`. About 15 tests need real edits rather than a path swap: `HomePageTest` (`assertTemplateUsed "home.html"` for `/`), `HomeTracerTests` (`<title>Line ratings</title>`), `EmptyStateTests` (empty state at `/`), `HistoryTests.test_history_renders_the_same_panel_as_home`, `test_home_marks_ratings_as_the_current_page`, the `FailureMatrixTests.URLS` tuple, `test_history_titles_nav_and_note` (nav text "Ratings" becomes "Overview").

### Pitfall 8: A new top-level payload key trips three exact-key tests

`UnavailablePayloadTests` asserts the exact top-level key set with the comment "D-01: the schema 1 payload gains no key" [VERIFIED: homepage/tests.py ~line 635-641]; `test_api.test_payload_has_every_schema_1_key` asserts exact key sets for the payload, each city and `late` [VERIFIED: dlrcore/tests/test_api.py:67-90]; `test_interface_doc` asserts the document's tables equal the payload keys. Update all three in the same plan that adds the keys, with the comment changed to "D-14: additive, schema stays 1". Also `FOUNDATION-INTERFACE.md` must keep its exact `##` heading list (`test_the_sections_are_present_in_order`), so new material goes under `###` headings and no document line may contain an em dash or en dash.

### Pitfall 9: Provisional and "Current until" with a state flip need `showLate` changes

`showLate` constructs a variant by hand and today passes no `is_provisional` and no until value [VERIFIED: live.js:263-282]. If `showVariant` hides the badge when `is_provisional` is not exactly true (as in Pattern 7), the late flip would drop the Provisional badge. `decide_state` keeps `is_provisional` for late rows [VERIFIED: states.py:177], so the late card should still show it.

### Pitfall 10: CSS stays inside the locked values

`StylesheetTests` pins the token block, the 48px reservations for `.banner-slot` and `.reasons`, `.headline` using the headline size and a reserved line, `.city-panel` max-width 640px, `.page` max-width 1440px, and `[hidden]` winning over display rules [VERIFIED: homepage/tests.py:1049-1146]. UI-SPEC "Reuse Notes" adds the no-new-value rule. Suggested extra test: no hex colour literal appears in `style.css` outside `:root`, and `font-size` values are only `var(--text-*)`. Hover must change the border colour but keep the 4px top band's colour (a plain `border-color` on hover overrides all four sides; use `border-left-color`, `border-right-color`, `border-bottom-color`). The band follows `section[data-role]`, which `live.js` already updates in place, so a late flip recolours it with no extra script. Neutral and caution edge colours have the same luminance (0.167 and 0.166, [VERIFIED: contrast.py run]), so the band is not a greyscale cue; the word and icon carry STA-01.

### Pitfall 11: Layout between 768 px and 1366 px

At 1024 px the card is about 222 px wide (inner about 172 px), narrower than the longest badge (251 px) and the word "normal" at 44 px (about 140 px with padding to spare). Set `min-width: 0` on cards, let the badge wrap (UI-SPEC E2 already allows it), and consider a two-by-two grid between 768 and about 1099 px (row-major keeps the fixed order) with four-up from 1100 px and one column below 768 px. This is within Claude's discretion; test no horizontal overflow at 320, 390, 768, 1024, 1280, 1366 and 1920.

### Pitfall 12: Old links in two handoff documents

`docs/integration/software-team-handoff.md` and `HANDOFF.md` of dashboard-detail say to open `/?category=Austin` and expect "a thermal limit and an age". After D-05 that URL redirects. Update both sentences, and the README "Pages" table (the README tests keep strings such as `manage.py test dlrcore homepage --exclude-tag browser`, so add text and do not reword those commands).

## Code Examples

### Summary view context (counting with `Counter`)

```python
# dlrcore/payload.py  (sketch)
from collections import Counter

SUMMARY_SEPARATOR = " · "

SUMMARY = {
    "count": [...],   # the arrays shown in Pattern 1
    "named": [...],
}

def summary_lines(summary, cards):
    """cards: [(name, state_code)] in card order. Counts and names only; never a rating value."""
    counts = Counter(code for _, code in cards)
    parts = [f"{counts[item['state']]} {item['label']}"
             for item in summary["count"] if counts[item["state"]]]
    groups = []
    for item in summary["named"]:
        names = [name for name, code in cards if code == item["state"]]
        if names:
            groups.append(f"{item['label']}: {', '.join(names)}")
    return SUMMARY_SEPARATOR.join(parts), SUMMARY_SEPARATOR.join(groups)
```

Check: with Austin weather_based, Corpus Christi weather_based, Midland normal_in_use, El Paso data_late this returns `("2 weather-based · 1 normal rating in use · 1 data late", "Data late: El Paso")`, matching D-12's example count line.

### Browser: four cards visible, in order, no scroll (OVR-01, UI-01)

```python
@tag("browser")
class OverviewLayoutTests(LiveTestCase):               # LiveTestCase from dlrcore.tests.test_live_browser
    def test_four_cards_fit_1366_by_768(self):
        self.stub_fetch(rows_all_states())              # new fixture: one row per state
        page = self.new_page(width=1366, height=768)
        page.goto(f"{self.live_server_url}/")
        boxes = [page.locator(f"[data-city='{key}']").bounding_box() for key in CITY_KEYS]
        self.assertEqual([b["x"] for b in boxes], sorted(b["x"] for b in boxes))
        for box in boxes:
            self.assertLessEqual(box["y"] + box["height"], 768)
            self.assertGreaterEqual(box["x"], 0)
            self.assertLessEqual(box["x"] + box["width"], 1366)
        self.assertEqual(page.locator("select").count(), 0)             # no selector (OVR-01)
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 1366)
```

### Browser: click and keyboard Enter reach the city route (OVR-03)

```python
def test_card_opens_its_city_by_mouse_and_keyboard(self):
    self.stub_fetch(rows_all_four())
    page = self.new_page()
    page.goto(f"{self.live_server_url}/")
    hrefs = page.locator("[data-city] a.city-link").evaluate_all("els => els.map(e => e.getAttribute('href'))")
    self.assertEqual(hrefs, ["/city/austin/", "/city/corpus-christi/", "/city/midland/", "/city/el-paso/"])
    with page.expect_request("**/city/midland/"):                 # asserts the request, not the final page,
        page.locator("[data-city='MIDLAND'] a.city-link").click()  # so it survives dashboard-detail taking over
    page.go_back()
    page.locator("[data-city='AUSTIN'] a.city-link").focus()       # or Tab until focused
    self.assertEqual(page.evaluate("getComputedStyle(document.activeElement).outlineWidth"), "3px")
    with page.expect_request("**/city/austin/"):
        page.keyboard.press("Enter")
```

(In the test, assert Tab order explicitly instead of `.focus()` for the keyboard walk: `Tab` from the page top reaches the three nav links and then the four cards in order; the spike's tab order on a four-link grid was `Ratings, History, Forecast, Austin, Corpus Christi, Midland, El Paso`.)

### Browser: greyscale evidence and the non-colour cues (STA-01)

```python
def test_each_state_is_identifiable_without_colour(self):
    self.stub_fetch(rows_all_states())
    page = self.new_page(1366, 768)
    page.goto(f"{self.live_server_url}/")
    cues = page.evaluate("""() => [...document.querySelectorAll('[data-city]')].map(p => ({
        label: p.querySelector('[data-slot=label]').textContent.trim(),
        icon: [...p.querySelectorAll('svg[data-icon]')].filter(s => !s.hasAttribute('hidden')).map(s => s.dataset.icon).join(),
        role: p.dataset.role}))""")
    self.assertEqual(len({(c["label"], c["icon"]) for c in cues}), 4)   # pairwise distinct without colour
    cdp = page.context.new_cdp_session(page)
    cdp.send("Emulation.setEmulatedVisionDeficiency", {"type": "achromatopsia"})
    shot(page, "overview-greyscale-1366")                    # DLR_SCREENSHOT_DIR pattern; human reads it in UAT
```

[VERIFIED: spike produced a greyscale screenshot of a four-card grid with this call on Playwright 1.65.2 / Chromium.] The automated half proves the cues differ; whether a person can tell the cards apart on the picture is the manual UAT item.

### Browser: axe scan, loaded from the vendored file (UI-16)

```python
AXE = Path(__file__).resolve().parents[1] / "dlrcore" / "tests" / "vendor" / "axe.min.js"
AXE_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]

def axe_findings(page):
    page.add_script_tag(path=str(AXE))
    return page.evaluate(
        """async (tags) => {
          const r = await axe.run(document, {runOnly: {type: 'tag', values: tags}});
          return {violations: r.violations.map(v => ({id: v.id, impact: v.impact, targets: v.nodes.map(n => n.target.join(' '))})),
                  incomplete: r.incomplete.map(v => v.id)};
        }""", AXE_TAGS)
```

Run it on: all-four-states fixture, Loading shell, Data unavailable (never-had-data banner), database banner, provisional plus reasons, and after the late flip. Assert `violations == []` and review `incomplete`. [VERIFIED: spike on a four-card grid with Provisional-free Phase 1 markup returned zero violations and zero incomplete, 21 passes.] `axe.run` excludes experimental rules by default [CITED: github.com/dequelabs/axe-core doc/API.md].

### Browser: UI-02 sizes and row order

```python
sizes = page.evaluate("""() => [...document.querySelectorAll('main *')].filter(e => e.offsetParent && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()))
                         .map(e => parseFloat(getComputedStyle(e).fontSize))""")
self.assertEqual(max(sizes), 44)               # the headline figure is the largest text
self.assertGreaterEqual(min(sizes), 16)
# row order inside each card: label < headline < amps < age < until < estimate (bounding-box y ascending)
```

### Wording guard exemption (Pitfall 4)

```python
def violations(text, allow=()):
    for phrase in allow:                       # exact, case-sensitive
        text = text.replace(phrase, " ")
    ...existing matching...

# in WordingTests: pass allow=("Provisional",) only for the overview's labels (the generator
# yields (label, response) pairs, so give the overview labels a recognisable prefix such as "overview ")
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Single-city Home page with a selector | Four-card overview at `/`, selector gone | This phase (D-05) | ~85 tests retarget (Pitfall 7) |
| `label-content-name-mismatch` as an experimental axe rule | Tagged `wcag21a` / `wcag253` and run by default with WCAG tags in 4.14.1 | present in the packed 4.14.1 source | An `aria-label` that differs from visible text now fails the scan (Pitfall 1) |
| Pixel libraries for greyscale checks | Chromium CDP vision-deficiency emulation | available on the pinned Playwright | No new package |

**Deprecated or outdated:** the README "Pages" table and the two handoff sentences about `/?category=Austin`; the "about 17 kB" sentence in the interface document.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Count-line order is weather-based, below normal, normal rating in use, data late, data unavailable; named-line order is data late, below normal | Pattern 1, Open Question 1 | D-12 says "in the ch. 5.2 order" but its example runs in a different order than that table; if the owner wants the table order (late first), flip the `count` array: no code change beyond the data |
| A2 | `data_unavailable` is counted as "data unavailable" and is not named on the second line | Pattern 1 | The summary would need another label and group if the owner wants unavailable cities named |
| A3 | Loading summary text is a plain no-digit phrase such as "Loading ratings" rendered by the template, and the script leaves it alone while any card is `loading` | Pattern 6 | UI-13 requires no digits while Loading; wording is Claude's discretion |
| A4 | New-row heights (until row 28, estimate label 64, band +3) are computed, not measured; font metrics are macOS `system-ui` | Pitfall 2 | A Windows or Linux font could add a line; the browser test must measure, not trust the table |
| A5 | Provisional badge goes in the city-name row to keep the worst case inside 768 px | Pitfall 2 | STA-05 says "beside the state label"; the owner may prefer literal placement and accept a taller card or a smaller reserved block |
| A6 | Two-by-two grid between 768 and about 1099 px, four-up from 1100 px | Pitfall 11 | Discretion item; only 1366, 1920 (four-up) and below 768 (one column) are required |
| A7 | The late card should keep the Provisional badge | Pitfall 9 | `decide_state` keeps `is_provisional` for late rows; if the owner wants it hidden when late, `showLate` passes false |
| A8 | `/city/<unknown>/` redirects to `/` | Pattern 5 | D-01 only says "no city, never an error page"; `/history/` empty state is the other candidate |

## Open Questions

1. **Summary order (D-12 vs D-13 examples).**
   - What we know: D-12 says "in the ch. 5.2 order" and shows weather-based, normal in use, data late; ch. 5.2's table is late, normal in use, below normal, weather-based. D-13's example names late before below normal.
   - What's unclear: whether the owner wants the example order or the table order for the count line, and where "below normal" sits.
   - Recommendation: build both orders as data in `summary` (A1), default to the examples, confirm at plan time. Changing the order is a data edit plus vectors.

2. **D-02: accessible name.**
   - What we know: the literal D-02 (an `aria-label` holding the announcer sentence) produces a serious axe violation (Pitfall 1) and goes stale offline.
   - What's unclear: whether the owner accepts "name from content" as the meaning of D-02.
   - Recommendation: no `aria-label`; content order reads as the sentence; the announcer still speaks the exact sentence on state changes. Plan this as a decision checkpoint, because D-02 is a locked decision and the plan departs from its literal wording.

3. **Owner's label dependency (Q1).** Fixed label stays as D-10 says. If Data Science answers no, the fallback is the expandable `rating_basis` text; keep the label in one constant and out of the markup so that swap is local.

4. **When `dashboard-detail` replaces `/history/`, the retargeted tests break again.** Recommendation: one constant for the one-card test URL in `dlrcore/tests/browser.py` (Pitfall 7), and tell `dashboard-detail` through the interface document that these tests exist.

5. **Provisional placement.** Name row (keeps the height budget) versus beside the badge (literal STA-05, needs a wrapped row or a smaller reserved block). See Pitfall 2.

6. **axe-core vendoring.** One `checkpoint:human-verify` to confirm the file against the GitHub release or CDN hash and to accept committing a 654 kB MPL-2.0 file (keep the license text beside it). The project already accepted a similar gate for Playwright (STATE.md, plan 01-02).

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python venv | all tests | yes | 3.12 | none needed |
| Django | views, tests | yes | 5.2.18 | none needed |
| Playwright and Chromium | browser tests | yes (baseline: 44 browser tests pass in about 30 s) | playwright 1.65.2; chromium builds 1248 and 1255 in the cache | tests skip with the install message when Chromium is missing |
| axe-core file | UI-16 scan | no (not in repo); obtainable | 4.14.1 | hand-written WCAG checks plus the contrast test (weaker evidence) |
| npm | only to fetch the one file once, outside the repo | yes | n/a | download the release asset from GitHub |
| git | `test_hygiene` tracked-file scan | yes | n/a | the test skips without it |

**Missing dependencies with no fallback:** none.
**Missing dependencies with fallback:** the axe file, behind the human-verify checkpoint.

Baseline before any change: `manage.py test dlrcore homepage --exclude-tag browser` ran 383 tests in 32 s, OK; `--tag browser` ran 44 tests in 30 s, OK [VERIFIED: runs this session, branch `feature/dashboard`].

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | Django 5.2.18 test runner (`unittest`); `StaticLiveServerTestCase` with Playwright 1.65.2 sync API for browser tests, tag `browser` |
| Config file | none; discovery by `manage.py test`. New files `homepage/test_overview.py` and `homepage/test_overview_browser.py` are found by the default `test*.py` pattern next to the existing `homepage/tests.py` |
| Quick run command | `cd frontend && .venv/bin/python manage.py test dlrcore homepage --exclude-tag browser` (about 35 s today) |
| Full suite command | `cd frontend && .venv/bin/python manage.py test` (about 65 s today; needs Chromium) |

### Phase Requirements to Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| OVR-01 | Four cards, fixed order, no select, no fifth card, each card inside 1366x768 | server + browser | `cd frontend && .venv/bin/python manage.py test homepage.test_overview` and `... homepage.test_overview_browser.OverviewLayoutTests --tag browser` | Wave 0 |
| OVR-02 | Summary counts and names; D-12/D-13 examples; no digit other than counts; no amps figure; not aria-live; reserved second line | server + vectors + browser | `... manage.py test dlrcore.tests.test_summary homepage.test_overview` and `... homepage.test_overview_browser.SummaryLiveTests --tag browser` | Wave 0 |
| OVR-02 (DATA-06) | No code combines ratings | AST scan | `... manage.py test dlrcore.tests.test_no_cross_city` | exists |
| OVR-03 | hrefs, click, Tab and Enter, back via nav "Overview", redirects, unknown slug | server + browser | `... manage.py test homepage.test_overview.RedirectTests` and `... homepage.test_overview_browser.CardNavigationTests --tag browser` | Wave 0 |
| STA-01 | (label, icon) distinct for the four states; badge identical to the panel's; greyscale screenshot saved | server + browser (+ manual read) | `... homepage.test_overview_browser.StateCuesTests --tag browser` | Wave 0 |
| STA-04 | 1500/1825 gives "18% below normal", `data-role="caution"`, band colour `rgb(154, 103, 0)`; 1824/1825 gives Weather-based "Same as normal" | server + browser | `... manage.py test homepage.test_overview.StateFixtureTests` | Wave 0 |
| STA-05 | Badge for provisional fixture only; exact tooltip; survives late flip | server + browser | `... homepage.test_overview.ProvisionalTests` and browser flip test | Wave 0 |
| HEAD-01 | 2150/1825 gives `+18%` and `above normal`, amps `2,150 A per wire · normal 1,825 A`, tooltip on every amps figure | server + payload | `... manage.py test dlrcore.tests.test_states dlrcore.tests.test_api homepage.test_overview` | partly exists |
| FRESH-01 | "Updated 12 min ago"; `valid_time` 2026-11-11T20:00Z gives "Current until 3:30 PM CST"; July gives CDT; late card shows no until row; flips without reload | server + browser | `... homepage.test_overview.FreshnessTests` and `... homepage.test_overview_browser.LateFlipOverviewTests --tag browser` | Wave 0 |
| LBL-01 | Label text on all four cards in every state; literal defined once | server + source scan | `... homepage.test_overview.EstimateLabelTests` | Wave 0 |
| UI-01 | No overflow and cards in viewport at 1366x768 and 1920x1080; one column at 390x844 in order; no horizontal overflow at 320 to 1920 | browser | `... homepage.test_overview_browser.OverviewLayoutTests --tag browser` | Wave 0 |
| UI-02 | Largest font is the figure at 44px; min 16px; row order by y | browser | `... homepage.test_overview_browser.HierarchyTests --tag browser` | Wave 0 |
| UI-05 | Token pair contrast (text 4.5, icon/border/band 3) and axe `color-contrast` in every state | unit + browser | `... manage.py test dlrcore.tests.test_contrast` and axe test | Wave 0 |
| UI-06 | 2150.4 gives "2,150 A"; 18.6% gives "+19% above normal" on the page | server | `... homepage.test_overview.FormatTests` | Wave 0 |
| UI-07 | CST and CDT in "Current until"; relative ages | server | `... homepage.test_overview.FreshnessTests` | Wave 0 |
| UI-08 | Missing amps or age shows a dash with "No data", no "0" | server | `... homepage.test_overview.MissingValueTests` | Wave 0 |
| UI-11 | No `transition` or `animation` outside the reduced-motion block; reduced motion emulation | static + browser | `... manage.py test homepage.tests.StylesheetTests` | exists |
| UI-12 | No dialog or sound on a flip to Data late; script has no `alert(` or `new Audio` | browser + static | `... manage.py test dlrcore.tests.test_script_static` and browser test | partly exists |
| UI-16 | axe: no violations (tags wcag2a, wcag2aa, wcag21a, wcag21aa) in every state; Tab order; focus ring 3px; announcer sentence on change | browser | `... homepage.test_overview_browser.AccessibilityTests --tag browser` | Wave 0 |
| UI-04 (carried) | A poll that changes every state moves no card; second identical payload mutates nothing; second summary line height reserved | browser | `... homepage.test_overview_browser.StabilityTests --tag browser` | Wave 0 |
| Guards | Wording, secrets, cross-city extended to overview states; payload key sets; interface document | server | `... manage.py test dlrcore.tests.test_wording dlrcore.tests.test_no_secret_in_output dlrcore.tests.test_api dlrcore.tests.test_interface_doc` | exists, edit in Wave 0 |
| UI-18 (carried) | Overview answers within 5 s with a slow database (Loading state) | server | `... manage.py test dlrcore.tests.test_page_time_bound` | extend |

ISO 9241 SD-2 items the overview must pass, and where each is checked [VERIFIED: rows with "Proved in" containing SD-2 in ISO-9241-TRACEABILITY.md]:

| Principle (row) | Check named in the list | Phase 2 test |
|---|---|---|
| Suitability (OVR-01, OVR-02, HEAD-01, FRESH-01) | fixture answers to ch. 2.2 questions 1 to 3 | `test_overview` state and summary fixtures |
| Self-descriptiveness (STA-01, UI-08, LBL-01, HEAD-01, UI-16) | wording test, greyscale screenshot | extended `every_page_response`; `StateCuesTests` |
| Conformity with expectations (UI-04, UI-06, UI-07, OVR-01) | bounding-box nothing-moves, format fixtures | `StabilityTests`, `FormatTests` |
| Learnability, status partial (OVR-03, STA-05, HEAD-01) | UI-03 testers in Phase 3 | note in the summary that this row stays partial; D-11 forbids "Details" text |
| Controllability (UI-12, UI-04, OVR-03) | focus and scroll unchanged on refresh | `StabilityTests` on the overview |
| Detectability, Discriminability (STA-01, UI-02, UI-05, STA-04) | greyscale screenshot, accessibility scan | `StateCuesTests`, `AccessibilityTests` |
| Conciseness (OVR-02, UI-02) | five-second test is SD-3 | none in Phase 2 beyond hierarchy test |
| Unambiguous interpretability (UI-06, UI-07, UI-08, HEAD-01, LBL-01) | wording test, format fixtures | as above |
| Freedom from distraction (UI-04, UI-11, UI-12, UI-05) | CSS search, behavioural tests | `StylesheetTests`, dialog test |
| Consistency (UI-05, UI-06, UI-07, OVR-01) | one badge, one banner, one age algorithm, one clock | badge-equality test, shared vectors |
| Software accessibility (UI-16, UI-05, UI-02, STA-01, UI-08) | automated scan plus keyboard walk | `AccessibilityTests` |
| ISA 5 Human factors (UI-02, UI-05) | computed font sizes, contrast script | `HierarchyTests`, `test_contrast` |
| ISA 6 Display hierarchy (OVR-03) | navigation test | `CardNavigationTests` (overview to city route and back) |
| ISA 7 User interaction (UI-06, UI-08) | format fixtures | `FormatTests`, `MissingValueTests` |

### Sampling Rate

- **Per task commit:** `cd frontend && .venv/bin/python manage.py test dlrcore homepage --exclude-tag browser`
- **Per wave merge:** `cd frontend && .venv/bin/python manage.py test` (adds the browser tests)
- **Phase gate:** full suite green before `/gsd-verify-work`, plus the manual items: read the greyscale screenshot, a keyboard-only pass, the 1366x768 and 390x844 screenshots saved with `DLR_SCREENSHOT_DIR`

### Wave 0 Gaps

- [ ] Retarget the old one-card tests to `/history/?category=...` and add the one-card URL constant in `dlrcore/tests/browser.py` (Pitfall 7), so the suite is green before new code
- [ ] `dlrcore/tests/fixtures.py`: `rows_all_states()` (Austin weather-based provisional, Corpus Christi below normal, Midland normal in use with G4, El Paso late) and any variant rows
- [ ] `dlrcore/tests/summary_vectors.json` and `dlrcore/tests/test_summary.py`
- [ ] `dlrcore/tests/test_contrast.py`: parse `:root` from `style.css`, assert the documented pairs (text on tint at least 4.5; edge on tint, border on white, band edge on white at least 3). Reference values from this session: info text/bg 9.39, edge/bg 5.44; neutral 8.69, 4.08; caution 8.95, 4.40; border/white 3.68; focus accent/white 17.74
- [ ] `homepage/test_overview.py` and `homepage/test_overview_browser.py`
- [ ] Vendored `dlrcore/tests/vendor/axe.min.js` and its license, behind the human-verify checkpoint
- [ ] Raise `MAX_BYTES` in `test_script_static.py` and add `alert(` and `new Audio` to its forbidden tokens
- [ ] Extend `every_page_response` (overview states, redirect responses for the secret scan only), update the `15 + 15 + 5` count and the `> 30` count, extend `test_extreme_values` and `test_page_time_bound` with the overview
- [ ] Extend `test_interface_doc` to scan the card template and `_state_badge.html` for `data-slot` values, so the new slots cannot go undocumented

## Security Domain

`security_enforcement` is not set in `.planning/config.json` (absent means enabled).

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | read-only public dashboard, no login (open question Q7 is outside this phase) |
| V3 Session Management | no | no sessions or signed data are used (STATE.md 01-02 decision) |
| V4 Access Control | no | no per-user data; nothing is writable |
| V5 Input Validation | yes | `category` accepted only if it equals one of four display names; slug resolved by dictionary lookup; both reach no query, no template output of the raw value and no redirect target built from input |
| V6 Cryptography | no | none used; the key stays server-side |
| V7 Error handling and logging | yes | pages never raise (shared data layer); redirect view never answers an error page; no row values in logs (existing rule) |
| V14 Configuration | yes | `never_cache` on the overview and the redirect view; key and host never in a response (guard extended to overview states); no new third-party script served (axe is test-only and not under `static/`) |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Open redirect through `category` or `slug` | Tampering | Targets built only from the fixed four-city map; unknown input goes to `/` |
| XSS through server strings written by the script | Tampering | Script sets `textContent` and attributes only; templates autoescape; payload embedded with `json_script` (existing `test_script_static` bans `innerHTML` and relatives) |
| Reflected city name or slug in the page | Information disclosure | Never echo request input; render names from the server map |
| Key or database host in a response or static file | Information disclosure | `test_no_secret_in_output` extended to the overview and to redirect responses' headers |
| A late rating looking current in assistive tech | Spoofing (of freshness) | Name from content stays live; summary recount never leaves counts that contradict a card |
| Vendored third-party file | Tampering (supply chain) | Pin the file hash in a comment beside it, license kept, human-verify checkpoint, file used only in tests |

## Project Constraints (from CLAUDE.md)

No `CLAUDE.md` and no `.claude/skills` or `.agents/skills` exist in the worktree [VERIFIED: ls and cat of ./CLAUDE.md and ./.claude]. The constraints that bind research and plan are therefore the project's own, carried in CONTEXT.md and the Phase 1 tests:

- Django server-rendered, plain JavaScript, no build step, no npm or bun in the project; Python and Django only; Playwright Python is the single browser tool.
- No new colour, type size or spacing value (01-UI-SPEC Reuse Notes); no animation or transition outside the reduced-motion guard.
- The script holds no state wording and reads no wall clock; counts and names only for the summary (DATA-06).
- `FOUNDATION-INTERFACE.md` is updated in the same change as any payload key, slot or hook, and keeps its `##` headings and no em or en dashes.
- Work is in the worktree on `feature/dashboard`; do not touch `dlrcore` files owned by the foundation from `dashboard-detail`.

## Sources

### Primary (HIGH confidence)
- Code read this session: `frontend/dlrcore/{payload,states,formatting,views,datalayer}.py`, `dlrcore/static/dlrcore/live.js`, `dlrcore/templates/dlrcore/*.html`, `homepage/{views,tests}.py`, `homepage/templates/*.html`, `homepage/static/css/style.css`, `frontend/urls.py`, `frontend/settings.py`, `frontend/README.md`, and `dlrcore/tests/{test_wording,test_no_cross_city,test_no_secret_in_output,test_script_static,test_interface_doc,test_api,test_live_browser,test_page_time_bound,test_hygiene,test_traceability,test_extreme_values,browser,fixtures}.py`
- Planning documents: `02-CONTEXT.md`, `REQUIREMENTS.md`, `STATE.md`, `ROADMAP.md`, `docs/DASHBOARD-REQUIREMENTS.md` ch. 2.3, 5.1 to 5.5, 6, 11, `docs/FOUNDATION-INTERFACE.md`, `docs/ISO-9241-TRACEABILITY.md`, `01-UI-SPEC.md`, `01-VALIDATION.md`, dashboard-detail `HANDOFF.md` and `ROADMAP.md`
- Spikes run in the session scratchpad (not project code): card width and wrapping measurement, axe-core runs on four `<a>` name variants, CDP achromatopsia screenshot, Tab order, `emulate_media`, WCAG contrast script over the real `:root` tokens
- axe-core 4.14.1 packed with `npm pack --ignore-scripts` and read: rule `label-content-name-mismatch` tags; `sri-history.json` entry
- Baseline test runs: 383 non-browser tests and 44 browser tests, all passing

### Secondary (MEDIUM confidence)
- https://github.com/dequelabs/axe-core/blob/develop/doc/API.md (tag names, return shape, experimental rules excluded by default)
- https://docs.djangoproject.com/en/5.2/ref/class-based-views/base/#redirectview (302 when `permanent` is false; 410 when the URL is `None`)

### Tertiary (LOW confidence)
- none

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH, nothing new except one vendored test asset, flagged SUS by version age and gated
- Architecture: HIGH for payload, script and test contracts (read in full); MEDIUM for the card height budget (new rows computed) and the breakpoint recommendation
- Pitfalls: HIGH for 1, 3 to 10 (reproduced or read directly); MEDIUM for 2 and 11 (layout numbers depend on the system font)

**Research date:** 2026-11-28
**Valid until:** 2026-12-28 (the contract files are local and stable; re-check axe-core if the vendoring checkpoint slips past a minor release)
