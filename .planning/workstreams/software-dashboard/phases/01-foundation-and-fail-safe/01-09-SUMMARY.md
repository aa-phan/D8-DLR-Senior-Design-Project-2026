---
phase: 01-foundation-and-fail-safe
plan: 09
subsystem: docs
tags: [documentation, json-contract, django, readme, handoff, doc-to-code-tests]

requires:
  - phase: 01-foundation-and-fail-safe
    provides: "the built foundation (01-01 to 01-08): dlrcore data layer, state rules, payload, page shell, browser script, restated requirements"
provides:
  - "FOUNDATION-INTERFACE.md: the schema 1 JSON contract field by field, the Python, template and script interfaces, how a page opts in, reusable tests, and the change rules"
  - "frontend/README.md rewritten for the real app: setup on macOS, Linux and Windows, every environment variable by name, run and test commands, runtime process model, CI gap, sleep decision"
  - "software-team-handoff.md Get access: Django dashboard reads only SUPABASE_PUBLISHABLE_KEY, sends it in the apikey header only, keeps it on the server"
  - "test_interface_doc.py: 19 doc-to-code checks that keep the interface document, the README and the handoff key notes in step with the code"
affects: [dashboard-detail, phase-02, phase-03, phase-1-verification]

actuals:
  tokens: 15700
  tasks: 3
  commits: 3

tech-stack:
  added: []
  patterns:
    - "Documents are tied to code by tests that read both: a payload key, data hook, public function or settings variable missing from its document fails the build, and a document row for something the code does not have fails it too"
    - "Doc examples are real output: the example payloads in the interface document come from a build_payload run on the shared fixtures with a fixed time"

key-files:
  created:
    - .planning/workstreams/software-dashboard/docs/FOUNDATION-INTERFACE.md
    - frontend/dlrcore/tests/test_interface_doc.py
  modified:
    - frontend/README.md
    - docs/integration/software-team-handoff.md

key-decisions:
  - "The JSON field tables are checked both ways against build_payload (one table per object, backticked first cell): the document cannot omit a key and cannot name one the payload does not produce"
  - "The interface document records that base.html has no block inside head, so dashboard-detail cannot add a second stylesheet cleanly; it states the stop-gap (a link at the top of the content block) and the request path (an additive head block made in software-dashboard) instead of editing base.html in this documentation plan"
  - "The README states the sleep decision as the owner recorded it: option-conservative, with the outage cost worded as 'while the page cannot reach Django', which is when the failed return-refresh actually happens"
  - "The README quotes the two start-up error messages; the test checks the quoted fragments against settings.py so the README cannot drift from the messages"

patterns-established:
  - "Pattern: doc tests build payloads directly from datalayer result types and the shared fixtures, with no database and no browser, so they run in the quick suite"
  - "Pattern: test sources hold no dash characters; they build U+2014 and U+2013 with chr() so the dash scan can cover tests too"

requirements-completed: [DATA-01, SW-NF6]

coverage:
  - id: D1
    description: "FOUNDATION-INTERFACE.md documents the schema 1 JSON contract of GET /api/ratings/ field by field (type, meaning, null rules, units), timing semantics and state codes, with real example payloads"
    requirement: "DATA-01"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_interface_doc.py#JsonContractDocumentTests (5 tests: every key named, field tables equal the payload exactly, endpoint and schema named, no dashes)"
        status: pass
    human_judgment: false
  - id: D2
    description: "FOUNDATION-INTERFACE.md documents the Python interface, the templates with every data hook, the browser script and how a page opts in, reusable tests, and the change rules; a missing hook or public function fails a test"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_interface_doc.py#InterfaceCoverageTests (7 tests)"
        status: pass
    human_judgment: false
  - id: D3
    description: "frontend/README.md describes the app as built: setup, environment variables by name only, run and test commands, process model, CI gap, sleep decision; every variable settings.py reads appears, no key or URL value is shown, cited paths and links exist"
    requirement: "SW-NF6"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_interface_doc.py#ReadmeAndHandoffTests (7 tests)"
        status: pass
    human_judgment: false
  - id: D4
    description: "The handoff's Get access section says the Django dashboard reads only SUPABASE_PUBLISHABLE_KEY, sends it in the apikey header only, and never sends it to the browser"
    requirement: "DATA-01"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_interface_doc.py#ReadmeAndHandoffTests.test_the_handoff_states_how_the_django_dashboard_handles_the_key"
        status: pass
    human_judgment: false
  - id: D5
    description: "The interface document is sufficient for the dashboard-detail workstream to build a page without reading the code"
    verification: []
    human_judgment: true
    rationale: "Tests prove the document names everything the code has, not that a reader who has never seen the code can build from it; the detail workstream owner should read it before their first plan"

