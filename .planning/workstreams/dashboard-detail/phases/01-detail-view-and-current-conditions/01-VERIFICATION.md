---
phase: 01-detail-view-and-current-conditions
verified: 2026-12-02T20:00:00Z
status: human_needed
score: 6/7 must-haves verified
covered_files:
  - ".planning/workstreams/dashboard-detail/phases/01-detail-view-and-current-conditions/01-01-PLAN.md"
  - ".planning/workstreams/dashboard-detail/phases/01-detail-view-and-current-conditions/01-01-SUMMARY.md"
  - ".planning/workstreams/dashboard-detail/phases/01-detail-view-and-current-conditions/01-02-PLAN.md"
  - ".planning/workstreams/dashboard-detail/phases/01-detail-view-and-current-conditions/01-02-SUMMARY.md"
  - ".planning/workstreams/dashboard-detail/phases/01-detail-view-and-current-conditions/01-03-PLAN.md"
  - ".planning/workstreams/dashboard-detail/phases/01-detail-view-and-current-conditions/01-03-SUMMARY.md"
  - "frontend/citydetail/apps.py"
  - "frontend/citydetail/formatting.py"
  - "frontend/citydetail/static/citydetail/detail.css"
  - "frontend/citydetail/static/citydetail/detail.js"
  - "frontend/citydetail/templates/citydetail/_about.html"
  - "frontend/citydetail/templates/citydetail/_drivers.html"
  - "frontend/citydetail/templates/citydetail/_forecast.html"
  - "frontend/citydetail/templates/citydetail/_note_slot.html"
  - "frontend/citydetail/templates/citydetail/_technical.html"
  - "frontend/citydetail/templates/citydetail/detail.html"
  - "frontend/citydetail/urls.py"
  - "frontend/citydetail/views.py"
  - "frontend/frontend/settings.py"
  - "frontend/frontend/urls.py"
covered_digest: "v4:sha256:2de7e92cb6e829f96542e73748105e11f397fef27d3f36bafd59060fce15d22d"
behavior_unverified: 0
overrides_applied: 0
human_verification:
  - test: "Open /city/<slug>/ for a city whose rating_basis is very long (or inject one), set browser zoom to 200% at 1366 px wide."
    expected: "About this rating wraps inside the 640 px column; no horizontal scrollbar; text never truncated."
    why_human: "Plan truth tagged backstop (UI-SPEC E3). No test exercises it; detail.css has white-space: pre-wrap and overflow-wrap: anywhere, which is presence only."
  - test: "At 390x844, open Technical details on a populated city."
    expected: "Label and value stack; the page scrolls vertically only."
    why_human: "Backstop truth (UI-SPEC E4). A browser test proves there is no horizontal overflow at 390 px with the section open, but not the stacked label/value layout."
  - test: "Against the live read-only key, open one city's overview card and its detail page side by side."
    expected: "Same state, headline and freshness; drivers, forecast, rating_basis and the 19 fields match the city_rating newest row."
    why_human: "Every automated check stubs dlrcore.supabase.fetch or get_city_newest. No test touches the real database (01-VALIDATION.md Manual-Only)."
  - test: "Install Playwright Chromium and run python manage.py test citydetail.tests.test_detail_browser."
    expected: "20 tests pass (they skip here without Chromium)."
    why_human: "Environmental. The verifier reproduced 20/20 only through a scratch Edge launcher (channel=msedge)."
---

# Phase 1: Detail view and current conditions Verification Report

**Phase Goal:** From a city card, the operator opens a page that explains why the rating is what it is, what the next hour looks like, and where the number comes from.
**Verified:** 2026-12-02
**Status:** human_needed
**Re-verification:** No, initial verification

