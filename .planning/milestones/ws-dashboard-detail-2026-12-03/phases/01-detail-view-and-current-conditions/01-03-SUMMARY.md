---
phase: 01-detail-view-and-current-conditions
plan: 03
subsystem: infra
tags: [django, wiring, url-routing, installed-apps, cross-workstream, citydetail]

requires:
  - phase: 01-detail-view-and-current-conditions/01
    provides: citydetail app, page, formatting primitives, foundation guards
  - phase: 01-detail-view-and-current-conditions/02
    provides: data endpoint, detail.js poller, browser tests
  - phase: software-dashboard/01 (dlrcore foundation)
    provides: get_city_newest (shipped by Aaron in 23141e9 after the checkpoint), redirect-test and SCANNED updates
provides:
  - "citydetail registered in INSTALLED_APPS"
  - "/city/<slug>/ served by the citydetail include under the unchanged URL name 'city' (no homepage edit)"
  - "Confirmed contract: dlrcore.datalayer.get_city_newest matches the D-02 stub shape and the 32-column select"
  - "Missing-reader guard (_read_newest) and test_missing_reader.py, now a safety net"
affects: [phase 01 verification, phase 02 (history/chart windows)]

actuals:
  tokens: 4400    # chars/4 over the 5 files changed by this plan (frontend/ only)
  tasks: 4
  commits: 3      # MEASURED: git rev-list --count 8cbb7a0..a92c78b (this plan's three commits; see Commits note)
plan_head_before: 8cbb7a004d692dad8544d605d8446cb0ab5963bd
plan_head_after: a92c78bcaa405c7fb7a5a95339a67efa0e1e9918

tech-stack:
  added: []
  patterns:
    - "Missing-dependency guard: getattr(datalayer, 'get_city_newest', None) -> None -> never-succeeded sections (D-03 fallback)"
    - "Route swap tests use the real frontend.urls (no test URLconf) to prove the published name 'city' resolves to the detail view"

key-files:
  created:
    - frontend/citydetail/tests/test_missing_reader.py
    - frontend/citydetail/tests/test_route_swap.py
  modified:
    - frontend/frontend/settings.py
    - frontend/frontend/urls.py
    - frontend/citydetail/views.py

key-decisions:
  - "Task 1 outcome at the checkpoint: 'absent' with a guard (user chose 'Absent + add guard'); superseded in fact by Aaron's 23141e9, which shipped get_city_newest and confirmed matching on re-verification"
  - "Task 3 decision: approve-swap (user); /city/<slug>/ is the detail page, name 'city' kept"
  - "Task 4 hand-off was completed by Aaron in 23141e9 for five of six items; item 6 is optional and still open"

requirements-completed: [DATA-03]

coverage:
  - id: E1
    description: "citydetail is in INSTALLED_APPS; the app's tests pass through the project"
    requirement: "DATA-03"
    verification:
      - kind: unit
        ref: "python manage.py test citydetail --exclude-tag browser -> 113 tests OK (merged branch)"
        status: pass
    human_judgment: false
  - id: E2
    description: "reverse('city', args=['austin']) == /city/austin/ and resolves to citydetail.views.city_detail; known slug is 200 not 302; unknown slug is 200 with no card; data endpoint resolves under the project URLconf"
    requirement: "DATA-03"
    verification:
      - kind: unit
        ref: "citydetail/tests/test_route_swap.py#ProjectRouteSwapTests"
        status: pass
    human_judgment: false
  - id: E3
    description: "When datalayer has no get_city_newest, the page and endpoint return the 'Details unavailable' fallback (no 500, no stub data)"
    verification:
      - kind: unit
        ref: "citydetail/tests/test_missing_reader.py"
        status: pass
    human_judgment: false
  - id: E4
    description: "Shipped get_city_newest matches the D-02 envelope and the 32 select columns the detail fixtures carry"
    verification:
      - kind: other
        ref: "read of dlrcore/datalayer.py + dlrcore/tests/test_city_newest.py against citydetail/views.py and citydetail/tests/fixtures.py; set difference of CITY_NEWEST_SELECT vs city_rating_row() keys is empty"
        status: pass
    human_judgment: false