plan_head_before: 1622a97003da50c8f99da4ba3d9eb76f2da51702
plan_head_after: 06a5d7a326ea8538b378cdf8310e31bbc15aa475

duration: 11min
completed: 2026-11-27
status: complete
---

# Phase 1 Plan 09: Foundation interface document, README and handoff Summary

**FOUNDATION-INTERFACE.md gives the dashboard-detail workstream the schema 1 JSON contract field by field plus the Python, template and script interfaces and the change rules, the README now describes the real Django app (setup on three platforms, every variable by name, Chromium step, process model, CI gap, sleep cost), the handoff states how the key is handled, and 19 tests fail when any of them drifts from the code**

## Performance

- **Duration:** 11 min
- **Started:** 2026-11-27T05:46:08Z
- **Completed:** 2026-11-27T05:57Z
- **Tasks:** 3 (1 tracer, 2 auto)
- **Files modified:** 4 (2 created, 2 modified)

## Accomplishments

- **JSON contract (D-01).** A table per object (top level, `database`, `cities[]`, `late`) gives each field's type, meaning, null rule and unit; two example payloads come from a real `build_payload` run on `ROW_WEATHER_BASED` and on a city with no row. The timing rules say `age_s` and `late_in_s` already include Django's holding time, that a consumer counts forward with a monotonic timer and never reads the desktop clock, and that `late_in_s` 0 means already late. The state codes, roles, labels and headlines are tabulated.
- **Interfaces and change rules.** The document lists the data layer results (`timed_out`, `never_had_data`, `db_ok`, `elapsed_s` and the cache rules), `decide_state` with every `CityState` and `LateVariant` field, the formatting helpers with sample output, `build_payload` and `banner_for`, the `UpstreamError` kinds, the `base.html` blocks and context variables, every `data-slot`, `data-icon`, `data-state`, `data-role`, `data-city` hook and banner kind, what `live.js` does and never does, how a page opts in, the reusable test base and fixtures, and the add-only change rules (a rename, removal or meaning change bumps `schema` to 2 and is planned in software-dashboard).
- **README for the real app.** Pages, layout, setup (macOS, Linux, Windows, Chromium, recreating an older venv), the five environment variables by name with the two quoted start-up messages, run, the quick, full and browser-only test commands, the runtime process model (one process, several threads; per-process cache and lock; shared-cache change), the CI gap with the Linux `--with-deps` note, and the sleep decision as the owner recorded it with its outage cost.
- **Handoff.** Step 3 and one new paragraph in "Get access" say the Django dashboard reads only `SUPABASE_PUBLISHABLE_KEY`, sends it from the server in the `apikey` header only, and keeps it on the server. Nothing else in the file changed.
- **Doc-to-code tests.** `test_interface_doc.py` checks the field tables against `build_payload` in both directions, every data hook, block, template id, context variable and public function or class against the interface document, every `os.getenv` name in `settings.py` against the README, the README's quoted start-up messages against `settings.py`, that no key or URL value is shown, that cited paths and links exist, and that none of the three documents holds an em or en dash. Mutation checks (removing a table row, a hook, a function name, a variable; adding a URL or a dash; renaming a cited path) each made a test fail.
- Quick suite: 335 tests OK (316 before this plan plus the 19 here). The full suite with Chromium ran 363 tests OK, none skipped.

## Task Commits

1. **Task 1: Tracer, the JSON contract section and a test against build_payload** - `7e259d7` (docs)
2. **Task 2: Python, template and script interfaces and the change rules** - `858c1d1` (docs)
3. **Task 3: README rewrite and the handoff's key notes** - `06a5d7a` (docs)

**Plan metadata:** the `docs(01-09)` commit that adds this file and the STATE and ROADMAP updates.

## Files Created/Modified

- `.planning/workstreams/software-dashboard/docs/FOUNDATION-INTERFACE.md` - the shared-foundation contract (six sections)
- `frontend/dlrcore/tests/test_interface_doc.py` - 19 doc-to-code tests in three classes
- `frontend/README.md` - rewritten from the old "Not started" placeholder
- `docs/integration/software-team-handoff.md` - "Get access" step 3 and one paragraph added

## Decisions Made

