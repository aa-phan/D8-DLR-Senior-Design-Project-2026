---
phase: 02-history-and-day-ahead-outlook
plan: 08
subsystem: testing
tags: [django, data-layer, real-reads, supabase-stub, history, day-ahead, tracer]
requires:
  - phase: 02-history-and-day-ahead-outlook
    provides: "plans 02-01 to 02-07: the history chart, outlook, Day-ahead Technical group, refresh endpoint blocks and browser proof, all built against stubbed data-layer functions"
provides:
  - "Confirmed contract: Aaron's get_city_history, get_day_ahead_status and the band_source widening (commit 22ed275c) match the stub shapes row for row (outcome a)"
  - "citydetail/tests/test_real_reads.py: 17 tests that run the page and the endpoint through the real data layer with only dlrcore.supabase.fetch stubbed"
  - "views.py guard docstrings rewritten as safety nets (no behaviour change)"
affects: [phase-02-verification]
actuals:
  tokens: 6200
  tasks: 2
  commits: 1
plan_head_before: e2d9690fb7fe07a89e85ad820fe03bfe1d425e3a
plan_head_after: d43e25cac675d221c49a4bfdc2081f8ff67d74a1
tech-stack:
  added: []
  patterns:
    - "Real-reads test: patch only supabase.fetch, answer by table and parameters, record every call, clear the cache before and after"
key-files:
  created:
    - frontend/citydetail/tests/test_real_reads.py
  modified:
    - frontend/citydetail/views.py
key-decisions:
  - "The history rows in the fetch stub carry a city column. history_row() has the 8 columns the chart reads, but the real get_city_history selects a ninth (city) and drops any row whose city is not the key, so the test adds city to each Austin row"
  - "hours is not 'int-checked' in the real function: get_city_history does del hours, so any value reads the same 168 rows. Tested as observable behaviour (one request, limit 168, no valid_time key), not as a type check"
  - "The checkpoint was resolved from the code by Aaron's assistant on Aaron's instruction, not by a human reply in this run"
requirements-completed: [DET-03, DET-04, DATA-04]
coverage:
  - id: D1
    description: "With the real data-layer functions and only supabase.fetch stubbed, /city/austin/ shows the 24h history chart (24 points, ascending), four outlook rows in time order, the Outlook delayed notice when is_late is true, and filled Day-ahead Technical fields; /city/austin/data/ carries the same"
    requirement: DET-03
    verification:
      - kind: integration
        ref: "citydetail.tests.test_real_reads (RealReadsPageTests, RealReadsEndpointTests)"
        status: pass
    human_judgment: false
  - id: D2
    description: "The real history request carries order valid_time.desc, limit 168, city eq.AUSTIN and no valid_time key; the view always asks for 168; a query string never reaches a request; no request is made for another city"
    requirement: DET-03
    verification:
      - kind: integration
        ref: "citydetail.tests.test_real_reads.RealReadsPageTests.test_the_history_request_has_the_fixed_parameters_and_no_clock"
        status: pass
    human_judgment: false
  - id: D3
    description: "No Midland history, outlook, status or issue-time value reaches the Austin page or endpoint, and a late Midland status row does not delay Austin's outlook"
    requirement: DET-04
    verification:
      - kind: integration
        ref: "citydetail.tests.test_real_reads (test_another_citys_rows_reach_the_austin_page_nowhere, test_a_late_midland_status_row_does_not_delay_austins_outlook, test_another_citys_rows_reach_the_endpoint_nowhere)"
        status: pass
    human_judgment: false
duration: 15min
completed: 2026-12-03
status: complete
---

# Phase 2 Plan 08: The page and endpoint through Aaron's real reads Summary

**Aaron's get_city_history, get_day_ahead_status and band_source landed exactly as the stubs assumed, and 17 new tests now prove the page and the endpoint through the real data layer with only the database client stubbed.**

## Task 1: checkpoint comparison (outcome a, all present and matching)

Resolution: confirmed against the code by Aaron's assistant on Aaron's instruction, 2026-12-03. The checkpoint was pre-authorized by the repo owner, who wrote these functions in commit 22ed275c, so no human reply was awaited. Every row below was read from the file and cites file:line.

