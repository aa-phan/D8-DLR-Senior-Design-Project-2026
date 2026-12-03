# Plan 02-03 hand-off to Aaron (software-dashboard): reads, wording and shared-file edits for the detail Phase 2

From: Allie (dashboard-detail). To: Aaron (software-dashboard). Written 2026-12-03.

Plan 02-08 of dashboard-detail (the real wiring) waits on items 1 to 3. Everything before it is built
against stubs, so nothing else of ours depends on you. Items 4 to 9 are wording, review and decisions.
This workstream edits no file named in items 1 to 4 (`datalayer.py`, `test_datalayer.py`,
`fixtures.py`, `FOUNDATION-INTERFACE.md`, the two requirement files); they are yours.

## To build (items 1 to 3 land together, with the interface doc)

### 1. `get_city_history(city_key, hours)` (D-24, user decision 2026-12-03)

- Request `city_rating` with these parameters and nothing else:
  - `select`: `valid_time,rating_amps,static_rating_amps,status,config_fingerprint,forecast_model_sha256,anomaly_model_sha256,origin`. We recommend also adding `city`, so rows can be checked against the key the way `get_city_newest` checks them (a row for another city is never returned).
  - `city=eq.<KEY>`
  - `order=valid_time.desc`
  - `limit=168`
  - no time filter at all.
- Shape: `GET city_rating?select=<columns>&city=eq.AUSTIN&order=valid_time.desc&limit=168`.
- Why: with `limit=168` and no `valid_time=gte.<start>` the request has no clock in it, so a city that is late cannot miss rows that belong in the window (RESEARCH Pitfall 2). The page draws the newest row as the right edge anyway. Rows come back newest first and the function re-sorts them ascending in Python.
- `hours` is int-checked. Any value other than 168 is treated as 168, because the cache is per city, not per window (the 24-hour view is the last 24 rows of the same 168).
- Lock and cache name `history:<KEY>`, registered in `_locks` from `CITIES` at import, next to the existing `newest:<KEY>` entries. Each city keeps its own cache, back-off and single-flight lock.
- Envelope: `CityHistory(rows: tuple, elapsed_s, db_ok, last_success_utc, never_had_data, timed_out)`, frozen dataclass like `CityNewest` and `DayAhead`.
- A key that is not one of the four cities makes no request and returns `rows=()` with `never_had_data=True`. It never raises and never returns `None`.
- Threat T-02-09: the key comes only from `CITIES`, `hours` is clamped, and no request input reaches the cache key or the query parameters.

### 2. `get_day_ahead_status()`

- Request `day_ahead_status` with `select=city,checked_at,next_target_time,upcoming_count,newest_issued_at,missing_targets,is_late` and `order=city`.
- Lock and cache name `daystatus`, registered in `_locks`.
- Envelope: `DayAheadStatus(rows_by_city: dict, elapsed_s, db_ok, last_success_utc, never_had_data, timed_out)` (city key to its status row), same shape family as `DayAhead`.

### 3. D-25 resolved per UI-SPEC Open Item 4: widen `DAY_AHEAD_SELECT` by `band_source` only

- `issued_at` is not needed: the status row's `newest_issued_at` gives the issue time. One short text column on at most 16 rows, no second read, so DATA-05 holds.
- Files you update (we do not touch them):
  - `frontend/dlrcore/datalayer.py` (`DAY_AHEAD_SELECT`, line 37)
  - `frontend/dlrcore/tests/test_datalayer.py` (`DAY_AHEAD_COLUMNS` at lines 28-31 and the request test at lines 382-386)
  - `frontend/dlrcore/tests/fixtures.py` (`day_ahead_row`, lines 22-31, add `band_source`)
  - `.planning/workstreams/software-dashboard/docs/FOUNDATION-INTERFACE.md` (lines 281-286; the `DAY_AHEAD_SELECT` sentence is at 284)
- `dlrcore/tests/test_interface_doc.py` ties the doc to the code, so items 1 to 3 and the doc change go in together.

## Wording (item 4)

### 4. D-26: DATA-04 no longer says "every 10 minutes"

Replace the 10-minute poll wording with the detail page's 2-minute poll over the shared cache (no extra database requests, DATA-05 holds):

- `.planning/workstreams/software-dashboard/docs/DASHBOARD-REQUIREMENTS.md`, line 392: today it ends "While the view is open, its page script asks Django for fresh values every 10 minutes." Suggested ending: "While the view is open, the page's 2-minute refresh asks Django again; the answer comes from the shared cache, so no extra database requests are made."
- `.planning/workstreams/software-dashboard/REQUIREMENTS.md`, DATA-04 line 97: add the same refresh wording.

