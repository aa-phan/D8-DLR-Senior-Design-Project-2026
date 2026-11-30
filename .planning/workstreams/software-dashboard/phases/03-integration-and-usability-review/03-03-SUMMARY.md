---
phase: 03-integration-and-usability-review
plan: 03
subsystem: testing
tags: [django, management-command, playwright, usability, fixtures]

requires:
  - phase: 02-overview-screen
    provides: the overview at "/", dlrcore.payload.build_payload, dlrcore.tests.fixtures rows
provides:
  - usability_session management command (DEBUG-only fixture server, exact five-second view)
  - usability_fixtures module (fixtures A and B, payload-derived answer keys, D-07 question wordings)
  - dlrcore/management/ package for plans 03-04 and 03-05
  - four fixture screenshots for the domain reviewer's packet (UI-19)
affects: [03-04, 03-05, 03-06, 03-07]

plan_head_before: 9c5d9149a76b165ad7522dc578cffb3e4c3146d9
plan_head_after: c231cb3943f58c153207bdacf50cd994693681d6

actuals:
  tokens: 6400
  tasks: 2
  commits: 2

tech-stack:
  added: []
  patterns:
    - "Answer keys derived from build_payload over the fixture rows, never hand-written"
    - "Time-relative fixture rows: valid_time = launch minus base age, age counts up from launch"
    - "In-process LiveServerThread outside the test runner for a facilitator tool"

key-files:
  created:
    - frontend/dlrcore/management/__init__.py
    - frontend/dlrcore/management/commands/__init__.py
    - frontend/dlrcore/management/commands/usability_session.py
    - frontend/dlrcore/tests/usability_fixtures.py
    - frontend/dlrcore/tests/test_usability_fixtures.py
    - .planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-screenshots/fixture-a-1920x1080.png
    - .planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-screenshots/fixture-a-1366x768.png
    - .planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-screenshots/fixture-b-1920x1080.png
    - .planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-screenshots/fixture-b-1366x768.png
  modified: []

key-decisions:
  - "Fixture mechanism is a management command, not a view or settings flag, so a deployed process has no path to fixture ratings (wsgi never runs management commands)"
  - "Fixture rows take valid_time from the runner's launch time minus the row's age (RESEARCH Open Question 6, derived option); states, numbers and wording are identical for every tester"
  - "Fixture B uses RESEARCH's recommended arrangement; the owner may change it before session 1 (plan 03-07)"
  - "Fixture B most-capacity key raises ValueError on a tie, so an ambiguous fixture cannot ship"

requirements-completed: [UI-03, UI-17]

coverage:
  - id: D1
    description: "Fixtures A and B put each city in a different state, with answer keys derived from build_payload"
    requirement: UI-17
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_usability_fixtures.py#UsabilityFixtureTests"
        status: pass
    human_judgment: false
  - id: D2
    description: "usability_session refuses without DEBUG, binds 127.0.0.1, and nothing a deployed process loads mentions the fixtures"
    requirement: UI-17
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_usability_fixtures.py#SessionGuardTests"
        status: pass
    human_judgment: false
  - id: D3
    description: "Fixture A is on screen for 5.0 to 5.5 s, then replaced by a blank page, with the measured exposure printed"
    requirement: UI-03
    verification:
      - kind: automated_ui
        ref: "frontend/dlrcore/tests/test_usability_fixtures.py#SessionBrowserTests.test_fixture_a_is_shown_for_five_seconds_then_hidden"
        status: pass
    human_judgment: false
  - id: D4
    description: "Headed Google Chrome kiosk run on the facilitator's laptop (the automated test runs headless Chromium)"
    requirement: UI-03
    verification: []
    human_judgment: true
    rationale: "Headed kiosk mode and the chrome channel are not exercised by the automated test; the facilitator dry run in plan 03-06/03-07 covers it"
  - id: D5
    description: "Four fixture screenshots saved for the reviewer packet"
    requirement: UI-17
    verification:
      - kind: automated_ui
        ref: "playwright:03-screenshots/fixture-{a,b}-{1920x1080,1366x768}.png"
        status: pass
    human_judgment: false

duration: 6min
completed: 2026-11-30
status: complete
---

# Phase 3 Plan 03: Usability fixtures and session runner Summary

**A DEBUG-only `manage.py usability_session` command that serves fixture A or B on 127.0.0.1 through a patched data layer, shows the overview for an exact five seconds, and checks its answer keys against the dashboard's own payload.**

## Performance

- **Duration:** 6 min
- **Completed:** 2026-11-30T04:21Z
- **Tasks:** 2 (one tracer, one tdd auto)
- **Files modified:** 9 created, 0 modified

## Accomplishments