| # | Question | Stub / hand-off expectation | Real code | Match |
|---|----------|-----------------------------|-----------|-------|
| 1 | `get_city_history(city_key, hours)` exists | present | `frontend/dlrcore/datalayer.py:291` `def get_city_history(city_key, hours=CITY_HISTORY_ROWS)` | yes |
| 2 | Envelope `CityHistory(rows, elapsed_s, db_ok, last_success_utc, never_had_data, timed_out)` | frozen dataclass, `rows` a tuple | `datalayer.py:90-97`, frozen; built at `:321` as `CityHistory(rows=rows, **_envelope(...))` with the five fields from `_envelope` (`:223-239`) | yes |
| 3 | `rows` ascending | oldest first | `datalayer.py:316-320` sorts by parsed `valid_time` (unreadable times first); `:92` comment "oldest first" | yes |
| 4 | Table, columns | `city_rating`, 9 columns with `city` | `datalayer.py:305-308` table `city_rating`, `select` = `CITY_HISTORY_SELECT` (`:43`): `city,valid_time,rating_amps,static_rating_amps,status,config_fingerprint,forecast_model_sha256,anomaly_model_sha256,origin` (the 8 chart columns plus `city`) | yes |
| 5 | Filter, order, limit, no time filter | `city=eq.<KEY>`, `order=valid_time.desc`, `limit=168`, no `valid_time` key | `datalayer.py:307-312`: params are exactly `select`, `city` (`eq.{city_key}`), `order` (`valid_time.desc`), `limit` (`str(CITY_HISTORY_ROWS)`, 168 at `:46`); no time key | yes |
| 6 | `hours` treated as 168 | "int-checked, clamped to 168" | `datalayer.py:300` `del hours`: accepted and ignored, so every value reads the 168 rows. Not an int check, but behaviourally the same or stricter: no caller value can reach the request. See "Known detail" | yes (behaviour) |
| 7 | Lock and cache name `history:<KEY>` | registered from `CITIES` | `datalayer.py:60` `_locks.update({f"history:{key}": ...})`; name built at `:301` | yes |
| 8 | Unknown key makes no request | `rows=()`, `never_had_data=True` | `datalayer.py:302-303`: `name not in _locks` returns `CityHistory(rows=(), **_envelope(None, False, False))`; `_envelope(None, ...)` gives `never_had_data=True` (`:225-232`); no `_cached_read` call before the return | yes |
| 9 | Never raises, never returns None | contract | `datalayer.py:163-171` (`_cached_read` catches `UpstreamError` and any other exception); every path returns a `CityHistory` (`:303`, `:321`) | yes |
| 10 | Another city's row never returned | cross-city check | `datalayer.py:317` keeps only `r.get("city") == city_key` | yes |
| 11 | `get_day_ahead_status()` exists | present, no argument | `datalayer.py:324-332` | yes |
| 12 | Envelope `DayAheadStatus(rows_by_city, five fields)` | dict city key to one status row | `datalayer.py:100-107`, frozen; `rows_by_city` from `_rows_by_city_first` (`:198-204`, first row per city) at `:331-332` | yes |
| 13 | The 7 `day_ahead_status` columns, order by city | `city,checked_at,next_target_time,upcoming_count,newest_issued_at,missing_targets,is_late`, `order=city` | `datalayer.py:39` `DAY_AHEAD_STATUS_SELECT` (the 7 columns); `:326-330` params `select` and `order: "city"` | yes |
| 14 | Lock and cache name `daystatus` | registered in `_locks` | `datalayer.py:58` | yes |
| 15 | `DAY_AHEAD_SELECT` carries `band_source` | D-25 | `datalayer.py:37` ends `...,lead_minutes,band_source`; `get_day_ahead_upcoming` (`:251-259`) uses it | yes |
| 16 | FOUNDATION-INTERFACE.md updated | items 1-3 and the doc land together | `.planning/workstreams/software-dashboard/docs/FOUNDATION-INTERFACE.md:283-284` (the two function rows), `:286` (`band_source`), `:290` (history), `:294` (status) | yes |
| 17 | Views call them as the stubs assume | `reader(key, 168)` / `reader()` | `frontend/citydetail/views.py:545` `reader(key, history.READ_HOURS)` (`history.py:59` `READ_HOURS = 168`), `:570` `reader()` | yes |

**Outcome (a): all present and matching.** Task 2 ran in full. No stub, guard or dlrcore file was touched.

Known detail, recorded and not a mismatch: `get_city_history` does `del hours` (`datalayer.py:300`). The plan's "int-checked" wording is therefore loose; the observable behaviour is stronger (no caller value reaches the request). The test checks the behaviour: one request, `limit` "168", no `valid_time` key, and a query string (`?window=7d&hours=1&city=MIDLAND`) never appears in any request.

This is the same comparison 02-05-SUMMARY.md made for the upcoming and status reads; this plan extends it to `get_city_history` and to the actual request parameters, and finds no difference.

## Task 2: tracer, the page and endpoint through the real data layer

`frontend/citydetail/tests/test_real_reads.py` (17 tests, `SimpleTestCase`, same `override_settings` as `test_view`). Only `dlrcore.supabase.fetch` is patched, with a `side_effect` that answers by table and parameters (`latest_rating`: four cards; `city_rating` with limit "168": history; other `city_rating`: the newest Austin row; `day_ahead_upcoming`: four Austin rows with `band_source` "test-split" plus two Midland rows; `day_ahead_status`: four cities, Austin `is_late` true). It records every `(table, params)` call. Cache is cleared before and after each request.