All five roadmap success criteria hold in the code. No gap blocks the goal. The status is human_needed because one backstop truth (long-text wrapping at 200% zoom) has no test and nothing has been run against a live database.

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | SC1: the page opens with the same state, headline and freshness as the city's card, via the shared state rules | VERIFIED | `views.py:379-389` `_read_card` builds the entry exactly as `homepage/views.py` does (`get_latest_ratings` -> `build_payload`). `detail.html:12` includes the shared `dlrcore/_city_panel.html`, and `live=True` brings in `live.js` from `base.html:29`. A spot-check render gave exactly one `data-city` element. |
| 2 | SC2: drivers in °F, mph and W/m² with their fixed explanations; empty readings show "No weather reading" and no zeros | VERIFIED | `views.py:42-47, 220-241` hold the verbatim DASHBOARD-REQUIREMENTS copy. `formatting.py` converts with Decimal ROUND_HALF_UP and returns None for missing, non-finite or bool input. `_drivers.html` renders "No weather reading" per driver, and one line when all three are missing. Tests in `test_view.py:160-195` pass. |
| 3 | SC3: forecast text follows `forecast_status`; no number for cold_start or failed | VERIFIED | `views.py:244-287`. `cold_start` and `failed`/NULL/empty/partial-ok branches return before any `amps_display` call and set `percent_line=None`. The fixed safety note is always present. `test_view.py:196-237` pass. |
| 4 | SC4: "About this rating" equals the newest row's `rating_basis` character for character; Technical details is collapsed and lists 19 fields | VERIFIED | Spot-check with a basis containing `<b>`, `&`, quotes, a degree sign, newlines and double spaces: the HTML-unescaped slot text equalled the input exactly. `_technical.html` renders `<details>` with no `open` attribute and 19 `technical-field` rows; `_TECHNICAL_GROUPS` totals 7+2+4+2+4 = 19 and matches the DET-06 table minus the Phase 2 Day-ahead group (D-07). |
| 5 | SC5: the page reads the city's newest `city_rating` row through the shared layer and refreshes by a 2-minute poll keyed on a `valid_time` change | VERIFIED | `views.py` reads only `datalayer.get_city_newest(key)`; the real function (`datalayer.py:225-251`) queries `city=eq.<KEY>&order=valid_time.desc&limit=1` with the 32-column select. The endpoint returns `refresh_after_s=120` (floored at 60) and an opaque `valid_time`. `detail.js` rewrites only when `valid_time` or the time line changes, with an inFlight guard, a 10 s abort, and stop-when-hidden. I ran the 20 browser tests through a scratch Edge launcher: 20/20 OK. |
| 6 | Plan truth: `/city/<slug>/` is served by citydetail under the unchanged URL name `city`; unknown slug is 200 with no card; no foundation file edited by this workstream | VERIFIED | `frontend/frontend/urls.py` has `path("city/", include("citydetail.urls"))` and no `city_redirect`; `'citydetail'` is in `settings.py:103`. Spot-check: GET `/city/austin/` 200, `/city/atlantis/` 200, POST to the data endpoint 405, home page links to `/city/austin/`. Changes under `dlrcore/` and `homepage/` since this workstream's last commit come from Aaron's `23141e9`/merge, not from plans 01-03. |
| 7 | Plan truth (backstop): a long `rating_basis` wraps inside the 640 px column with no horizontal scroll at 200% zoom (UI-SPEC E3) | UNCERTAIN | `detail.css:159-160` sets `white-space: pre-wrap; overflow-wrap: anywhere`, but no test or observation covers it. Backstop truths abstain without direct evidence; routed to human verification. |

**Score:** 6/7 truths verified (0 behavior-unverified; 1 uncertain)

The behavior-dependent truths in SC5 (update in place, open/closed state survives, no requests while hidden, nothing blinks) are VERIFIED on a passing behavioral test, not on presence. I ran the whole `test_detail_browser` suite myself.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `frontend/citydetail/views.py` (576 lines) | page view, endpoint, shared composer | VERIFIED | Substantive, wired, data flows from `get_city_newest` and `get_latest_ratings` |
| `frontend/citydetail/formatting.py` | °F, mph, W/m², UTC primitives | VERIFIED | No `strftime`; used by views |
| `frontend/citydetail/urls.py` | routes under name `city`, `city_data` | VERIFIED | Included from the project URLconf |
| `frontend/citydetail/templates/citydetail/*.html` (6) | page and sections | VERIFIED | Auto-escaped, no `|safe` |
| `frontend/citydetail/static/citydetail/detail.js` (426 lines) | poller | VERIFIED | `textContent` only; no `innerHTML`, `setInterval`, `Date`, `reload`, `.focus(` outside comments |
| `frontend/citydetail/static/citydetail/detail.css` | tokenised stylesheet | VERIFIED | Linked at the top of `content` (base.html has no head block) |
| `frontend/citydetail/tests/` (11 modules) | fixtures, guards, endpoint, static, browser | VERIFIED | 113 non-browser tests green; 20 browser tests green under Edge |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `views.py` | `dlrcore.states.key_for_slug` | slug to key | WIRED | Unknown slug returns None, no-card page |
| `views.py` | `dlrcore.payload.build_payload` / `banner_for` | card entry | WIRED | `_read_card`, `city_detail` |
| `views.py` | `dlrcore.datalayer.get_city_newest` | detail read | WIRED | Via `_read_newest`; real function exists and the envelope matches |
| `detail.html` | `dlrcore/base.html`, `_city_panel.html` | extends and include | WIRED | One `data-city` on a known page |
| `detail.js` | `city_detail_data` | `fetch(data-detail-url)` | WIRED | Browser tests exercise it |
| `frontend/urls.py` | `citydetail.urls` | include at `city/` | WIRED | `reverse('city')` resolves to `/city/<slug>/` |

### Data-Flow Trace (Level 4)

