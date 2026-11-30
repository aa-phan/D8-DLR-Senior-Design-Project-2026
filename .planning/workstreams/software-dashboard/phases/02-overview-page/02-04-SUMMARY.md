---
phase: 02-overview-page
plan: 04
subsystem: ui
tags: [django, overview, city-cards, redirect, css-grid, wording-guard, d-01, d-02, d-05, d-09, d-11, d-18]

requires:
  - phase: 02-overview-page
    provides: plan 02-01 ONE_CARD_URL and the one-card test path; plan 02-03 CITY_SLUGS, slug_for_key, key_for_slug, summary_lines, headline split, _state_badge.html, rows_all_states
provides:
  - overview and city_redirect views, ESTIMATE_LABEL, routes "" (home) and city/<slug>/ (city)
  - overview.html with the summary block and four city-card links
  - stylesheet rules for the four-up grid, the role band, hover, reserved rows
  - nav link renamed Overview
  - homepage/test_overview.py and the wording guard coverage of 15 overview states
affects: [02-05, 02-06, 02-07, dashboard-detail]

actuals:
  tokens: 12500
  tasks: 3
  commits: 3

plan_head_before: 720111fbc7ca92d35712f74917800cc4687c6c69
plan_head_after: 174ba8d7b0b754f664d28c0eb81a720e4d3d7b54

tech-stack:
  added: []
  patterns:
    - "Redirect targets are built only from CITIES and CITY_SLUGS by dictionary lookup; request text never reaches a context or a Location header"
    - "The role band and every state change on a card follow section[data-role], which live.js already updates, so no script is needed for colour"
    - "The estimate label literal lives once in homepage/views.py and a test scans application sources to keep it so"

key-files:
  created:
    - frontend/homepage/templates/overview.html
    - frontend/homepage/test_overview.py
  modified:
    - frontend/homepage/views.py
    - frontend/frontend/urls.py
    - frontend/homepage/static/css/style.css
    - frontend/dlrcore/templates/dlrcore/base.html
    - frontend/homepage/tests.py
    - frontend/dlrcore/tests/test_wording.py

key-decisions:
  - "city_redirect is a function view answering 302 for every slug (unknown goes to /), never a RedirectView, so no bad slug can produce 404 or 410"
  - "The overview redirects /?category=<display name> to /city/<slug>/ before reading the data layer; any other category renders the overview with 200"
  - "The estimate label sits at the bottom of each card (margin-top auto) and is muted text, using existing tokens only"
  - "until-time is on its own template line so the three data-slot lines (provisional, until, until-time) are countable; rendered text is unchanged after whitespace collapse"

patterns-established:
  - "violations(text, allow=()) replaces exact case-sensitive phrases before matching; only overview labels allow 'Provisional'"

requirements-completed: [OVR-01, STA-01, STA-04, LBL-01, UI-02, UI-06, UI-08, UI-11, UI-12]
# The plan lists 17 ids; this plan is the server-render half. OVR-02, OVR-03, STA-05, HEAD-01,
# FRESH-01 and UI-07 stay unchecked until plan 02-05 (live updates of the new slots and the
# summary recount); UI-01 and UI-05 stay unchecked until plan 02-07 (browser layout at 1366 by 768,
# greyscale and keyboard evidence). Same handling as 02-01 to 02-03.

status: complete
---

# Phase 2 Plan 04: Overview page Summary

**The overview at `/`: four city cards in the fixed order, each one link to `/city/<slug>/`, with the counting summary, headline, amps, freshness, Provisional badge, estimate label, role band and a four-up grid.**

## Accomplishments

- **Tracer (e11d525):** `overview` and `city_redirect` views, routes, `overview.html`, and the tests that pin the redirects (T-02-06 to T-02-08), card states and edge values. The old `home_page` is gone; `/?category=Austin` redirects to `/city/austin/`, which redirects to `/history/?category=Austin`.
- **Summary and card details (b808923):** `ESTIMATE_LABEL`, the first-render summary from `summary_lines`, the `Current until` line (kept at full height when hidden), the Provisional badge with its exact title, the estimate label on every card including Loading.
- **Layout and nav (174ba8d):** grid (4, 2, 1 columns at 1100 and 768 px), band by role, hover on three borders only, reserved row heights, nav renamed Overview.
- The wording guard now covers 15 overview states, allows exactly `Provisional` on overview pages, and still flags lower-case `provisional` everywhere.

## Verification

- `manage.py test` (full suite with browser tests): 509 tests OK, none skipped.
- `dlrcore homepage --exclude-tag browser`: OK. `test_no_cross_city` and `test_hygiene`: OK.
- All acceptance greps of the three tasks give the counts the plan names (the `data-slot` provisional/until/until-time grep gives 3 after splitting `until-time` onto its own line).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Test expectations for word-only headlines**
- **Found during:** Task 1
- **Issue:** My first test paired a Normal-rating-in-use fixture with "Use normal rating" and an exact-normal row with "At normal rating". The server gives "At normal rating" for a fallback row and "Same as normal" for 0%; "Use normal rating" is the Data unavailable headline (covered separately).
- **Fix:** Corrected the expected strings in the test; no production change.
- **Files modified:** frontend/homepage/test_overview.py
- **Commit:** e11d525

**2. [Rule 3 - Blocking] Tamper test echoed legitimate page text**
- **Found during:** Task 1
- **Issue:** Asserting that "AUSTIN" and "austin" are absent from the page fails because the cards carry `data-city="AUSTIN"` and `/city/austin/` hrefs.
- **Fix:** The no-echo assertion runs only for values the page cannot contain by itself ("Atlantis", the SQL string, the script string).
- **Files modified:** frontend/homepage/test_overview.py
- **Commit:** e11d525

**Other adjustments (not rule-driven):** I added `.estimate-label` styling (muted colour, bottom-anchored, `padding-top` from the space scale) because the plan lists no rule for it; it uses only existing tokens.

## Known Stubs

None. Between this plan and 02-05 the unchanged `live.js` still writes the whole headline into the headline slot on a refresh (correct text, unsplit); plan 02-05 restores the split, as the plan states.

## Threat Flags

None beyond the plan's threat model; T-02-06 to T-02-09 are mitigated as planned (exact-lookup redirect targets, no request text in context, function-view 302s, no aria-label on the card link).

## Issues Encountered

- Open question Q1 (the short estimate label) stays with the Data Science owner; `ESTIMATE_LABEL` is the one place to change.
- The overview page loads `live.js`, but the script's overview behaviour (new slots, summary recount, `Current until` updates) is plan 02-05. I did not exercise the script against the overview in a browser here.

## Self-Check: PASSED

- Files exist: overview.html, test_overview.py (created); views.py, urls.py, style.css, base.html, tests.py, test_wording.py (modified).
- Commits e11d525, b808923 and 174ba8d are ancestors of HEAD.