duration: closed out 2026-12-02
completed: 2026-12-02
status: complete
---

# Phase 1 Plan 03: Wire the Detail App and Take Over the City Route Summary

**citydetail added to INSTALLED_APPS and /city/<slug>/ swapped from the temporary History redirect to the detail app under the unchanged URL name `city`, with Aaron's now-shipped `get_city_newest` verified against the D-02 stub shape (32 columns, same envelope, no mismatch).**

## Performance

- **Tasks:** 4 of 4 (two blocking checkpoints and one decision, all resolved by the user; one auto task)
- **Plan commits:** 3 (below). The merge `b3dae0c` brought about 130 commits from `feature/dashboard`; they are not this plan's.
- **Files:** 2 shared project files edited (`settings.py`, `urls.py`), 1 app file edited (`citydetail/views.py`), 2 app test files created. Nothing under `frontend/dlrcore/` or `frontend/homepage/` was edited by this plan.

## Accomplishments

- `'citydetail'` added to `INSTALLED_APPS` right after `'homepage'` (one line).
- `frontend/frontend/urls.py`: the `city_redirect` route is replaced (not duplicated) by `path("city/", include("citydetail.urls"))`. The name `city` still reverses to `/city/<slug>/`, so `homepage/views.py` was not touched.
- `/city/austin/` serves the detail page (200, no `Location`); `/city/atlantis/` serves the no-card page with 200 and no database read; `/city/austin/data/` resolves under the project URLconf.
- `get_city_newest` contract confirmed against the real function (Task 1, below).
- Foundation hand-off (Task 4) found complete except one optional item (below).

## Task Commits

1. **Task 1 (checkpoint, human-verify): verify get_city_newest vs D-02** - no commit; outcome recorded below.
2. **Task 2: Register citydetail in INSTALLED_APPS** - `760a079` (chore)
3. **Guard (user-authorized, outside the task list)** - `4898c6e` (fix): `_read_newest` + `test_missing_reader.py`
4. **Task 3 (checkpoint, decision): swap the route** - `a92c78b` (feat): urls.py + `test_route_swap.py`
5. **Task 4 (checkpoint, human-action): hand-off to Aaron** - no commit; completed by Aaron in `23141e9`.

Incidental, NOT part of this plan: `5a66b72 fix(settings): load .env from the repo root` is the user's own settings.py commit made while this plan was paused. It is in the plan's commit range only because it sits between this plan's commits; it is not counted.

**Plan metadata:** the `docs(01-03)` commit that adds this SUMMARY, STATE.md, ROADMAP.md and deferred-items.md.

