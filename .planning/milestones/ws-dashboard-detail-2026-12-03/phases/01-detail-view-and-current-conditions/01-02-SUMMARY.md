---
phase: 01-detail-view-and-current-conditions
plan: 02
subsystem: ui
tags: [django, json-endpoint, plain-javascript, polling, playwright, citydetail]

requires:
  - phase: 01-detail-view-and-current-conditions/01
    provides: citydetail app, finished-string sections builder, data-detail-* hooks, foundation guards
  - phase: software-dashboard/01 (dlrcore foundation)
    provides: key_for_slug, payload/banner builders, shared card, PlaywrightTestCase, live.js lifecycle pattern
provides:
  - "GET /city/<slug>/data/ (schema 1): finished display strings, whole-second refresh_after_s, opaque valid_time"
  - "One shared server-side composer (_read_card + _compose_sections) used by the page and the endpoint"
  - "detail.js: plain-JS poller that rewrites the four sections in place, keeping the <details> element"
  - "Endpoint tests, detail.js static guard, and 20 Playwright browser tests"
affects: [01-03 (wiring into INSTALLED_APPS and frontend/urls.py, get_city_newest checkpoint)]

actuals:
  tokens: 22799   # chars/4 over the 8 files changed (frontend/ only)
  tasks: 3
  commits: 3      # MEASURED: git rev-list --count e8302a4..HEAD (task commits only; summary commit follows)
plan_head_before: e8302a44d32b396d729a9da15b4f49c9d95a8838
plan_head_after: 8c3b317ae35b21a3049d484ae9006fb279f93674

tech-stack:
  added: []
  patterns:
    - "Page and endpoint share one composer, so wording lives in one place (asserted by source test)"
    - "Script builds DOM from the JSON with createElement + textContent, off-page, then swaps all four bodies in together"
    - "Native <details> contents are rewritten, never the element, so open/closed state survives"
    - "Browser tests mount the app via citydetail/tests/urls.py + override_settings and drive polls with the fake clock"

key-files:
  created:
    - frontend/citydetail/static/citydetail/detail.js
    - frontend/citydetail/tests/test_endpoint.py
    - frontend/citydetail/tests/test_script_static.py
    - frontend/citydetail/tests/test_detail_browser.py
  modified:
    - frontend/citydetail/views.py
    - frontend/citydetail/templates/citydetail/detail.html
    - frontend/citydetail/tests/test_view.py
    - frontend/citydetail/tests/test_no_secret_in_output.py

key-decisions:
  - "Endpoint field names (D-04, Claude's discretion): schema, refresh_after_s, valid_time, available, note, unavailable_text, details_time, missing{mark,label}, drivers{reason_label,reasons,weather_label,no_weather,rows[{name,value,explanation,note}]}, forecast{line,percent_line,note}, about, technical[{name,note,fields[{label,column,column_label,value}]}]"
  - "Every label the script would otherwise need ('Reason', 'Weather at that time', 'No weather reading', the missing-value dash and 'No data') is sent by the server, so detail.js holds no wording"
  - "Rewrite gate is the opaque valid_time OR a changed finished time line (see Deviations 2); the note slot follows the server on every answer"
  - "Unknown slug on the data endpoint is HTTP 200 with available=false and no database read"

patterns-established:
  - "data_get(client, ...) in test_endpoint is the shared helper for any test that calls the data endpoint with both reads stubbed"

requirements-completed: [DATA-03]

coverage:
  - id: D1
    description: "Data endpoint returns finished strings, whole-second refresh_after_s (>= 60) and an opaque valid_time; GET-only (405 otherwise) and never_cache"
    requirement: "DATA-03"
    verification:
      - kind: unit
        ref: "citydetail/tests/test_endpoint.py#DetailEndpointContractTests, #DetailEndpointMethodAndLeakTests"
        status: pass
    human_judgment: false
  - id: D2
    description: "Page and endpoint share one composer and emit identical section strings; wording literals live in one place"
    verification:
      - kind: unit
        ref: "citydetail/tests/test_endpoint.py#SharedComposerTests, #PageAndEndpointAgreeTests"
        status: pass
    human_judgment: false
  - id: D3
    description: "Never-succeeded detail read gives available=false with the 'Details unavailable' notice; a detail-only failure keeps values, switches to 'Details as of' and carries the refresh note; the card banner does not fire"
    verification:
      - kind: unit
        ref: "citydetail/tests/test_endpoint.py#DetailEndpointStateTests"
        status: pass
      - kind: integration
        ref: "citydetail/tests/test_detail_browser.py#StateChangeTests"
        status: pass
    human_judgment: false
  - id: D4
    description: "Endpoint leaks no key or host in any state, including 405 and unknown slug"
    verification:
      - kind: unit
        ref: "citydetail/tests/test_endpoint.py#DetailEndpointMethodAndLeakTests; test_no_secret_in_output.py"
        status: pass
    human_judgment: false
  - id: D5
    description: "detail.js static guard: shared forbidden-token table absent, required tokens present, lifecycle constants (ABORT_MS<=10000, floor 60, default 120), chained timer, no wording, no number formatting"
    verification:
      - kind: unit
        ref: "citydetail/tests/test_script_static.py"
        status: pass
    human_judgment: false
  - id: D6
    description: "Poll rewrites sections in place only on a changed valid_time; Technical details keeps its element and open state; reload returns it collapsed; nothing scrolls, moves focus, animates or opens a dialog; polling stops while hidden and fetches at once on visible/pageshow-persisted"
    requirement: "DATA-03"
    verification:
      - kind: e2e
        ref: "citydetail/tests/test_detail_browser.py (20 tests, run under local Edge via a scratch launcher; skips cleanly where Playwright Chromium is absent)"
        status: pass
    human_judgment: false

