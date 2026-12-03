---
phase: "01"
slug: "foundation-and-fail-safe"
# status lifecycle: draft (seeded by plan-phase) -> validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-11-26"
---

# Phase 01 - Validation Strategy

> Per-phase validation contract for feedback sampling during execution. Derived from `01-RESEARCH.md` "Validation Architecture"; task IDs are filled in by the planner.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | Django 5.2.18 test runner (`unittest`); `StaticLiveServerTestCase` with Playwright 1.65.2 sync API for browser tests, tagged `browser` |
| **Config file** | none; tests discovered by `manage.py test`. Wave 0 adds the `frontend/dlrcore/tests/` package |
| **Quick run command** | `cd frontend && .venv/bin/python manage.py test dlrcore homepage --exclude-tag browser` |
| **Full suite command** | `cd frontend && .venv/bin/python manage.py test` (needs `playwright install chromium`) |
| **Estimated runtime** | quick under 10 s; full under 40 s |

---

## Sampling Rate

- **After every task commit:** run the quick command
- **After every plan wave:** run the full command
- **Before `/gsd-verify-work`:** full suite green, plus the manual items below
- **Max feedback latency:** 40 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 01-01-T1, 01-01-T2 | 01-01 | 1 | DATA-01 | key disclosure, credential in URL | `apikey` header only; no `Authorization`; key not in URL; missing key stops start-up | unit, wire-level, subprocess | `manage.py test dlrcore.tests.test_supabase dlrcore.tests.test_settings` | ❌ W0 | ⬜ pending |
| 01-01-T1, 01-01-T3, 01-07-T2 | 01-01, 01-07 | 1, 4 | DATA-02 | N/A | exact 10-column select; one all-cities request; 120 s TTL; 120 s poll | unit, browser | `manage.py test dlrcore.tests.test_datalayer` | ❌ W0 | ⬜ pending |
| 01-01-T3, 01-07-T2, 01-07-T3 | 01-01, 01-07 | 1, 4 | DATA-05 | request amplification | single-flight; 60 s back-off; no `assert_fresh`; hidden tab fetches nothing | unit, browser, grep | `manage.py test dlrcore.tests.test_datalayer` | ❌ W0 | ⬜ pending |
| 01-04-T2, 01-04-T3 | 01-04 | 2 | DATA-06 | N/A | no cross-city combination | AST smoke test plus code review | `manage.py test dlrcore.tests.test_no_cross_city` | ❌ W0 | ⬜ pending |
| 01-04-T3, 01-07-T2 | 01-04, 01-07 | 2, 4 | DATA-07 | N/A | script has no rating arithmetic and no `Date` | grep test plus code review | `manage.py test dlrcore.tests.test_script_static` | ❌ W0 | ⬜ pending |
| 01-04-T2, 01-04-T3, 01-05-T2 | 01-04, 01-05 | 2, 3 | DATA-08 | N/A | unknown extra column changes nothing | unit | `manage.py test dlrcore.tests.test_states` | ❌ W0 | ⬜ pending |
| 01-04-T2, 01-05-T2 | 01-04, 01-05 | 2, 3 | STA-02 | stale shown as current | 91-minute row and no-row are Data late with normal amps only | unit | `manage.py test dlrcore.tests.test_states` | ❌ W0 | ⬜ pending |
| 01-04-T1, 01-04-T2, 01-05-T2, 01-06-T3 | 01-04, 01-05, 01-06 | 2, 3, 4 | STA-03 | hidden fallback | fallback row not stale shows Normal rating in use with reasons; neutral role | unit, view | `manage.py test dlrcore.tests.test_states homepage.tests` | ❌ W0 | ⬜ pending |
| 01-04-T2, 01-07-T1, 01-07-T3 | 01-04, 01-07 | 2, 4 | FRESH-02 | stale shown as current | offline flip to Data late; +2 h `Date` shift changes nothing; cached rows age | browser, unit | `manage.py test dlrcore.tests.test_live_browser --tag browser` | ❌ W0 | ⬜ pending |
| 01-05-T2, 01-05-T3, 01-07-T2 | 01-05, 01-07 | 3, 4 | UI-04 | N/A | in-place update moves no box, scroll or focus; no reload | browser | `manage.py test dlrcore.tests.test_live_browser --tag browser` | ❌ W0 | ⬜ pending |
| 01-05-T2, 01-07-T2 | 01-05, 01-07 | 3, 4 | UI-13 | N/A | Loading with `aria-busy` and no digits | view | `manage.py test homepage.tests` | ❌ W0 | ⬜ pending |
| 01-05-T2, 01-07-T2 | 01-05, 01-07 | 3, 4 | UI-14 | N/A | database, server and never-had-data banners; one at a time | view, browser | `manage.py test homepage.tests dlrcore.tests.test_live_browser --tag browser` | ❌ W0 | ⬜ pending |
| 01-04-T2, 01-05-T2 | 01-04, 01-05 | 2, 3 | UI-15 | N/A | missing city is Data late with "No rating received yet" | view | `manage.py test homepage.tests` | ❌ W0 | ⬜ pending |
| 01-03-T1, 01-08-T3 | 01-03, 01-08 | 2, 5 | SW-F11 | N/A | traceability list complete and consistent with REQUIREMENTS.md | doc consistency test plus owner review | `manage.py test dlrcore.tests.test_traceability` | ❌ W0 | ⬜ pending |
| 01-01-T3, 01-05-T2, 01-06-T2 | 01-01, 01-05, 01-06 | 1, 3, 4 | SW-NF1 | hidden fallback, stale shown as current | every page returns 200 on database error, timeout, HTTP error, bad JSON, empty answer | view | `manage.py test homepage.tests` | ❌ W0 | ⬜ pending |
| 01-01-T2, 01-02-T1, 01-06-T3 | 01-01, 01-02, 01-06 | 1, 4 | SW-NF6 | key disclosure, secret committed | no `django-insecure` literal; `DEBUG` false by default; key never in any response; `db.sqlite3` and `.pyc` untracked | unit plus repository check | `manage.py test dlrcore.tests.test_settings dlrcore.tests.test_no_secret_in_output` | ❌ W0 | ⬜ pending |

Cross-cutting checks: forbidden wording in rendered text (ch. 2.3), shared age-phrase vectors (`age_phrase_vectors.json`, used by Python and the script), no `print(` in application code, Central Time strings (CST and CDT examples).

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `frontend/dlrcore/tests/` package with `fixtures.py` (one row per state, plus G1, G4, G9, empty, G1+G4, fallback-not-stale, 91-minute, no-row, extra-column) and `age_phrase_vectors.json`
- [ ] the test modules named in the map above
- [ ] `playwright` and `greenlet` in `frontend/requirements.txt` (UTF-8); `playwright install chromium` run once, behind a human-verify checkpoint
- [ ] `os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")` in the browser test module
- [ ] delete `frontend/functional_tests.py`; remove the Selenium packages
- [ ] a `TESTING` branch in `settings.py` supplying a fake key and secret

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| No cross-city combination; no rating arithmetic in the script | DATA-06, DATA-07 | the requirements define the check as code review | review `dlrcore` and `live.js` against the Done-when text |
| Banner behaviour at 1366 px and 768 px; greyscale state check | UI-14, UI-SPEC backstops | visual | screenshots per UI-SPEC UI Considerations backstop rows |
| Candidate ISO 9241 gaps G-A, G-B, G-C | SW-F11 (D-14) | owner approval | owner approves or rejects each drafted requirement before Phase 2 |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 40s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
