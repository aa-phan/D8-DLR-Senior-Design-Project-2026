# Phase 3: Integration and usability review - Research

**Researched:** 2026-11-29
**Domain:** Test tooling, usability-test protocol and results documentation for the Django 5.2 operator dashboard (`frontend/`). No new dashboard feature, no new package.
**Confidence:** HIGH on the code seams, fixtures and fault displays (all read or run this session); MEDIUM on protocol conventions (secondary sources); LOW on two items that need the owner (live credentials, T&E report layout).

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

All decisions below are the orchestrator's recommendations, accepted by the owner in full on 2026-11-30 ("go with all recommended answers"). Values marked **proposed** are starting values the team may change, but only before the first tester session.

#### Carried forward (decided before this discussion; do not re-open)
- Django 5.2 server-rendered dashboard with the Phase 1 data layer, schema 1 JSON and `live.js`; Playwright (pinned) is the only browser-test tool; vendored axe-core 4.14.1 for accessibility scans (Phase 1 D-10, Phase 2 D-19).
- The overview at `/`, cards linking to `/city/<slug>/`, which redirects to History until the dashboard-detail workstream takes the route over (Phase 2 D-01, D-05).
- UI-03's pass bar is fixed by the requirement: at least four of five non-technical testers answer correctly for a fixture with all four states present.
- UI-17: the response-time and satisfaction bars are written down before the first tester session. UI-19: the domain review is dated before the Phase 3 test and every finding carries a requirement ID.
- Owner-accepted Phase 2 limits stay as they are: cards may grow taller when a state changes (WR-01/02), and a Data unavailable city is counted but not named (WR-03). Testers may notice them; any finding is filed against UI-04 or OVR-02, not fixed here.
- The database is owned by Data Science; the dashboard's key is read-only.

#### Detail-view dependency
- **D-01:** Phase 3 runs now on what exists: the overview, the History page and the Forecast page. It does not wait for dashboard-detail (0 of 2 phases complete on 2026-11-30). - **Reversibility:** reversible - the detail view's share is added later without redoing these results.
- **D-02:** The detail view's share of criterion 1 (value match) and criterion 3 (review covering "the whole user experience", traceability row 98) is recorded as an explicit pending item in the results document, with the checks it needs written down, so it can be run when dashboard-detail Phase 2 completes. The ISO "Whole user experience" row stays "partial" until then.

#### Usability test setup
- **D-03:** Testers: five non-technical people who have not used the dashboard and are not on the project team, recruited by the team. Each is recorded by tester number only in the repository (no names or contact details); the team keeps the name list privately. **Owner action:** recruit them and fix the dates (open question Q4).
- **D-04:** Domain reviewer (UI-19): a real grid operator if one is available; otherwise a team member from the Power Systems sub-team acting as one. The review happens before the first tester session and is recorded with reviewer role, date and findings by requirement ID. **Owner action:** name the reviewer.
- **D-05:** Sessions run in person on a desk monitor at 1920 by 1080 (primary) in Chrome, with one session repeated at 1366 by 768. No remote sessions.
- **D-06:** Testers see a fixed fixture, not live data: all four states present (one city each), served locally so every tester sees exactly the same screen. A second fixture with a different arrangement of states is used for the response-time tasks, so a tester cannot answer from memory. The fixture mechanism is the planner's choice, but it must be impossible to enable in a deployed copy (DEBUG-only or test-only).
- **D-07:** Protocol per tester: (1) five-second view of fixture A, screen hidden, then the three UI-03 questions (which cities are on the normal rating, which are late, which are above normal); (2) timed tasks on fixture B with the screen visible ("Which city should you not trust right now?", "Which city has the most extra capacity?", "Open El Paso's details and come back"); (3) satisfaction rating. A written script is read the same way to every tester; no guidance beyond it.
- **D-08 (proposed bars):** response time median of 10 seconds or less per timed task across testers, measured from question read to answer; satisfaction mean of 4.0 or higher on a single 1 to 5 rating ("How easy was it to understand the dashboard?"). Task success is reported as correct answers out of N attempts. The bars are written into the results document, dated, before the first session.

#### Value-match and fault tests
- **D-09:** Criterion 1 runs against the live database: a script reads the current `latest_rating` rows (and the History and Forecast sources) through the existing data layer, renders the pages in Playwright, and compares every displayed value, unit label ("A per wire", "%") and timezone label (CST/CDT) with what the row implies. It reports per-field matches and mismatches and must show zero mismatches. It is kept in the repository as a runnable command and also has a fixture-based automated version in the test suite so it cannot silently rot.
- **D-10:** Criterion 2 injects faults at the data-layer boundary in automated browser tests, never by changing the real database: a row older than 90 minutes, a fallback row, a row with a missing status, and an unreachable database. Each produces the documented display from DASHBOARD-REQUIREMENTS.md ch. 5.2 and 6.8, captured as a screenshot for the report. Phase 1 and 2 tests that already prove a case are cited rather than duplicated.

#### T&E report and end-to-end scope
- **D-11:** Phase 3 writes its results into one Markdown document in this workstream (`docs/TEST-RESULTS.md`), laid out to paste into the Test and Evaluation Report's Software section. It does not edit the Test and Evaluation Report itself, which is untracked in the main checkout and owned by the whole team.
- **D-12:** SW-F12's end-to-end half is covered from the dashboard side only: observe that a new hourly row written by the Data Science pipeline appears on the overview within one 2-minute refresh, with timestamps recorded. Nothing in the pipeline is triggered or changed. Full-system integration (weather input to rating through the Data Science pipeline and PSS/E) is a cross-team test and is out of this phase's scope.

#### Deferred by the owner (2026-11-30)
- **D-13:** Recruiting the five testers (D-03) and naming the domain reviewer (D-04) are deferred by the owner. Planning and building proceed without them: the fixtures, the session script, the timing method, the dated bars, the results template, the value-match command and the fault checks are all built now. The tester sessions (UI-03, UI-17) and the domain review (UI-19) are left as one blocking human checkpoint at the end of the phase. Until they run, success criterion 3 stays open and the phase cannot be verified complete.

### Claude's Discretion
- How the value-match command and the fixture mode are built (management command, test-only view, settings flag), within D-06 and D-09.
- The results document's internal layout, as long as it carries the bars dated before the first session, per-tester results by number, task success out of N, the domain review record, the fault screenshots and the pending detail-view item.
- Whether timing uses a stopwatch or a small helper page, as long as the method is written down.

### Deferred Ideas (OUT OF SCOPE)
- Recruiting the five testers and naming the domain reviewer (D-13). The sessions and the review run once they exist.
- Full-system integration test (weather input through the Data Science pipeline and PSS/E to the dashboard): cross-team, outside this workstream (D-12).
- The detail view's share of the value match and the review: runs after dashboard-detail Phase 2 (D-02).
- Fixing the owner-accepted Phase 2 limits (WR-01 to WR-03) if testers flag them: a later phase.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| UI-03 | The overview passes the five-second test: a person who has not used the dashboard sees the overview for five seconds, then is asked which cities are on the normal rating, which are late and which are above normal. Done when at least four of five non-technical testers answer correctly for a fixture with all four states present. | Fixture A is `rows_all_states()` (one city per state). Answer key derived from `build_payload` so it cannot drift. Headed-browser runner gives a timed 5 s view. Sessions are the human checkpoint (D-13). See "Fixtures and answer keys" and "Human vs automated". |
| UI-17 | The usability review records each tester's satisfaction rating and an operator response time against a bar set before the test. Done when the results table has both for every tester and the bar was written down before the first test. | Bars block dated and committed before session 1; aggregator checks date order and completeness. Recording sheet columns and failure handling are specified below. |
| UI-19 | A domain user reviews the overview design before the Phase 3 test; every finding is filed against a requirement ID. Done when a review record names the reviewer and date, is dated before the Phase 3 test, and every finding carries a requirement ID. | Review record template plus a doc test that every finding ID exists in REQUIREMENTS.md and the review date precedes the first session date. Human step. |
| SW-F12 | Verify end to end: weather change reaches the dashboard within the trusted-duration refresh window; run the ISO 9241 usability review (PRD line 88). | Dashboard-side half: observation watcher with timestamps (D-12) and a corrected lag bar (see Pitfall 6). Usability half: sessions plus aggregator. Value-match and fault tests support the "outputs accurately reflected" test text of System Design Report 3.3. |
| SW-NF3 | Human-centred design (ISO 9241): operators interpret ratings and alerts without additional guidance; acceptance is the usability review in SW-F12 (PRD line 94). | Maps to ISO 9241-11 Effectiveness (UI-03 and task success), Efficiency and Satisfaction (UI-17) in ISO-9241-TRACEABILITY.md. Results doc states which traceability rows the data supports. |
</phase_requirements>

