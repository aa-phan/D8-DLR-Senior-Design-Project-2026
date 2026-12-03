---
phase: 01-foundation-and-fail-safe
plan: 02
subsystem: infra
tags: [pip, requirements, playwright, greenlet, chromium, gitignore, django]

# Dependency graph
requires: []
provides:
  - "frontend/requirements.txt as UTF-8 with LF endings: twelve exact pins, readable by pip on Windows and macOS"
  - "Playwright 1.65.2 and greenlet 3.5.6 installed in frontend/.venv, plus the Chromium build for Playwright 1.65.2"
  - "Selenium removed from the pin list and frontend/functional_tests.py deleted (D-10)"
  - "db.sqlite3 and twelve compiled .pyc files untracked, *.sqlite3 ignored"
affects: [01-07 browser tests, 01-09 frontend/README.md, every plan that runs manage.py test]

# Actuals (#2632) - chars/4 over the text files actually changed (binary untracked files excluded)
actuals:
  tokens: 250
  tasks: 3
  commits: 2

# Tech tracking
tech-stack:
  added: [playwright==1.65.2, greenlet==3.5.6, Chromium build for Playwright 1.65.2]
  patterns:
    - "Exact == pins in a sorted, UTF-8 requirements.txt"
    - "New third-party packages install only after a blocking-human legitimacy checkpoint"

key-files:
  created: []
  modified:
    - frontend/requirements.txt
    - .gitignore
  deleted:
    - frontend/functional_tests.py

key-decisions:
  - "Owner approved playwright 1.65.2, greenlet 3.5.6 and the Chromium download before any install ran"
  - "Playwright is the single browser-test tool for both workstreams; Selenium is gone from the pin list"
  - "Untracking db.sqlite3 and the .pyc files does not remove the old SECRET_KEY literal from git history; accepted because the dashboard uses no sessions or signed data"

patterns-established:
  - "Run the scratch-venv install check against the final pin file, not an intermediate one"

requirements-completed: [SW-NF6]

# Coverage metadata (#1602)
coverage:
  - id: D1
    description: "requirements.txt is UTF-8 with LF endings, carries twelve exact pins, and installs cleanly into a fresh virtual environment"
    requirement: "SW-NF6"
    verification:
      - kind: other
        ref: "file frontend/requirements.txt (ASCII text); grep -c '==' prints 12; /tmp/dlr-reqcheck fresh venv pip install -r frontend/requirements.txt succeeded"
        status: pass
      - kind: unit
        ref: "DJANGO_DEBUG=1 frontend/.venv/bin/python frontend/manage.py test dlrcore homepage --exclude-tag browser (69 tests OK; manage.py check no issues)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Selenium is gone: no selenium pin and frontend/functional_tests.py deleted"
    requirement: "SW-NF6"
    verification:
      - kind: other
        ref: "grep -ci selenium frontend/requirements.txt prints 0; test ! -e frontend/functional_tests.py"
        status: pass
    human_judgment: false
  - id: D3
    description: "git no longer tracks db.sqlite3 or any compiled .pyc under frontend, and .gitignore keeps sqlite3 files out"
    requirement: "SW-NF6"
    verification:
      - kind: other
        ref: "git ls-files frontend shows no .pyc and no sqlite3; grep -c '^\\*\\.sqlite3$' .gitignore prints 1; local db.sqlite3 still on disk"
        status: pass
    human_judgment: false
  - id: D4
    description: "Playwright 1.65.2 and greenlet 3.5.6 are pinned exactly, installed after owner approval, and headless Chromium launches from frontend/.venv"
    requirement: "SW-NF6"
    verification:
      - kind: other
        ref: "frontend/.venv/bin/python -c 'sync_playwright ... pg.inner_text(\"p\")' prints chromium-ok; pip show playwright reports Version: 1.65.2"
        status: pass
    human_judgment: false
  - id: D5
    description: "The owner's package-legitimacy confirmation is on record"
    verification: []
    human_judgment: true
    rationale: "A person, not a test, confirmed the PyPI project pages and the Chromium download; the reply is quoted in Task 2 below."

