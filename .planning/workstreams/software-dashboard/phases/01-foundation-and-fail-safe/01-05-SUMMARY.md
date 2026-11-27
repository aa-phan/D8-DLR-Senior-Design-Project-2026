---
phase: 01-foundation-and-fail-safe
plan: 05
subsystem: ui
tags: [django, templates, fail-safe, banner, state-badge, css-tokens, accessibility, tdd]

requires:
  - phase: 01-foundation-and-fail-safe
    provides: "plan 01-01 get_latest_ratings (timed_out, never_had_data); plan 01-04 build_payload, banner_for and the ready-made strings (age_line, announce, reasons)"
provides:
  - "dlrcore/base.html: the one page shell (doctype first, lang en, landmarks, Pages nav with aria-current, banner slot, banner templates, announcer, initial payload, live.js include)"
  - "dlrcore/_banner.html and dlrcore/_city_panel.html with the data-slot DOM contract plan 01-07 and dashboard-detail drive"
  - "Home and History rendered by Django from the shared payload through one helper (_city_page); History crash (X1) and missing rating (X2) fixed"
  - "style.css: the UI-SPEC token block plus minimal component rules"
  - "homepage/tests.py: a small element-tree helper (parse, panel_of, slot, banners_in_slot, visible_reasons) reusable by plan 01-06"
affects: [01-06, 01-07, 01-08, 01-09, dashboard-detail]

actuals:
  tokens: 17200
  tasks: 3
  commits: 5

tech-stack:
  added: []
  patterns:
    - "Pages never read the database directly: view -> get_latest_ratings -> build_payload -> the chosen city's entry -> template; every string comes from the payload"
    - "Loading is chosen in one place (never_had_data and timed_out) and passes no payload and no banner, so the script fetches at once"
    - "Missing values are paired spans (value, dash) with exactly one hidden; a [hidden] rule with display none !important lets the attribute beat component display rules"
    - "Tests parse the page into a small tree and ask what a visitor sees (hidden, script and template contents excluded)"

key-files:
  created:
    - frontend/dlrcore/templates/dlrcore/base.html
    - frontend/dlrcore/templates/dlrcore/_banner.html
    - frontend/dlrcore/templates/dlrcore/_city_panel.html
    - .planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-05-screenshots/ (5 PNGs, E1 and E7 backstop evidence)
  modified:
    - frontend/homepage/views.py
    - frontend/homepage/templates/home.html
    - frontend/homepage/templates/history.html
    - frontend/homepage/static/css/style.css
    - frontend/homepage/tests.py

key-decisions:
  - "The headline placeholder bar sits beside p.headline in a grid wrapper (div.headline-row, both in one cell), not inside it, so the script can set the headline slot's text without deleting the placeholder; amps and age placeholders sit inside their p rows as the contract says"
  - "history.html was rewritten in Task 2 (it extends home.html), not Task 3, because Task 2's failure matrix covers /history/ and the old template raised NoReverseMatch"
  - "A fast failure with nothing cached is Data unavailable; only a first read that itself timed out is Loading (RESEARCH Open Question 1, as the plan resolved it)"
  - "Error tokens are used by .banner rules only; the badge, panel and placeholder bars use the neutral tokens, so Normal rating in use can never pick up a caution or error colour"

patterns-established:
  - "Pattern: pages pass live, loading, panel_cities, generated_display, payload and banner to the shell; base.html renders the live hooks only when live is set"
  - "Pattern: StylesheetTests parse selector blocks with a small regex, so a later plan that adds a token or a rule can assert it the same way"

requirements-completed: [UI-13, UI-14, UI-15, STA-02, STA-03, UI-04, SW-NF1]