## Summary

Phase 3 builds no dashboard feature. It builds five things around the existing app: (1) an independent value-match checker with a live-data command and a fixture twin; (2) four browser fault-injection tests with screenshots; (3) tester-facing fixtures A and B behind a DEBUG-only runner; (4) a usability protocol, recording sheet, dated bars and an aggregator; (5) `docs/TEST-RESULTS.md` laid out for the T&E report. Everything automatable can run now. Criterion 3 cannot complete without five testers and a domain reviewer (D-13), so the plan must end in one blocking human checkpoint and the phase stays `human_needed` until the results document has no pending markers.

The existing harness is a strong base. This session the Phase 1/2 verify commands both ran green: `manage.py test dlrcore homepage --exclude-tag browser` ran 471 tests OK in 45 s, and `manage.py test dlrcore.tests.test_live_browser --tag browser` ran 44 tests OK in 31 s. A spike also proved the key mechanism for both new commands: a Django `LiveServerThread` started outside any test, with `dlrcore.supabase.fetch` patched to fixed rows, served the overview to headless Chromium under Playwright's fake clock, and the card text read back correctly (output quoted under Code Examples).

Five findings change how the phase should be planned. (a) Dashboard-detail has not started, so the ROADMAP dependency is unmet and D-01 waives it; "Open El Paso's details" opens the History page, which shows a note that history is unavailable. (b) A value-match script that uses the dashboard's own `decide_state` and formatters as its oracle proves nothing; it needs an independent oracle and negative controls. (c) The "missing status" display is not in DASHBOARD-REQUIREMENTS ch. 5.2 or 6.8; it is documented only in FOUNDATION-INTERFACE.md and the Phase 1 decisions, so the fault test must cite that. (d) D-12's bar "within one 2-minute refresh" can be exceeded by a correct system: server cache TTL (120 s) plus browser poll (120 s) gives a worst case near 240 s. (e) The T&E report is untracked in the main checkout and was not inspected, so the results layout is unconfirmed.

**Primary recommendation:** Put all oracle, fixture and aggregation logic in `dlrcore/tests/` (outside the hygiene scans), keep the two management commands thin, freeze the real rows once and serve them through a patched `supabase.fetch` so render and oracle see the same rows, and end the phase with a single `checkpoint:human-action` plan whose artifacts (protocol, run sheet, recording sheet, review template, bars) are all built and committed before any tester sits down.

## Dependency status: dashboard-detail

| Fact | Evidence |
|------|----------|
| dashboard-detail is not started: "Status: Not started", "Phases Complete: 0 of 2", "Last Activity: 2026-11-25" | [VERIFIED: .planning/workstreams/dashboard-detail/STATE.md, Current Position and Progress sections] |
| Its phases directory is empty | [VERIFIED: `ls .planning/workstreams/dashboard-detail/phases` printed nothing] |
| No detail-view code exists: git history touching `frontend/citydetail` and the workstream shows only documentation commits (09747ee, 1f531f8, e91373a) | [VERIFIED: `git log --all --since=2026-11-20` over those paths] |
| ROADMAP Phase 3 says "Depends on: Phase 2 and the dashboard-detail workstream's last phase" | [VERIFIED: software-dashboard/ROADMAP.md, Phase 3 block] |
| Its Phase 2 owns DET-03, DET-04, DATA-04, UI-09, UI-10 and replaces `/history/` and `/forecast/` | [VERIFIED: dashboard-detail/ROADMAP.md, Phase 2 criterion 5] |

What it means for this phase:
1. The ROADMAP dependency is not met. D-01 waives it deliberately; record the waiver in the plan frontmatter or objective so a verifier does not read it as an oversight.
2. Testers' task 3 ("Open El Paso's details and come back") lands on `/history/?category=El Paso`, a one-city page that includes a city selector form and the note "Rating history is not available on this page yet." [VERIFIED: homepage/templates/history.html and home.html read this session; views.py `city_redirect` lines 126-138]. A tester may be confused by it. File any finding against OVR-03 or DET-03, say so in the protocol, and do not change the task wording.
3. The detail share is written down as pending (D-02). Checks to list, taken from the dashboard-detail success criteria: DET-01 weather drivers in F, mph and W/m2 equal the conversion of the `city_rating` values and show "No weather reading" with no zeros; DET-02 forecast text follows `forecast_status` with no number for `cold_start` or `failed`; DET-05 "About this rating" equals `rating_basis` character for character; DET-06 Technical details collapsed and lists all 22 fields; DET-03 chart points equal the `city_rating` rows for 24 h and 7 d; DET-04 day-ahead rows with band, percentage, Central Time and the label "Planning estimate, not validated. Does not affect the current rating."; UI-09 and UI-10. Also: extend the value-match run to the detail page, repeat task 3 on the real detail view, and re-run the keyboard walk.
4. UI-19 reviews "the overview design" only, so the domain review is not blocked by the missing detail view.
5. Discrepancy to resolve while planning: D-02 says the ISO "Whole user experience" row stays "partial", but ISO-9241-TRACEABILITY.md gives that row the status `process evidence`; the row that is `partial` is "Users involved throughout design and development" (and "Learnability") [VERIFIED: ISO-9241-TRACEABILITY.md rows read this session]. Do not edit statuses blindly: `test_traceability.py` validates the document against a fixed vocabulary and a fixed principle order, and has a test named `test_no_em_or_en_dash_anywhere` (line 165).

## Architectural Responsibility Map

This phase is test and documentation tooling, so tiers are the ones the tooling crosses.

| Capability | Primary tier | Secondary tier | Rationale |
|------------|-------------|----------------|-----------|
| Value-match oracle (expected text from a raw row) | Python test support (`dlrcore/tests/`) | none | Must not import the dashboard's own state or formatting code, or it is circular |
| Reading displayed values | Browser (Playwright, fake clock) | none | `live.js` rewrites slots, so only the browser shows what an operator sees |
| Fault injection | Data-layer seam (`dlrcore.supabase.fetch` patched) | Browser assertions | Established pattern; the real database is never written (CONTEXT code_context) |
| Tester fixtures A and B | Dev-only server (management command, refuses unless DEBUG) | Python fixtures module | Satisfies D-06 without a code path in the deployed request path |
| Five-second timing and screen hiding | Headed browser driven by the runner | Facilitator | A 5 s timer in code is exact; a facilitator stopwatch is not |
| Response-time capture | Human with stopwatch (or helper) | Aggregator script | A 10 s bar tolerates human timing error of about 0.5 s |
| Results aggregation and bar checks | Python (pure functions, stdlib `csv`) | Django test | Keeps the dated-bars and requirement-ID rules checkable |
| Hourly-row observation (SW-F12 half) | Long-running script with wall clock | Real server plus real database | Cannot be simulated; needs a real pipeline write |
| Results and protocol documents | Markdown in the workstream `docs/` | Doc tests | Existing pattern (`test_docs.py`, `test_traceability.py`) |

## Standard Stack