duration: ~12min
completed: 2026-12-02
status: complete
---

# Phase 1 Plan 02: Detail Refresh Endpoint and Poller Summary

**JSON endpoint carrying finished display strings plus an opaque valid_time, and a plain-JS poller (live.js lifecycle) that rewrites the four detail sections in place while keeping Technical details open or closed as the user left it.**

## Performance

- **Duration:** ~12 min
- **Started:** 2026-12-02T03:05Z
- **Completed:** 2026-12-02
- **Tasks:** 3 of 3
- **Files:** 4 created, 4 modified (all under `frontend/citydetail/`); nothing under `frontend/dlrcore/` or `frontend/homepage/` touched

## Accomplishments

- Tracer: `GET /city/<slug>/data/` resolves end to end. The page and the endpoint now call one `_read_card` + `_compose_sections` pair, so a string cannot differ between them. The tracer gate (re-run of the automated verify, `human_verify_mode=end-of-phase`) passed before expansion.
- Endpoint contract: finished strings and two whole-second integers only (`schema`, `refresh_after_s`), `refresh_after_s` from `DLR_REFRESH_S` floored at 60, `valid_time` opaque, `@require_GET` + `@never_cache`, 200 with `available=false` for an unknown slug (no reads).
- `detail.js` (about 14 KB, plain JS): chained `setTimeout`, one in flight, 10 s abort, 60 s floor, silent on failure, stops while hidden, fetches at once on visible and on `pageshow` persisted. DOM is built with `createElement`/`textContent` into fragments, and all four bodies are swapped in together only after every build succeeded.
- Technical details: only the inner `.technical-body` is rewritten, so the same `<details>` element stays open. The browser test asserts element identity and `open` across a poll.
- 20 browser tests pass against a real Chromium-family browser; a deliberate mutation (gate disabled) was caught by the unchanged-hour test, then reverted.

## Task Commits

1. **Task 1: JSON endpoint, shared composer (tracer)** - `a5d4904` (feat)
2. **Task 2: detail.js poller + static guard + template hooks** - `6272a63` (feat)
3. **Task 3: Browser tests** - `8c3b317` (test)

**Plan metadata:** recorded in the `docs(01-02)` commit that adds this SUMMARY.

## Files Created/Modified

- `frontend/citydetail/views.py` - `_read_card`, `_compose_sections`, `_opaque_valid_time`, JSON builders, filled `city_detail_data`
- `frontend/citydetail/static/citydetail/detail.js` - the poller
- `frontend/citydetail/templates/citydetail/detail.html` - `<script defer>` for detail.js and `data-detail-root` / `data-detail-url` / `data-detail-valid-time` on the column wrapper (known pages only)
- `frontend/citydetail/tests/test_endpoint.py`, `test_script_static.py`, `test_detail_browser.py` - new
- `frontend/citydetail/tests/test_view.py`, `test_no_secret_in_output.py` - adjusted for the filled endpoint (Deviations 1)

## Decisions Made

- Endpoint field names are listed in the frontmatter `key-decisions`. The script reads them only through `validAnswer`, which rejects any other shape and keeps the page as is.
- The server sends every label the script would otherwise need to type, so `test_script_static` can assert the script contains none of the state wording, no unit strings and no number formatting.
- `window.DLRLive.agePhrase` / `ageWords` are not used: the detail sections carry no age text (the card owns it), so reuse had nothing to apply to. `detail.js` also loads before `live.js` in document order, so the global is not yet defined when it runs.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Two plan-01 tests broke when the endpoint stub was filled**
- **Found during:** Task 1
- **Issue:** `test_view.test_the_data_endpoint_route_resolves` asserted the old `{"schema": 1}` stub body, and `test_no_secret_in_output` requested the data endpoint without stubbing `get_city_newest`, which still does not exist in `dlrcore.datalayer`.
- **Fix:** First test now stubs both reads and asserts `schema == 1`; the secret test uses the new `data_get` helper (both reads stubbed). Same assertions otherwise.
- **Files modified:** `frontend/citydetail/tests/test_view.py`, `frontend/citydetail/tests/test_no_secret_in_output.py`
- **Commit:** `a5d4904`

