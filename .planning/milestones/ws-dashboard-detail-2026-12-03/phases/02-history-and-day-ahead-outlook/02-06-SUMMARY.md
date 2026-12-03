---
phase: 02-history-and-day-ahead-outlook
plan: 06
subsystem: api
tags: [django, endpoint, json-fragments, concurrency, threadpool, ui-18, wording-guard, xss]
requires:
  - phase: 02-history-and-day-ahead-outlook
    provides: "plans 02-04 and 02-05: _compose_history, _compose_outlook, the _history_body / _history_tables / _outlook_body include templates, the shared fakes; 02-01 owner decision OI-2 (markup swap APPROVED)"
provides:
  - "/city/<slug>/data/ (schema 1) carries additive history and outlook blocks: opaque change value, finished time line, captions or notice and label flags, and server-rendered fragments from the page's own include templates"
  - "views.history_change, views.outlook_change; data-history-change and data-outlook-change on the page, equal to the endpoint's values for the same reads"
  - "views._detail_reads(key): the five guarded reads in one ThreadPoolExecutor(max_workers=5), shared by city_detail and city_detail_data"
  - "test_page_time.py: UI-18 timing and concurrency proof for the detail page and endpoint"
  - "Wording guard scanning every history and outlook state on the page and in the fragments; Show as table disclosure no longer exempt"
affects: [02-07, 02-08]
actuals:
  tokens: 15889
  tasks: 3
  commits: 4
plan_head_before: 58a354b82a20896a1137447dfb84998f6adca0b0
plan_head_after: a756199b5d02219d49647131d5ec947266f75fe0
tech-stack:
  added: []
  patterns:
    - "One composer per section (_compose_history, _compose_outlook) stamps its own change value, so page and endpoint cannot disagree"
    - "Fragments are render_to_string of the same includes the page renders, autoescaped, never built by hand"
    - "Concurrent reads through module globals so tests can patch each helper"
key-files:
  created:
    - frontend/citydetail/tests/test_page_time.py
  modified:
    - frontend/citydetail/views.py
    - frontend/citydetail/templates/citydetail/_history.html
    - frontend/citydetail/templates/citydetail/_outlook.html
    - frontend/citydetail/tests/test_endpoint.py
    - frontend/citydetail/tests/test_wording.py
    - frontend/citydetail/tests/test_no_secret_in_output.py
    - frontend/citydetail/tests/test_missing_reader.py
key-decisions:
  - "The change value always starts with the section state, so unavailable is the string 'unavailable||' (history) and 'unavailable|||||' (outlook), not '': data parts are empty, the state part is not. An unknown slug is the only case with change ''"
  - "history_change = state|newest valid_time|time line; outlook_change = state|newest issue time|late flag|row count|first row valid_time|time line. _compose_outlook adds issued_at, is_late and change to the composed dict (outlook.py untouched)"
  - "Endpoint history fragments are always rendered with the default 24h window selected; the script re-applies the visitor's window after a swap (UI-SPEC Refresh rule 4)"
  - "history.captions is always an object with both keys ('24h', '7d'), values None when there are none; history.fragments.tables is '' outside the chart state; fragments is None only for an unknown slug"
  - "detail_get in test_wording.py stubs all four detail reads (Pitfall 13) and the state table NEW_SECTION_STATES is shared by the wording and no-secret guards"
requirements-completed: [DATA-04, DET-03, DET-04]
coverage:
  - id: D1
    description: "Endpoint carries history and outlook blocks with finished fragments equal to the page's, and change values that move only when their section's data moves"
    requirement: DATA-04
    verification:
      - kind: integration
        ref: "citydetail.tests.test_endpoint.HistoryOutlookBlockTests"
        status: pass
    human_judgment: false
  - id: D2
    description: "The five reads run concurrently: page and endpoint answer in about one read's time, and inside 5 s against a trickling or silent database"
    requirement: DET-03
    verification:
      - kind: integration
        ref: "citydetail.tests.test_page_time"
        status: pass
    human_judgment: false
  - id: D3
    description: "Wording, no-secret, missing-reader and fragment-safety guards cover every new state and fragment; payload below 400,000 bytes"
    requirement: DET-04
    verification:
      - kind: integration
        ref: "citydetail.tests.test_wording.NewSectionWordingTests / NewSectionGuardCanFailTests"
        status: pass
      - kind: integration
        ref: "citydetail.tests.test_endpoint.FragmentSafetyTests / PayloadBudgetTests"
        status: pass
      - kind: integration
        ref: "citydetail.tests.test_missing_reader.MissingHistoryAndOutlookReaderTests"
        status: pass
    human_judgment: false
duration: 57min
completed: 2026-12-03
status: complete
---

# Phase 2 Plan 06: Endpoint history and outlook, concurrent reads, extended guards Summary

**The 2-minute refresh endpoint now carries finished history and outlook fragments with opaque change values that equal the page's, the page and endpoint run their five reads at the same time (17.5 s serial against a trickling database became under 5 s), and every new state and fragment is covered by the wording, no-secret, missing-reader and fragment-safety guards.**

## Accomplishments