Our side is done: `dashboard-detail/REQUIREMENTS.md` (DATA-04 row) and `dashboard-detail/ROADMAP.md` (a note under Phase 2's Requirements line).

## Shared files this workstream edited, for review (item 5, D-27 "told to Aaron")

All of these are in your workstream's area. Nothing is silent; please review.

Production files:

- `frontend/frontend/urls.py`: `/history/` and `/forecast/` now point at `citydetail.redirects` (301 to `/city/<slug>/`, Austin for an unknown or inexact name). Route names `history` and `forecast` still resolve.
- `frontend/frontend/settings.py`: `TEST_RUNNER = "frontend.testing.OneCardTestRunner"`.
- `frontend/frontend/testing.py` (new): the test-only URLconf (`/one-card/` plus every production route) and the runner that enables it for the whole test run.
- `frontend/homepage/views.py`: the `forecast` view, `_outlook_rows` and `FORECAST_ROW_LIMIT` removed; the `history` view and `_city_page` kept as the test vehicle.
- `frontend/homepage/templates/forecast.html`: deleted.

Shared tests:

- `frontend/dlrcore/tests/browser.py` (`ONE_CARD_URL = "/one-card/"`, `one_card_path`)
- `frontend/homepage/tests.py`, `frontend/homepage/test_overview.py`
- `frontend/dlrcore/tests/test_extreme_values.py`, `test_page_time_bound.py`, `test_wording.py` (scan count now `15 + 15 + 14`)
- `frontend/dlrcore/tests/valuematch.py` (forecast oracle and driver removed; names `ONE_CARD_PATH` itself because its independence test forbids a `dlrcore` import; `run_value_match` keeps its now-ignored `day_ahead_rows` and `day_ahead_read_window` parameters)
- `frontend/dlrcore/tests/test_valuematch.py` (the browser twin tests now check the overview and the one-card pages only; forecast-only twin tests removed; the checked-field minimums lowered from 100 to 80)
- `frontend/dlrcore/tests/test_live_browser.py` (the forecast-table scroll test removed, to be re-created for the outlook table in our plan 02-07)
- `frontend/dlrcore/tests/test_axe_vendor.py` (opens `one_card_path("Austin")`)
- `frontend/homepage/test_polish_browser.py` (Forecast page removed from `PAGES`; `ForecastPageMixin`, `ForecastShellTests`, `ForecastNoClipTests` and the forecast parts of `ShellControlTests` removed; the empty one-card state checks kept through `ONE_CARD_URL`. The nav href list and Tab order assertions keep their `/forecast/` entry on purpose.)

Deviation from D-27 (user decision 2026-12-03):

- `homepage.views.history` and `history.html` are kept, mounted only in the test URLconf at `/one-card/` (about 120 shared test references drive one card through them). `/forecast/` is fully retired.
- `homepage/static/css/style.css` is untouched: `.data-table` and `.table-wrap` are now used by the detail tables. The comment "Data table (Forecast)" at `style.css:730` is stale; fixing it is your call.
- `history.html`'s "not available on this page yet" note is now test-only text.
- `frontend/README.md`: the Pages rows for `/history/` (line 15) and `/forecast/` (line 16), and the sentence at line 9 and the run example at line 98, still describe the old pages. They should say "redirects to the detail page". Not edited by us.

## Decisions and optional follow-ups (items 6 to 9)

### 6. UI-SPEC Open Item 6: the nav after the redirects

The History and Forecast nav items both land on `/city/austin/` with no current item. Decide whether to keep, rename or remove them, and whether the redirects should add `#history` / `#outlook` (the detail sections carry those ids). The route names `history` and `forecast` must keep resolving, because `base.html` builds the links with `{% url %}`. If you change the redirect target, tell us: `citydetail/redirects.py` and `citydetail/tests/test_redirects.py` and `test_redirect_browser.py` pin the plain `/city/<slug>/` today.

### 7. Foundation wording guard

`dlrcore/tests/test_wording.py` `_DETAIL_EXEMPT` (line 213) removes every `details` element on the detail page, which will also skip our new "Show as table" disclosure. Narrow it to the `details` element with class `technical`. (We narrow our own guard in plan 02-06.)

### 8. Optional, UI-SPEC Open Item 10

Add the chart contrast pairs to `dlrcore/tests/test_contrast.py`. We pin them in `citydetail/tests/test_chart_contrast.py`.

### 9. Still open from Phase 1 (`01-03-HANDOFF.md` item 6)

A `head` block and a `scripts` block in `dlrcore/templates/dlrcore/base.html`. Until then `chart.js` also loads from the `content` block.

## Follow-ups from plan 02-02 (found while executing it)

### 10. The `value_match` management command cannot reach the one-card page

`frontend/dlrcore/management/commands/value_match.py` serves pages with the production URLconf (`frontend.urls`). There `/one-card/` is a 404 and `/history/` redirects to the detail page, while `valuematch.run_value_match` now visits `/one-card/`. One line fixes it: enable `override_settings(ROOT_URLCONF="frontend.testing")` beside the command's existing `modify_settings(ALLOWED_HOSTS=...)` (line 145). Whether a management command may use the test URLconf is your call. Until then the live command's panel checks fail against production routes; the twin tests are fine (the runner already sets that URLconf).

### 11. Browser twin tests (done on our side)

`ValueMatchTwinTests` no longer expects `forecast (<city>)` pages. Nothing for you to do, listed for the record (see `test_valuematch.py` above).

## What we need back

- Tell us when items 1 to 3 are on the branch (name the commit), so plan 02-08 can run against the real reads.
- If you change any request shape or envelope field name above, tell us before you commit.