### Core (all already pinned; nothing to install)
| Library | Version | Purpose | Why standard |
|---------|---------|---------|--------------|
| Django | 5.2.18 | App, test runner, management commands, `LiveServerThread` | Project stack [VERIFIED: frontend/requirements.txt] |
| playwright (Python) | 1.65.2 | Only browser-test tool (carried-forward decision) | [VERIFIED: frontend/requirements.txt]; Chromium present, 44 browser tests ran green this session |
| greenlet | 3.5.6 | Playwright dependency | [VERIFIED: frontend/requirements.txt] |
| requests | 2.34.2 | Imported only by `dlrcore/supabase.py` | [VERIFIED: requirements.txt; test_hygiene.py `test_only_the_data_client_imports_requests`] |
| tzdata + stdlib `zoneinfo` | tzdata 2026.5 | Independent CST/CDT oracle | [VERIFIED: requirements.txt] |
| axe-core (vendored) | 4.14.1 | Existing accessibility scans; reuse on fixtures A and B if wanted | [CITED: STATE.md decision 02-02] |
| stdlib `csv`, `json`, `statistics`, `datetime` | n/a | Recording sheet, aggregation | No dependency needed |

### Alternatives considered
| Instead of | Could use | Tradeoff |
|------------|-----------|----------|
| In-process `LiveServerThread` for both commands | `runserver --noreload` in a thread | `LiveServerThread` is a Django test class used outside tests; it worked in the spike but is not a documented public API [ASSUMED: stable across Django versions]. `runserver --noreload` is the documented fallback; never use the autoreloader because it forks and loses the patch |
| Facilitator stopwatch for 5 s | JS timer in the runner | Use the runner (code) for the five-second view; stopwatch only for the 10 s tasks |
| New packages (pandas, BeautifulSoup, a timer app) | stdlib and Playwright locators | Not needed; keeps the supply-chain gate empty |

**Installation:** none. Do not add a dependency in this phase.

**Version verification:** versions above were read from `frontend/requirements.txt` and the test run (Playwright and Django imported and ran). No registry lookup was needed because no package is added.

## Package Legitimacy Audit

No new external package is recommended, so no package legitimacy check was run and no `checkpoint:human-verify` install task is needed. If the planner is tempted to add one (for example a CSV or HTML parser), stop: stdlib `csv` and Playwright locators cover every need here, and any addition must go through the Phase 1 plan 01-02 package gate.

**Packages removed due to [SLOP] verdict:** none (none proposed)
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System architecture diagram

```
                         REAL DATABASE (Supabase, read-only key)
                                   |  one read each: latest_rating, day_ahead_upcoming
                                   v
    fixtures A / B / fault rows    FROZEN ROWS (list of dicts, recorded once)
    (dlrcore/tests/fixtures.py)           |
              \                          /
               v                        v
        patched dlrcore.supabase.fetch  (same process; LocMemCache shared)
                         |
                         v
        in-process Django server (LiveServerThread, StaticFilesHandler)
        pages: / , /history/?category=X , /forecast/?category=X , /api/ratings/
                         |
        +----------------+--------------------------------+
        |                                                 |
        v                                                 v
  PLAYWRIGHT (fake clock, 1366x768 / 1920x1080)     PLAYWRIGHT headed (session runner)
  reads visible [data-slot] text                    fixture A: show 5 s, then about:blank
        |                                           fixture B: stay on screen for timed tasks
        v                                                 |
  INDEPENDENT ORACLE(row, elapsed bracket)                 v
  expected label, headline, amps, age, until,        facilitator + stopwatch + recording CSV
  reasons, tz label, forecast cells                          |
        |                                                    v
        v                                            AGGREGATOR: x of N, medians, mean,
  per-field MATCH / MISMATCH table, exit code        bars vs dates, finding IDs valid
        |                                                    |
        +-------------------> docs/TEST-RESULTS.md <---------+
                                (+ fault screenshots, pending detail-view list)

  SW-F12 observation (separate, real wall clock):
  real runserver + headless page on /  ||  60 s DB poll of computed_at  ->  timestamped log
```

### Recommended project structure

```
frontend/dlrcore/
  management/__init__.py                      # new (no management dir exists today)
  management/commands/__init__.py
  management/commands/value_match.py          # live run: read, freeze, serve, render, compare, report
  management/commands/usability_session.py    # DEBUG-only fixture server + five-second runner
  management/commands/observe_refresh.py      # SW-F12 dashboard-side watcher (or a plain script)
  tests/valuematch.py                         # oracle + collector + comparer (pure, importable)
  tests/usability_fixtures.py                 # fixture A, fixture B, answer keys, derived from build_payload
  tests/usability_results.py                  # CSV parse, bars check, date checks, finding-ID check
  tests/test_valuematch.py                    # fixture twin (browser tag) + negative controls (no browser)
  tests/test_usability_fixtures.py            # states per city, answer keys, guard refuses without DEBUG
  tests/test_usability_results.py             # aggregator and doc-structure tests
frontend/homepage/test_fault_injection_browser.py   # criterion 2, four faults + screenshots
.planning/workstreams/software-dashboard/
  docs/TEST-RESULTS.md                        # D-11, paste-ready for the T&E Software section
  docs/USABILITY-PROTOCOL.md                  # facilitator script, setup, rules
  docs/USABILITY-RECORDING-SHEET.csv          # blank per-tester sheet (tester number only)
  docs/DOMAIN-REVIEW.md                       # review template and record
  phases/03-integration-and-usability-review/03-screenshots/   # precedent: 01-05-screenshots/
```

Why oracle and fixtures sit in `dlrcore/tests/`: the hygiene scans skip any directory named `tests` [VERIFIED: test_hygiene.py `SKIPPED_DIRS`; test_no_cross_city.py `SKIPPED_DIRS`], and the new commands must still pass the scans that do cover them (no `print`, no `requests` import, and no `sum`, `min` or `max` call whose arguments mention `rating_amps`, `static_rating_amps`, `amps`, `rows_by_city`, `cities` or `CITIES` [VERIFIED: test_no_cross_city.py `COMBINERS` and `MENTIONS`]). Use `self.stdout.write` in commands.

### Pattern 1: freeze the rows, then serve and compare the same rows
**What:** Read the real rows once through `supabase.fetch` (read-only), keep that list, then patch `dlrcore.supabase.fetch` to return it for the rest of the run. The pages and the oracle then see identical rows; a new hourly row arriving mid-run cannot cause a false mismatch, and the 120 s cache expiry cannot trigger a second real read.
**When to use:** the live value-match command. The fixture twin is the same function fed `rows_all_states()` and friends.
**Why not "just call `get_latest_ratings()` and compare":** after 120 s the in-process server would refetch the real database and could return a newer row than the oracle holds.

### Pattern 2: bracket the elapsed time, do not equal it
The server ages every row by the seconds since it read the answer: `effective_s = max(0, age_minutes * 60 + elapsed_s)` [VERIFIED: states.py line 260]. The oracle cannot know `elapsed_s` exactly, so compute it before and after the page load and accept any age phrase in the bracket; also install the fake clock so the script's own ticker does not rewrite the age. If the bracket straddles the 90-minute boundary (`LATE_AFTER_S = 5400`, states.py line 40), report "indeterminate, rerun" rather than a mismatch.

### Pattern 3: unclaimed visible slot is a mismatch
Collect every visible `[data-slot]` text on the page, run each through the oracle map, and fail on any visible slot the oracle does not claim. This is what makes "every displayed value" checkable rather than a hand-picked list.

### Pattern 4: negative controls
A checker that cannot fail is worthless (the existing `test_no_cross_city.py` has `ScannerTests` for exactly this reason). The twin test must also feed the comparer a deliberately wrong rendering (for example amps off by 1, "per wire" removed, "CST" swapped for "CDT", a stale value shown as current) and assert it reports each as a mismatch.

### Anti-patterns to avoid
- **Oracle = system under test.** Do not import `dlrcore.states`, `dlrcore.formatting` or `dlrcore.payload` into the oracle. The only shared inputs are the raw row and the requirements text.
- **Reading `text_content()` for display text.** It joins the headline figure and words without a space ("+18%above normal") and returns text of hidden slots (the hidden "Current until" label on a late card). Use `inner_text()` on specific slots and check visibility [VERIFIED: spike output this session].
- **Running the live command through `manage.py test`.** Under test the settings replace the URL and key with fakes (`TESTING = "test" in sys.argv`, settings.py lines 22 and 32-34). Also never pass a bare argument `test` to any command: it flips `TESTING` because the check is list membership.
- **Using `runserver` with the autoreloader.** The reloader forks; the patch is lost in the child.
- **Tampering with the real database for faults.** Forbidden by D-10.