See `key-decisions`. The one that matters to the next workstream: `base.html` has no block inside `<head>`, so the document tells dashboard-detail how to add a second stylesheet today (a `<link>` at the top of the `content` block) and that the clean fix is an additive head block made in software-dashboard.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Dash characters written into the test source by the editor**
- **Found during:** Task 2 (dash scan over the test file)
- **Issue:** the Write tool turned the unicode escapes for the two dashes in `test_interface_doc.py` into literal em and en dash characters, so the plan's "no em dash, no en dash" scan matched the test file itself.
- **Fix:** the two constants are built with `chr(0x2014)` and `chr(0x2013)`.
- **Files modified:** `frontend/dlrcore/tests/test_interface_doc.py`
- **Verification:** the dash scan prints 0 for the file; the tests still pass.
- **Committed in:** `858c1d1`

---

**Total deviations:** 1 auto-fixed (1 bug)
**Impact on plan:** none on scope. The tests are stricter than the plan asked (field tables compared both ways, cited README paths and links checked, context variables read from the templates); that is added coverage for the same must-haves, not new scope.

## Issues Encountered

- **Pin guard run as split commands.** The tool refuses compound git commands, so `git rev-parse --show-toplevel` was compared with the pinned path before the first write and before every commit (always `/Users/aphan/Senior_Design/.claude/worktrees/dashboard-dev`). Branch `feature/dashboard`, as dispatched for sequential execution.
- **Commit ledger held by hand.** The ledger file under the git directory could not be written (compound shell refused), so the base is `1622a97003da50c8f99da4ba3d9eb76f2da51702` (the 01-08 docs commit); `commits: 3` equals `git rev-list --count 1622a97..HEAD`.
- **Tracer gate.** The tracer's `<verify>` is automated only; it was re-run after the commit and in every later run, and passed, so expansion continued without a checkpoint.
- **Left alone as instructed:** modified `state.json` and untracked `config.json` and `milestone.lock` in the workstream directory (the gsd-tools state writes below may touch `state.json`).
- **No window ledger entries.** No stubs, no skipped tests (the full suite skipped none), no unrun verification.

## Flagged for the owner

- **dashboard-detail HANDOFF.md section 1 is stale** and is outside D-09's list, so it was not edited: it still says `requirements.txt` is saved as UTF-16 (it is UTF-8 now), has no Chromium install step, says the History page crashes (it renders the current card with a note), and shows `manage.py runserver` with no mention that it needs `DJANGO_DEBUG=1` or `DJANGO_SECRET_KEY`. Update it before handing the workstream over.
- **RESEARCH Open Questions 7 and 8 stay open.** The README records the single-process assumption (A9) and the missing frontend CI job as owner questions; it decides neither.
- **Known gap for dashboard-detail.** `base.html` has no `<head>` block (see Decisions). A head block is a small additive change to ask for in software-dashboard.
- **Old secret still in git history.** From 01-02: the removed Django secret literal and `db.sqlite3` remain in history. Not documented in the README; the owner may want a line in the handoff.

## Phase 1 verification flags carried forward

- UI-18 (from 01-08): Phase 1 verification needs a stated-time check, a slow database showing Loading or a banner by 5 s for a page and 10 s for a refresh; its checklist line is left unchecked.
- DATA-06 and DATA-07 end in human code reviews (`states.py` and `payload.py`; `live.js`). The automated halves pass.
- Backstop human checks E1, E6 and E7 (01-05, 01-06 screenshots) remain the verifier's.

## Known Stubs

None. The documents describe built behaviour; the only placeholders are the angle-bracket values in the README's sample `.env`, which exist so that no value is shown.

## Threat Flags

None. T-01-24 is mitigated: the README and handoff name variables only, repeat the never-commit, never-paste rule for `.env`, and a test rejects URL values, key-shaped strings and any `.env` assignment line whose value is not an angle-bracket placeholder. No package was installed (T-01-SC accepted as planned).

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 1 has all nine plans executed: ready for phase verification.
- dashboard-detail can start from FOUNDATION-INTERFACE.md. Its first plans should cite the JSON field tables and the opt-in steps instead of reading the code.
- Full suite: `cd frontend && .venv/bin/python manage.py test` runs 363 tests, OK. Quick suite: `DJANGO_DEBUG=1 .venv/bin/python manage.py test dlrcore homepage --exclude-tag browser` runs 335 tests, OK.

## Self-Check: PASSED

- All four files exist on disk (the interface document, `test_interface_doc.py`, `frontend/README.md`, the handoff).
- Commits `7e259d7`, `858c1d1` and `06a5d7a` are ancestors of HEAD; `git rev-list --count 1622a97..HEAD` printed 3 before this file was committed.
- Quick suite 335 tests OK; full suite 363 tests OK; the dash scan prints 0 for the interface document, the README, the handoff and this file.

---
*Phase: 01-foundation-and-fail-safe*
*Completed: 2026-11-27*
