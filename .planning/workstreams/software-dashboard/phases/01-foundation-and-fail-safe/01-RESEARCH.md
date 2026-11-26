# Phase 1: Foundation and fail-safe - Research

**Researched:** 2026-11-26
**Domain:** Django 5.2 server-rendered operator dashboard with one data layer, one state function, a small plain-JavaScript refresh script, Playwright browser tests, and an ISO 9241 / ISA-101 traceability list
**Confidence:** HIGH for the stack, the Playwright and cache behaviour (probed in this session) and the ISO 9241-110 / 210 / 11 wording (read from published previews); MEDIUM for ISO 9241-112 / 171 edition status and for ISA-101 principle content beyond its table of contents (paywalled; secondary sources used where marked)

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Carried forward (decided before this discussion; do not re-open)**
- Framework is Django 5.2, server-rendered, in `frontend/` (STATE.md, 2026-11-25).
- Hybrid data access: Django renders, a small browser script handles live age, Data late and refresh; replaces OD-2's browser polling (STATE.md; grounding/findings.md D1).
- The detail view is a separate Django app owned by the `dashboard-detail` workstream; it reuses this phase's data layer, state rules and script and does not edit them.
- Times in Central Time labelled CST/CDT; whole amps labelled "per wire"; no "dynamic" or "static" wording on operator screens (DASHBOARD-REQUIREMENTS.md ch. 2.3, ch. 6.5).
- The key is read from `SUPABASE_PUBLISHABLE_KEY` and sent only in the `apikey` header; no `Authorization` header (rest-api.md:15; DATA-01; grounding/findings.md D4, V1).
- A rating is late when `is_stale` is true or its age passes 90 minutes (FRESH-02; `expose_latest_rating.sql`).

**Live updates**
- **D-01:** Django exposes a read-only JSON endpoint carrying what the cards need; one plain-JavaScript file (no library, no build step) fetches it every 2 minutes and updates values in place. No full-page reload (UI-04). - **Reversibility:** costly - the JSON shape is the interface the `dashboard-detail` workstream builds against; changing it later touches both workstreams.
- **D-02:** Django sends each page already filled with current values; the script only keeps them fresh. The UI-13 "Loading" state appears only when Django has no data at all to render.
- **D-03:** While the tab is hidden, the script stops fetching. When the tab becomes visible it fetches immediately and recomputes every age.
- **D-04:** City state is decided once, in Python, by one function that follows DASHBOARD-REQUIREMENTS.md ch. 5.2 in order. The JSON carries each city's state and the exact moment it becomes late. The script's only state rule is "past that moment means Data late". The script measures elapsed time with the browser's own monotonic timer from the last successful response, never the desktop clock (FRESH-02).

**Database outage**
- **D-05:** Django keeps the last successful database answer in memory. When the database cannot be reached, it serves those values with the red banner and the time of the last success; cards keep ageing and turn Data late on time. Only when Django has never had data does it show the Loading or unavailable state.
- **D-06:** Django reuses a database answer for 2 minutes, shared across all viewers, so database requests stay at one per view per 2 minutes however many tabs are open (DATA-02, DATA-05).
- **D-07:** Two banner messages: "Can't reach the rating database since <time> CST. Ratings below are from the last successful update." when Django cannot reach the database, and "Can't reach the dashboard server since <time> CST. Ratings below are from the last successful update." when the browser cannot reach Django. Both keep the last values and the ageing. This amends UI-14's wording; the edit to DASHBOARD-REQUIREMENTS.md is part of this phase.

**Existing pages**
- **D-08:** Keep Home, History and Forecast working and patch them: fix the History crash and the Forecast crash, the fallback shown as dynamic (STA-03), the stale and outage labelling, the forbidden wording, the debug output, and wire all three to the new data layer. Minimal styling effort; the overview (Phase 2) and the detail view replace them later.
- **D-09:** Fix only the documents this phase's changes affect: DASHBOARD-REQUIREMENTS.md ch. 7 (OD-2 and DATA-02 to DATA-05 restated for server rendering plus script), FRESH-02, UI-13 and UI-14 as needed, the handoff's key-name and header notes, and `frontend/README.md`. The other drift items go to a separate task (see Deferred).
- **D-10:** Playwright is the browser-test tool for both workstreams. It replaces the unused Selenium file (`frontend/functional_tests.py`) and its packages. Phase 1's browser tests cover: a card turns Data late with the network blocked, a wrong desktop clock changes no card's state or age, and the two banners appear within one refresh interval.