coverage:
  - id: D1
    description: "Home and History render one shared shell and one city panel filled by Django from the shared payload; five page views make one database request"
    requirement: "UI-04"
    verification:
      - kind: integration
        ref: "frontend/homepage/tests.py#HomeTracerTests, HistoryTests"
        status: pass
    human_judgment: false
  - id: D2
    description: "Normal rating in use shows its label, 'At normal rating', the normal amps and the plain reason lines in the neutral role, with no caution or error class anywhere on the page"
    requirement: "STA-03"
    verification:
      - kind: integration
        ref: "frontend/homepage/tests.py#FallbackPageTests, ReasonBlockTests"
        status: pass
    human_judgment: false
  - id: D3
    description: "A 91-minute row shows Data late, Use normal rating, 1,825 A per wire and 'Last updated 1 h 31 min ago'; the weather-based figure appears nowhere in the page"
    requirement: "STA-02"
    verification:
      - kind: integration
        ref: "frontend/homepage/tests.py#LatePageTests"
        status: pass
    human_judgment: false
  - id: D4
    description: "Database down with a last good answer keeps the aged values under the database banner with the Central last-success time; never reached shows Data unavailable with the never-had-data banner"
    requirement: "UI-14"
    verification:
      - kind: integration
        ref: "frontend/homepage/tests.py#DatabaseBannerTests, DataUnavailableTests"
        status: pass
    human_judgment: false
  - id: D5
    description: "A first answer that times out shows the Loading state: label Loading, placeholder bars, aria-busy, no banner, no initial payload, and no character with isdigit() true in the panel text"
    requirement: "UI-13"
    verification:
      - kind: integration
        ref: "frontend/homepage/tests.py#LoadingStateTests"
        status: pass
    human_judgment: false
  - id: D6
    description: "A city with no row shows Data late with the dash and 'No rating received yet'; a missing age or normal rating shows the dash with No data, never None and never 0"
    requirement: "UI-15"
    verification:
      - kind: integration
        ref: "frontend/homepage/tests.py#MissingCityTests, MissingValueTests"
        status: pass
    human_judgment: false
  - id: D7
    description: "Every page and city answers 200 for timeout, connection, http, decode and shape errors, an empty answer and an answer missing a city; an unknown or tampered category is the empty state with no database request"
    requirement: "SW-NF1"
    verification:
      - kind: integration
        ref: "frontend/homepage/tests.py#FailureMatrixTests, EmptyStateTests"
        status: pass
    human_judgment: false
  - id: D8
    description: "The panel reserves its rows (48px banner slot, one-line headline, 48px reason block, tabular figures) and the stylesheet carries the UI-SPEC tokens with error tokens only in banner rules, no keyframes and motion only inside a reduced-motion guard"
    requirement: "UI-04"
    verification:
      - kind: unit
        ref: "frontend/homepage/tests.py#StylesheetTests"
        status: pass
      - kind: other
        ref: "Playwright headless Chromium measurements: 01-05-screenshots/ (panel top identical healthy vs database banner at 1366 and 1024)"
        status: pass
    human_judgment: true
    rationale: "The visual backstops (E1 banner overflow at 1366 and 768, E7 long reason at 200% zoom) are a human check in the plan; the automated measurements and screenshots are evidence for the verifier, not a sign-off"

plan_head_before: 6014b79765e999c33bea6006518b7b76fdbd4b33
plan_head_after: d2ebfe9410e07de59215032bfa975b136af51123

duration: 12min
completed: 2026-11-27
status: complete
---

# Phase 1 Plan 05: Shared page shell, city panel and fail-safe states Summary

**Home and History now render through one shared Django shell and city panel filled from the schema 1 payload, with Data late, Normal rating in use, Data unavailable, Loading and both database banners as explicit calm states, and a UI-SPEC token stylesheet underneath**

## Performance

- **Duration:** 12 min
- **Started:** 2026-11-27T01:04:23Z
- **Completed:** 2026-11-27T01:16:00Z
- **Tasks:** 3 (5 task commits: 1 tracer, 2 TDD pairs)
- **Files modified:** 8 (3 created, 5 modified), plus 5 screenshots

## Accomplishments

- A tracer slice first: `/?category=Austin` renders the weather-based panel inside `dlrcore/base.html` (doctype first, `lang="en"`, stylesheet in head, landmarks, Pages nav with `aria-current`), and five views make one database request (defect X8).
- Every failure is a named state with HTTP 200: Loading only when the first read itself timed out, Data unavailable with the never-had-data banner on a fast failure, the last values aged under "Can't reach the rating database since 2:05 PM CST. ..." after an outage, Data late for a missing city or a 91-minute row, and the dash with "No data" for any missing value. The failure matrix covers five upstream error kinds, an empty answer and a missing city across Home and History.
- History works on the same panel (X1, X2); the old wording, the reload script, inline styles, `get_rating_row`, the two label constants and four unused imports are gone (X7).
- `style.css` holds the UI-SPEC token block verbatim and minimal rules. A test reads the file and proves: error tokens appear only in `.banner` rules, neutral badge rules use only neutral tokens, no `@keyframes`, every transition or animation sits inside `prefers-reduced-motion`, the banner slot and reason block reserve 48px, and `[hidden]` always wins.
- Measured in headless Chromium: the panel top is identical with and without the database banner at 1366 and 1024 px (banner is one 42 px line inside the 48 px slot); at 768 px the banner wraps to 66 px and content moves down once, the owner-accepted behaviour.

## Task Commits

1. **Task 1: Tracer, Home shows one city's server-filled panel in the shared shell** - `ad35047` (feat)
2. **Task 2: Fail-safe states and banners** - `cbd66eb` (test, RED), `ff0f587` (feat, GREEN)
3. **Task 3: History on the same panel and the shared stylesheet tokens** - `0f337b7` (test, RED), `d2ebfe9` (feat, GREEN)

**Plan metadata:** recorded by the docs commit that follows this file.

## Files Created/Modified

- `frontend/dlrcore/templates/dlrcore/base.html` - shared shell and live hooks
- `frontend/dlrcore/templates/dlrcore/_banner.html` - database, never and server banner variants
- `frontend/dlrcore/templates/dlrcore/_city_panel.html` - the panel with every data-slot hook
- `frontend/homepage/views.py` - `_city_page` helper; Home and History on it; old helpers removed
- `frontend/homepage/templates/home.html`, `history.html` - city form, panel or empty state; History adds a note
- `frontend/homepage/static/css/style.css` - tokens and component rules
- `frontend/homepage/tests.py` - 61 tests (was 1), including the page-tree helper
- `.planning/.../01-05-screenshots/` - screenshots for the E1 and E7 backstops