# Metrics
duration: "~8 min active in this continuation (Task 1 done by the previous executor; about 16 h wall-clock including the owner checkpoint wait)"
completed: 2026-11-26
status: complete
plan_head_before: 009e454d99fa7b3416cda019492502408d7670ab
plan_head_after: 16d2a27e5b2e5ed43a12203d85b452a35b8c42c5
---

# Phase 1 Plan 02: Clean requirements, drop Selenium, install Playwright Summary

**UTF-8 twelve-pin requirements.txt (Selenium gone, playwright 1.65.2 and greenlet 3.5.6 added after owner approval), tracked database and compiled files untracked, and headless Chromium verified from frontend/.venv**

## Performance

- **Duration:** about 8 min active in this continuation; Task 1 was committed at 2026-11-26T08:04:53Z by the previous executor and the owner reply arrived afterwards, so wall-clock to Task 3 (2026-11-27T00:27:41Z) is about 16 h
- **Started:** 2026-11-26T08:04Z (Task 1 commit)
- **Completed:** 2026-11-27T00:27Z (Task 3 commit; 2026-11-26 Central)
- **Tasks:** 3 (1 tracer, 1 blocking-human checkpoint, 1 auto)
- **Files modified:** 3 text files (frontend/requirements.txt, .gitignore, frontend/functional_tests.py deleted) plus 13 binary files untracked (db.sqlite3 and twelve .pyc)

## Accomplishments

- requirements.txt converted from UTF-16 to UTF-8 with LF endings, so pip reads it on any platform; it carries twelve exact pins and no Selenium-only packages
- frontend/functional_tests.py removed and the Selenium dependency chain dropped from the pin list (D-10)
- db.sqlite3 and twelve compiled .pyc files (which held the old settings module and its secret literal) untracked with local copies kept; `*.sqlite3` added to .gitignore
- Playwright 1.65.2 and greenlet 3.5.6 pinned and installed after the owner's explicit approval; Chromium for Playwright 1.65.2 downloaded; a headless page renders from the project venv

## Task Commits