- **Tracer (Task 1, b511901):** `history` and `outlook` blocks added to the schema-1 body (still version 1, KEYS updated by exact set equality). Each block's fragments are `render_to_string` of the page's own includes. OI-2 was checked first in 02-01-SUMMARY.md: APPROVED. The tracer gate re-ran the verify command (40 endpoint tests, then the whole citydetail suite, 328 OK) before expanding.
- **Concurrent reads (Task 2, RED c16d18f, GREEN eb64c2c):** `_detail_reads(key)` submits the card, newest, history, upcoming and status helpers to a 5-worker pool used as a context manager. RED measured 5.0 s with 1 s sleeping helpers and 15 to 17.5 s against the slow local database; GREEN passes all ten tests (12 s, mostly the deliberate slow-database waits).
- **Guards (Task 3, a756199):** the wording exemption is now `details.technical` only, so the Show as table disclosure is scanned. 16 new states are scanned on the page and in the three fragments plus the time lines, notices and captions. Fragment safety is tested with script-like text in every database text column. Payload and missing-reader cases are covered.

## Measured payload

`/city/austin/data/` for a full 168-row history plus four outlook rows: **232,574 bytes** (budget 400,000; 58 percent). `PAYLOAD_BYTES` is printed by `PayloadBudgetTests`. The hostile-text body is also under budget.

## Verification

- `python manage.py test dlrcore homepage citydetail --exclude-tag browser`: **1196 tests OK** (baseline 1150; +46). No Windows-only failures on this machine.
- `python manage.py test dlrcore homepage citydetail --tag browser`: **158 tests OK** (the existing Phase 1 poller ignores the new keys).
- Source assertions: `grep -c '"history",' test_endpoint.py` 3; `grep -c "data-history-change" _history.html` 1; `grep -c "ThreadPoolExecutor" views.py` 2; `grep -c "def test_show_as_table_disclosure_is_scanned" test_wording.py` 1.
- No file under `frontend/dlrcore/` or `frontend/homepage/` was touched.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Phase 1 test asserted the views call `_read_card(` directly**
- **Found during:** Task 2
- **Issue:** `SharedComposerTests.test_both_views_call_the_same_composer` asserted both view sources contain `_read_card(`; after the concurrent helper they call `_detail_reads(`.
- **Fix:** it now asserts `_compose_sections(` and `_detail_reads(` in both views and that `_detail_reads` calls `_read_card`. Not loosened: the same sharing guarantee, one level up.
- **Files modified:** frontend/citydetail/tests/test_endpoint.py
- **Commit:** eb64c2c

**2. [Rule 3 - Blocking] `detail_get` extended in Task 1, not Task 3**
- **Issue:** the page-vs-endpoint equality test in the tracer needs the page rendered with history and day-ahead reads stubbed, which the plan placed in Task 3.
- **Fix:** `detail_get` takes `history`, `upcoming` and `status` from Task 1 on; Task 3 added the states and guards.
- **Commit:** b511901

**3. [Interpretation] "empty change values" in the missing-reader action**
- The must_haves say the change value combines the section state, so an unavailable section's value is the state alone (`unavailable` followed by empty parts), not `""`. The missing-reader test asserts every data part is empty. Only an unknown slug has `change == ""`.

**4. [Test correction] one of my own fragment-safety tests was too broad**
- A first draft scanned every string leaf in the body, including the plain-text Technical values (which legitimately carry script-like text and are written with textContent). Narrowed to the history and outlook blocks, the only markup paths.

**Total deviations:** 4, none changing scope.

## Deferred Issues

None new.

## Notes for 02-07 (the script)

- Block shapes (all leaves are string, bool or null):
  - `history`: `{change, time_line, captions: {"24h","7d"}, switch_hidden, tables_hidden, fragments: {body, tables}}`
  - `outlook`: `{change, time_line, label_hidden, notice, fragments: {body}}`
- `fragments` is `null` only for an unknown slug (change is `""`). For a known slug both history fragments are strings; `tables` is `""` outside the chart state and `body` is the state markup (loading, unavailable or empty block). Treat an empty string as "clear the region".
- `captions` is always an object with both keys, values `null` when no chart. The page renders the two caption paragraphs only in the chart state; when `captions` are null the script should hide them.
- The history fragments are rendered with the 24h window visible; the script must re-apply the visitor's chosen window (hidden attributes on `[data-history-window]` elements) after a swap.
- Page attribute names: `data-history-change` on `section[data-detail-section="history"]`, `data-outlook-change` on `section[data-detail-section="outlook"]`. HTML-decoded attribute value equals the endpoint's string exactly.
- Change values are compared only, never parsed. A revised row with an unchanged newest `valid_time` and time line does not change `history.change` (as the plan specifies); the outlook value moves when the row count or first row's time moves.
- The Technical values (band source, missing targets) are plain text for textContent; do not insert them as markup.
- Fragment refusal rule the tests enforce on the server side: no script, iframe, object, embed, no `on*` attribute, no `javascript:` URL. The script's own refusal must match (`FragmentSafetyTests` has a reusable checker, `unsafe_in`).
- The page reads are concurrent now: patching `citydetail.views._read_*` or `dlrcore.datalayer.get_*` works from any thread.

## Known Stubs

None.

## Threat Flags

None. T-02-14 mitigated and tested (autoescaped includes only, script-like text in every column). T-02-15 mitigated (leaks_in over all 16 new states, page and endpoint). T-02-16 mitigated (232,574 bytes; pool capped at 5 and released). T-02-17 mitigated (query string test).

## Self-Check: PASSED