## Don't Hand-Roll

| Problem | Don't build | Use instead | Why |
|---------|-------------|-------------|-----|
| Live server for a script | A custom WSGI loop | `django.test.testcases.LiveServerThread` with `StaticFilesHandler` (spike-verified), fallback `runserver --noreload` | Static files and threading handled |
| Fake clock in the page | Sleeping in tests | `page.clock.install(time=...)` and `fast_forward` | Already the repo pattern (`test_live_browser.py` lines 58-74) |
| Screenshots | A new capture helper | Copy the `shot()` pattern from `homepage/test_overview_browser.py` lines 47-53 (env var `DLR_SCREENSHOT_DIR`, full page) | Proven; write to the committed `03-screenshots/` folder |
| Fault injection | Network blocking or DB tampering | `stub_fetch(rows=..., error=UpstreamError("connection"))` from `dlrcore/tests/browser.py` lines 89-102 | Real DB never touched |
| Timezone label | Hand-coded CST/CDT date rules | stdlib `zoneinfo` (`America/Chicago`) in the oracle | DST edge cases are correct for free |
| Rounding | `round()` or `format(x, ",.0f")` | `Decimal` with `ROUND_HALF_UP` | Dashboard rounds half up; Python `round` and `format` are half-even [VERIFIED: formatting.py module docstring lines 1-8] |
| Usability statistics | A stats package | `statistics.median`, `statistics.mean` | n = 5; nothing more is warranted |
| Survey or timer tooling | A web app | A CSV sheet, a phone stopwatch and the runner for the 5 s view | Fewest moving parts for five people |

**Key insight:** the risk in this phase is not engineering effort but false assurance: a checker that agrees with the code it checks, fixtures that differ between testers, bars written after the fact, or a results table with blanks. Each item above exists to prevent one of those.

## Fixtures and answer keys

Fixture A (five-second test) is `rows_all_states()`: Austin weather-based and provisional (2,150 of 1,825 A), Corpus Christi below normal (1,500 A), Midland normal rating in use (fallback, G4), El Paso data late (91 min, `is_stale` true) [VERIFIED: fixtures.py lines 89-101]. The spike rendered exactly that: Austin "Weather-based rating | +18% above normal", Corpus Christi "Below normal | 18% below normal", Midland "Normal rating in use | At normal rating", El Paso "Data late | Use normal rating | Last updated 1 h 31 min ago".

UI-03 answer key for fixture A: normal rating = Midland; late = El Paso; above normal = Austin. Derive it in code from `build_payload` states (state `normal_in_use`, `data_late`, `weather_based`) so a later state-rule change fails a test instead of silently invalidating the key.

Fixture B (timed tasks) needs a different arrangement with one city per state. A usable arrangement: Austin Data late, Corpus Christi Weather-based (+18%, 2,150 A, the largest amps on screen), Midland Below normal, El Paso Normal rating in use. Task keys: "not trust" = Austin; "most extra capacity" = Corpus Christi; task 3 returns to the overview. Make the largest-amps city and the highest-percentage city the same city so the key is unambiguous. Note that "not trust" has a defensible wrong answer (the fallback city) and a tester choosing it is a real finding against STA-03, not a flaw in the test.

Ages: the data layer re-reads the stubbed fetch every 120 s and the age returns to its fixture value, so a tester sees "Updated 12 min ago" tick up and snap back. This is harmless; record it in the protocol so the facilitator is not surprised. A fresh fixture row (12 min) has about 78 minutes before it would turn late, so a session cannot flip a card.

Fixed `valid_time` (2026-11-26) shows a "Current until 2:30 PM CST" that has nothing to do with the testing wall clock. Option: build `valid_time` from the launch time minus the row age, so the screen is plausible, with identical states for every tester. This is a discretion call; see Open Question 6.

## Fault injection (criterion 2)

Injection point is `dlrcore.supabase.fetch`, as in `stub_fetch`. Expected displays below are read from code and from the requirement text.

| Fault | Injection | Documented display | Where it is documented | Existing proof to cite (do not duplicate) |
|-------|-----------|--------------------|------------------------|-------------------------------------------|
| Row older than 90 min | `rows_all_states()` El Paso row, or `ROW_LATE_91` | State "Data late", headline "Use normal rating", amps "1,825 A per wire", age "Last updated 1 h 31 min ago", no "Current until", caution role, no dynamic value | DASHBOARD-REQUIREMENTS.md ch. 5.2 order 1 and STA-02 (quoted: "a fixture row 91 minutes old shows "Data late", the normal rating, and no dynamic value on the card.") | `test_states.py` (`state(fx.ROW_LATE_91)` near lines 164 and 223); `test_wording.py` line 139 |
| Fallback row | `ROW_FALLBACK_G4` | "Normal rating in use", "At normal rating", amps per wire, plain reason line, neutral (not caution) role | ch. 5.2 order 2 and STA-03 | `test_states.py` line 35; `homepage/tests.py` line 376 `test_fallback_is_neutral_and_never_an_error` |
| Missing status | `ROW_STATUS_MISSING` = `without(row(), "status")` | Data late, "Use normal rating", amps "1,825 A per wire", age phrase "Last updated 12 min ago", late_in_s 0 | NOT in ch. 5.2 or 6.8. Documented in FOUNDATION-INTERFACE.md lines 210-211: "`data_late` ... no row, a late rating, or a row the table cannot place" and in STATE.md Phase 1 decision 01-04 | `test_states.py` `MalformedRowTests.test_unknown_or_missing_status_is_data_late_with_normal_amps` (line 316) |
| Database unreachable, never had data | `stub_fetch(error=UpstreamError("connection"))` on a clean cache | Four "Data unavailable" cards and the banner "Can't reach the rating database. No ratings have been received yet." | ch. 6.8 UI-14 (third banner) and UI-15 | `test_live_browser.py` `DatabaseBannerTests.test_never_had_data_shows_the_never_banner_and_unavailable_cards` (line 292) |
| Database unreachable after a success | success, then `side_effect = UpstreamError("connection")` with `ttl_zero()` | Database banner "Can't reach the rating database since {time}. Ratings below are from the last successful update.", cards keep their values and keep ageing | ch. 6.8 UI-14 | `test_live_browser.py` `DatabaseBannerTests.test_database_down_shows_the_database_banner` (line 278) |

The new browser tests add what the existing ones lack: the overview at `/` (not only the one-card page), all four states in one frame, and a saved screenshot per fault for the report. Assert the displayed words from the table, not just the `data-state` attribute. Because the unit and browser tests already prove each case, the new tests should be one short class (`FaultDisplayTests`) of five tests plus `shot()` calls, and the results document should list "proved by" lines pointing at both.

Flag for the planner: D-10 says each fault produces "the documented display from DASHBOARD-REQUIREMENTS.md ch. 5.2 and 6.8". For the missing-status row that is untrue as written. Cite FOUNDATION-INTERFACE.md, and optionally add one sentence to ch. 5.2 (requirements-document edits have a precedent in plan 01-08) so the documented display exists in the requirement text itself.

## Value-match design (criterion 1)

What "every displayed value" means, per page, from the templates read this session:

| Page | Visible values to claim | Unit / label to check |
|------|------------------------|-----------------------|
| Overview `/` card (per city) | state label, headline figure, headline words, amps line, age line, "Current until" time, reason lines, Provisional badge, estimate label (fixed text) | "%" in headline, " per wire" in amps line, "A" unit, CST/CDT on the "Current until" time |
| Overview summary | count line and named line | state words only; no ratings (DATA-06) |
| History `/history/?category=X` | the same city panel (same slots, minus provisional and until) | same as card |
| Forecast `/forecast/?category=X` | per row: time, predicted, range low, range high, time from now; "Outlook loaded at" | "A per wire" is in the column headers; Central Time label CST/CDT on every time |
| Banners | time in database and server banners | CST/CDT |
| `/api/ratings/` JSON | per-city `headline`, `amps_line`, `current_until_display`, `generated_display` | optional extra surface; cheap to add |