1. **Task 1: Tracer - UTF-8 requirements, Selenium and tracked artifacts gone** - `639964a` (chore)
2. **Task 2: Owner confirms the playwright and greenlet packages** - no commit (blocking-human checkpoint, resolved by the owner's reply below)
3. **Task 3: Pin and install Playwright, then install Chromium** - `16d2a27` (chore)

**Plan metadata:** recorded in the `docs(01-02)` commit that adds this file (see git log).

### Task 2 checkpoint record (T-01-07, T-01-08, T-01-SC)

- **Gate:** blocking-human (never auto-approved)
- **Owner reply (verbatim):** "approved"
- **Date:** 2026-11-26
- **What the owner confirmed:** playwright 1.65.2 (Microsoft, github.com/microsoft/playwright-python) and greenlet 3.5.6 (github.com/python-greenlet/greenlet) on PyPI, and acceptance of the one-time Chromium download of about 100 MB from cdn.playwright.dev into ~/Library/Caches/ms-playwright
- **Order of events:** no pip install of playwright or greenlet ran before this reply; the install in Task 3 ran after it. After install, `pip show playwright` reported Author "Microsoft Corporation" and home page github.com/Microsoft/playwright-python, matching what the owner confirmed.

## Files Created/Modified

- `frontend/requirements.txt` - UTF-8, LF, twelve exact pins in sorted order: asgiref, certifi, charset-normalizer, Django, greenlet, idna, playwright, python-dotenv, requests, sqlparse, tzdata, urllib3
- `.gitignore` - adds `*.sqlite3` in the Python section
- `frontend/functional_tests.py` - deleted (Selenium test replaced by Playwright in plan 01-07)
- `frontend/db.sqlite3` and twelve `__pycache__/*.cpython-311.pyc` files - untracked, local copies kept

## Decisions Made

- Both new packages were gated behind a blocking-human checkpoint because the research audit flagged them on registry-metadata gaps only; exact `==` pins tie each Playwright version to its own Chromium build.
- No `--with-deps` on macOS; a Linux CI job would add it (see Issues Encountered).
- The old SECRET_KEY literal and the old db.sqlite3 stay in git history. Untracking does not un-publish them. The dashboard uses no sessions or signed data, so the plan records a note for the owner instead of a key rotation.

## Deviations from Plan

None - plan executed exactly as written, with two process notes that changed no outcome:

- The scratch-venv install check, planned inside Task 1, was deferred by the previous executor and run once here against the final twelve-pin file instead (fresh `/tmp/dlr-reqcheck` venv, all twelve pins installed cleanly, directory removed afterwards). This covers the check for both the ten-pin and twelve-pin states.
- The project-root pin guard script was refused by the tool as too complex for a worktree-isolated session. The same comparison was run as separate plain git commands (`git rev-parse --show-toplevel` against `git -C <pinned root> rev-parse --show-toplevel`); both returned `/Users/aphan/Senior_Design/.claude/worktrees/dashboard-dev` before the commit.

**Total deviations:** 0 auto-fixed
**Impact on plan:** none

## Issues Encountered

- The Write tool preserved the UTF-16 encoding when it overwrote requirements.txt in Task 1 (previous executor). Resolved by recreating the file as UTF-8; Task 3 used Edit and `file` confirmed "ASCII text" afterwards.
- Selenium and its dependencies remain installed in each developer's existing frontend/.venv until the venv is recreated; plan 01-09 documents this in frontend/README.md. The fresh-venv check proves a new install carries none of them.
- The `dlrcore: unexpected RuntimeError reading latest_rating` lines in the test output are expected log output from fail-safe tests in plan 01-01, not failures; all 69 tests pass.

## Flagged for the owner

- **CI:** `.github/workflows` has no frontend job, so browser tests run only on developer machines until one is added. It would need `playwright install --with-deps chromium` on Linux. Not added in this phase; plan 01-09 records it in frontend/README.md. This needs the owner (RESEARCH Open Question 8).
- **History:** the old SECRET_KEY literal and db.sqlite3 remain in git history. Rewriting history would change every commit hash, so it was not done.

## Known Stubs

None.

## Threat Flags

None - no new network endpoint, auth path, file access pattern or trust-boundary schema change beyond the plan's threat model (T-01-07, T-01-08, T-01-09, T-01-SC), all of which were mitigated as planned.

## User Setup Required

None - no external service configuration required. Each teammate runs `pip install -r frontend/requirements.txt` and `python -m playwright install chromium` once; plan 01-09 documents both in frontend/README.md.

## Next Phase Readiness

- Plan 01-07 can write Playwright browser tests: Playwright 1.65.2 and Chromium launch headless from frontend/.venv.
- Every later plan can run `manage.py test` from a readable requirements file. Regression check: `DJANGO_DEBUG=1 .venv/bin/python manage.py test dlrcore homepage --exclude-tag browser` passes 69 tests; `manage.py check` reports no issues.
- No blockers.

## Self-Check: PASSED

- FOUND: frontend/requirements.txt (ASCII text, 12 pins, contains `playwright==1.65.2` and `greenlet==3.5.6`)
- FOUND: .gitignore rule `*.sqlite3`
- FOUND: frontend/db.sqlite3 kept locally; frontend/functional_tests.py absent
- FOUND: commit 639964a (Task 1) and commit 16d2a27 (Task 3), both ancestors of HEAD
- Chromium launch one-liner printed `chromium-ok`; `pip show playwright` reports Version 1.65.2

---
*Phase: 01-foundation-and-fail-safe*
*Completed: 2026-11-26*