| Artifact | Data variable | Source | Real data | Status |
|----------|---------------|--------|-----------|--------|
| Drivers, forecast, about, technical sections | `row` | `get_city_newest` -> `supabase.fetch("city_rating", city=eq.KEY, limit=1)` | Yes (stubbed at `supabase.fetch` in my spot-check; row values appeared in the page and the JSON) | FLOWING |
| Card top | `entry` | `get_latest_ratings` -> `build_payload` | Yes | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| App tests | `python manage.py test citydetail --exclude-tag browser` | 113 tests OK | PASS |
| Browser tests under Edge | scratch launcher in the scratchpad adding `channel="msedge"`, no repo edit | 20/20 OK | PASS |
| End-to-end render with the real data layer and `supabase.fetch` patched | script in the scratchpad | 200, 1 `data-city`, basis round-trips, `<details>` not open, 19 fields, JSON `schema=1`, `refresh_after_s=120`, `available=true`; POST 405; `/city/atlantis/` 200 | PASS |
| Browser tests in the default environment | `manage.py test citydetail --tag browser` | 5 classes skipped (no Chromium) | SKIP (environmental) |

### Probe Execution

Step 7c: SKIPPED. No `probe-*.sh` is declared by any plan or exists for this phase.

### Requirements Coverage

| Requirement | Source plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| DET-01 | 01-01 | Three drivers with fixed explanations | SATISFIED | SC2; reason first in Normal-in-use (`test_view.py:183`) |
| DET-02 | 01-01 | Next-hour forecast by `forecast_status` | SATISFIED | SC3 |
| DET-05 | 01-01 | About this rating = `rating_basis` | SATISFIED | SC4 |
| DET-06 | 01-01 | Technical details, collapsed, 19 fields (D-07) | SATISFIED | SC4 |
| DATA-03 | 01-02, 01-03 | Read the city's newest row; refresh in step with the overview | SATISFIED | SC5, as reworded by D-05 (2-minute poll on `valid_time` instead of 10 minutes) |

All five IDs in the plans' frontmatter appear in `REQUIREMENTS.md` mapped to Phase 1. No orphaned requirements: DET-03, DET-04, DATA-04, UI-09 and UI-10 map to Phase 2.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `views.py` | 324-325 | An unparseable but truthy `valid_time` raises AttributeError (review WR-01) | Warning | Only on a malformed database value; the real column is a timestamp. No must-have breaks. |
| `views.py` | 91, 126-134 | An empty `alerts` list renders as "No data" (WR-02) | Warning | Misstates a healthy value in Technical details; it is still a displayed field. |
| `views.py` | 149-170 | Numeric helpers lack the finite/magnitude guard (WR-03) | Warning | Robustness only. |
| `views.py` | 414-426 | `_read_newest` guard is dead code with a stale docstring (WR-04, IN-01) | Warning | Harmless; a deliberate cleanup. |
| `templates/_*.html`, `detail.js` | n/a | No loading shell, no `aria-busy` (UI-REVIEW UI-13) | Warning | Not in any plan truth. The server renders the page complete. |
| `detail.css` | n/a | No `summary:focus-visible` ring; type tokens differ from the UI-SPEC (UI-REVIEW) | Warning | Advisory; not a must-have. |

None of these is a TBD/FIXME/XXX marker (grep found none) or a stub. They stay `open` in `01-REVIEW-DISPOSITION.md` and are not blockers.

### Human Verification Required

1. **Long text at 200% zoom.** Test: a very long `rating_basis` at 200% zoom, 1366 px wide. Expected: it wraps inside the 640 px column with no horizontal scroll. Why human: backstop truth E3, no test.
2. **Technical details at 390x844.** Test: open the section. Expected: label and value stack, vertical scroll only. Why human: backstop truth E4; only overflow is tested.
3. **Live-key comparison.** Test: compare an overview card with its detail page using the real read-only key. Expected: values match. Why human: every automated check stubs the database.
4. **Chromium run.** Test: `playwright install chromium`, then the browser suite. Expected: 20 pass. Why human: environmental; reproduced here only under Edge.

### Gaps Summary

There are no gaps. The route, the five sections, the endpoint and the poller exist, are wired, and carry data. The 113 non-browser tests pass, and the 20 browser tests pass in my own Edge run. The phase is held at human_needed by the four items above. The open review warnings (WR-01 to WR-04), the UI-REVIEW fixes and optional hand-off item 6 do not break any must-have.

Documentation drift for the owners to reconcile: `software-dashboard/REQUIREMENTS.md` DATA-03 still says "every 10 minutes", and `DASHBOARD-REQUIREMENTS.md` DET-06 still says "22 fields". Both were reworded by D-05 and D-07 in this workstream's ROADMAP and are Aaron's edits.

---

_Verified: 2026-12-02_
_Verifier: Claude (gsd-verifier)_