**2. [Rule 1 - Bug] Rewrite gate is "valid_time OR finished time line", not valid_time alone**
- **Found during:** Task 2 design
- **Issue:** The plan says sections rewrite ONLY when valid_time changes. But the server flips "Details for" to "Details as of" (card goes late, or a detail-only failure recovers) without the row's valid_time changing. Gating on valid_time alone would leave a stale "as of" label for the rest of the hour after a recovery.
- **Fix:** The script also compares the server's finished `details_time` string (still opaque to it; nothing composed). An unchanged hour with unchanged line rewrites nothing, as the plan requires; the browser test counts zero mutations for that case. The note slot is written on every answer but only when its text changes.
- **Files modified:** `frontend/citydetail/static/citydetail/detail.js`
- **Commit:** `6272a63`

**3. [Rule 3 - Blocking] Initial valid_time stamp added to the page**
- **Found during:** Task 2
- **Issue:** Without the rendered valid_time, the first poll could not tell the hour is unchanged and would rewrite identical content.
- **Fix:** `detail_valid_time` in the page context and `data-detail-valid-time` on the root element (the plan only named the endpoint-URL attribute).
- **Files modified:** `frontend/citydetail/views.py`, `frontend/citydetail/templates/citydetail/detail.html`
- **Commit:** `6272a63`

**4. [Process - Verification] Browser tests ran under local Edge, not Playwright Chromium**
- **Issue:** Playwright's Chromium is not installed here, so the plan's own verify command reports `OK (skipped=5)`.
- **Fix:** Ran all 20 tests once through a scratch launcher (outside the repo) that adds `channel="msedge"`; all passed. No browser or package was installed. In a normal checkout with Chromium the tests run as written.

**Total deviations:** 4 (3 code-level, all within this app; 1 process)
**Impact on plan:** No scope change. Deviation 2 is the only one that departs from a stated must-have, and only to prevent a stale label.

## Issues Encountered

None beyond the deviations above. Every task passed on the first full run after the fixes in Deviations 1.

## Known Stubs

| File | Item | Reason / resolving plan |
|------|------|-------------------------|
| `frontend/citydetail/views.py` | `datalayer.get_city_newest` still does not exist in `dlrcore.datalayer` | Aaron's function (D-01), stubbed in every test; an unstubbed real request to a known slug raises `AttributeError`. Plan 03 gates the real wiring behind a checkpoint. Carried from 01-01. |
| `frontend/frontend/urls.py`, `frontend/frontend/settings.py` | App not yet in `INSTALLED_APPS` or the project URLconf | Plan 03; tests (including the browser tests) mount the app through `citydetail/tests/urls.py` and `override_settings`. Carried from 01-01. |

Both are the planned hand-offs from plan 01, not new defects.

## Threat Flags

None. The only new surface is `/city/<slug>/data/`, already covered by T-01-06 (textContent only, asserted by the static guard and by a browser test that injects `<b>` into `rating_basis`), T-01-07 (leak test over every state), and T-01-09 (slug only via `key_for_slug`).

## User Setup Required

None. To run the browser tests locally: `python -m playwright install chromium`, then `python manage.py test citydetail.tests.test_detail_browser --tag browser`.

## Next Phase Readiness

- Ready for 01-03: wire `citydetail` into `INSTALLED_APPS` and `frontend/frontend/urls.py`, and confirm Aaron's real `get_city_newest` envelope against `_fake_newest` (row, db_ok, never_had_data). The real URL names `city` and `city_data` are what `detail.html` and the view already reverse.
- Pre-existing uncommitted user changes (`frontend/frontend/settings.py`, workstream `state.json`, two `.verification-ledger.json` files) were left untouched.

## Self-Check: PASSED

- Created files present: `detail.js`, `test_endpoint.py`, `test_script_static.py`, `test_detail_browser.py`; commits `a5d4904`, `6272a63`, `8c3b317` are ancestors of HEAD.
- `python manage.py test citydetail`: 123 tests, OK (skipped=5 browser classes without Chromium); `--exclude-tag browser`: 103 tests, OK; browser suite 20/20 under Edge.
- `grep -c 'setInterval\|innerHTML\|new Date\|localStorage' detail.js` = 0; `git diff --name-only` shows no change under `frontend/dlrcore/` or `frontend/homepage/` since `e8302a4`.

---
*Phase: 01-detail-view-and-current-conditions*
*Completed: 2026-12-02*