Oracle formulas (from requirements text, not from dashboard code): headline percent = round half up of `(rating / static - 1) * 100` as a whole number; "+N% above normal" for N > 0, "N% below normal" for N < 0, "Same as normal" for 0; amps = whole amps, half up, thousands separator, " A"; amps line "`{rating} per wire` · normal `{static}`" for ok rows and "`{static} per wire`" for fallback and late rows; "Current until" = `valid_time + 90 min` in `America/Chicago`, 12-hour clock with the zone abbreviation the zone database gives for that instant; age phrase from `floor((age_minutes * 60 + elapsed) / 60)`; Data late when `is_stale` is not false or effective age is 5,400 s or more [VERIFIED against states.py lines 241-312, read this session; the oracle restates them independently, it does not import them].

Time-zone edge cases the fixture twin must include: a winter row (CST) and a summer row (CDT), and a row whose `valid_time + 90 min` crosses the March DST change (for example `valid_time` 2027-03-14T07:00Z gives 01:00 CST, but "Current until" is 08:30Z = 3:30 AM CDT). Today's real rows (November 2026) are CST only, so the live run alone cannot prove the CDT label.

Report format: a table of (page, city, field, displayed, expected, MATCH or MISMATCH), a per-field summary, a total, and exit code 0 only when every field matches and no visible slot was unclaimed. Never print the URL or key. Live run prerequisite: a reachable database and the real publishable key in the environment; if the read fails, report "no observation" and exit non-zero, never "0 mismatches".

## Human vs automated (criterion 3)

| Part | Automatable now | Needs a person | Artifact that makes the human part runnable |
|------|-----------------|----------------|---------------------------------------------|
| Fixtures A and B, answer keys, "four states present" and "different arrangement" checks | Yes, with tests | No | `usability_fixtures.py` plus tests |
| DEBUG-only guard (cannot run in a deployed copy) | Yes, test that the command raises `CommandError` when `DEBUG` is false | No | `usability_session` guard and test |
| Five-second view with exact timing | Yes: headed browser, wait 5 s, navigate to `about:blank` | Facilitator presses Enter to start | `usability_session --fixture a` and protocol step text |
| Three UI-03 questions and scoring | Scoring yes (key from code) | Tester answers aloud; facilitator records | Recording sheet with answer columns, automatic correct/incorrect |
| Timed tasks on fixture B | Fixture and key yes | Tester performs; facilitator times with a stopwatch | `usability_session --fixture b`, script wording, timing rule, sheet columns |
| Satisfaction rating | Aggregation yes | Tester gives 1 to 5 | Exact question wording in the protocol |
| Bars written and dated before session 1 | Check yes (date order, and git commit date of the bars) | Owner confirms or edits bars before session 1 | Bars block in TEST-RESULTS.md, committed alone |
| Domain review | Template and ID validation yes | Reviewer reviews and signs | `DOMAIN-REVIEW.md` with fixture screenshots and a requirement-keyed checklist |
| Recruiting five testers, naming reviewer, dates | No | Owner (D-13) | Recruit checklist (non-technical, not on the team, has not used the dashboard) |
| Results into the T&E format | Draft yes | Team pastes into the report | `TEST-RESULTS.md` layout; placeholders marked `PENDING-HUMAN` |

Gate design: keep the normal test suite green while sessions are pending by making the structural doc tests pass with `PENDING-HUMAN` markers present, and add a separate completeness command (for example `manage.py check_results`) that exits non-zero while any marker remains, any tester row lacks a satisfaction rating or three task times, the bars date is not before the first session date, the domain review date is not before the first session date, or any finding lacks a valid requirement ID. That command is the phase gate for `/gsd-verify-work`.

Protocol content (the planner should have the protocol task write all of these): pre-registered bars block; recruit criteria; setup checklist (Chrome at 100 percent zoom, 1920 by 1080, one session at 1366 by 768, notifications off, dummy `SUPABASE_*` values and `DJANGO_DEBUG=1` exported because settings stop start-up without them [VERIFIED: settings.py lines 36-50 and README lines 71-73]); privacy line (tester number only, name list kept outside the repo, no recordings); verbatim script with exact question wording; the facilitator may answer nothing beyond the script ("Please do what you think is best"); no think-aloud during timed tasks, because thinking aloud inflates time on task [CITED: UXPA summary found by search, secondary source]; a 60 s cap per task recorded as a failure; timing rule (clock starts when the facilitator finishes reading the question, stops at the spoken answer, or at the overview being shown again for task 3); crash or interruption rule (discard the session, recruit a replacement, keep the discarded row marked); a short open debrief question whose answers become findings.

Definitions to write into the bars block (all editable only before session 1): UI-03 "answers correctly" means all three questions right for that tester (strict), with a per-question breakdown also reported; failed attempts count against task success and are excluded from the response-time median (the usual reporting convention [CITED: UXPA via search, secondary]), and the count of failures is shown beside the median; N is stated (5 testers times 3 tasks = 15 timed attempts, plus 5 five-second tests). Optional and flagged for the owner: a task-success bar (for example at least 4 of 5 per task, mirroring UI-03) because D-08 sets only the two numeric bars.

Method note: the five-second test is a recall method for a single-purpose screen with success thresholds set before testing [CITED: maze.co and related guides found by search, secondary sources]. The dashboard overview is a single-purpose screen, so it fits. With five testers every figure is descriptive, not statistical; say so in the results.

## SW-F12 dashboard-side observation (D-12)