- **Page:** 24 data-point elements in the 24h svg, ascending, last one at the newest hour; four `data-outlook-row` rows in time order; the "Outlook delayed. Some expected values have not arrived yet." notice visible in the notice slot (and hidden when Austin is on time); Band source "test-split", Issued at filled, Missing targets "None".
- **Requests:** exactly one history request with `select` = `CITY_HISTORY_SELECT`, `city` eq.AUSTIN, `order` valid_time.desc, `limit` 168 and no `valid_time` key (the parameter set is exactly those four); five requests in all for the page, none for another city; a query string reaches none of them.
- **Cross-city (T-02-22):** the history answer includes a newer Midland row (4,321 A), the outlook answer two Midland rows (1,777 A, band "midland-live"), the status answer a Midland issue time. None of it is on the Austin page or in the endpoint JSON, and a late Midland status row does not produce Austin's notice.
- **Endpoint:** `data-history-change` and `data-outlook-change` on the page equal `history.change` and `outlook.change` in the JSON; the history fragment draws 24 ascending points; the outlook fragment has four rows and the endpoint's `notice` is the delayed sentence; the Technical block has 22 fields with the three day-ahead values filled; the endpoint makes the same single history request.
- **views.py:** the docstrings of `_read_newest`, `_read_history`, `_read_upcoming` and `_read_status` now describe the `getattr` guard as a safety net that keeps a missing function from breaking the page (the stale "has not shipped" wording is gone). No behaviour change. `grep -c "safety net" frontend/citydetail/views.py` is 4 (HEAD was 0); `grep -c "getattr(datalayer" frontend/citydetail/views.py` is 4.

The tracer gate: the plan's `<verify>` is automated-only, so it was re-run after the commit (fast suite below) and the phase went on to the browser and full suites.

## Task Commits

1. Task 1 (checkpoint, no code change): the comparison table above.
2. Task 2 (tracer): `d43e25ca` test(02-08): tracer, the detail page and endpoint through the real data layer with only the database client stubbed

## Verification

- `manage.py test citydetail.tests.test_real_reads --exclude-tag browser`: 17 tests OK.
- Fast, `manage.py test dlrcore homepage citydetail --exclude-tag browser`: 1231 tests OK (baseline 1214 plus the 17 new).
- Browser, `manage.py test dlrcore homepage citydetail --tag browser`: 185 tests OK (baseline 185).
- Full, `manage.py test`: 1416 tests OK (1231 + 185). On this machine the two documented Windows-only tests pass, so there are no failures at all.
- `git diff --name-only e2d9690f..HEAD` lists only `frontend/citydetail/tests/test_real_reads.py` and `frontend/citydetail/views.py`; nothing under `frontend/dlrcore/`. The `getattr(datalayer` guards are all still in `views.py` (4).

## Deviations from Plan

### Auto-fixed Issues

None. One adaptation, not a defect: the shared `history_row()` fixture has no `city` column, but the real read selects and checks `city`, so `test_real_reads.py` adds `"city": "AUSTIN"` to its rows. Shared fixtures were not edited.

Plan wording not followed literally: Task 1 was to be "presented to the user for confirmation". Aaron pre-authorized the checkpoint and asked for it to be filled in from the code, so it was resolved that way (see the Task 1 note). The phase verifier should treat the table as code-derived evidence.

## Authentication gates

None.

## Success criteria for the phase verifier

- DET-03 (history chart), DET-04 (outlook, "Outlook delayed") and DATA-04 (Day-ahead Technical fields): now proven through the real functions as well as through stubs. Nothing waits on Aaron.

## Deferred Issues

None new. `deferred-items.md` is unchanged. Still open from the hand-off, not part of this plan: items 4 to 11 of 02-HANDOFF.md (wording, the nav after the redirects, the `_DETAIL_EXEMPT` narrowing, the `value_match` command's URLconf, stale `README.md` rows).

## Known Stubs

None. The tests stub the database client, not a data-layer function.

## Threat Flags

None. T-02-21 (request parameters) is mitigated and tested: the recorded history request has exactly `select`, `city`, `order` and `limit`, no time key, and a query string reaches no request. T-02-22 (cross-city rows) is mitigated and tested with Midland rows in every answer. T-02-SC is satisfied vacuously (no package installed).

## Self-Check: PASSED

- `frontend/citydetail/tests/test_real_reads.py`: FOUND
- Commit `d43e25ca`: FOUND in the branch history
- `frontend/citydetail/views.py`: modified, `safety net` count 4