## Decisions Made

See `key-decisions`. Two for later plans: the headline placeholder is a sibling of `p.headline` inside `div.headline-row`, so plan 01-07's script should write the headline slot's text and toggle the three `data-slot="placeholder"` elements (one per row) without touching the wrapper. And `home.html` defines `after_panel`, so pages that extend it add content below the panel without redefining the form.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] History template rewritten in Task 2, not Task 3**
- **Found during:** Task 2 (writing the failure matrix)
- **Issue:** the Task 2 behaviour list asserts `/history/` and `/history/?category=El Paso` answer 200, but `history.html` still held the broken `{% url '' %}` until Task 3, so those cases could not pass.
- **Fix:** `history.html` now extends `home.html` with the title, heading and note blocks; the History tests added in Task 3 therefore passed at the Task 3 RED step except the views-module and stylesheet ones, which failed as planned.
- **Files modified:** `frontend/homepage/templates/history.html`
- **Committed in:** `ff0f587`

**2. [Rule 1 - Bug avoided] Placeholder bar moved out of `p.headline`**
- **Found during:** Task 2 (reading plan 01-07's script contract)
- **Issue:** the DOM contract puts a placeholder "in" each row. Inside `p.headline` it would be deleted when the script sets that slot's text.
- **Fix:** a `div.headline-row` grid holds `p.headline` and the placeholder in one cell. Amps and age placeholders stay inside their `p` rows (the script only sets the inner spans). The hook names are unchanged.
- **Files modified:** `frontend/dlrcore/templates/dlrcore/_city_panel.html`, `style.css`
- **Committed in:** `ff0f587`, `d2ebfe9`

---

**Total deviations:** 2 (1 blocking, 1 contract-protecting adjustment)
**Impact on plan:** none on scope; both keep the plan's DOM contract intact for 01-07.

## Issues Encountered

- **Pin guard run as split commands.** The tool refuses the compound guard script, so `git rev-parse --show-toplevel` was compared with the pinned path before the first write and before every commit (always equal); branch is `feature/dashboard`. The plan commit ledger was held by hand: base `6014b79765e999c33bea6006518b7b76fdbd4b33` (the 01-03 docs commit); `commits: 5` is measured with `git rev-list --count` to `d2ebfe9`.
- **Line endings.** `views.py`, `tests.py` and `style.css` were CRLF in the repository and are now LF, so their diffs show whole-file changes. `views.py` keeps the old Forecast view unchanged apart from that; plan 01-06 rewrites it.
- **Forecast page.** It still uses its old template, which now picks up the new stylesheet (the old Courier and inline styling are gone from the CSS), so it looks different until plan 01-06 rebuilds it. It still answers 200 and is covered by `ViewsModuleTests`.
- **Tracer gate.** The tracer's `<verify>` is automated only; it was re-run after the commit and in every later run, and passed, so expansion continued without a checkpoint.
- **live.js.** The shell links `dlrcore/live.js`; it does not exist until plan 01-07, so the browser logs a 404 and the page works without it, as the plan states.

## Flagged for the owner and the verifier

- The `<human-check>` backstops E1 (banner overflow) and E7 (long reason at 200% zoom) are the verifier's. I ran Playwright against a stubbed database and saved screenshots in `01-05-screenshots/`: banner is one line at 1366 and 1024 and moves nothing; at 768 it wraps without clipping and content moves down once; at a 683 px viewport (200% zoom of 1366) there is no horizontal scroll. The longest reason fit on one line at 683 px, so its wrapping was not exercised; a synthetic narrower width would.
- The sr-only "No data" text sits after a visible dash inside the `.missing` span; the span also carries `title="No data"` for hover.

## User Setup Required

None - no external service configuration required.

## Known Stubs

None. The only hardcoded empty values are the six hidden empty reason slots and hidden placeholder bars, which are the documented DOM contract for the script (plan 01-07).

## Threat Flags

None. T-01-13 (autoescape on, no safe filter, `json_script` for the payload), T-01-14 (category whitelisted against the four display names, no database read for anything else) and T-01-15 (XFrameOptionsMiddleware untouched) are in place and tested; no new endpoint or schema.

## Next Phase Readiness

- Plan 01-06 can extend `dlrcore/base.html` for the Forecast page (it supplies `nav`, a banner slot and the table styles `.table-wrap` and `.data-table`) and reuse the test helpers in `homepage/tests.py`.
- Plan 01-07's script can rely on every hook in the plan's DOM contract; note the headline placeholder placement above.
- Quick suite: `cd frontend && DJANGO_DEBUG=1 .venv/bin/python manage.py test dlrcore homepage --exclude-tag browser` runs 264 tests, OK.

## Self-Check: PASSED

All created files exist on disk (three templates, five screenshots); commits ad35047, cbd66eb, ff0f587, 0f337b7 and d2ebfe9 are ancestors of HEAD; the quick suite prints OK.

---
*Phase: 01-foundation-and-fail-safe*
*Completed: 2026-11-27*
