---
phase: "03"
slug: "integration-and-usability-review"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-11-29"
---

# Phase 03 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution. Seeded from 03-RESEARCH.md § Validation Architecture.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | Django 5.2 test runner (unittest); `StaticLiveServerTestCase` plus Playwright sync API, tag `browser` |
| **Config file** | none; discovery by `manage.py test` |
| **Quick run command** | `cd frontend && .venv/bin/python manage.py test dlrcore homepage --exclude-tag browser` |
| **Browser run command** | `cd frontend && .venv/bin/python manage.py test <module> --tag browser -v 2` |
| **Full suite command** | `cd frontend && .venv/bin/python manage.py test` |
| **Estimated runtime** | ~45 s quick, ~140 s full |

---

## Sampling Rate

- **After every task commit:** quick run command for non-browser work, or the module's own `--tag browser` command for browser work
- **After every plan wave:** full suite command
- **Before `/gsd-verify-work`:** full suite must be green
- **Max feedback latency:** 150 seconds

---

## Per-Task Verification Map

Filled in by the planner and executor; requirement-level map below.

| Req ID | Behavior | Test Type | Automated Command | File Exists | Status |
|--------|----------|-----------|-------------------|-------------|--------|
| SW-F12 (crit 1) | Every visible slot matches the independent oracle for fixture rows, incl. CST, CDT, DST straddle | browser | `manage.py test dlrcore.tests.test_valuematch --tag browser -v 2` | ❌ W0 | ⬜ pending |
| SW-F12 (crit 1) | Comparer flags wrong amps, missing "per wire", wrong zone label, unclaimed slot | unit | `manage.py test dlrcore.tests.test_valuematch --exclude-tag browser -v 2` | ❌ W0 | ⬜ pending |
| SW-F12 (crit 1, live) | `value_match` against real rows reports zero mismatches | manual command | `manage.py value_match` | ❌ W0 | ⬜ pending |
| SW-F12 (crit 2) | Stale row, fallback, missing status, DB unreachable each show documented display; screenshots saved | browser | `manage.py test homepage.test_fault_injection_browser --tag browser -v 2` | ❌ W0 | ⬜ pending |
| UI-03 | Fixture A/B answer keys derived from payload, unambiguous; runner refuses without DEBUG | unit | `manage.py test dlrcore.tests.test_usability_fixtures --exclude-tag browser -v 2` | ❌ W0 | ⬜ pending |
| UI-17, UI-19 | Bars dated before first session; results complete; finding IDs exist in REQUIREMENTS.md | unit | `manage.py test dlrcore.tests.test_usability_results --exclude-tag browser -v 2` | ❌ W0 | ⬜ pending |
| UI-03, UI-17, UI-19 | Sessions held, review held, results filled | manual checkpoint | `manage.py check_results` exits 0 | ❌ W0 | ⬜ pending |
| SW-NF3 | Results document paste-ready, incl. pending detail-view section | unit | `manage.py test dlrcore.tests.test_usability_results` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `frontend/dlrcore/tests/valuematch.py` and `test_valuematch.py`
- [ ] `frontend/dlrcore/tests/usability_fixtures.py` and `test_usability_fixtures.py`
- [ ] `frontend/dlrcore/tests/usability_results.py` and `test_usability_results.py`
- [ ] `frontend/homepage/test_fault_injection_browser.py`
- [ ] `frontend/dlrcore/management/` package and its commands

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Five-second test, timed tasks, satisfaction | UI-03, UI-17 | Needs real non-technical testers (D-03, D-13) | Follow USABILITY-PROTOCOL.md; record in USABILITY-RECORDING-SHEET.csv |
| Domain review | UI-19 | Needs a real or acting operator (D-04, D-13) | Fill DOMAIN-REVIEW.md |
| Live value match and refresh observation | SW-F12 | Needs live key and a real hourly pipeline write | `manage.py value_match`; `manage.py observe_refresh` over one hourly write |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 150s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