**ISO 9241 checklist**
- **D-11:** The traceability list is principle-level: each named principle maps to the requirement IDs that carry it and to how it is checked. It works from the published principle names and definitions; no clause-by-clause conformance review.
- **D-12:** It covers ISO 9241 Part 110 (interaction principles), Part 112 (presentation of information), Part 11 (usability: effectiveness, efficiency, satisfaction, which the Phase 3 review measures), Part 210 (the human-centred design process the course documents quote) and Part 171 (software accessibility, overlapping UI-16's WCAG basis). The researcher confirms the part numbers and principle names against a published source before the list is written.
- **D-13:** It also maps the key principles of ANSI/ISA-101.01 (HMI for process automation), principle-level, as the named "HMI safety standard" the Project Definition asks for. The researcher confirms what ISA-101 covers before it is used.
- **D-14:** A principle no requirement covers is marked as a gap with a drafted new requirement (next free ID in its chapter, with a "Done when" test). It enters DASHBOARD-REQUIREMENTS.md and REQUIREMENTS.md only after the owner approves it, before Phase 2 starts. - **Reversibility:** costly - an approved requirement binds both workstreams and the Phase 3 review.

### Claude's Discretion
- Module layout of the shared data layer and state function inside `frontend/` (a shared module both Django apps import), and the URL of the JSON endpoint.
- The exact JSON field names, as long as they carry what D-01 and D-04 need and are documented for the `dashboard-detail` workstream.
- Cache backend for D-05 and D-06 (Django's local-memory cache is acceptable for a single server process).
- Django settings hygiene for SW-NF6: `SECRET_KEY` and `DEBUG` from the environment, `ALLOWED_HOSTS` set, a missing `SUPABASE_PUBLISHABLE_KEY` failing at start-up with a clear message; remove the committed `db.sqlite3`; convert `requirements.txt` to UTF-8.
- Test fixtures and how `fetch_from_supabase` is stubbed in Django tests.
- Whether the `SUPABASE_KEY` fallback read is removed outright (findings D4 recommends it).

### Deferred Ideas (OUT OF SCOPE)
- The remaining documentation drift from the grounding, as a separate quick task for the Data Science owner: `rest-api.md` items R1 to R5 (readable-objects list, filters on computed columns, "up to four rows", AUSTIN status, delivery-history wording), handoff H2 and H3, PRD P1 to P3, COLUMN-GUIDE C1, and the read examples that omit `rating_basis` (V13). See `grounding/findings.md`.
- The Test and Evaluation Report's "React application with a Flask back end" wording (untracked in the main checkout).
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| DATA-01 | Publishable key only, in the `apikey` header | Header-per-call client, fail-fast key check, wire-level test (Pattern 1, Code Examples 1 and 7, Pitfall 12) |
| DATA-02 | Overview reads the 10 named `latest_rating` columns every 2 minutes | Exact `select` string, one all-cities request, 120 s cache TTL, 120 s script poll (Pattern 1, Pattern 4) |
| DATA-05 | Never faster than 60 s; no `rpc/assert_fresh` | Two-tier cache, single-flight lock, failure back-off of 60 s, one request per endpoint (Pattern 1, Pitfalls 3 and 4) |
| DATA-06 | Never combine cities' ratings | State function takes one row; per-city payload; code-review plus AST smoke test (Validation Architecture) |
| DATA-07 | No rating math in the browser beyond named display arithmetic | Script holds no rating values or state copy; carries seconds only (Pattern 4, Validation Architecture) |
| DATA-08 | Ignore unknown columns | Explicit select list; state function reads only named keys; extra-key fixture (Validation Architecture) |
| STA-02 | Data late shows the normal rating, never the old dynamic value | State function order 1; Data late variant carried in the JSON (Pattern 2, Pattern 3) |
| STA-03 | Normal rating in use shows plain reasons, not styled as error | Reason mapping from UI-SPEC and COLUMN-GUIDE ch. 3; neutral role (Pattern 2) |
| FRESH-02 | Age keeps counting without the desktop clock; Data late on time, even offline | Relative `late_in_s`, `performance.now()` baseline, server-side ageing of cached rows, Playwright clock probes (Pattern 4, Pitfalls 1, 2, 7) |
| UI-04 | Values update in place; no layout shift | Text-only DOM updates, reserved slots, bounding-box test (Pattern 4, Validation Architecture) |
| UI-13 | Loading state with no numbers | Render-budget fallback shell, `aria-busy`, no-digits assertion (Pattern 5, Open Question 1) |
| UI-14 | Outage banner; cards keep ageing | Two banners, last-good cache, banner decision matrix (Pattern 5) |
| UI-15 | City with no row shows Data late with "No rating received yet" | State function order 1 with `row is None` (Pattern 2) |
| SW-F11 | Display-requirements list traceable to ISO 9241 | Verified part numbers, titles, principle names and definitions (Standards Research) |
| SW-NF1 | Fail-safe display | Result-returning data layer, no crash paths, Data late and Normal rating wording (Patterns 1, 2, 5) |
| SW-NF6 | No secrets in repo or browser | Settings hygiene list, tracked-file cleanup, key-never-in-body test (Pattern 6, Security Domain) |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

No `./CLAUDE.md`, `./.claude/CLAUDE.md`, `.claude/skills/` or `.agents/skills/` exists in the repo (checked with `ls -la` at the worktree root and `ls .claude`, `ls .agents`). The directives below come from the invoking prompt, the user's memory index and the repo's own documents, and the planner should treat them with CLAUDE.md authority:

- Documentation style: no em dashes or en dashes in documents; use commas, colons or " - " (invocation prompt; UI-SPEC "Document style").
- Never read or print `.env`; the repo-root `.env` defines `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` by name only. Load through python-dotenv, never shell-source (memory: never-shell-source-env).
- Run git as plain single commands (worktree guard rejects compound git commands).
- Plain-language rule on operator screens (DASHBOARD-REQUIREMENTS.md ch. 2.3); no "dynamic"/"static"/"DLR"/"ampacity"/"fallback"/"gate"/"stale"/"UTC"/city keys/raw codes outside Technical details.
- Explain decisions plainly before option questions (memory: explain-decisions-plainly): any checkpoint the planner writes for the owner needs a plain-English setup first.
- A static (normal) rating fallback is the safe outcome; only an above-band rating is a safety issue (memory: static-rating-fallback-is-safe), so the normal-rating state is Neutral and never styled as an error.

## Summary

Phase 1 is a Python-and-plain-JavaScript foundation, not a design phase. It needs five pieces: (1) a data layer that returns a result object, never `None` or an exception, backed by a two-tier in-process cache (a 120 s answer plus a never-expiring last-good copy); (2) one pure state function that follows ch. 5.2 in order; (3) one read-only JSON endpoint built from the same function; (4) one script that ticks ages from `performance.now()` and flips a card at a server-supplied relative moment; (5) patches to the three existing pages. Alongside sit the traceability list (documents, not code), the ch. 7 restatement, settings hygiene and Playwright tests. Every research item the user asked for was resolved against published sources or probed in a scratch environment this session (scripts in `/tmp/pwscratch` and `/tmp/djprobe`, outside the repo).

Ten findings change how the plans should be written, and none is in CONTEXT.md:

1. **Send a relative `late_in_s`, not an absolute late timestamp.** D-04 says the JSON carries "the exact moment it becomes late". An absolute instant would have to be compared with `Date.now()` and would break under a wrong desktop clock. A number of seconds from the moment the response was built, counted against `performance.now()`, does not.
2. **Cached rows must be aged on every read.** `age_minutes` comes from Supabase at fetch time. A row served from the 2-minute cache, and especially from the never-expiring last-good copy during an outage, is older than its `age_minutes` says. The server must add the elapsed time since the fetch (server monotonic clock) before it computes age, state and `late_in_s`. Without this, D-05 shows frozen ages and a card that never turns late.
3. **An outage needs a failure back-off.** D-06 caches successes only. If the database is down and every page view or script poll retries, DATA-05 is broken exactly when the system is least healthy. Record a failure for 60 s and serve last-good without calling upstream during it.
4. **Fetch all four cities in one request per endpoint and pick the city in Python.** The roadmap criterion is "one per endpoint per 60 seconds, however many tabs"; per-city requests multiply it by four, and a user-supplied city in a cache key is an avoidable surface. `latest_rating` returns one row per city with data, and `day_ahead_upcoming` holds one value per city per 00/06/12/18 UTC target, so one all-cities read of each is a handful of rows.
5. **Playwright can test every D-10 case, with four facts that were verified by running them.** `page.clock.install` must run before `goto`; `set_system_time` moves `Date` but not `performance.now()`; `fast_forward` moves both and fires each due timer once; headless Chromium reports every page as visible, so a hidden tab must be simulated by redefining `document.visibilityState`. Django's `StaticLiveServerTestCase` and pytest-django `live_server` both fail with `SynchronousOnlyOperation` unless `DJANGO_ALLOW_ASYNC_UNSAFE=true` is set (both failures reproduced).
6. **`performance.now()` can stop during system sleep** on macOS and Linux Chrome [CITED: MDN]. A laptop asleep for two hours understates every age until the next successful fetch. D-03's refetch on visible covers the online case; the offline-after-sleep case is a residual risk the owner should know about (Open Question 3).
7. **Python's `round()` is banker's rounding** (`round(18.5)` is 18, `round(19.5)` is 20, verified). The percentage that decides Below normal (ch. 5.2 order 3) and the UI-06 amps format must use `Decimal` with `ROUND_HALF_UP`.
8. **The team uses Windows.** `requirements.txt` is UTF-16 with CRLF, which is what PowerShell's `pip freeze >` writes. `strftime("%-I")` does not work on Windows and `zoneinfo` needs the `tzdata` package there; use a hand-built 12-hour string and keep `tzdata` pinned.
9. **The ISO landscape moved.** ISO 9241-112 has a second edition (2025) that cancels the 2017 edition, and ISO 9241-171 has a 2025 edition that replaces 2008. The course documents quote Part 210's scope text, but not verbatim. ISO 9241-110 states in its own scope that it does not cover the specifics of safety-critical systems, which is the published reason D-13 adds ISA-101.
10. **Repo hygiene is wider than CONTEXT lists.** Twelve compiled `.pyc` files are tracked in `frontend/` in addition to `db.sqlite3`, and `.gitignore` has no entry for `*.sqlite3`.

**Primary recommendation:** Build one shared package (`frontend/dlrcore/`) containing the Supabase client, the cached data layer, the state function, time and age formatting, the JSON endpoint, the banner/badge partials and `live.js`; make Home, History and Forecast thin consumers of it; seed every test from one fixtures file that both Django unit tests and the Playwright tests read; and write the traceability list from the verified principle names below, with each mapping marked as a draft for the owner.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Hold the publishable key and call Supabase | Django server | none | DATA-01, SW-NF6: the key never reaches the browser, HTML, JSON or JS |
| Shared 2-minute cache and last-good copy | Django server (process memory) | none | D-05, D-06: shared across all viewers; LocMemCache is per-process |
| Decide a city's state, headline, amps line, reasons | Django server (one Python function) | none | D-04, DATA-07: no rating logic in the browser |
| Central Time strings and "since" times | Django server | none | UI-07, FRESH-02: the browser must not read the wall clock or format a zone |
| Age phrase at render | Django server | Browser script (same algorithm, shared test vectors) | UI-SPEC: "one algorithm, used by Django at render and by the script" |
| Tick ages, flip to Data late at the relative moment | Browser script | none | FRESH-02 must hold when Django and the database are unreachable |
| Poll the JSON endpoint every 2 minutes, pause when hidden | Browser script | none | D-01, D-03 |
| Show the server-unreachable banner | Browser script (markup supplied by a Django `<template>`) | none | Only the browser knows it cannot reach Django; copy stays in Django templates |
| Show the database-unreachable banner | Django server (payload flag) | Browser script (applies payload) | Only Django knows the database state |
| Static file serving | Django staticfiles (dev and tests) | none | `StaticLiveServerTestCase` serves them in tests without `collectstatic` |
| Browser tests | Playwright (Chromium) driving a Django live server in the same process | none | D-10 |
| Traceability list | Planning docs (`docs/`) | Automated doc-consistency check | SW-F11; no runtime tier |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Django | 5.2.18 (already pinned and installed in `frontend/.venv`) | Server rendering, JSON endpoint, cache framework, test runner, `StaticLiveServerTestCase` | CONTEXT locked; `[VERIFIED: pip list in frontend/.venv]` shows `Django 5.2.18` |
| requests | 2.34.2 (already pinned) | One HTTPS GET per read to Supabase REST | Already the project's client; keep, no new HTTP library |
| python-dotenv | 1.2.4 (already pinned) | Load the repo-root `.env` into the environment | Already used in `settings.py:15-17`; do not replace |
| tzdata | 2026.5 (already pinned) | IANA zone data for `zoneinfo` on Windows | Needed on Windows; the team's UTF-16 requirements file indicates Windows machines |
| Python stdlib `zoneinfo`, `decimal`, `threading`, `time`, `dataclasses`, `unittest.mock` | Python 3.12 | Central Time, rounding, single-flight lock, monotonic clock, result types, stubbing | No third-party code is needed for any of these |
| Django `django.core.cache` with `LocMemCache` | in Django 5.2.18 | Two-tier cache (D-05, D-06) | `[CITED: docs.djangoproject.com/en/5.2/topics/cache/]`: "This cache is per-process (see below) and thread-safe." |

### Supporting (test only)
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| playwright (Python) | 1.65.2 (PyPI latest at research time; API probed on 1.64.1 and 1.65.2) | Headless Chromium for the D-10 browser tests | Browser tests only; `page.clock` exists since 1.45 `[CITED: playwright.dev/python/docs/api/class-clock]` |
| greenlet | 3.5.6 (Playwright's only declared dependency) | Playwright sync API runtime | Installed automatically; pin it |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Django test runner plus `StaticLiveServerTestCase` | pytest-django 4.14.0 `live_server` plus pytest-playwright 0.10.0 | Both work (both probed); the pytest route adds two packages and a second config because the repo-root `pytest.ini` points at `backend/tests`. The existing `homepage/tests.py` already uses the Django runner. **Use the Django runner.** pytest-playwright's screenshot-on-failure and tracing are the only things lost |
| `LocMemCache` | `FileBasedCache` or a database cache | Cross-process sharing, but pickles to disk on every call and adds a file path to manage. Only worth it if hosting runs several worker processes (Open Question 7) |
| In-process `mock.patch` of the fetch function | A local fake Supabase `http.server` | The fake server exercises the real wire (headers, URL, params) and is the better DATA-01 proof; mock.patch is simpler and enough for everything else. Use both: one wire-level test, the rest patched |
| `AbortSignal.timeout(10000)` | Manual `AbortController` plus `setTimeout` | Both abort under Playwright's fake clock in Chromium 159 (probed: `{'native': 'TimeoutError', 'manual': 'AbortError'}`). Use the manual pattern: it works in browsers older than `AbortSignal.timeout` and the error name is the same for all failures if you treat every rejection alike |

**Installation (target state of `frontend/requirements.txt`, UTF-8, LF):**

```bash
# in frontend/.venv, after replacing requirements.txt
pip install -r requirements.txt
playwright install chromium            # downloads the browser build tied to the pinned playwright version
# Linux CI only: playwright install --with-deps chromium
```

Target `requirements.txt` content: keep every existing pin that Django, requests, python-dotenv and tzdata need, drop `selenium` and everything only Selenium pulled in, add Playwright:

```
asgiref==3.12.1
certifi==2026.10.18
charset-normalizer==3.5.2
Django==5.2.18
greenlet==3.5.6
idna==3.20
playwright==1.65.2
python-dotenv==1.2.4
requests==2.34.2
sqlparse==0.6.0
tzdata==2026.5
urllib3==2.8.0
```

Dropped as Selenium-only: `selenium`, `trio`, `trio-websocket`, `outcome`, `sniffio`, `sortedcontainers`, `h11`, `wsproto`, `websocket-client`, `PySocks`, `attrs`, `cffi`, `pycparser`, `typing_extensions` (asgiref needs it only below Python 3.11). `[VERIFIED: fresh venv install]` of `Django==5.2.18 python-dotenv==1.2.4 requests==2.34.2 playwright==1.65.2` resolved to exactly `asgiref certifi charset-normalizer Django greenlet idna playwright python-dotenv requests sqlparse urllib3` (a fresh resolve picks newer patch versions of some; keep the existing pins above). The planner should run `pip install -r` in a scratch venv and the test suite before committing the new file.

**Version verification:** `pip index versions playwright` (run with `frontend/.venv/bin/pip`) listed 1.65.2 as newest on 2026-11-26; its wheel metadata names Microsoft Corporation, `github.com/Microsoft/playwright-python`, Apache-2.0 `[VERIFIED: pip show playwright in a scratch venv]`. `playwright install chromium --dry-run` on 1.65.2 reported "Chrome for Testing 159.0.8154.6 (playwright chromium v1255)"; on 1.64.1 it reported v1248. Each Playwright version needs its own browser build `[CITED: playwright.dev/python/docs/browsers]`, so pin the package exactly and re-run `playwright install chromium` whenever the pin changes.

## Package Legitimacy Audit

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| playwright | PyPI | years (Microsoft; latest 1.65.2 published 2026-11-14) | not reported by the seam | `github.com/Microsoft/playwright-python` in wheel metadata; seam saw none | SUS (seam reasons: `too-new` for the latest release, `unknown-downloads`, `no-repository`) | Flagged. The package name is confirmed by the official docs (playwright.dev/python/docs/library: `pip install playwright`) and by D-10, so it is kept. The planner must add a `checkpoint:human-verify` before the install task |
| greenlet | PyPI | years | not reported | greenlet.readthedocs.io | SUS (seam reason: `unknown-downloads` only) | Flagged as transitive. Playwright's only declared dependency; same checkpoint covers it |

`gsd_run query package-legitimacy check --ecosystem pypi playwright pytest-playwright pytest-django gunicorn responses` and `... greenlet` were run on 2026-11-26. All six returned SUS, and the stated reasons are metadata gaps (no PyPI download counts, no repository URL in the registry record), not findings about the packages. `pytest-playwright`, `pytest-django`, `gunicorn` and `responses` are **not** recommended here, so no install checkpoint is needed for them.

**Packages removed due to SLOP verdict:** none.
**Packages flagged as suspicious (SUS):** playwright, greenlet. The planner inserts one `checkpoint:human-verify` before the task that installs them. Note for that checkpoint: `playwright install chromium` also downloads a browser binary (about 100 MB) from `cdn.playwright.dev`, which is a network fetch outside pip.

## Architecture Patterns

### System Architecture Diagram

```
                    Supabase REST (latest_rating, day_ahead_upcoming)
                                     ^
                                     | one GET per endpoint, apikey header only,
                                     | timeout about 5 s, at most once per 120 s
                                     |
 +-----------------------------------+------------------------------------+
 | Django process (single worker with threads)                            |
 |                                                                        |
 |  dlrcore.datalayer                                                     |
 |   cache "ttl"        (120 s)  --hit--> Snapshot(rows, fetched_mono)    |
 |   cache "last_good"  (forever)                                         |
 |   cache "backoff"    (60 s, set on failure)                            |
 |   threading.Lock: only one thread calls upstream on a miss             |
 |        |                                                               |
 |        v  LatestRatings(rows_by_city, elapsed_s, db_ok, last_success)  |
 |  dlrcore.states.decide_state(row, elapsed)  -> CityState               |
 |        |            (one pure function, ch. 5.2 order)                 |
 |        +--> page views (Home, History, Forecast) -> templates          |
 |        |        server-rendered values, data-* attributes,             |
 |        |        banner slot, hidden aria-live region, <template>       |
 |        +--> GET /api/ratings/  (JSON, no-store)  <-----------------+   |
 +-------------------------------------------------------------------|---+
                                                                     |
 Browser                                                             | every 120 s (not while hidden),
  live.js                                                            | immediately when visible again,
   baseline = performance.now() at each successful response  --------+ 10 s abort
   every 15 s: elapsed = performance.now() - baseline
               if elapsed >= late_in_s  -> swap card to its Data late text
               else                      -> rewrite age phrase if the minute changed
   fetch fails (network, non-2xx, 10 s) -> show server banner, keep ticking
   payload.database.reachable false     -> show database banner
   payload ok                           -> clear banner, update text nodes only
```

### Recommended Project Structure

```
frontend/
  frontend/settings.py        # env-driven SECRET_KEY, DEBUG, ALLOWED_HOSTS, CACHES, key check
  frontend/urls.py            # adds path("api/", include("dlrcore.urls"))
  dlrcore/                    # NEW shared package, installed app (templates and static discovery)
    apps.py
    supabase.py               # headers per call, timeout, error type; no other module imports requests
    datalayer.py              # get_latest_ratings(), get_day_ahead_upcoming(); cache, lock, back-off
    states.py                 # decide_state(); pure; the only place state rules live
    formatting.py             # Central Time, age phrase, amps, percent (Decimal HALF_UP)
    payload.py                # build_payload(): the JSON shape, also used by page views
    views.py                  # ratings_json (GET only, never_cache)
    urls.py
    templates/dlrcore/
      base.html               # doctype, head, landmarks, banner slot, hidden live region, scripts
      _banner.html            # server-banner <template> plus the database banner markup
      _state_badge.html
      _city_panel.html
    static/dlrcore/live.js
    tests/
      fixtures.py             # fixture rows shared by Python and Playwright tests
      age_phrase_vectors.json # the UI-SPEC test vectors, read by both implementations
      test_states.py  test_datalayer.py  test_api.py  test_formatting.py
      test_settings.py  test_wording.py
      test_live_browser.py    # tag "browser"
  homepage/                   # existing pages, patched to consume dlrcore
    static/css/style.css      # token block owned by Phase 1 (UI-SPEC)
    templates/{home,history,forecast}.html
    tests.py
```

`homepage` stays where it is because `dashboard-detail` links `homepage/static/css/style.css` (UI-SPEC "Stylesheet ownership"). The script lives in `dlrcore` so both workstreams include it from the shared base template. The package name is the planner's choice; what matters is one importable package that holds no page of its own.

### Pattern 1: Result-returning, two-tier cached data layer

**What:** The data layer never raises to a view and never returns `None`. It returns a result object that says which rows, how old they are now, whether the database answered, and when it last did.

**Rules the plan must encode** (each traced to a requirement):
- Build headers per call from `settings.SUPABASE_PUBLISHABLE_KEY`; send `apikey` only, plus `Accept: application/json`. No `Authorization`, no key in the URL or params (DATA-01). The module-level `headers = {...}` in `supabase_utils.py:5-11` is the defect to remove: it is built at import and sends `Bearer None` when the key is missing (finding V1).
- `select` for `latest_rating` is exactly the ten columns of DATA-02, with `order=city`: `city,valid_time,rating_amps,static_rating_amps,status,fallback_gates,exhausted,age_minutes,is_stale,is_provisional`. Today's code selects 6 of them (`views.py` select list; coverage.md DATA-02 "Partial").
- One request returns all cities. The view picks the city in Python. `latest_rating` has one row per city that has data (`distinct on (city)`, `[VERIFIED: supabase/migrations/20261026195124_expose_latest_rating.sql]`), so a missing city is simply absent from `rows_by_city`, which is the UI-15 case.
- Day-ahead: one `day_ahead_upcoming` request ordered `city.asc,valid_time.asc`, filtered per city in Python, at most four rows shown. rest-api.md says "One value per city for each 00, 06, 12 and 18 UTC hour" and rows are for future targets only, so the all-cities result is a few dozen rows at most `[CITED: docs/integration/rest-api.md "Targets" bullet]`.
- Cache layout (LocMemCache, one named location): key `ttl` with timeout 120 s (D-06); key `last_good` with timeout `None` (never expires); key `backoff` with timeout 60 s set only on failure. Keep the last good answer in its own key; do not rely on the TTL entry still existing (it expires by design).
- `Snapshot` stores the raw rows, `time.monotonic()` at fetch, and the UTC wall time at fetch. Every read computes `elapsed_s = time.monotonic() - fetched_mono` and passes it to the state function. LocMemCache pickles values, so a stored snapshot cannot be mutated by a caller `[VERIFIED: probe: after mutating the original dict, cache.get still returned {'rows': [1, 2]}]`. A monotonic stamp is only meaningful inside one process; if a cross-process backend is ever chosen, fall back to the wall stamp.
- Single-flight: LocMemCache is thread-safe but check-then-fetch is not atomic, and `runserver` serves requests on threads. Take a `threading.Lock` around the miss path and re-check the cache after acquiring it. Otherwise N simultaneous viewers produce N upstream requests and DATA-05 fails.
- Failure path: catch `requests.RequestException`, `ValueError` (covers JSON decode errors) and `TypeError`/`KeyError` from an unexpected shape; set `backoff`; return last-good with `db_ok=False`; if there is no last-good return a result with `rows_by_city={}`, `db_ok=False`, `never_had_data=True`.
- Timeout: UI-SPEC wants a render not to wait on the database longer than about 5 seconds. Use `timeout=(3.05, 5)` and make the budget a setting so tests can shrink it. A `requests` timeout bounds each socket wait, not total time `[ASSUMED]`, so a slow-drip response can exceed it; accept that, or enforce a deadline with a worker thread if the planner wants a hard cap.
- Never call `rpc/assert_fresh` (DATA-05). Add a grep test for the string in `frontend/`.

### Pattern 2: One pure state function

**What:** `decide_state(row_or_none, elapsed_s, *, normal_amps=None)` returns an immutable `CityState` carrying `code`, `label`, `headline`, `amps_line`, `reasons`, `role`, `age_s`, `late_in_s` and the full Data late variant. It follows ch. 5.2 in order `[VERIFIED: DASHBOARD-REQUIREMENTS.md:166-171]`:

```
| 1 | No row for the city, or the rating is late (FRESH-02) | **Data late** | "Use normal rating" and the normal rating in amps | Caution |
| 2 | `status` is `fallback` | **Normal rating in use** | "At normal rating" and the amps | Neutral |
| 3 | `status` is `ok` and the percentage is -1% or lower | **Below normal** | "12% below normal" and the amps | Caution |
| 4 | `status` is `ok` otherwise | **Weather-based rating** | "+18% above normal", or "Same as normal" at 0%, and the amps | Informational |
```

Details the planner must pin down in tasks (all testable):
- **Late test:** `row["is_stale"]` is not `False` (so `None` or missing counts as late, the fail-safe direction), or `age_minutes + elapsed_s/60 > 90`. FRESH-02's own wording is "adds the time elapsed since that poll", so the effective age is the fetched `age_minutes` plus elapsed. Because the database rounds `age_minutes` up (`ceil(...)`, `[VERIFIED: expose_latest_rating.sql:80]`, comment at `:121` "stale when greater than 90"), a row with `age_minutes` 90 is fresh for zero further seconds under this rule. That matches the database exactly at request time and errs toward late afterwards, which is the safe direction.
- **`late_in_s`:** `max(0, (90 - age_minutes) * 60 - elapsed_s)`. Zero means already late. Carry it as a number of seconds from response build time, never as a timestamp (Finding 1).
- **Percentage:** whole percent of `rating_amps / static_rating_amps - 1`, rounded half away from zero with `Decimal` and `ROUND_HALF_UP` (verified: `Decimal` gives 19, 20, -1, 19 for 18.5, 19.5, -0.5, 18.6; Python `round` gives 18 for 18.5). Below normal is rounded percentage `<= -1`. Fixtures: 1,824 vs 1,825 is Same as normal; 1,500 vs 1,825 is "18% below normal" (`[VERIFIED: DASHBOARD-REQUIREMENTS.md:186]`); 2,150 vs 1,825 is "+18% above normal" (`:193`).
- **Amps format:** whole number with thousands separator; use `Decimal` quantize `ROUND_HALF_UP`, not `format(x, ",.0f")` (float formatting is half-even: `format(2150.5, ',.0f')` gave `2,150` in the probe).
- **Reasons** (Normal rating in use only), from COLUMN-GUIDE ch. 3 `[VERIFIED: COLUMN-GUIDE.md:49-55]` and UI-SPEC `[VERIFIED: 01-UI-SPEC.md:188-198]`: `exhausted` true gives only "No weather station could be reached"; otherwise one line per code of `fallback_gates` in check order G1, G2, G3, G4, G6 with the UI-SPEC wording; an unrecognised code (including G5) gives "A safety check failed"; an empty list gives "Reason not recorded". Sort codes into check order, do not trust array order. Duplicate unknown codes should collapse to one line.
- **A row the table cannot place** (status missing or not `ok`/`fallback`, `rating_amps` missing under `ok`, `static_rating_amps` missing or zero): ch. 5.2 does not say. Recommendation in Open Question 2.
- **Unknown extra keys** in the row are ignored (DATA-08); the function reads only named keys.
- The function takes **one** row. There is no signature that accepts several, which makes DATA-06 structural.

### Pattern 3: JSON payload, the interface `dashboard-detail` builds on (D-01, costly to change)

Field names are the planner's choice; the shape below satisfies UI-SPEC "Reuse Notes" and D-04. Version it (`"schema": 1`), document it in a `docs` file for the other workstream, and add only keys later (the script ignores unknown keys, mirroring DATA-08).

```json
{
  "schema": 1,
  "refresh_after_s": 120,
  "generated_display": "2:07 PM CST",
  "database": {
    "reachable": true,
    "never_had_data": false,
    "last_success_display": "2:07 PM CST"
  },
  "cities": [
    {
      "key": "AUSTIN",
      "name": "Austin",
      "state": "weather_based",
      "label": "Weather-based rating",
      "headline": "+18% above normal",
      "amps_line": "2,150 A per wire · normal 1,825 A",
      "reasons": [],
      "age_s": 720,
      "late_in_s": 4680,
      "announce": "Austin, weather-based rating, 18% above normal, updated 12 minutes ago",
      "late": {
        "label": "Data late",
        "headline": "Use normal rating",
        "amps_line": "1,825 A per wire",
        "age_prefix": "Last updated",
        "announce_state": "Austin, data late, use normal rating"
      }
    }
  ]
}
```

- `age_s` and `late_in_s` are both "as of the moment the server built this response", already adjusted for cache age (Pitfall 1).
- Every string the card shows is produced on the server (UI-SPEC: "the script contains no state copy of its own, except the age phrases and the server banner text"). The script swaps `label`, `headline`, `amps_line` and the age prefix for the `late` variant; it never composes them.
- Send `Cache-Control: no-store` (Django `never_cache`) on the JSON and on pages, and allow GET only (`require_GET`).
- The same `build_payload()` feeds the server-rendered pages (as `data-*` attributes and initial text) and the JSON, so the first paint and every refresh cannot disagree.

### Pattern 4: The browser script

Rules (each from a decision or the UI-SPEC interaction contract, `[VERIFIED: 01-UI-SPEC.md:250-259]`):
- `baseline = performance.now()` is set at DOM ready for the server-rendered values and reset on every successful response. Elapsed is `performance.now() - baseline`. The script reads `Date`/`new Date` nowhere (a test greps for it).
- Tick every 15 s: for each card, `if (elapsed >= late_in_s) showLate(card) else if (minute changed) writeAge(card)`. Write text with `textContent`, never `innerHTML`; write only when the string differs (avoids needless DOM mutation and repeated screen-reader announcements).
- Poll with a chained `setTimeout` (not `setInterval`) every 120 s, so a slow request never overlaps the next. `fetch(url, {cache: 'no-store', credentials: 'same-origin', headers: {Accept: 'application/json'}, signal})` with a manual `AbortController` aborted after 10 s, `clearTimeout` in `finally`. Treat every rejection, a non-2xx status, and a payload that fails a basic shape check the same way: show the server banner, keep values, keep ticking, retry at the next interval.
- Page Visibility: on `visibilitychange`, if `document.visibilityState === 'hidden'` clear the poll timer; when `visible`, fetch now and recompute every age `[CITED: developer.mozilla.org/en-US/docs/Web/API/Page_Visibility_API]`. Also refetch on `pageshow` with `event.persisted` so a back-forward-cache restore does not resume with an old baseline `[ASSUMED]`.
- First load: if any panel carries the Loading state, fetch immediately instead of waiting 2 minutes.
- The server banner markup comes from a Django-rendered `<template>` in the page, cloned and filled with the last server-supplied `generated_display`. Only the time slot is script-written. This keeps all banner copy in Django templates.
- Live regions: the banner slot and a hidden announcements region exist in the page at load (UI-SPEC Component Contract). Update only the one city sentence whose state label changed. MDN: set up the live region empty before updating it; use `polite` for status; `assertive` only for an imperative interruption `[CITED: developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Reference/Attributes/aria-live]`. `role="status"` implies polite.
- No arithmetic on rating values exists in the script, only seconds (DATA-07).

### Pattern 5: Banner and state decision matrix

| Django result | Browser fetch | What shows |
|---------------|---------------|------------|
| Rows, database answered | ok | Values; no banner |
| Last-good rows, database not answering | ok (payload says unreachable) | Values; database banner "Can't reach the rating database since <last success> CST..." |
| No rows ever, database not answering | ok | Each city "Data unavailable" (Caution, "Use normal rating"); banner "Can't reach the rating database. No ratings have been received yet." (owner-confirmed 2026-11-26, UI-SPEC copywriting contract) |
| Any | fails (network, non-2xx, 10 s) | Server banner "Can't reach the dashboard server since <last good generated time> CST..." replaces any database banner; values stay; ticking continues |
| Row missing for a city, others present | ok | That city: Data late, "No rating received yet" in place of the age (UI-15) |
| No rows ever, render exceeded the budget | n/a | Loading shell for every city, `aria-busy="true"`; the script's immediate fetch follows (Open Question 1) |

At most one banner shows. Neither has a close control. Each clears on the next fully successful refresh. Banner times are server strings (`generated_display`, `last_success_display`) so a wrong desktop clock cannot change them.

### Pattern 6: Settings hygiene (SW-NF6), concrete checklist

Current values the plan changes `[VERIFIED: frontend/frontend/settings.py:19-21,31,34,36]`: `SUPABASE_KEY = os.getenv("SUPABASE_KEY") or os.getenv("SUPABASE_PUBLISHABLE_KEY")`; `SECRET_KEY = 'django-insecure-...'`; `DEBUG = True`; `ALLOWED_HOSTS = []`. Also `TIME_ZONE = 'UTC'` at `:116`, which is fine because Central Time is produced in Python with `ZoneInfo("America/Chicago")`.

- `SUPABASE_PUBLISHABLE_KEY` only; delete the `SUPABASE_KEY` read (findings D4; CONTEXT leaves removal to discretion, research recommends removal because the handoff documents only the one name). Raise `ImproperlyConfigured` with a message naming the variable and "see frontend/README.md" when it is missing or empty. Do the check in `settings.py`, skipping it when running tests (`"test" in sys.argv`) and give tests a dummy key value that is obviously fake.
- `python-dotenv` does not override variables that already exist, even empty ones, so a "missing key" test that runs a subprocess must set `SUPABASE_PUBLISHABLE_KEY=""` rather than unset it; otherwise `load_dotenv()` fills it from the developer's real `.env` and the test passes or fails by machine. The test must never read or print `.env`.
- `SECRET_KEY` from `DJANGO_SECRET_KEY`; fail at start-up when `DEBUG` is false and it is missing; in development generate nothing silently (a clear error is better than a per-run random key that logs everyone out).
- `DEBUG` from `DJANGO_DEBUG`, default false. `ALLOWED_HOSTS` from a comma-separated `DJANGO_ALLOWED_HOSTS`; when `DEBUG` is true default to `localhost,127.0.0.1`.
- `CACHES`: `LocMemCache` with an explicit `LOCATION` so the dashboard cache cannot collide with a second locmem cache `[CITED: docs.djangoproject.com/en/5.2/topics/cache/]`.
- Repo cleanup: remove tracked `frontend/db.sqlite3` and the 12 tracked `.pyc` files (`git ls-files frontend` shows `frontend/frontend/__pycache__/*.cpython-311.pyc` and `frontend/homepage/__pycache__/*.cpython-311.pyc`; `.gitignore:55-56` already ignores `__pycache__/` and `*.pyc` but they were committed first); add `frontend/db.sqlite3` to `.gitignore`. Convert `requirements.txt` to UTF-8 with LF (the file starts with a UTF-16 byte-order mark). Delete `frontend/functional_tests.py`.
- The `SECRET_KEY` literal is already in git history. Removing it from the file does not un-publish it; because it signs nothing the dashboard uses (no sessions or auth in use), a note to the owner is enough, no rotation task.

### Pattern 7: Testing pattern (Django runner, tags)

- Unit and view tests: `django.test.TestCase`, stub the fetch at its use site, clear the cache in `setUp` (`cache.clear()`), build rows from `dlrcore/tests/fixtures.py`.
- Browser tests: `StaticLiveServerTestCase` with `@tag("browser")`, Playwright started in `setUpClass` and stopped in `tearDownClass`, and `os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")` at the top of the browser test module. Without it, every test errors with `SynchronousOnlyOperation` in the live-server test case's per-test database flush `[VERIFIED: probe: "Ran 2 tests ... FAILED (errors=2)" without the variable, "Ran 2 tests ... OK" with it]`. The Django docs warn the flag is unsafe under concurrent use `[CITED: docs.djangoproject.com/en/5.2/topics/async/]`; here the dashboard has no ORM use, so it only silences the check for the test runner's own flush.
- `mock.patch("dlrcore.datalayer.supabase.fetch", ...)` applied in the test thread is visible to the live-server thread because both are one process `[VERIFIED: probe: page rendered "ok stub" through the live server while the patch was active]`.
- Skip browser tests cleanly when Chromium is not installed (`unittest.skipUnless`), and print the install command in the skip message.

### Anti-Patterns to Avoid
- **Computing "late" from `Date.now()` or a server-sent absolute time in the browser.** Breaks the wrong-clock test and FRESH-02.
- **Serving cached rows without adding elapsed time.** Frozen ages; a card that never turns late during an outage.
- **Retrying the database on every request during an outage.** Breaks DATA-05 when the database is down.
- **A per-city cache key built from the request.** Multiplies upstream requests by four and lets request input choose cache keys.
- **`round()` or `format(..., ",.0f")` for percentages and amps.** Half-even rounding gives 18% for 18.5% and flips a Below normal boundary.
- **Using `strftime("%-I")`.** Not supported on Windows.
- **A second copy of state rules in JavaScript.** There must be exactly one decider.
- **`innerHTML` for server strings, re-creating panels, `location.reload()`, `scrollTo`, moving focus.** UI-SPEC forbids all of them.
- **Testing the late flip with a real 90-minute wait or a mocked `Date` only.** Use `page.clock` with `fast_forward`, and a separate test that shifts `Date` without moving `performance.now()`.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Shared cache with expiry | A dict with timestamps | `django.core.cache` `LocMemCache` | Thread-safe, TTL and LRU built in (still add the lock for single-flight) |
| Central Time with CST/CDT | Fixed UTC offsets or a DST table | `zoneinfo.ZoneInfo("America/Chicago")` and `tzname()` | Verified: 20:00 UTC is "2:00 PM CST" in November and "3:00 PM CDT" in July, matching UI-07's examples |
| ISO timestamp parsing | Regex | `datetime.fromisoformat` (Python 3.12 accepts offsets and fractions) | rest-api.md warns only Python before 3.11 cannot parse these strings |
| Rounding | `round()` | `decimal.Decimal` with `ROUND_HALF_UP` | Banker's rounding is wrong for a displayed percentage |
| Header and URL building | f-strings into URLs | `requests.get(url, headers=..., params=...)` | Keeps the key out of URLs by construction |
| Fake time in browser tests | Monkey-patching `Date` | `page.clock` (`install`, `set_system_time`, `fast_forward`) | Fakes `Date`, timers, `requestAnimationFrame` and `performance` as one coherent clock `[CITED: playwright.dev/python/docs/clock]` |
| Network failure in browser tests | A proxy or firewall rule | `context.set_offline(True)` and `page.route(..., lambda r: r.abort())` | Both probed and working |
| Hidden-tab test | Trying to background a headless tab | Redefine `document.visibilityState` and `document.hidden`, dispatch `visibilitychange` | Headless Chromium keeps every page `visible` (probed) |
| HTML escaping of server strings | Manual escaping | Django autoescape in templates; `textContent` in the script | No injection path |
| Accessibility announcements | Custom focus tricks | A pre-existing `aria-live="polite"` region updated by text | MDN pattern |
| Standards text | Paraphrased principle definitions | The verbatim wording quoted in Standards Research below | Paraphrase drifts; reviewers compare to the standard |

**Key insight:** every hard part of this phase is a correctness trap around time (age arithmetic, caching, clocks, rounding, time zones), not a missing library. The stack is already installed; the work is writing the few functions precisely and testing the edges with a fake clock.

## Runtime State Inventory

This is not a rename phase, but it removes a variable name (`SUPABASE_KEY`), deletes tracked artifacts and swaps a test dependency, so each category is answered.

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | `frontend/db.sqlite3` is tracked in git. The app defines no models, so it holds Django's own default tables at most; its contents were not read. The in-process cache holds nothing across restarts by design | Code edit: untrack and ignore. No data migration |
| Live service config | None in the repo. The deployed host's environment may still define `SUPABASE_KEY` (grounding unknowns.md U9: "Is the live `SUPABASE_KEY` value (if the deployed host sets it) the publishable key and not a stronger one?"). Hosting is undecided (Q6) | Owner checks the host environment before the `SUPABASE_KEY` read is removed; if a host sets only the old name, the app will fail at start-up with the new clear message |
| OS-registered state | None found. No scheduler, service or task registration for the frontend exists in the repo (grep below) | None |
| Secrets and env vars | Repo-root `.env` defines `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` by name (per the invocation; contents not read). Code currently also reads `SUPABASE_KEY` (`settings.py:21`). New names introduced: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS` | Code edit plus README documentation of every name. Teammates add the three new names to their own `.env` only if they run with `DEBUG` false; dev defaults make them optional |
| Build artifacts / installed packages | `frontend/.venv` currently has `selenium 4.51.0`, `trio`, `trio-websocket`, `websocket-client` and others installed `[VERIFIED: pip list]`; they stay until each teammate recreates the venv. 12 compiled `.pyc` files are tracked. Playwright browsers install to `~/Library/Caches/ms-playwright` (macOS), outside the repo | Plan a "recreate venv" step in the README; `git rm --cached` the tracked files; `playwright install chromium` per developer |

**Nothing found in category OS-registered state:** none. A grep of `frontend/`, `api/` and `.github/` for `launchd`, `systemd`, `crontab`, `schtasks` and `pm2` matched only third-party files inside `frontend/.venv`.

## Standards Research (CONTEXT D-11 to D-14)

All wording in quotation marks below was read from the document named, this session. Sources were publisher-hosted previews (iTeh Standards PDF previews of the ISO documents, an ISA table-of-contents excerpt) because the ISO Online Browsing Platform and the ANSI webstore returned HTTP 403 to automated fetches. Previews reproduce the cover, contents, foreword, introduction, scope and early clauses, which is where the principle lists sit. Clause bodies beyond the previews are paywalled, so no clause-by-clause claim is made (consistent with D-11).

### ISO 9241 is a series, not one document

| Part | Title as published | Edition | Status in this research |
|------|--------------------|---------|-------------------------|
| 11 | Ergonomics of human-system interaction - Part 11: Usability: Definitions and concepts | Second edition, 2018-03 | `[VERIFIED: iTeh preview cover of ISO 9241-11:2018]` |
| 110 | Ergonomics of human-system interaction - Part 110: Interaction principles | Second edition, 2020-05; replaces 9241-110:2006 | `[VERIFIED: iTeh preview cover and foreword of ISO 9241-110:2020]` |
| 112 | Ergonomics of human-system interaction - Part 112: Principles for the presentation of information | First edition 2017-03; a second edition (2025) "cancels and replaces the first edition (ISO 9241-112:2017), which has been technically revised" | `[VERIFIED: iTeh previews of ISO 9241-112:2017 and ISO/FDIS 9241-112:2025]`; the 2025 text read is the Final Draft (voting ended 2025-05-06). iTeh also lists "EN ISO 9241-112:2025"; publication date not confirmed on ISO's own page (403) |
| 171 | 2025 edition: "Ergonomics of human-system interaction - Part 171: Software accessibility", December 2025, replaces ISO 9241-171:2008 "Guidance on software accessibility" | 2025 | `[CITED: boutique.afnor.org ISO 9241-171:2025 page]`; clause content not read |
| 210 | Ergonomics of human-system interaction - Part 210: Human-centred design for interactive systems | Second edition, 2019-07; a minor revision of 9241-210:2010 | `[VERIFIED: iTeh preview cover and foreword of ISO 9241-210:2019]` |

Cite the edition with each part in the list. The course documents cite "ISO 9241, 2019" (`docs/Project Definition.md:139`, `docs/System Design Report.md:93`); the only 2019 edition in this set is Part 210, which fits the scope text they quote.

**The course quote is not verbatim.** `docs/Project Definition.md:164` and `docs/System Design Report.md:116` quote ISO 9241 as establishing "requirements and recommendations for human-centered design principles applied throughout the development lifecycles of interactive computer-based systems." Part 210's published scope reads: "This document provides requirements and recommendations for human-centred design principles and activities throughout the life cycle of computer-based interactive systems." The sense is the same; the words differ and the spelling is "centred". Either quote the published text or drop the quotation marks. That edit sits in course documents outside this phase's D-09 list, so it is a note for the owner, not a Phase 1 task.

### Part 110:2020 interaction principles (seven)

Read from clause 4.1 of the preview. "The order in which the principles are presented here does not imply any priority" (same clause). The 2020 edition renamed "dialogue principles" to "interaction principles"; "the principle of individualization has been merged into the principle of controllability; a new principle on user engagement has been developed" (foreword). A 2006-edition list (seven different names, including "error tolerance" and "suitability for learning") is still taught widely; do not use it.

| # | Principle | Definition (verbatim, clause 4.1) | Recommendation categories (Table 1) |
|---|-----------|-----------------------------------|--------------------------------------|
| 1 | Suitability for the user's tasks | "An interactive system is suitable for the user's tasks when it supports the users in the completion of their tasks, i.e. when the operating functions and the user-system interactions are based on the task characteristics (rather than the technology chosen to perform the task)." | identifying suitability of the interactive system for a given task; optimizing effort in task accomplishment; defaults supporting the task |
| 2 | Self-descriptiveness | "The interactive system presents appropriate information, where needed by the user, to make its capabilities and use immediately obvious to the user without unnecessary user-system interactions." | presence and obviousness of the information; clear indication of processing status |
| 3 | Conformity with user expectations | "The interactive system's behaviour is predictable based on the context of use and commonly accepted conventions in this context." | appropriate system behaviour and responses; consistency (internal and external); changes in the context of use |
| 4 | Learnability | "The interactive system supports discovery of its capabilities and how to use them, allows exploration of the interactive system, minimizes the need for learning and provides support when learning is needed." | discovery; exploration; retention |
| 5 | Controllability | "The interactive system allows the user to maintain control of the user interface and the interactions, including the speed and sequence and individualization of the user-system interaction." | interruption by the user; flexibility; individualization |
| 6 | Use error robustness | "The interactive system assists the user in avoiding errors and in case of identifiable errors treats them tolerantly and assists the user when recovering from errors." | use error avoidance; use error tolerance; use error recovery |
| 7 | User engagement | "The interactive system presents functions and information in an inviting and motivating manner supporting continued interaction with the system." | motivating the user; trustworthiness of the system; increasing user involvement with the system |

Two statements in the same document the list should carry as notes:
- Clause 4.5: "Each of the principles needs to be considered in analysis, design and evaluation. However, principles can vary in their relative importance depending on the context of use and any constraints on the design." This supports marking a principle "applies with reduced weight" or "not applicable, reason given" instead of forcing a requirement for each (see Candidate gaps).
- Clause 1 (scope): "While this document is applicable to all types of interactive systems, it does not cover the specifics of every application domain (e.g. safety critical systems, collaborative work, artificial intelligence features)." This is the published reason the Project Definition's separate ask for an HMI safety standard (D-13) is needed.

### Part 112 principles for the presentation of information (six)

Both editions read. Names in the 2017 contents: Detectability; Freedom from distraction; Discriminability; Interpretability; Conciseness; Consistency (internal and external). Names in the 2025 Final Draft contents, in this order: Detectability; Discriminability; Conciseness; Unambiguous interpretability; Freedom from distraction; Consistency (internal and external). Part 110:2020's Figure 1 alternative text uses the 2020-era wording "detectability, freedom from distraction, discriminability, unambiguous interpretability, conciseness, and consistency (internal and external)". Use the 2025 names; "Interpretability" in the 2017 contents is the same principle.

The principle definitions sit in clauses 6.x.1 of the paid text. What the previews let us quote verbatim is the introduction's list of "usability problems with presented information" that the principles prevent (both editions, same wording), which makes a sound one-line gloss for the list:

| Principle | Problem it prevents (verbatim from the Introduction) | Notes |
|-----------|------------------------------------------------------|-------|
| Detectability | "Users do not detect information, although the information is present." | 2017 contents list guidance on prominence, timely presentation, making controls detectable, continuity |
| Freedom from distraction | "Users are distracted from information they are focusing on by other information." | |
| Discriminability | "Users cannot discriminate between pieces of information, since they appear to be identical." | A web search summary quoted the definition "if the information is presented such that discrete items or groups of items can be accurately differentiated" (secondary, not read in the preview) |
| Unambiguous interpretability | "Users misinterpret information since the meaning of the information is ambiguous." | 2017 contents list guidance on comprehensibility, unambiguous meaning, closure, textual coherence, media and modality, user capabilities |
| Conciseness | "Users expend unnecessary time in understanding information since the information presented is unnecessarily lengthy." | |
| Consistency (internal and external) | "Users do not understand information due to unknown conventions used in the information presented." | 2017 contents list guidance on consistency across pieces of information, logical consistency, consistency with conventions known to the user |

Part 112's scope also says the guidance "is aimed at helping the user to accomplish tasks" and is "not aimed at the presentation of information for other reasons (e.g. corporate branding or advertising)". The planner should state in the list that the exact principle definitions are in the standard's clauses 6.x.1 and that the gloss above is the standard's own problem statement.

### Part 11:2018 usability (the three outcomes the Phase 3 review measures)

Verbatim definitions (quoted in Part 110:2020 clauses 3.6 and 4.4, and in Part 210:2019 clause 3, each tagged "SOURCE: ISO 9241-11:2018"):
- usability: "extent to which a system, product or service can be used by specified users to achieve specified goals with effectiveness, efficiency and satisfaction in a specified context of use".
- effectiveness: "accuracy and completeness with which users achieve specified goals".
- efficiency: "resources used in relation to the results achieved" (Part 210 adds: "Typical resources include time, human effort, costs and materials").
- satisfaction: "extent to which the user's physical, cognitive and emotional responses that result from the use of a system, product or service meet the user's needs and expectations".
- context of use: "combination of users, goals and tasks, resources, and environment".

The 2018 contents also list outcomes of use beyond the three (accessibility, user experience, avoidance of harm from use, clause 6.6).

### Part 210:2019 human-centred design

Scope, verbatim: "This document provides requirements and recommendations for human-centred design principles and activities throughout the life cycle of computer-based interactive systems. It is intended to be used by those managing design processes". Clause 5.1 lists six principles, which are process principles, not screen properties:

a) "the design is based upon an explicit understanding of users, tasks and environments (see 5.2)"; b) "users are involved throughout design and development (see 5.3)"; c) "the design is driven and refined by user-centred evaluation (see 5.4)"; d) "the process is iterative (see 5.5)"; e) "the design addresses the whole user experience (see 5.6)"; f) "the design team includes multidisciplinary skills and perspectives (see 5.7)".

Clause 7 names four activity groups (understand and specify the context of use; specify the user requirements; produce design solutions; evaluate the design) and Annex B is "a checklist that can be used to support claims of conformance". Because Part 210 governs how the project works, the traceability list should record Part 210 as process evidence (documents and phase artifacts), not as screen requirements.

### Part 171 software accessibility

Current edition (December 2025) abstract, per AFNOR: "sets requirements and gives guidelines for designing software that is accessible to people with a wide range of physical, sensory, and cognitive abilities", including people temporarily or situationally disabled and older adults; "it complements general usability design covered by other parts of ISO 9241, notably ISO 9241-11 and ISO 9241-210"; it "does not cover the behaviour of or requirements for assistive technologies" `[CITED: boutique.afnor.org]`. The principle-level treatment is a single row: accessibility is carried by UI-16 (WCAG 2.1 AA basis), UI-05 (contrast), UI-02 (minimum text size), STA-01 (not colour alone), UI-08 and the UI-SPEC announcement contract. Cite both editions in a footnote, because the 2008 edition is still the one most teaching material names.

### ANSI/ISA-101.01 (D-13)

**What it is:** American National Standard ANSI/ISA-101.01-2015, "Human Machine Interfaces for Process Automation Systems", approved 9 July 2015 `[VERIFIED: ISA excerpt cover page]`. **Purpose, verbatim** (Introduction, "Purpose"): "The purpose of this standard is to address the philosophy, design, implementation, operation, and maintenance of Human Machine Interfaces (HMIs) for process automation systems, including multiple work processes throughout the HMI lifecycle." It "should: a) provide guidance to design, build, operate and maintain HMIs to achieve a safer, more effective, and more efficient process control system under all operating conditions. b) improve the user's abilities to detect, diagnose, and properly respond to abnormal situations." "Clause 4 presents the lifecycle model for the HMI. Clauses 5 through 9 provide additional details to support the lifecycle." It contains "mandatory requirements and non-mandatory recommendations as noted" per clause. ISA states it applies to continuous, batch and discrete processes and stresses "human-centered design, effective display structures, intuitive user interaction, operator training" `[CITED: isa.org ISA-101 standards page]`. It is being adopted by IEC as IEC 63303 `[CITED: isa.org InTech 2020 article; adoption status today not checked]`.

**Table of contents, verbatim** (clauses and subclauses; page numbers omitted) `[VERIFIED: ISA table-of-contents excerpt]`:

| Clause | Title | Subclauses |
|--------|-------|------------|
| 1 | Scope | 1.1 General Applicability; 1.2 Exclusions; 1.3 Intended Audience |
| 4 | HMI System Management | 4.1 Introduction; 4.2 System Standards; 4.3 The Design Process; 4.4 The Implementation Stage of the HMI Lifecycle; 4.5 The Operate Stage of the HMI Lifecycle; 4.6 Continuous Work Processes |
| 5 | Human Factors Engineering & Ergonomics | 5.1 General Principles of HMI Design; 5.2 User Sensory Limits; 5.3 User Cognitive Limits |
| 6 | Display Styles and Overall HMI Structure | 6.1 Introduction; 6.2 Display Styles; 6.3 Display Hierarchy |
| 7 | User Interaction | 7.1 Introduction; 7.2 Software Methods for User Interaction; 7.3 Hardware Interfaces |
| 8 | Performance | 8.1 Introduction; 8.2 HMI Categories; 8.3 HMI Duty Factors |
| 9 | Training | 9.1 User Training |

The excerpt's figure and table lists name "Sample Level 1 Display" to "Sample Level 4 Display" (Figures 3 to 6, so a four-level display hierarchy), "Table 7 - Example numeric decimal formatting" and "Table 8 - Example access and navigation performance". There is no separate clause for alarms or for colour: alarm management is not an ISA-101.01 clause (a vendor guide says it is deferred to ISA-18.2 `[CITED: hmilibrary.com/standards/isa-101, secondary]`). The list must not claim ISA-101 "alarm conventions" or "colour conventions" as clause-level content.

**Principle-level items for the list** (names from the verified contents; any gloss beyond the contents is marked secondary):

| ISA-101.01 principle area | What the verified contents say it covers | Secondary gloss (not verified against the standard) |
|---------------------------|------------------------------------------|------------------------------------------------------|
| HMI lifecycle and system management (cl. 4) | A style guide and system standards before design; design; implementation; operation; continuous work processes | Style guide (palette, fonts, symbols) fixed before screens are drawn |
| Human factors: general principles, sensory limits, cognitive limits (cl. 5) | Clause titles only | Situation awareness: perceive, comprehend, project |
| Display styles and display hierarchy (cl. 6) | Four sample display levels | Level 1 overview, Level 2 unit or area, Level 3 equipment detail, Level 4 diagnostics |
| User interaction: software methods, numeric formatting (cl. 7) | Includes an example table on numeric decimal formatting | Consistent symbols and numeric alignment |
| Performance: access and navigation (cl. 8) | An example table on access and navigation performance | none |
| Training (cl. 9) | User training | none |

Applicability caveat the list must state: ISA-101.01 is written for operator interfaces of process automation systems; this dashboard is a read-only monitoring display fed from a database. Its principles apply by analogy, and the standard's own scope and "1.2 Exclusions" clause (text not read) govern what is excluded. Also there is a companion ISA-TR101.02 on HMI usability and performance (cited as 2019 by ISA and 2022 by the ANSI store, so the date is unsettled) `[CITED: isa.org InTech 2019 article and ANSI webstore listing via search]`, which Phase 3 may use for its review method.

### Candidate traceability map (a research draft, judgement marked `[ASSUMED]`)

This is a starting point for the plan that writes the list; the owner reviews it. "Phase" says where the item is proved. A requirement ID appears only if it is in `REQUIREMENTS.md`.

| Standard | Principle | Candidate requirement IDs | How checked | Phase | Flag |
|----------|-----------|---------------------------|-------------|-------|------|
| 110 | Suitability for the user's tasks | OVR-01, OVR-02, HEAD-01, FRESH-01 (the three questions of ch. 2.2 on the overview); DET-01 to DET-06 (questions 4 to 6) | Five-second test UI-03; Phase 3 task success | 2, 3 | covered |
| 110 | Self-descriptiveness (incl. processing status) | STA-01, UI-08, UI-13, UI-14, UI-15, LBL-01, HEAD-01 ("per wire" tooltip), UI-16 (announcements); ch. 2.3 plain-language rule | Automated wording test (this phase), greyscale screenshot (Phase 2), UI-03 | 1, 2 | covered |
| 110 | Conformity with user expectations | UI-04, UI-06, UI-07, OVR-01 (fixed order); same banner and badge across pages | Bounding-box test (this phase), format fixtures (UI-06, UI-07) | 1, 2 | covered, with one note: blue for weather-based departs from the green convention on purpose (ch. 6.4 "Why") |
| 110 | Learnability | OVR-03, STA-05 tooltip, HEAD-01 tooltip; ch. 2.1 "without additional guidance" | UI-03 testers | 2, 3 | partial: no requirement on discovering that cards are clickable beyond OVR-03 |
| 110 | Controllability | UI-12 (no pop-ups, no acknowledgement), UI-04 (nothing moves under the user), DET-03 window switch, DET-06 collapsed section, OVR-03 back control | Browser test: focus and scroll unchanged on refresh | 1, 2 | covered; individualization not applicable (read-only) |
| 110 | Use error robustness | STA-02, STA-03, UI-08, UI-14, UI-15, SW-NF1 (a misreading is the use error); UI-14 self-clears (recovery) | Fail-safe tests (this phase) | 1 | covered |
| 110 | User engagement | UI-11, UI-12 (restraint) | Rationale only | none | not applicable with reason: an operator monitoring tool; clause 4.5 allows weighting |
| 112 | Detectability | STA-01, UI-02, UI-05, UI-14 (banner), UI-16 (live regions) | Greyscale screenshot, axe scan | 2 | covered |
| 112 | Discriminability | UI-05 (four roles), STA-04 (below normal vs weather-based), STA-01 | Greyscale screenshot | 2 | covered |
| 112 | Unambiguous interpretability | ch. 2.3, UI-06, UI-07, UI-08, HEAD-01, LBL-01 | Wording and format tests | 1, 2 | covered |
| 112 | Conciseness | ch. 4 column tiers, OVR-02, UI-02, UI-03 | Five-second test | 2, 3 | covered |
| 112 | Freedom from distraction | UI-04, UI-11, UI-12, UI-05 (red only for unreachable) | CSS grep for animation; behavioural tests | 1, 2 | covered |
| 112 | Consistency (internal and external) | UI-05, UI-06, UI-07 (one clock), OVR-01, shared badge, banner and age algorithm | Shared-component tests | 1, 2 | covered |
| 11 | Effectiveness | UI-03 | At least 4 of 5 testers correct | 3 | covered |
| 11 | Efficiency | none stated as a numeric requirement; ROADMAP Phase 3 criterion 3 names "operator response time against a numeric bar the team sets" | Phase 3 | 3 | gap candidate G-A |
| 11 | Satisfaction | none | none | 3 | gap candidate G-A |
| 210 | Six process principles | ch. 2 (users, tasks, environment), UI-03 testers, ROADMAP Phase 3 findings filed against requirement IDs, GSD phases (iterative), team composition | Documents | n/a | process evidence; user involvement before testing is gap candidate G-C |
| 171 | Software accessibility | UI-16, UI-05, UI-02, STA-01, UI-08, UI-SPEC announcement contract | axe scan plus keyboard walk-through | 2 | covered; clause-level conformance not claimed (D-11) |
| ISA-101 | Lifecycle and style guide | UI-SPEC token block (the style guide), Phase 3 review (operate and improve) | Documents | 1, 3 | covered by process |
| ISA-101 | Human factors limits | UI-02 (text size), UI-05 (contrast), UI-03 | Computed font sizes, contrast script | 2, 3 | covered |
| ISA-101 | Display hierarchy | OVR-03, DET-06, ch. 4 tiers (overview, detail, technical details) | Navigation test | 2 | covered |
| ISA-101 | User interaction, numeric formatting | UI-06, UI-08 | Format fixtures | 2 | covered |
| ISA-101 | Performance: access and navigation | none states a response or refresh time as a requirement | none | 1 to 3 | gap candidate G-B |
| ISA-101 | Training | UI-03 and ch. 2.1 ("without additional guidance") | Phase 3 | 3 | not applicable with reason |

**Candidate gaps for D-14** (seed text only; IDs are the next free in each chapter: ch. 6 ends at UI-16 and ch. 7 at DATA-08; the owner decides whether any enters the documents):
- **G-A (ISO 9241-11 satisfaction, and efficiency's numeric bar):** "UI-17 The usability review records a satisfaction rating from each tester and an operator response time. *Done when:* the Phase 3 results table has both for every tester, against a bar the team sets before the test." Reason: the standard's third outcome is unmeasured today.
- **G-B (ISA-101 cl. 8 access and navigation performance; ISO 9241-110 "clear indication of processing status"):** "UI-18 A page and a refresh show their values or an explicit state within a stated number of seconds. *Done when:* a test with a slow database shows the Loading or banner state by the stated time." Reason: UI-SPEC sets a 5 s render budget and a 10 s fetch timeout, which are design values with no requirement behind them.
- **G-C (ISO 9241-210 principle b, users involved throughout):** a process requirement that a domain user reviews the overview design before Phase 3. Reason: involvement currently happens only at testing (Q4).

## Browser Test Findings (research items 3 and 5)

Every row below was produced by running a script in a scratch virtual environment (`/tmp/pwvenv`, outside the repo) with Playwright 1.64.1 and re-run on 1.65.2 against a throwaway Django project; results matched.

| Question | Result | Evidence |
|----------|--------|----------|
| Does `page.clock.install` fake `performance.now()`? | Yes. `install` fakes `Date`, `Temporal.Now`, the timer functions, `requestAnimationFrame`, `requestIdleCallback` and `performance` | `[CITED: playwright.dev/python/docs/api/class-clock]`; probed |
| Does `set_system_time` move `performance.now()`? | No. `Date` jumped by +2 h while `performance.now()` moved by 2 to 3 ms | probe output: `after set_system_time(+2h) {'date': 1795723200002, 'perf': 16} dDate=7199988 dPerf=2` |
| Does `fast_forward` move both? | Yes, both by the same amount, and due timers fire at most once | probe output: `after fast_forward(60s) ... dDate=60001 dPerf=60001`; `[CITED]` "Only fires due timers at most once." |
| `fast_forward` argument format | Milliseconds or `"mm:ss"` or `"hh:mm:ss"`. `"100:00"` fails with `Clock only understands numbers, 'mm:ss' and 'hh:mm:ss'` | probe error text; use `"01:40:00"` |
| `set_system_time` without `install` | Works for `Date` (and does not need `install`) | probe C: `Date` read 2026-11-26 20:00 UTC |
| `set_fixed_time` | Freezes `Date` only; `performance.now()` keeps running (delta 503 ms over about 500 ms real) | probe D |
| Wrong-clock test design | Install clock, load page, `set_system_time(+8 h)`, `fast_forward("01:40:00")`: elapsed counted by `performance.now()` was 6,480 s (100 min plus four 2-minute polls), unaffected by the 8 h shift | `ELAPSED attr after ff: 6480` |
| Install order | `install` must precede any other clock call and is best called before `goto` `[CITED: playwright.dev/python/docs/clock]` | docs |
| Offline | `context.set_offline(True)` makes in-page `fetch` reject; `set_offline(False)` restores | Probe: 2nd poll showed `fail 2` offline, recovered to `ok stub` after unroute |
| Block one URL | `page.route("**/api/ratings/", lambda r: r.abort())` makes only that fetch fail | probe; `[CITED: playwright.dev/python/docs/network]` |
| Service workers can hide requests from `route` | Not relevant (the dashboard registers none); create the context with `service_workers="block"` as insurance | `[CITED: playwright.dev/python/docs/network]` |
| Stub the Supabase fetch under a live server | `mock.patch` in the test thread is visible to the live-server thread | probe: page showed `ok stub` |
| `StaticLiveServerTestCase` / `live_server` with Playwright sync API | Fails with `SynchronousOnlyOperation` unless `DJANGO_ALLOW_ASYNC_UNSAFE` is set | probe: errors without, OK with, for both runners |
| Hidden tab | Headless Chromium keeps `document.visibilityState` at `visible` even after `bring_to_front` on a second page; no event fires | probe: `after 2nd page + bring_to_front: p1 = visible events []` |
| Hidden tab simulation that works | `Object.defineProperty(document, 'visibilityState', {get: () => 'hidden', configurable: true})`, same for `hidden`, then `document.dispatchEvent(new Event('visibilitychange'))` | probe: `after override: state hidden hidden True events ['hidden']` |
| `AbortSignal.timeout` under the fake clock | Fired on `fast_forward(11000)` in Chromium 159 as `TimeoutError`; a manual `AbortController` plus `setTimeout` fired as `AbortError` | probe: `{'native': 'TimeoutError', 'manual': 'AbortError'}` |
| Browser install | `playwright install chromium` (add `--with-deps` on Linux CI); headless uses a separate headless-shell build; `--only-shell` skips the full Chromium; cache at `~/Library/Caches/ms-playwright` on macOS, `%USERPROFILE%\AppData\Local\ms-playwright` on Windows | `[CITED: playwright.dev/python/docs/browsers]` |
| Pinning | Each Playwright version needs specific browser builds; pin `playwright==1.65.2` exactly and re-run `playwright install chromium` when it changes | `[CITED: playwright.dev/python/docs/browsers]`; 1.64.1 uses v1248, 1.65.2 uses v1255 per `--dry-run` |

**How `performance.now()` behaves in real use (research item 5):**
- Monotonic: "its current time never decreases and isn't subject to adjustments", and `Date.now()` "may have been impacted by system and user clock adjustments, clock skew" `[CITED: developer.mozilla.org/en-US/docs/Web/API/Performance/now]`. That is why FRESH-02 and D-04 choose it.
- **Sleep:** "The specification (Level 2) requires that `performance.now()` should tick when the operating system sleeps or the browser process freezes in any other way. It appears that only browsers on Windows keep ticking during sleep" (same MDN page). A search summary reports Chrome on macOS and Linux reading a clock that does not tick in sleep and mentions the same effect for `Date.now()` minus `performance.now()` growing by the sleep duration. So after a suspend on a Mac, the baseline-relative elapsed understates real time. See Open Question 3.
- Precision is coarsened (100 microseconds in non-isolated documents), irrelevant here.
- Background tabs: timers are throttled and, after the hidden delay, run rarely `[CITED: developer.mozilla.org/en-US/docs/Web/API/Page_Visibility_API]`. D-03 stops fetching while hidden; the tick may also be cleared while hidden, then recomputed on `visible`, so throttling cannot matter.

## Common Pitfalls

### Pitfall 1: Cached or last-good rows served with a stale age
**What goes wrong:** the page shows "Updated 12 min ago" for a row fetched 40 minutes ago, or a card never turns Data late during an outage.
**Why it happens:** `age_minutes` is computed by Supabase at request time (`[VERIFIED: expose_latest_rating.sql:80]`); a cached copy does not update it.
**How to avoid:** add `time.monotonic()` elapsed since fetch to `age_minutes` at every read, for the TTL copy and the last-good copy alike (Pattern 1). Test with a patched monotonic clock.
**Warning signs:** the same `age_s` across two page loads a minute apart.

### Pitfall 2: Absolute late time, or any `Date` use, in the script
**What goes wrong:** a desktop clock two hours ahead flips every card late (or two hours behind keeps a late card current).
**How to avoid:** `late_in_s` relative to the response; baseline from `performance.now()`; grep the script for `Date`.
**Warning signs:** the wrong-clock test fails, or any `new Date` in `live.js`.

### Pitfall 3: No failure back-off
**What goes wrong:** with the database down, each page view and each script poll calls Supabase again, so request rate grows with viewers during an outage (DATA-05).
**How to avoid:** the 60 s `backoff` key; a unit test that two calls within 60 s after a failure produce one upstream call.

### Pitfall 4: Check-then-fetch race
**What goes wrong:** several simultaneous viewers each miss the cache and each calls upstream.
**How to avoid:** the lock plus a second cache read inside it; a threaded test (10 threads, `call_count == 1`).

### Pitfall 5: Half-even rounding
**What goes wrong:** 18.5% displays as 18 and 19.5% as 20; a rating just under the Below normal boundary is misclassified.
**How to avoid:** `Decimal` with `ROUND_HALF_UP`; fixtures at the ties 18.5, 19.5, -0.5.

### Pitfall 6: Windows-only breakage
**What goes wrong:** `strftime("%-I:%M %p")` raises on Windows; `ZoneInfo("America/Chicago")` raises without `tzdata`.
**How to avoid:** build the 12-hour string by hand (`f"{dt.hour % 12 or 12}:{dt.minute:02d} {dt:%p} {dt.tzname()}"`, verified to give "2:00 PM CST" and "3:00 PM CDT"); keep `tzdata` pinned. Path separators in `.venv\Scripts\python` in README commands.

### Pitfall 7: The fake clock installed after navigation
**What goes wrong:** the script's `baseline` was taken against the real clock, then the clock is swapped, giving nonsense elapsed values.
**How to avoid:** `page.clock.install()` before `page.goto()`; never call clock methods before `install`.

### Pitfall 8: `fast_forward` fires each timer once
**What goes wrong:** a test expects 50 polls after `fast_forward("01:40:00")` and sees one.
**How to avoid:** assert state, not call counts; to count polls use repeated `fast_forward("02:00")` steps as in the probe.

### Pitfall 9: Tab-hidden tests that never hide the tab
**What goes wrong:** a test claims to cover D-03 but the page stayed `visible`.
**How to avoid:** redefine `visibilityState` and `hidden` and dispatch the event; assert that the page's own request counter does not rise.

### Pitfall 10: `Loading` and `Data unavailable` confusion
**What goes wrong:** the UI-SPEC says a render must fall back to a Loading shell after about 5 seconds, D-05 says "Loading or unavailable" when Django never had data, and a failed database is also "unavailable". Two paths can both claim the same situation.
**How to avoid:** settle Open Question 1 before writing the view tests.

### Pitfall 11: Repeated announcements
**What goes wrong:** a screen reader re-reads every city every refresh.
**How to avoid:** write the announcement sentence only when the state label changed; do not rebuild the region. UI-SPEC already requires this (`[VERIFIED: 01-UI-SPEC.md:270]`).

### Pitfall 12: An `Authorization` header from the environment
**What goes wrong:** `requests` can add authentication from a `~/.netrc` entry matching the host when `trust_env` is on, which would put an `Authorization` header on a request that must carry only `apikey`.
**How to avoid:** use a `requests.Session` with `trust_env = False`, or assert the sent headers in the wire-level test. `[ASSUMED]` from knowledge of the requests library; the wire-level test is the proof.

### Pitfall 13: `python-dotenv` filling a deliberately empty variable
**What goes wrong:** a "key missing" test passes on CI and fails on a laptop that has a `.env`.
**How to avoid:** set the variable to the empty string in the subprocess environment (python-dotenv does not override existing variables); treat empty as missing in settings.

### Pitfall 14: Tracked build files re-added
**What goes wrong:** `git rm` of `db.sqlite3` and the `.pyc` files is undone by the next `git add -A` because `.gitignore` lacks `*.sqlite3`.
**How to avoid:** add the ignore entry in the same change.

## Code Examples

Skeletons only; they follow the patterns above and the planner turns them into tasks. Values that appear (column names, status strings, banner text, ages) are quoted from the cited files.

### 1. Supabase client and DATA-01 wire test

```python
# dlrcore/supabase.py
import requests
from django.conf import settings

class UpstreamError(Exception):
    """Any failure to get a usable answer from the database."""

_session = requests.Session()
_session.trust_env = False          # no netrc or proxy-derived Authorization header

def fetch(table, params):
    key = settings.SUPABASE_PUBLISHABLE_KEY
    try:
        resp = _session.get(
            f"{settings.SUPABASE_URL}/rest/v1/{table}",
            headers={"apikey": key, "Accept": "application/json"},   # never Authorization
            params=params,
            timeout=settings.SUPABASE_TIMEOUT,                       # e.g. (3.05, 5)
        )
        resp.raise_for_status()
        rows = resp.json()
    except (requests.RequestException, ValueError) as exc:
        raise UpstreamError(type(exc).__name__) from None            # never include the URL or headers
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise UpstreamError("unexpected shape")
    return rows
```

```python
# test: the headers on the wire (DATA-01). Run a stdlib http.server on 127.0.0.1:0, point
# settings.SUPABASE_URL at it, call supabase.fetch(...), then assert on the captured request:
#   captured.headers.get("apikey") == "TEST-KEY-NOT-REAL"
#   "Authorization" not in captured.headers
#   "TEST-KEY-NOT-REAL" not in captured.path
```

### 2. Data layer (cache, lock, back-off)

```python
# dlrcore/datalayer.py  (skeleton)
import threading, time
from dataclasses import dataclass
from datetime import datetime, timezone
from django.core.cache import cache
from . import supabase

TTL_S, BACKOFF_S = 120, 60
LATEST_SELECT = ("city,valid_time,rating_amps,static_rating_amps,status,"
                 "fallback_gates,exhausted,age_minutes,is_stale,is_provisional")
_lock = threading.Lock()

@dataclass(frozen=True)
class Snapshot:
    rows: list
    fetched_mono: float
    fetched_utc: datetime

@dataclass(frozen=True)
class LatestRatings:
    rows_by_city: dict      # only cities that have a row
    elapsed_s: float        # server seconds since the rows were fetched
    db_ok: bool
    last_success_utc: datetime | None
    never_had_data: bool

def _result(snap, db_ok):
    if snap is None:
        return LatestRatings({}, 0.0, False, None, True)
    return LatestRatings({r["city"]: r for r in snap.rows if "city" in r},
                         time.monotonic() - snap.fetched_mono, db_ok, snap.fetched_utc, False)

def get_latest_ratings():
    snap = cache.get("ttl")
    if snap is not None:
        return _result(snap, True)
    with _lock:
        snap = cache.get("ttl")                              # another thread may have filled it
        if snap is not None:
            return _result(snap, True)
        if cache.get("backoff"):                             # recent failure: do not call upstream
            return _result(cache.get("last_good"), False)
        try:
            rows = supabase.fetch("latest_rating", {"select": LATEST_SELECT, "order": "city"})
        except supabase.UpstreamError:
            cache.set("backoff", True, BACKOFF_S)
            return _result(cache.get("last_good"), False)
        snap = Snapshot(rows, time.monotonic(), datetime.now(timezone.utc))
        cache.set("ttl", snap, TTL_S)
        cache.set("last_good", snap, None)                   # None: never expires
        return _result(snap, True)
```

### 3. State function core (order, rounding, late)

```python
# dlrcore/states.py  (skeleton; strings come from a copy table, not inline)
from decimal import Decimal, ROUND_HALF_UP

LATE_AFTER_MIN = 90

def whole_percent(rating, normal):
    pct = (Decimal(str(rating)) / Decimal(str(normal)) - 1) * 100
    return int(pct.quantize(Decimal("1"), rounding=ROUND_HALF_UP))   # ties away from zero

def late_in_s(row, elapsed_s):
    if row is None or row.get("is_stale") is not False or row.get("age_minutes") is None:
        return 0.0
    return max(0.0, (LATE_AFTER_MIN - row["age_minutes"]) * 60 - elapsed_s)

def decide_state(row, elapsed_s):
    if row is None or late_in_s(row, elapsed_s) <= 0:
        return "data_late"
    status = row.get("status")
    if status == "fallback":
        return "normal_in_use"
    if status == "ok":
        pct = whole_percent(row["rating_amps"], row["static_rating_amps"])
        return "below_normal" if pct <= -1 else "weather_based"
    return "data_late"        # unrecognised status: provisional choice, see Open Question 2
```

### 4. Stubbing the fetch in Django tests

```python
from unittest import mock
from django.core.cache import cache
from django.test import TestCase
from dlrcore import supabase
from dlrcore.tests.fixtures import ROW_WEATHER_BASED

class HomePageFailSafeTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_database_down_never_had_data_does_not_crash(self):
        with mock.patch.object(supabase, "fetch", side_effect=supabase.UpstreamError("Timeout")):
            for url in ("/", "/history/", "/forecast/", "/?category=Austin", "/forecast/?category=Austin"):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_one_upstream_call_for_many_views(self):
        with mock.patch.object(supabase, "fetch", return_value=[ROW_WEATHER_BASED]) as f:
            for _ in range(5):
                self.client.get("/?category=Austin")
        self.assertEqual(f.call_count, 1)
```

### 5. Browser test skeleton for the three D-10 cases

```python
import datetime, os
from unittest import mock
os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")      # see Pattern 7
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import tag
from playwright.sync_api import sync_playwright, expect

@tag("browser")
class LiveScriptTests(StaticLiveServerTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(headless=True)
    @classmethod
    def tearDownClass(cls):
        cls.browser.close(); cls.pw.stop(); super().tearDownClass()

    def test_card_turns_late_offline(self):
        # fixture: Austin age_minutes 85 -> late_in_s 300
        ctx = self.browser.new_context(service_workers="block"); page = ctx.new_page()
        with mock.patch(...):                                    # stub dlrcore.supabase.fetch
            page.clock.install(time=datetime.datetime(2026, 11, 26, 12, 0, 0))   # before goto
            page.goto(self.live_server_url + "/?category=Austin")
            ctx.set_offline(True)
            page.clock.fast_forward("06:00")
            expect(page.locator("[data-city='AUSTIN'] [data-slot='label']")).to_have_text("Data late")
            expect(page.locator("[data-slot='banner']")).to_contain_text("Can't reach the dashboard server")

    def test_wrong_desktop_clock_changes_nothing(self):
        # same page; before: record label and age text; page.clock.set_system_time(+2 h);
        # fast_forward("00:15"); assert label and age text equal those of a run without the shift
        ...
```

### 6. Simulated hidden tab

```python
HIDE = """() => {
  Object.defineProperty(document, 'visibilityState', {get: () => 'hidden', configurable: true});
  Object.defineProperty(document, 'hidden', {get: () => true, configurable: true});
  document.dispatchEvent(new Event('visibilitychange'));
}"""
```

### 7. Script core (monotonic baseline, abort, visibility)

```javascript
// dlrcore/static/dlrcore/live.js  (skeleton, no library, no Date)
(function () {
  'use strict';
  var REFRESH_MS = 120000, TICK_MS = 15000, ABORT_MS = 10000;
  var baseline = performance.now();            // set again on every successful response
  var pollTimer = null, tickTimer = null;

  function elapsedS() { return (performance.now() - baseline) / 1000; }

  function fetchOnce() {
    var ctrl = new AbortController();
    var t = setTimeout(function () { ctrl.abort(); }, ABORT_MS);
    return fetch(URL, { cache: 'no-store', credentials: 'same-origin',
                        headers: { Accept: 'application/json' }, signal: ctrl.signal })
      .then(function (r) { if (!r.ok) { throw new Error('status'); } return r.json(); })
      .then(applyPayload)                      // resets baseline, clears banner, writes textContent only
      .catch(showServerBanner)                 // any rejection, non-2xx or bad shape
      .finally(function () { clearTimeout(t); });
  }
  function schedule() { pollTimer = setTimeout(function () { fetchOnce().finally(schedule); }, REFRESH_MS); }
  document.addEventListener('visibilitychange', function () {
    if (document.visibilityState === 'hidden') { clearTimeout(pollTimer); return; }
    fetchOnce().finally(function () { clearTimeout(pollTimer); schedule(); });
    tick();
  });
  // tick(): for each card, if elapsedS() >= lateInS then swap to the late text, else rewrite the age phrase
  // only when the whole minute changed. No arithmetic on rating values anywhere.
})();
```

### 8. Settings fragment

```python
# frontend/frontend/settings.py  (fragment)
import os, sys
from django.core.exceptions import ImproperlyConfigured

TESTING = "test" in sys.argv
DEBUG = os.getenv("DJANGO_DEBUG", "").lower() in {"1", "true", "yes"}
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY") or ("test-only-not-secret" if (DEBUG or TESTING) else None)
if not SECRET_KEY:
    raise ImproperlyConfigured("Set DJANGO_SECRET_KEY (see frontend/README.md).")
ALLOWED_HOSTS = [h for h in os.getenv("DJANGO_ALLOWED_HOSTS", "").split(",") if h] or (
    ["localhost", "127.0.0.1"] if DEBUG else [])
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_PUBLISHABLE_KEY = os.getenv("SUPABASE_PUBLISHABLE_KEY") or ("TEST-KEY-NOT-REAL" if TESTING else None)
if not (SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY):
    raise ImproperlyConfigured(
        "SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY must be set in the repo-root .env (see frontend/README.md).")
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "dlr-dashboard"}}
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| ISO 9241-110 "dialogue principles" (2006, seven names including error tolerance and suitability for individualization) | "Interaction principles" (2020), seven names including learnability and user engagement; individualization merged into controllability | 2020-05 | The traceability list must use the 2020 names |
| ISO 9241-112:2017 (detectability, freedom from distraction, discriminability, interpretability, conciseness, consistency) | Second edition 2025, same six principles under revised terms and guidance, "unambiguous interpretability" | 2025 (FDIS vote closed 2025-05-06) | Cite the 2025 edition; note 2017 for readers who have it |
| ISO 9241-171:2008 "Guidance on software accessibility" | ISO 9241-171:2025 "Software accessibility" | 2025-12 | Cite 2025 with a footnote to 2008 |
| Selenium and Firefox for Django browser tests | Playwright; Django's own test suite is migrating to it (a ticket proposes updating the LiveServerTestCase docs to Playwright) | ongoing | D-10 aligns with the direction; no Django-endorsed recipe yet, hence the `DJANGO_ALLOW_ASYNC_UNSAFE` note |
| Hand-written fake `Date` in browser tests | `page.clock` (Playwright 1.45+) | 2024 | One coherent fake clock including `performance` |

**Deprecated or outdated in this repo:**
- `frontend/functional_tests.py` and the Selenium packages: replaced by Playwright (D-10).
- `Authorization: Bearer` on Supabase reads: the contract says `apikey` only (rest-api.md, "Send the key in the `apikey` header only").
- Django 5.2 is a long-term-support release `[ASSUMED]`; no upgrade pressure inside this phase.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Mapping judgements in the candidate traceability table (which requirement carries which principle, which are gaps or not applicable) are mine | Standards Research | The owner reviews the list before it binds anything (D-14); low risk |
| A2 | ISA-101 principle glosses beyond the verified table of contents (four display levels' meanings, colour reserved for abnormal, style-guide-first) come from a vendor guide, not the standard | Standards Research | The list could overstate what the standard requires; label them secondary and have the owner or a copy holder confirm before Phase 3 cites them |
| A3 | `requests` may add an `Authorization` header from a netrc entry when `trust_env` is on | Pitfall 12 | Low; the wire-level test proves the actual headers either way |
| A4 | A `requests` timeout bounds each socket wait, not the total time | Pattern 1 | A slow-drip response could exceed the 5 s render budget; a hard deadline would need a worker thread |
| A5 | `pageshow` with `persisted` is worth handling for back-forward-cache restores | Pattern 4 | A restored page may briefly show old text until the next tick or poll; harmless extra code if unnecessary |
| A6 | Django 5.2 is an LTS release | State of the Art | None for this phase |
| A7 | A row the table cannot place should resolve to Data late (Caution, "Use normal rating") | Pattern 2, Open Question 2 | If the owner prefers Normal rating in use with "Reason not recorded", a malformed row looks calmer than it should |
| A8 | ISO 9241-112:2025 and ISO 9241-171:2025 are final published editions as of 2026-11 | Standards Research | 112:2025 was read as a Final Draft and 171:2025 only through a retailer page; if either is not final, cite the 2017 and 2008 editions and keep the principle names |
| A9 | A single server worker with threads is the intended runtime | Open Question 7 | With several workers, each has its own cache and upstream request rate multiplies by the worker count |
| A10 | `LocMemCache` entries disappear on a `runserver` auto-reload, which is acceptable in development | Pattern 1 | A developer may see "never had data" after each file save; harmless |

## Open Questions

1. **Loading versus Data unavailable when Django cannot get data on first render.**
   - What we know: UI-SPEC says a render must not wait on the database longer than about 5 seconds before it falls back to the Loading shell "and lets the script fetch" (`01-UI-SPEC.md:252`). D-05 says only when Django has never had data does it show "the Loading or unavailable state". UI-SPEC also defines "Data unavailable" for the never-had-data database-error case and copy for it.
   - What's unclear: whether a timeout with nothing cached is Loading or Data unavailable, and what the script's immediate fetch returns (the data layer is in back-off after that failure).
   - Recommendation: a render that exceeds the budget with an empty cache returns the Loading shell and the data layer records the failure. The script's immediate fetch hits the back-off and gets "database unreachable, never had data", which turns every card to Data unavailable with the never-had-data banner. A fast outright error with an empty cache goes straight to Data unavailable at render. UI-13's test then uses a stub that raises a timeout and a small budget setting. The owner or planner confirms.

2. **A row the ch. 5.2 table cannot place** (status missing or neither `ok` nor `fallback`, `rating_amps` missing under `ok`, `static_rating_amps` missing or zero).
   - What we know: ch. 5.2 lists four orders and nothing for this; PRD SW-NF1 says resolve toward the static rating and say so; memory note says a low-side normal-rating fallback is safe.
   - What's unclear: which state to show.
   - Recommendation: Data late with "Use normal rating" in the Caution role when the normal rating is known, and Data unavailable (dash) when it is not. Caution is visible, shows the safe value, and never claims a weather-based rating. Needs owner confirmation (A7).

3. **`performance.now()` can stop during system sleep** (MDN).
   - What we know: FRESH-02 forbids trusting the desktop clock; D-03 refetches on visible; a failed refetch after sleep leaves ages understated by the sleep time on macOS and Linux Chrome.
   - What's unclear: whether the owner accepts that residual risk. A one-way guard that also reads `Date` (use the larger elapsed) would fix sleep but would flip cards late when the desktop clock steps forward, which contradicts the wrong-clock criterion.
   - Recommendation: follow the spec (monotonic only), document the residual risk in `frontend/README.md` and the traceability list, and rely on D-03 plus the server banner. Ask the owner once.

4. **Which editions to cite for Parts 112 and 171.**
   - What we know: 2017 and 2008 are the editions most documents name; 2025 editions exist.
   - Recommendation: cite the current editions with the superseded ones in a footnote (A8).

5. **How age is derived for display.**
   - What we know: the database rounds age up; UI-SPEC rounds the displayed age down.
   - Recommendation: effective age in seconds is `age_minutes * 60 + elapsed_s`; display floors to whole minutes; late is `> 90 min` of that value. Fixture the three edges (89, 90, 91 with elapsed 0 and 30 s).

6. **Candidate gaps G-A, G-B, G-C** (Standards Research) need the owner's approval before they enter any requirements file (D-14).

7. **Runtime process model.**
   - What we know: hosting is undecided (Q6). `LocMemCache` is per process; `runserver` is one serving process using threads.
   - Recommendation: document "one worker, several threads" in the README (for example `gunicorn --workers 1 --threads 4` if gunicorn is later chosen; not added in this phase). If hosting forces several workers, switch the cache backend to `FileBasedCache` or a shared cache; the data layer talks only to `django.core.cache`, so the change is settings-only except for the monotonic stamp (fall back to the wall stamp).

8. **CI.** `.github/workflows` contains only the day-ahead manifest check; there is no frontend job. Browser tests will not run in CI unless the owner adds one (Chromium install, `--with-deps`). Out of scope for the roadmap; note in the README.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python 3.12 in `frontend/.venv` | Everything | Yes | 3.12 (Django 5.2.18 installed) | none needed |
| System `python3` | not used | Yes | 3.9.6 | Do not use; the app needs 3.12 (`fromisoformat`, `zoneinfo`) |
| Django, requests, python-dotenv, tzdata | Phase code | Yes | 5.2.18, 2.34.2, 1.2.4, 2026.5 | none |
| playwright (Python) | D-10 browser tests | No (not installed in `frontend/.venv`) | 1.65.2 available on PyPI | none; install per the checkpoint |
| Chromium for Playwright 1.65.2 | D-10 | Installed in the user cache during this research (Chrome for Testing 159.0.8154.6, headless shell v1255); build v1248 also cached for 1.64.x | v1255 | `playwright install chromium` on each machine |
| Network to `cdn.playwright.dev` | One-time browser download | Yes (download succeeded) | n/a | Corporate proxy teammates may need `PLAYWRIGHT_DOWNLOAD_HOST` or a pre-seeded cache |
| Node.js | not needed (no build step) | Yes (v26.9.0) | n/a | n/a |
| Supabase project, `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` | Live runs only; all tests are stubbed | Names defined in the repo-root `.env` (contents not read) | n/a | Tests use a fake key and stubbed fetch |
| Windows teammate machines | Path and `strftime` portability | Presumed (UTF-16 CRLF requirements file) | n/a | Avoid `%-I`; README gives both venv paths |

**Missing dependencies with no fallback:** none.
**Missing dependencies with fallback:** Playwright package and browser (install step with a human-verify checkpoint).

Side effects of this research the owner should know: scratch virtual environments and probe scripts live in `/tmp` (outside the repo); `playwright install chromium` for 1.65.2 added about 100 MB to `~/Library/Caches/ms-playwright`. Nothing in the repo was changed except this file.

## Validation Architecture

`workflow.nyquist_validation` is absent from `.planning/config.json` (the file has only `workflow._auto_chain_active`, `workflow.use_worktrees` and `graphify.enabled`), so this section is included.

### Test Framework
| Property | Value |
|----------|-------|
| Framework | Django 5.2.18 test runner (`unittest`), `StaticLiveServerTestCase` for browser tests; Playwright 1.65.2 sync API |
| Config file | none; tests discovered by `manage.py test`. Tag browser tests with `@tag("browser")` |
| Quick run command | `cd frontend && .venv/bin/python manage.py test dlrcore homepage --exclude-tag browser` (Windows: `.venv\Scripts\python`) |
| Full suite command | `cd frontend && .venv/bin/python manage.py test` (needs `playwright install chromium`) |
| Estimated runtime | Quick under 10 s; the three browser classes under 30 s (probe suites ran in about 1 s each) |

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| DATA-01 | Only `apikey` header; no `Authorization`; key not in URL; missing or empty key stops start-up with a clear message | unit plus wire-level (fake http.server) plus subprocess settings test | `manage.py test dlrcore.tests.test_supabase dlrcore.tests.test_settings` | Wave 0 |
| DATA-02 | `select` is exactly the 10 columns; one all-cities request; TTL 120 s (patched monotonic); script poll interval 120 s | unit; browser | `manage.py test dlrcore.tests.test_datalayer`; browser `test_polls_every_two_minutes` | Wave 0 |
| DATA-05 | Single-flight (10 threads, one upstream call); back-off 60 s after failure; no `assert_fresh` in `frontend/`; hidden tab fetches nothing; at most one request per endpoint per 60 s | unit; browser; grep test | `manage.py test dlrcore.tests.test_datalayer`; browser `test_hidden_tab_stops_polling` | Wave 0 |
| DATA-06 | No cross-city combination | code review plus AST smoke test (no `sum`/`min`/`max`/`statistics` over rating fields in `dlrcore` and `homepage`) | manual review item (the stated Done-when) plus `manage.py test dlrcore.tests.test_no_cross_city` | Wave 0 |
| DATA-07 | Script has no rating arithmetic, no `Date`; payload carries strings and seconds | grep test on `live.js`; code review | `manage.py test dlrcore.tests.test_script_static` | Wave 0 |
| DATA-08 | A row with an extra unknown column renders and decides identically | unit | `manage.py test dlrcore.tests.test_states.UnknownColumnTests` | Wave 0 |
| STA-02 | 91-minute row: Data late, normal rating amps, no dynamic value; no row; `is_stale` true with small age; late variant in payload | unit | `manage.py test dlrcore.tests.test_states` | Wave 0 |
| STA-03 | G4; EXHAUSTED with `exhausted` true; unknown `G9`; empty list; `G1`+`G4` two lines in check order; fallback row that is not stale; neutral role, no caution or error class | unit and view | `manage.py test dlrcore.tests.test_states homepage.tests` | Wave 0 |
| FRESH-02 | Offline: card past 90 min turns Data late within one tick; `Date` shifted +2 h changes no state or age; `late_in_s` arithmetic with elapsed; cached-row ageing | browser; unit | `manage.py test dlrcore.tests.test_live_browser --tag browser`; unit in `test_datalayer` | Wave 0 |
| UI-04 | A poll that changes every card's state moves no element box, scroll, focus or document identity (a `window` marker survives, proving no reload) | browser | `test_live_browser.test_in_place_update_moves_nothing` | Wave 0 |
| UI-13 | With no cache and a timeout, every panel shows "Loading", `aria-busy="true"`, and no digit in the panel text | view test | `manage.py test homepage.tests.LoadingStateTests` | Wave 0 |
| UI-14 | Database banner verbatim with last-success time and CST/CDT; server banner within one refresh interval of an aborted fetch; never-had-data banner; one banner at a time | view and browser | `manage.py test homepage.tests dlrcore.tests.test_live_browser --tag browser` | Wave 0 |
| UI-15 | Only three cities in the stub: fourth is Data late with "No rating received yet" | view test | `manage.py test homepage.tests.MissingCityTests` | Wave 0 |
| SW-F11 | The traceability list exists; every requirement ID it cites exists in `REQUIREMENTS.md`; every principle name from the verified lists above appears; every gap has a drafted ID and "Done when" | doc consistency script plus owner review | `manage.py test dlrcore.tests.test_traceability` (reads the markdown) | Wave 0 |
| SW-NF1 | Home, History, Forecast return 200 for database error, timeout, HTTP error, bad JSON and empty answers; no "dynamic" label on a fallback row | view tests (all of the above) | `manage.py test homepage.tests` | Wave 0 |
| SW-NF6 | No `django-insecure` literal in tracked files; `DEBUG` false by default; key string never in any response body or header; `db.sqlite3` and `.pyc` untracked | unit plus a one-time repository check in the plan | `manage.py test dlrcore.tests.test_settings dlrcore.tests.test_no_secret_in_output`; `git ls-files frontend` during review | Wave 0 |

Cross-cutting automated checks (each is one small test):
- **Forbidden wording** (ch. 2.3): render Home, History and Forecast in every state and assert the visible text (tags and attributes stripped with `html.parser`, not class names) contains none of: dynamic, static, DLR, ampacity, fallback, gate, stale, provisional, UTC, `G1` to `G6`, `EXHAUSTED`, city keys such as `CORPUS_CHRISTI`, "None minutes".
- **Age phrase vectors:** one file (`age_phrase_vectors.json`) with the UI-SPEC vectors (0 gives "just now"; 59 gives "59 min ago"; 60 gives "1 h ago"; 61 gives "1 h 1 min ago"; 190 gives "3 h 10 min ago"; 1500 gives "1 d 1 h ago") read by the Python test and by a Playwright test calling the script's phrase function.
- **No debug output:** a grep test that `print(` is absent from `frontend/` application code (finding X6).
- **Central Time strings:** `2026-11-11T20:00:00+00:00` gives "2:00 PM CST" and `2026-07-15T20:00:00+00:00` gives "3:00 PM CDT" (UI-07 examples; verified).

### Sampling Rate
- **Per task commit:** the quick command above.
- **Per wave merge:** the full command.
- **Phase gate:** full suite green, plus the manual items below, before `/gsd-verify-work`.

### Manual-only items (with reasons)
- DATA-06 and DATA-07 code review (the requirements define the check as code review).
- A visual check at 1366 px and 768 px of banner behaviour (UI-SPEC backstop rows) and the greyscale screenshot, which belong to `/gsd-ui-review` and Phase 2.
- Owner approval of any candidate gap (D-14).

### Wave 0 Gaps
- [ ] `frontend/dlrcore/tests/` package: `fixtures.py` (one row per state, plus G1, G4, G9, empty, G1+G4, fallback-not-stale, 91-minute, no-row, extra-column), `age_phrase_vectors.json`.
- [ ] Test modules named in the table above.
- [ ] `playwright` and `greenlet` in `frontend/requirements.txt`; `playwright install chromium` run once (behind the human-verify checkpoint).
- [ ] `os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")` in the browser test module.
- [ ] Delete `frontend/functional_tests.py`; remove the Selenium packages from the requirements file.
- [ ] `TESTING` branch in `settings.py` supplying a fake key and secret.

## Security Domain

`security_enforcement` is absent from `.planning/config.json`, so it is treated as enabled.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | No (no login; Q7 is open and out of this phase) | none |
| V3 Session Management | No (no sessions used) | none |
| V4 Access Control | Minimal: the app is read-only and public by owner decision; the JSON endpoint is GET-only | `require_GET`; no write path exists |
| V5 Input Validation | Yes: the `category` query parameter | Validate against the fixed list of four names (already done in `views.py`); an unknown value renders the empty state, never an error; never put request input into a cache key |
| V6 Cryptography | No custom crypto; transport is HTTPS to Supabase via `requests` default verification | Do not set `verify=False`; no hand-rolled signing |
| V7 Error handling and logging | Yes | `DEBUG` false by default; exception text from `requests` never includes the key because the client re-raises a bare `UpstreamError`; do not log URLs with parameters or headers |
| V8 Data protection | Yes: the publishable key | Server-side only; a test asserts the key string is absent from every response body and header (HTML, JSON, static JS) |
| V12 Files and resources | Static serving only | Django staticfiles in development; production static hosting is undecided (Q6) |
| V13 API | Yes: the new JSON endpoint | GET only, `no-store`, a documented schema, no user-controlled output keys |
| V14 Configuration | Yes | `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS` from the environment; no secret in the repo |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Key disclosure through HTML, JSON, JS, logs or an error page | Information disclosure | Server-side use only; bare `UpstreamError`; `DEBUG` false; leak test on all bodies |
| Credential in a URL (referrer, access logs) | Information disclosure | `apikey` header only; a wire-level test asserts the key is not in the path or query |
| Stale or hidden fallback shown as current | Tampering (integrity of the displayed rating) | The state function and the server-side ageing; the Data late flip with no network (SW-NF1) |
| Cache poisoning or memory growth through request-built keys | Tampering, Denial of service | Fixed cache keys; all four cities in one entry; city chosen in Python after validation |
| Upstream request amplification by many viewers or during an outage | Denial of service | Single-flight lock, 120 s TTL, 60 s failure back-off (DATA-05) |
| Script injection from server strings | Tampering | Django autoescape; script writes `textContent`, never `innerHTML` |
| Clickjacking | Spoofing | `XFrameOptionsMiddleware` already in `MIDDLEWARE` (`settings.py`); keep it |
| Host header abuse | Spoofing | `ALLOWED_HOSTS` set from the environment, empty only when `DEBUG` is false and explicitly configured |
| Secret committed in history | Information disclosure | The old `SECRET_KEY` literal and `db.sqlite3` stay in git history; the dashboard uses no sessions or signed data, so note it to the owner rather than rotate |

## Sources

### Primary (HIGH confidence)
- ISO 9241-110:2020 preview PDF (iTeh Standards, cover, contents, foreword, introduction, scope, clauses 3 to 4): https://cdn.standards.iteh.ai/samples/75258/83c8cf072187487686645aad04eff40e/ISO-9241-110-2020.pdf (read in full)
- ISO 9241-210:2019 preview PDF (iTeh): https://cdn.standards.iteh.ai/samples/77520/8cac787a9e1549e1a7ffa0171dfa33e0/ISO-9241-210-2019.pdf (read through clause 5.6)
- ISO 9241-11:2018 preview PDF (iTeh), cover and contents: https://cdn.standards.iteh.ai/samples/63500/33c267a5a7564f298f02bbd65721a181/ISO-9241-11-2018.pdf
- ISO 9241-112:2017 preview PDF (iTeh): https://cdn.standards.iteh.ai/samples/64840/7c6064e1009c4444a9063d2124b2c0c1/ISO-9241-112-2017.pdf
- ISO/FDIS 9241-112:2025 preview PDF (iTeh): https://cdn.standards.iteh.ai/samples/87518/98e83e10c5734955a388a2f54ebd346c/ISO-FDIS-9241-112.pdf
- ANSI/ISA-101.01-2015 contents and introduction excerpt: https://www.grahamnasby.com/files_publications/ANSI-ISA-101-01-2015_TOC-excerpt.pdf
- Playwright Python clock guide and API: https://playwright.dev/python/docs/clock and https://playwright.dev/python/docs/api/class-clock
- Playwright Python network guide, library guide, browsers guide: https://playwright.dev/python/docs/network , https://playwright.dev/python/docs/library , https://playwright.dev/python/docs/browsers
- Django 5.2 cache framework, async safety, LiveServerTestCase: https://docs.djangoproject.com/en/5.2/topics/cache/ , https://docs.djangoproject.com/en/5.2/topics/async/ , https://docs.djangoproject.com/en/5.2/topics/testing/tools/
- MDN: Performance.now, Page Visibility API, aria-live: https://developer.mozilla.org/en-US/docs/Web/API/Performance/now , https://developer.mozilla.org/en-US/docs/Web/API/Page_Visibility_API , https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Reference/Attributes/aria-live
- Probes run this session (scratch, outside the repo): `/tmp/pwscratch/clock_probe.py`, `vis_probe.py`, `abort_probe.py`, `/tmp/djprobe/test_pw.py`, `probeapp/tests_live.py`, `cache_probe.py`, `fmt_probe.py`
- In-repo files read this session: `01-CONTEXT.md`, `01-UI-SPEC.md`, `REQUIREMENTS.md`, `ROADMAP.md`, `STATE.md`, `docs/DASHBOARD-REQUIREMENTS.md`, `grounding/findings.md`, `grounding/coverage.md`, `grounding/unknowns.md`, `docs/COLUMN-GUIDE.md` (lines 38 to 57, 90 to 93), `docs/integration/rest-api.md` (sections), `supabase/migrations/20261026195124_expose_latest_rating.sql`, `frontend/frontend/settings.py`, `frontend/frontend/urls.py`, `frontend/homepage/views.py`, `frontend/homepage/supabase_utils.py`, the three templates, `frontend/requirements.txt` (UTF-16), `.planning/workstreams/dashboard-detail/HANDOFF.md`, `docs/Project Definition.md` lines 139 and 163 to 164

### Secondary (MEDIUM confidence)
- ISO 9241-171:2025 retailer page: https://www.boutique.afnor.org/en-gb/standard/iso-92411712025/ergonomics-of-humansystem-interaction-part-171-software-accessibility/xs146936/454693
- ISA ISA-101 standards page and InTech articles: https://www.isa.org/standards-and-publications/isa-standards/isa-101-standards , https://www.isa.org/intech/2020/september-october/isa-101-01-human-machine-interfaces-for-process-au
- Web search summaries on `performance.now()` and sleep (WebKit, Mozilla and Chromium bug reports and a 2016 write-up), consistent with MDN

### Tertiary (LOW confidence)
- Vendor guide on ISA-101 principles (display levels, colour use): https://hmilibrary.com/standards/isa-101 (labelled secondary wherever used; A2)
- Search-result summary of the 112:2017 definition of discriminability

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - all libraries already pinned and installed except Playwright, whose API was exercised on two versions.
- Architecture: HIGH for cache, time and browser behaviour (probed); MEDIUM for the exact JSON shape and module layout, which are the planner's discretion.
- Pitfalls: HIGH - each is either reproduced (async-unsafe, hidden tab, rounding, clock behaviour) or traced to a cited document.
- Standards: HIGH for ISO 9241-110, -210 and -11 wording and for the ISA-101 contents and purpose; MEDIUM for 9241-112 (2025 text read as a Final Draft) and 9241-171 (retailer abstract); LOW for ISA-101 principle glosses beyond the contents.

**Research date:** 2026-11-26
**Valid until:** 2026-12-26 for the stack and Playwright pins (Playwright releases roughly monthly and each release changes the browser build); standards findings stay valid until a new ISO edition appears.