- Fixtures A and B: A is `rows_all_states()`; B puts every city in a different state (Austin late, Corpus Christi weather-based at 2,150 A, Midland below normal at 1,500 A, El Paso normal rating in use with G4). A test proves no city shares a state across the two.
- Answer keys come from `build_payload`, so a later change to the state rules fails a test: key A is normal = {Midland}, late = {El Paso}, above = {Austin}; key B is not trust = {Austin}, most capacity = {Corpus Christi}, details = El Paso. A tie for most capacity raises ValueError.
- `usability_session` refuses unless `settings.DEBUG`, adds no URL, view, template or setting (a scan test proves nothing a deployed process loads mentions the fixtures), serves through `LiveServerThread` on 127.0.0.1, and patches `dlrcore.supabase.fetch` for the whole run so no database is contacted.
- Fixture A: Enter, then the overview until all four cards are on screen with no `aria-busy`, then exactly 5.0 s (measured on the monotonic clock, printed as `Exposure: N.NN s`), then `about:blank`. Fixture B stays up until Enter. Viewports 1920x1080 and 1366x768, browsers chrome (default) and chromium, with a message for a missing Chrome.
- D-07 wordings live once in `usability_fixtures` (QUESTIONS_A, TASKS_B, SATISFACTION_QUESTION, SATISFACTION_SCALE).
- Ages stay truthful during a session: states hold at +30 min (fresh rows age 42), and the fresh weather-based row turns Data late at +79 min.
- Four screenshots saved in `03-screenshots/`; I viewed the 1920x1080 pair and each card matches the states in the plan's human-check.

## Task Commits

1. **Task 1: Tracer, fixture A served by the DEBUG-only runner for five seconds** - `8150dec` (feat)
2. **Task 2: Fixture B, key, timed-task mode, no-route proof, screenshots** - `c231cb3` (test)

Tracer gate: auto-mode off, `human_verify_mode` end-of-phase, tracer `<verify>` automated-only; re-run passed, so expansion continued.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] The runner's server rejected 127.0.0.1 as a host**
- **Found during:** Task 1
- **Issue:** `ALLOWED_HOSTS` is fixed at settings import time. Under `manage.py test` (DEBUG off at import) or with `DJANGO_ALLOWED_HOSTS` set, `127.0.0.1` is not accepted, so the page returned 400 and the card wait timed out.
- **Fix:** The command wraps its run in `modify_settings(ALLOWED_HOSTS={"append": "127.0.0.1"})`, enabled at start and disabled in the `finally` block. It is a run-time change that is never written anywhere, so `settings.py` is untouched, as the plan requires.
- **Files modified:** frontend/dlrcore/management/commands/usability_session.py
- **Commit:** 8150dec

**2. [Process] Fixture B code landed in Task 1's commit**
- The fixture B rows, key and runner mode were written together with fixture A and committed in Task 1. Their tests (and the screenshots) are in Task 2's commit. No behavior differs from the plan; Task 1's own tests cover only A.

**Total deviations:** 1 auto-fixed (Rule 3), 1 process note. **Impact:** none on scope.

## Issues Encountered

- The shared `.git/worktrees/...` directory is outside the worktree sandbox, so the plan commit ledger file (protocol 0c) could not be written there. `plan_head_before` above is the HEAD recorded before the first commit (`git rev-list --count 9c5d914..HEAD` = 2).
- Not verified here: headed Google Chrome with `--kiosk` (automated runs use headless Chromium). Covered by the facilitator dry run.

## Observation for plans 03-06 and 03-07

The overview's summary band names cities by state ("Data late: El Paso - Below normal: Corpus Christi"). With fixture A visible for five seconds, a tester can read the answer to "Which cities are late?" straight off that line. That is the dashboard working as designed (UI-03 and the summary requirement), but it means Task A measures the summary line plus the cards, and the report should say so. No change made.

## Known Stubs

None.

## Threat Flags

None. The new surface (a local fixture server) is the one the plan's threat model covers (T-03-05 to T-03-07): DEBUG guard, loopback bind and a patched fetch, each with a test.

## Self-Check: PASSED

- Files present: management/__init__.py, management/commands/__init__.py, usability_session.py, usability_fixtures.py, test_usability_fixtures.py, four fixture PNGs.
- Commits present on this branch: 8150dec, c231cb3.
- `manage.py test dlrcore.tests.test_usability_fixtures`: 24 tests OK, none skipped.
- `manage.py test dlrcore homepage --exclude-tag browser`: 522 tests OK (includes test_hygiene and test_no_cross_city).
- Acceptance greps: settings.DEBUG and 127.0.0.1 present in the command, no `print(`, four screenshots, one `Which city should you not trust right now?`, no mention of usability or fixture in urls, settings or templates.