**Commit measurement note (#3968):** `plan_head_before` is the ledger value `8cbb7a0`. `git rev-list --count 8cbb7a0..HEAD` on the merged branch is inflated by the `feature/dashboard` merge, so `commits: 3` and `plan_head_after` are measured to `a92c78b` (`git rev-list --count 8cbb7a0..a92c78b` = 3), the last of this plan's commits.

## Task 1: get_city_newest versus the D-02 stub (verified, MATCHING)

At the checkpoint the function was ABSENT; the user approved outcome "absent" and chose to add a guard. After that, Aaron shipped it in `23141e9` and the merge `b3dae0c` brought it onto this branch. Re-verified by reading `dlrcore/datalayer.py`, `dlrcore/tests/test_city_newest.py`, `citydetail/views.py` and `citydetail/tests/fixtures.py`:

| Check | Real function | citydetail expects | Result |
|---|---|---|---|
| Signature | `get_city_newest(city_key)` | `reader(key)` in `_read_newest` | match |
| Envelope | frozen dataclass `CityNewest(row, elapsed_s, db_ok, last_success_utc, never_had_data, timed_out)` | `_fake_newest` SimpleNamespace with the same six attributes; views read them through `getattr` | match |
| Request | `city_rating`, `city=eq.<KEY>`, `order=valid_time.desc`, `limit=1`, `select=CITY_NEWEST_SELECT` | D-02 | match |
| Cache/lock | per-city name `newest:<key>` (own cache, back-off, single-flight lock) | fixed per-city key | match |
| Never raises / never None | returns `CityNewest(row=None, ...)` envelope; unknown or non-string key makes no request | same | match |
| Column count (A2, 32 vs 35) | `CITY_NEWEST_SELECT` has **32** columns (counted by parsing the constant) | `city_rating_row()` fixture has **32** keys | match: set difference between the two is empty. The 32-vs-35 question resolves to 32; the three extra Phase 2 history fields are not in this select. |

Row filtering detail worth knowing: the real function keeps a row only if `row["city"] == city_key`, which the fixture rows satisfy (they carry `city`).

No mismatch found. No open reconciliation item for the contract itself.

## Task 3: route takeover (user decision: approve-swap)

The one-way interface change was approved by the user. Implemented as specified: line replaced, no second `city/<str:slug>/` route, name kept, `city_redirect` left to Aaron (he removed it in `23141e9`), no foundation test edited by this plan. `grep -c city_redirect frontend/frontend/urls.py` is 0.

## Task 4: hand-off to Aaron (completed by Aaron in 23141e9, one optional item open)

Verified by `git show --stat 23141e9` and reading the diffs:

| # | Item | Status | Evidence |
|---|---|---|---|
| 1 | Redirect tests updated + SessionGuard fix | DONE | `homepage/test_overview.py` x3 rewritten (`test_each_slug_serves_the_detail_page_for_its_city`, `test_an_unknown_slug_shows_the_empty_page_without_a_database_read`, `test_following_a_city_link_ends_on_the_detail_page_with_that_panel`); `test_no_secret_in_output.py` and `test_page_time_bound.py` updated (`/city/atlantis/` now expects 200); `test_usability_fixtures.py` SessionGuard uses `getattr` for `name`/`callback` so an `include()` resolver is tolerated |
| 2 | citydetail in SCANNED (cross-city, hygiene) | DONE | `test_no_cross_city.py`: `SCANNED = ("dlrcore", "homepage", "citydetail")`; `test_hygiene.py`: `("dlrcore", "homepage", "frontend", "citydetail")` |
| 3 | Detail states in the wording guard's every_page_response | DONE | `test_wording.py` `detail_page_responses` (10 row states, unavailable, loading, database banner, unknown city = 14); scan count now `15 + 15 + 5 + 14`; Technical details and the rating_basis paragraph exempted by selector, not by loosening the word list |
| 4 | README Pages row | DONE | `frontend/README.md` row for `/city/<slug>/` now describes the detail page |
| 5 | Remove homepage.views.city_redirect | DONE | removed in `homepage/views.py`; `grep city_redirect frontend --include=*.py` finds only a docstring mention in `citydetail/tests/urls.py` |
| 6 | Optional shared-panel Provisional badge / "Current until" / estimate label; `{% block head %}`/`{% block scripts %}` in base.html | NOT DONE | `23141e9` touched neither `base.html` nor `_city_panel.html`; `dlrcore/templates/dlrcore/base.html` still has only `title`, `heading`, `nav`, `content` blocks. Optional and Aaron's decision; recorded in `01-03-HANDOFF.md` |

The "four redirect tests will be red until Aaron acts" state from the plan never materialised on the merged branch: Aaron updated them in the same change that shipped the reader.

## Test Evidence

On the merged branch (`b3dae0c`), run by this closer:

- `python manage.py test citydetail --exclude-tag browser`: **113 tests, OK**.
- `python manage.py test citydetail homepage dlrcore --exclude-tag browser`: **957 tests, 2 failures, 0 errors**. Both are Windows-environmental and predate this plan (also fail with `citydetail` removed from INSTALLED_APPS; see `deferred-items.md`):
  - `dlrcore.tests.test_no_secret_in_output.NoSecretInStaticFilesTests.test_no_served_static_file_carries_the_key_or_the_host` (`css\style.css` vs `css/style.css`)
  - `dlrcore.tests.test_supabase.WireErrorTests.test_closed_port_is_a_connection_error` (`timeout` != `connection`)

## Deviations from Plan

### User-authorized

**1. [User-authorized - missing dependency guard] `_read_newest` fallback and `test_missing_reader.py`**
- **Found during:** Task 1 checkpoint (function absent on every branch)
- **Issue:** With `get_city_newest` absent and `citydetail` now installed and routed, a real request to a known slug would raise `AttributeError` (a 500) instead of the D-03 "Details unavailable" fallback.
- **Decision:** the user chose "Absent + add guard".
- **Fix:** `citydetail/views.py` `_read_newest(key)` returns None when `datalayer` has no `get_city_newest`; a None read is treated as never succeeded. Only a missing function is guarded; an error raised by a real function still surfaces. `citydetail/tests/test_missing_reader.py` replaces `citydetail.views.datalayer` with an empty `SimpleNamespace` and asserts the fallback page and endpoint body, no stub data, every known slug, and an unchanged unknown-slug page.
- **Files modified:** `frontend/citydetail/views.py`, `frontend/citydetail/tests/test_missing_reader.py`
- **Commit:** `4898c6e`
- **Status now:** since Aaron shipped the function, the guard is a safety net. It is still exercised by `test_missing_reader.py` (which does not depend on the module's real contents), so it keeps passing and is harmless.

**Total deviations:** 1 (user-authorized, within the citydetail app). The plan's verification line "git diff shows only frontend/frontend/ files" is exceeded by this guard (citydetail files), as the user chose; nothing under `dlrcore/` or `homepage/` was edited by this plan.

## Authentication Gates

None.

## Issues Encountered

None in execution. Two stale comments remain because source edits were out of scope for this close-out (cosmetic, listed under Open Items).

## Open Items

1. Optional hand-off item 6 (Provisional badge / "Current until" / estimate label in `_city_panel.html`; `{% block head %}`/`{% block scripts %}` in `base.html`) is not done; see `01-03-HANDOFF.md`. Not needed for Phase 1 requirements.
2. Stale text, cosmetic: the `_read_newest` docstring in `citydetail/views.py` still says Aaron's function "is not on any branch yet"; `citydetail/tests/urls.py` docstring mentions `city_redirect`, which no longer exists. The guard itself can stay or be removed later as a deliberate cleanup.
3. Two pre-existing Windows-environmental failures in `dlrcore` (above), Aaron's area, tracked in `deferred-items.md`.

## Known Stubs

None. The earlier stubs (app not installed or routed; `get_city_newest` missing) were resolved by this plan and Aaron's `23141e9`. Tests still stub `get_city_newest` and `dlrcore.supabase.fetch` as test doubles, which is intended.

## Threat Flags

None. T-01-10 (route swap) is mitigated: the route was replaced not duplicated, the name is kept, and the swap was human-approved. T-01-11 (foundation tests silently edited) is mitigated: this plan edited none; Aaron's edits are in his own commit. T-01-SC: no packages installed.

## Self-Check: PASSED

- Commits `760a079`, `4898c6e`, `a92c78b` are ancestors of HEAD; `23141e9` is referenced as Aaron's.
- `frontend/citydetail/tests/test_missing_reader.py` and `test_route_swap.py` exist; `urls.py` contains the include and no `city_redirect`; `settings.py` contains `'citydetail'`.