What can be automated: a script that runs the real dashboard (real fetch, real clock), keeps a headless page on `/`, and records wall-clock times for (a) the moment its own read shows a new `valid_time` or `computed_at` for a city, polled no faster than every 60 s (DATA-05's rule, which the watcher should respect), and (b) the moment the page's "Current until" text changes for that city. `computed_at` is "When this row was last saved" in `latest_rating` [VERIFIED: COLUMN-GUIDE.md line 71] but is not in the dashboard's ten selected columns (`LATEST_SELECT`, datalayer.py line 35), so the watcher makes its own read with `select=city,valid_time,computed_at`; this adds no dashboard code and writes nothing.

What it cannot do: make the pipeline write. A row appears hourly when the external trigger runs (`dlr_live.yml` is dispatched hourly by cron-job.org [VERIFIED: .github/workflows/dlr_live.yml lines 9 and 18]), so the observation needs a window that spans one hourly write. A person only has to start and stop it and confirm the pipeline was running. If the pipeline is paused, the result is "not observed", not a pass.

Bar arithmetic to fix before the run. D-12 says "within one 2-minute refresh". The data layer serves a cached answer while it is under `DLR_CACHE_TTL_S` (120 s) old [VERIFIED: datalayer.py lines 88-92 and settings.py line 62], and the browser polls every `DLR_REFRESH_S` (120 s) [VERIFIED: settings.py line 64; payload.py line 147]. A row written just after a server read can therefore wait up to 120 s for the next server read and up to 120 s more for the next browser poll, a worst case near 240 s; with a single tab polling at exactly 120 s the cache-age comparison is borderline, so every second poll can still hit the old snapshot [analysis from the code above, not measured]. A correct system can fail a 120 s bar. Recommend the bar be stated as one of: end-to-end `page_seen - computed_at` at most 300 s (240 s worst case plus 60 s watcher resolution); or two numbers, server read within 120 s of the write and page within 120 s of that server read. This is Open Question 2. The System Design Report's actual requirement is "within the trusted duration refresh window" [VERIFIED: System Design Report.md section 3.3], and the trusted duration is 90 minutes ("Current until"), so any of these bars is stricter than the course text.

## Common Pitfalls

### Pitfall 1: A value-match that cannot fail
**What goes wrong:** The script compares page text to `build_payload` or `decide_state` output, so it agrees by construction and "zero mismatches" means nothing.
**Why it happens:** Reusing the dashboard's helpers is the shortest path.
**How to avoid:** Independent oracle from the requirements text (see Value-match design), plus negative controls that the comparer must flag, plus Pattern 3 (unclaimed slot fails).
**Warning signs:** The oracle module imports from `dlrcore.states`, `.formatting` or `.payload`.

### Pitfall 2: Live rows change or age between read and render
**What goes wrong:** A false mismatch from a new hourly row, an age minute that rolled over, or a cache expiry that refetches.
**How to avoid:** Freeze rows (Pattern 1), install the fake clock, bracket elapsed (Pattern 2), and treat a 90-minute straddle as indeterminate.

### Pitfall 3: Hidden or concatenated text read as display text
**What goes wrong:** `text_content()` returns "+18%above normal" and the hidden "Current until" label on a late card, so a correct page looks wrong or a wrong page looks right.
**How to avoid:** `inner_text()` on named slots, and a visibility check before claiming a slot.

### Pitfall 4: Fixture mode reachable in a deployed copy
**What goes wrong:** A flag or view that serves fake ratings to operators is a safety defect for a tool whose first rule is that a late rating never looks current.
**How to avoid:** Put the fixture server in a management command that raises `CommandError` unless `settings.DEBUG`, adds no URL, view, template or settings flag, and has a test that asserts the refusal. `wsgi.py` never calls management commands, so a deployed process cannot reach it by request.

### Pitfall 5: Settings stop start-up on a tester machine
**What goes wrong:** `manage.py usability_session` raises `ImproperlyConfigured` because `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` are absent, even though fixture mode never calls the database [VERIFIED: settings.py lines 36-50].
**How to avoid:** The protocol's setup step exports dummy values (`https://supabase.invalid`, a non-secret placeholder) and `DJANGO_DEBUG=1` inline, as the README documents for a single run (README line 98). Never put a real key on the tester machine.

### Pitfall 6: The D-12 bar is stricter than the system's design
See SW-F12 section: up to about 240 s is normal. Fix the bar before the observation, not after.

### Pitfall 7: Bars written after the fact
**What goes wrong:** UI-17 fails its own Done-when ("the bar was written down before the first test").
**How to avoid:** Commit the bars block alone, before any session; the aggregator compares that commit's date and the bars date field with the earliest session date and fails otherwise. Edits after session 1 must be refused by the check, not by memory.

### Pitfall 8: Findings with no requirement ID, or an invented one
**How to avoid:** Validate each finding ID against `REQUIREMENTS.md` (the `test_traceability.py` pattern for cited IDs), and give the reviewer and facilitator a one-page ID list in the templates. Findings that fit no ID are filed against the nearest and flagged for the owner, not left blank.

### Pitfall 9: The human checkpoint stalls the whole phase
**What goes wrong:** Everything waits for recruits and the verifier cannot close the phase (D-13).
**How to avoid:** Front-load all automated work and all human artifacts; make the last plan the only `autonomous: false` plan and keep it small (run sheet, collect, aggregate, paste). Record `human_needed` as the expected end state of the automated part so a verifier does not read the open item as a defect.

### Pitfall 10: A hygiene test breaks on the new commands
**What goes wrong:** `print`, a `requests` import, or `sum(... cities ...)` in `dlrcore/management/` fails `test_hygiene.py` or `test_no_cross_city.py`.
**How to avoid:** Keep commands thin, write via `self.stdout`, keep arithmetic in `dlrcore/tests/`. Also keep new Markdown free of em and en dashes (the traceability test enforces it for its own file; the workstream docs follow it).

### Pitfall 11: Tester privacy
Record tester numbers only. The name list stays outside the repository. Do not record audio or screen. Do not commit screenshots that show a browser address bar or any key; the fixture run uses placeholders, but the live value-match run must not capture the URL.

## Code Examples

### In-process server plus Playwright outside tests (spike, ran this session)
```python
# Source: scratchpad spike run via `manage.py shell` with dummy env and DJANGO_DEBUG=1
from unittest import mock
from django.contrib.staticfiles.handlers import StaticFilesHandler
from django.test.testcases import LiveServerThread
from playwright.sync_api import sync_playwright

with mock.patch("dlrcore.supabase.fetch", return_value=rows):
    thread = LiveServerThread("127.0.0.1", StaticFilesHandler, connections_override={}, port=0)
    thread.daemon = True
    thread.start(); thread.is_ready.wait(10)
    if thread.error: raise thread.error
    base = f"http://127.0.0.1:{thread.port}"
    with sync_playwright() as p:
        page = p.chromium.launch(headless=True).new_context(
            service_workers="block", viewport={"width": 1366, "height": 768}).new_page()
        page.clock.install(time=START)            # fake clock before goto
        page.goto(base + "/")
        # ... read slots with inner_text() ...
    thread.terminate()
```
Observed output (verbatim, `text_content()`, showing the concatenation pitfall):
```
AUSTIN | Weather-based rating | +18%above normal | 2,150 A per wire · normal 1,825 A | Updated 12 min ago | ['Current', 'until', '2:30', 'PM', 'CST']
EL_PASO | Data late | Use normal rating | 1,825 A per wire | Last updated 1 h 31 min ago | ['Current', 'until']
```
`DJANGO_ALLOW_ASYNC_UNSAFE=true` was set for the spike, as `dlrcore/tests/browser.py` does (lines 12-14); whether it is needed outside tests was not tested.

### Fault-injection test skeleton (pattern from `dlrcore/tests/browser.py` and `test_live_browser.py`)
```python
@tag("browser")
class FaultDisplayTests(OverviewLiveTestCase):          # homepage.test_overview_browser helper
    def test_database_never_reached(self):
        self.stub_fetch(error=UpstreamError("connection"))
        page = self.load_overview(width=1366, height=768)
        self.assertEqual(self.banner_text(page), NEVER_BANNER)      # constant already in test_live_browser
        for key in CITY_KEYS:
            self.assertEqual(self.card_text(page, key, "label"), "Data unavailable")
        shot(page, "fault-database-unreachable-never")
```

### Independent oracle skeleton (do not import dashboard modules)
```python
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

CT = ZoneInfo("America/Chicago")

def half_up(x):                       # amps and percent both round half up
    return int(Decimal(str(x)).quantize(Decimal(1), rounding=ROUND_HALF_UP))

def amps(x):                          # 2150 -> "2,150 A"
    return f"{half_up(x):,} A"

def until_text(valid_time_iso):       # valid_time + 90 min, labelled CST or CDT for that instant
    t = datetime.fromisoformat(valid_time_iso.replace("Z", "+00:00")) + timedelta(minutes=90)
    local = t.astimezone(CT)
    return f"{local.hour % 12 or 12}:{local.minute:02d} {'AM' if local.hour < 12 else 'PM'} {local.tzname()}"
```

### DEBUG-only guard (the whole of the fixture protection)
```python
class Command(BaseCommand):
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("usability_session runs only with DJANGO_DEBUG on.")
        ...
```
Test: run with `override_settings(DEBUG=False)` and assert `CommandError`; assert no URL pattern, template or setting mentions the fixture.

## State of the Art

| Old approach | Current approach | When changed | Impact |
|--------------|------------------|--------------|--------|
| ISO 9241-110:2006 dialogue principles | 2020 "interaction principles"; usability outcomes from ISO 9241-11 (effectiveness, efficiency, satisfaction) | 2018 and 2020 | The traceability list already uses the new names; the results doc should report the three outcomes by those names |
| Hand-timed, observer-side screen hiding for five-second tests | Tool-controlled exact 5 s exposure | common practice in remote tools | The headed-browser runner replicates the exact timing locally |

**Deprecated or irrelevant here:** Selenium (removed, D-10); SUS (considered and not chosen in the discussion log).

## Runtime State Inventory

Not a rename or migration phase. Omitted. Noted for completeness: the phase adds no stored data, no service config and no OS registration; the only external state it reads is the live `latest_rating` and `day_ahead_upcoming` views (read-only), and the only state it leaves behind is files in the repository.

## Environment Availability

| Dependency | Required by | Available | Version | Fallback |
|------------|-------------|-----------|---------|----------|
| `frontend/.venv` Python with Django | all commands and tests | yes | Django 5.2.18 (suite ran) | none needed |
| Playwright with Chromium (headless) | value match, faults, screenshots | yes | 1.65.2; 44 browser tests ran OK in 31 s | none needed |
| Non-browser suite | quick feedback | yes | 471 tests OK in 45 s | none needed |
| git | bars-commit date check | yes | worktree on `feature/dashboard` | none needed |
| Real Google Chrome for the session runner (`channel="chrome"`) | D-05 says Chrome | not probed | unknown | Playwright Chromium; record the browser used |
| Headed display and a 1920 by 1080 monitor | tester sessions | not applicable to this machine | human setup | none; in-person is locked (D-05) |
| Live Supabase URL and publishable key in the environment | live value match, observation | NOT VERIFIED | unknown | Owner runs the commands and pastes the report; or the executor runs them if the environment is already configured. An attempt to list the environment variable names was refused by the permission layer, so no observation was made |
| Network path to the live database | same | not probed | unknown | same |
| The hourly pipeline running | SW-F12 observation | unknown (owned by Data Science) | unknown | Report "not observed" |

**Missing dependencies with no fallback:** none for the automated build. Five testers and a domain reviewer are required for criterion 3 and are the D-13 checkpoint.
**Missing dependencies with fallback:** live credentials (owner-run command), Chrome (Chromium).

## Security Domain

`security_enforcement` is not set to false in the workstream config, so it applies [VERIFIED: software-dashboard/config.json and .planning/config.json contain no such key].

### Applicable ASVS categories
| ASVS category | Applies | Standard control |
|---------------|---------|------------------|
| V2 Authentication / V3 Session | no | Dashboard is read-only, no login, no session data (Phase 1 decision) |
| V4 Access control | yes | Fixture mode unreachable in a deployed copy: management command guarded by `settings.DEBUG`, no route |
| V5 Input validation | limited | New commands take no request input; fixture selection is a closed choice (`a` or `b`); recording CSV parsed with a strict schema |
| V6 Cryptography | no | none added |
| V8 Data protection | yes | Tester numbers only in the repository; no names, contact details, audio or screen recordings |
| V14 Configuration | yes | Dummy env on tester machines; live key only on the owner's machine; no key or URL in reports or screenshots; bind to 127.0.0.1 |

### Known threat patterns
| Pattern | STRIDE | Standard mitigation |
|---------|--------|---------------------|
| Fixture or demo data served to operators | Tampering, Elevation | DEBUG-only command, no URL or flag, refusal test |
| Secret or database host leaking into the report, logs or a screenshot | Information disclosure | Reports print row fields only; never `settings.SUPABASE_*`; the existing `test_no_secret_in_output.py` idea applied to command output; crop or avoid the address bar |
| Tester identity in the repository | Information disclosure | Number-only rule; name list outside the repo; do not commit raw notes with names |
| Fixture server bound to all interfaces on a shared network | Information disclosure | Bind 127.0.0.1 only |
| Stale or fake results claimed as live | Repudiation | Report records timestamp, source (live or fixture) and row count; "no observation" on a failed read |

## Validation Architecture

`workflow.nyquist_validation` is not set to false in any config read, so this section is included [VERIFIED: .planning/config.json and software-dashboard/config.json].

### Test framework
| Property | Value |
|----------|-------|
| Framework | Django 5.2 test runner (unittest); `StaticLiveServerTestCase` plus Playwright 1.65.2 sync API, tag `browser` |
| Config file | none; discovery by `manage.py test` |
| Quick run command | `cd frontend && .venv/bin/python manage.py test dlrcore homepage --exclude-tag browser` (471 tests, 45 s) |
| Browser run command | `cd frontend && .venv/bin/python manage.py test dlrcore.tests.test_live_browser --tag browser -v 2` (44 tests, 31 s); new browser tests run with `--tag browser` on their module |
| Full suite command | `cd frontend && .venv/bin/python manage.py test` (559 tests, 132 s at the Phase 2 verification [CITED: 02-VERIFICATION.md]) |

### Phase requirements to test map
| Req ID | Behavior | Test type | Automated command | File exists? |
|--------|----------|-----------|-------------------|-------------|
| SW-F12 (criterion 1) | Every visible slot matches the independent oracle for fixture rows, including CST, CDT and the DST straddle | browser | `manage.py test dlrcore.tests.test_valuematch --tag browser -v 2` | Wave 0 |
| SW-F12 (criterion 1) | The comparer flags wrong amps, missing "per wire", wrong zone label, unclaimed slot (negative controls) | unit | `manage.py test dlrcore.tests.test_valuematch --exclude-tag browser -v 2` | Wave 0 |
| SW-F12 (criterion 1, live) | `value_match` against the real rows reports zero mismatches | manual command (needs live key) | `cd frontend && .venv/bin/python manage.py value_match` | Wave 0 |
| SW-F12 (criterion 2) | Stale row, fallback, missing status, database unreachable (never and after success) each show the documented display; screenshots saved | browser | `manage.py test homepage.test_fault_injection_browser --tag browser -v 2` | Wave 0 |
| UI-03 | Fixture A has all four states, one city each; key derived from the payload | unit | `manage.py test dlrcore.tests.test_usability_fixtures --exclude-tag browser -v 2` | Wave 0 |
| UI-03, UI-17 | Fixture B differs per city from A, one city per state, key unambiguous | unit | same | Wave 0 |
| UI-03 | Runner refuses without DEBUG; no route or flag exposes fixtures | unit | same | Wave 0 |
| UI-17 | Bars dated before first session; every tester row has satisfaction and three times; medians and mean computed; failures handled per the written rule | unit | `manage.py test dlrcore.tests.test_usability_results --exclude-tag browser -v 2` | Wave 0 |
| UI-19 | Review record has reviewer role, date before first session, every finding ID exists in REQUIREMENTS.md | unit | same | Wave 0 |
| UI-03, UI-17, UI-19 | Sessions held, review held, results filled | manual (human checkpoint) | `manage.py check_results` exits 0 | Wave 0 (command); sessions after D-13 |
| SW-F12 (end to end half) | A new hourly row appears on the overview within the stated bar | long-running manual | `manage.py observe_refresh` over one hourly write | Wave 0 |
| SW-NF3 | Results document structure paste-ready, includes pending detail-view section | unit | `manage.py test dlrcore.tests.test_usability_results` | Wave 0 |

### Sampling rate
- **Per task commit:** quick run command for non-browser work, or the module's own `--tag browser` command for browser work
- **Per wave merge:** full suite (`manage.py test`), expect 559 plus new tests green
- **Phase gate:** full suite green; the automated criteria (1 and 2, and the results structure) complete; criterion 3 closes only when `check_results` exits 0 after the human checkpoint

### Wave 0 gaps
- [ ] `frontend/dlrcore/tests/valuematch.py` and `test_valuematch.py` (oracle, collector, comparer, twin, negative controls)
- [ ] `frontend/dlrcore/tests/usability_fixtures.py` and `test_usability_fixtures.py`
- [ ] `frontend/dlrcore/tests/usability_results.py` and `test_usability_results.py`
- [ ] `frontend/homepage/test_fault_injection_browser.py`
- [ ] `frontend/dlrcore/management/` package and the three commands
- [ ] Framework install: none (existing infrastructure covers it)

### Manual-only items and why
| Item | Why manual |
|------|-----------|
| Five-second test, timed tasks, satisfaction | Requires real non-technical people (D-03, D-13) |
| Domain review | Requires a real or acting operator (D-04, D-13) |
| Live value match and observation | Needs the live key and a real hourly pipeline write |
| Greyscale and layout judgments from Phase 2 | Already owner-passed; not repeated |

## Suggested plan shape (for the planner, not a decision)

1. **Wave 1, independent:** fixtures and answer keys with the DEBUG-only session runner (`usability_session`); value-match oracle, collector, comparer, twin and negative controls.
2. **Wave 2:** live `value_match` command and report (depends on wave 1 oracle); fault-injection browser tests with screenshots.
3. **Wave 3:** protocol, recording sheet, domain-review template, bars block (committed alone), aggregator, `check_results`, `TEST-RESULTS.md` skeleton with the pending detail-view list; `observe_refresh` watcher.
4. **Wave 4, final and blocking (`autonomous: false`):** owner recruits and names; run the live value match and the observation; domain review; five sessions plus the 1366 by 768 repeat; aggregate; paste results; `check_results` must exit 0.

Keep the bars edit, the first domain review and the first session in that date order; the order is itself evidence.

## Assumptions Log

| # | Claim | Section | Risk if wrong |
|---|-------|---------|---------------|
| A1 | `LiveServerThread` used outside tests stays usable across Django 5.x; it is a test-support class, not a documented public API | Standard Stack, Code Examples | Command breaks on a Django upgrade; fallback `runserver --noreload` in a thread |
| A2 | Real Chrome (`channel="chrome"`) is installed on the facilitator machine and works with the pinned Playwright | Environment Availability | Sessions run in Chromium instead; record which |
| A3 | The executor's environment has the live Supabase URL and key; otherwise the owner runs the live commands | Environment Availability | Criterion 1 live run and the observation are blocked until the owner runs them |
| A4 | A human stopwatch (about 0.5 s error) is adequate against a 10 s bar | Human vs automated | Borderline medians near 10 s are ambiguous; add a helper page only if results fall within 1 s of the bar |
| A5 | A single 1 to 5 item is an acceptable ISO 9241-11 satisfaction measure | Phase requirements | D-08 already locks it; ISO 9241-11 measure guidance was only read in secondary summaries, so a reviewer might ask for a standard scale (SUS was considered and not chosen) |
| A6 | "Answers correctly" for UI-03 means all three questions right; failed attempts excluded from the time median; 60 s cap | Human vs automated | Owner may prefer a different rule; it must be settled before session 1 |
| A7 | Worst-case dashboard lag near 240 s (cache TTL plus poll period) | SW-F12 section | If the owner insists on 120 s the system may fail it through no defect; resolve before the run |
| A8 | The T&E report's Software section expects results in a particular layout | Open Questions | The results document may need restructuring; report not inspected |
| A9 | Five-second test and timing guidance from vendor and tutorial sources reflects accepted practice | Human vs automated | Low: the method is simple and the bars are locked by the requirement |
| A10 | `DJANGO_ALLOW_ASYNC_UNSAFE` may be needed when Playwright's sync API runs inside a management command | Code Examples | A `SynchronousOnlyOperation` error at run time; set it as `browser.py` does |

## Open Questions

1. **What layout does the T&E report's Software section expect?**
   - What we know: the report is untracked in the main checkout and not readable from this worktree; ROADMAP criterion 4 says "replace the placeholders".
   - What is unclear: headings, tables and units of the placeholders.
   - Recommendation: ask the owner for the Software-section skeleton before the results template task, or design `TEST-RESULTS.md` sections to match the CONTEXT discretion list and adapt later.
2. **Which lag bar for D-12?** Recommend end-to-end at most 300 s, or the two-number form, stated before the run (see SW-F12 section).
3. **Exact pass and failure rules** for UI-03 (all three questions), task failures, the 60 s cap, and an optional per-task success bar. Settle and commit them with the bars.
4. **Fixture B arrangement and keys.** Recommend the arrangement given above; owner may change it before session 1.
5. **Are live credentials available to the executor?** Not verified. If not, the owner runs `value_match` and `observe_refresh` and pastes the output.
6. **Fixture clock:** static 2026-11-26 `valid_time` (identical screens, but a "Current until" unrelated to the room clock) versus `valid_time` derived from launch time (plausible, still identical states). Recommend derived, discretion item.
7. **Chrome versus Chromium** for sessions (D-05 says Chrome).
8. **Traceability edits.** Which ISO rows should change status after results, given `test_traceability.py` constraints and the "partial" versus "process evidence" mismatch in D-02. Recommend a small separate task that edits the document and runs `test_traceability` in the same commit.
9. **Task 3 wording on a page that has no real detail view.** Keep as written (D-07) and record the History page limitation in the protocol.

## Project Constraints (from CLAUDE.md)

No `CLAUDE.md` or `.claude/` directory exists in the worktree root [VERIFIED: `ls CLAUDE.md .claude` returned "No such file or directory"], and no project skills directory was found. The user's global instructions (brief, blunt, push back, no padding) shape how results and findings should be reported but impose no code rule. Repository conventions observed and enforced by tests, which the plan must respect:
- No `print` in application modules; use `self.stdout.write` in commands [VERIFIED: test_hygiene.py `NoPrintTests`].
- Only `dlrcore/supabase.py` imports `requests` [VERIFIED: test_hygiene.py `SingleClientTests`].
- No call that combines cities' rating or capacity values in application code (DATA-06) [VERIFIED: test_no_cross_city.py].
- Verify commands run as `cd frontend && .venv/bin/python manage.py test ...` and browser tests carry `@tag("browser")` [VERIFIED: 03-CONTEXT.md code_context; test_live_browser.py].
- The database is read-only for the dashboard; never write it (CONTEXT).
- No em or en dashes in the traceability document, a convention the workstream docs follow [VERIFIED: test_traceability.py line 165 test name].
- No secret in any tracked file or output [VERIFIED: test_hygiene.py `TrackedSecretTests`, test_no_secret_in_output.py].

## Sources

### Primary (HIGH confidence): files read or run this session
- `.planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-CONTEXT.md` and `03-DISCUSSION-LOG.md`
- `.planning/workstreams/software-dashboard/REQUIREMENTS.md`, `STATE.md`, `ROADMAP.md`, `docs/DASHBOARD-REQUIREMENTS.md` (ch. 5.1, 5.2, 6.1 to 6.9, 11, 13), `docs/ISO-9241-TRACEABILITY.md`, `docs/FOUNDATION-INTERFACE.md` (state table lines 176 and 210-211), `docs/COLUMN-GUIDE.md` (lines 59-103)
- `.planning/workstreams/dashboard-detail/STATE.md`, `ROADMAP.md`
- `docs/frontend/PRD.md` (SW-F11, SW-F12 line 88, SW-NF3 line 94) and `docs/System Design Report.md` section 3.3
- `frontend/dlrcore/{datalayer,payload,states,formatting,supabase,views}.py`, `frontend/homepage/views.py`, templates (`overview.html`, `history.html`, `home.html`, `forecast.html`, `_city_panel.html`, `base.html`), `frontend/frontend/{settings,urls}.py`, `frontend/requirements.txt`, `frontend/README.md`
- `frontend/dlrcore/tests/{fixtures,browser,test_live_browser,test_hygiene,test_no_cross_city,test_traceability,test_settings,test_states}.py`, `frontend/homepage/test_overview_browser.py`
- `02-VERIFICATION.md`, `02-UAT.md`, `02-VALIDATION.md`
- Command runs: non-browser suite (471 OK, 45 s), `test_live_browser` (44 OK, 31 s), and the in-process server spike (scratchpad script, output quoted above)

### Secondary (MEDIUM confidence)
- Five-second test method summaries: https://maze.co/guides/ux-research/five-second-test/, https://blog.logrocket.com/ux-design/step-by-step-guide-five-second-testing-ux, https://www.oreilly.com/library/view/the-ux-five-second/9780128005347/xhtml/CHP001.xhtml (found by search; not fetched in full)
- ISO 9241-11 measure mapping and reporting conventions (task completion, time on task, post-task ratings, exclude failed times): UXPA Journal (https://uxpajournal.org/?p=3814) and related secondary sources found by search

### Tertiary (LOW confidence)
- ISO 9241-11:2018 clause text was not read (paywalled); only the definitions quoted in ISO-9241-TRACEABILITY.md were used.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH, nothing new, versions read from `requirements.txt` and exercised by passing runs
- Architecture: HIGH for the in-process server, patching and fault seams (run or read this session); MEDIUM for the headed-browser five-second runner (not exercised)
- Fault displays: HIGH, read from code, tests and a rendered spike
- Usability protocol: MEDIUM, conventions from secondary sources; bars are locked by CONTEXT
- Observation bar: MEDIUM, arithmetic from code, not measured
- Pitfalls: HIGH for the repo-specific ones, MEDIUM for protocol ones

**Research date:** 2026-11-29
**Valid until:** 2026-12-29 for the code seams (stable); re-check the dashboard-detail status and the live-environment availability before the final checkpoint.
