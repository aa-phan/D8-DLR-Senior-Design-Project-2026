---
phase: "2"
slug: "overview-page"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-11-28"
---

# Phase 2 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution. Source: 02-RESEARCH.md § Validation Architecture.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | Django 5.2 test runner (`unittest`); `StaticLiveServerTestCase` + Playwright 1.65.2 sync API for browser tests, tag `browser` |
| **Config file** | none; discovery by `manage.py test` (`test*.py`) |
| **Quick run command** | `cd frontend && .venv/bin/python manage.py test dlrcore homepage --exclude-tag browser` |
| **Full suite command** | `cd frontend && .venv/bin/python manage.py test` |
| **Estimated runtime** | ~35 s quick, ~65 s full (baseline before Phase 2: 383 non-browser + 44 browser tests green) |

---

## Sampling Rate

- **After every task commit:** Run the quick run command
- **After every plan wave:** Run the full suite command
- **Before `/gsd-verify-work`:** Full suite green, plus the manual items below
- **Max feedback latency:** 70 seconds

---

## Per-Task Verification Map

Task IDs are assigned by the planner; each task's `<automated>` command must come from this map.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| TBD | TBD | 0 | (retarget) | — | N/A | server + browser | `cd frontend && .venv/bin/python manage.py test` | ✅ | ⬜ pending |
| TBD | TBD | TBD | OVR-01, UI-01 | — | N/A | server + browser | `cd frontend && .venv/bin/python manage.py test homepage.test_overview` / `... homepage.test_overview_browser.OverviewLayoutTests --tag browser` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | OVR-02 | — | No combined ratings (DATA-06) | server + vectors + AST | `cd frontend && .venv/bin/python manage.py test dlrcore.tests.test_summary homepage.test_overview dlrcore.tests.test_no_cross_city` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | OVR-02 (live) | — | Summary never says current for a late card | browser | `... homepage.test_overview_browser.SummaryLiveTests --tag browser` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | OVR-03 | — | Unknown slug is no city, not an error | server + browser | `... homepage.test_overview.RedirectTests` / `... homepage.test_overview_browser.CardNavigationTests --tag browser` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | STA-01, STA-04 | — | N/A | server + browser | `... homepage.test_overview.StateFixtureTests` / `... homepage.test_overview_browser.StateCuesTests --tag browser` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | STA-05 | — | N/A | server + browser | `... homepage.test_overview.ProvisionalTests` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | HEAD-01, UI-06 | — | N/A | server + payload | `... dlrcore.tests.test_states dlrcore.tests.test_api homepage.test_overview.FormatTests` | partly | ⬜ pending |
| TBD | TBD | TBD | FRESH-01, UI-07 | — | Late card never shows "Current until" | server + browser | `... homepage.test_overview.FreshnessTests` / `... homepage.test_overview_browser.LateFlipOverviewTests --tag browser` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | LBL-01 | — | N/A | server + source scan | `... homepage.test_overview.EstimateLabelTests` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | UI-02 | — | N/A | browser | `... homepage.test_overview_browser.HierarchyTests --tag browser` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | UI-05 | — | N/A | unit + browser | `... dlrcore.tests.test_contrast` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | UI-08 | — | N/A | server | `... homepage.test_overview.MissingValueTests` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | UI-11, UI-12 | — | No dialog, no sound | static + browser | `... homepage.tests.StylesheetTests dlrcore.tests.test_script_static` | exists | ⬜ pending |
| TBD | TBD | TBD | UI-16 | — | N/A | browser (axe) | `... homepage.test_overview_browser.AccessibilityTests --tag browser` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | UI-04 (carried) | — | N/A | browser | `... homepage.test_overview_browser.StabilityTests --tag browser` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | Guards | — | Key and DB host never in output | server | `... dlrcore.tests.test_wording dlrcore.tests.test_no_secret_in_output dlrcore.tests.test_api dlrcore.tests.test_interface_doc` | exists, edit W0 | ⬜ pending |
| TBD | TBD | TBD | UI-18 (carried) | — | N/A | server | `... dlrcore.tests.test_page_time_bound` | extend | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] Retarget the ~87 one-card tests from `/?category=...` to `/history/?category=...` behind one URL constant in `dlrcore/tests/browser.py`
- [ ] `dlrcore/tests/fixtures.py`: `rows_all_states()` (weather-based provisional, below normal, normal in use with G4, late)
- [ ] `dlrcore/tests/summary_vectors.json` and `dlrcore/tests/test_summary.py`
- [ ] `dlrcore/tests/test_contrast.py` over the `:root` tokens
- [ ] `homepage/test_overview.py` and `homepage/test_overview_browser.py`
- [ ] Vendored `dlrcore/tests/vendor/axe.min.js` 4.14.1 + license, hash-checked against the dequelabs GitHub release (D-19)
- [ ] Raise `MAX_BYTES` in `test_script_static.py`; add `alert(` and `new Audio` to forbidden tokens
- [ ] Extend `every_page_response`, `test_extreme_values`, `test_page_time_bound`, `test_interface_doc` to the overview

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Greyscale screenshot read | STA-01 | Distinguishability is a visual judgment on top of the automated cue checks | Open the achromatopsia screenshot saved under `DLR_SCREENSHOT_DIR`; name each card's state |
| Keyboard-only pass | UI-16 | Confirms the felt focus order beyond axe | Tab through nav and four cards, Enter on each, back via "Overview" |
| Layout screenshots | UI-01 | Visual evidence for the record | Save 1366x768 and 390x844 screenshots via `DLR_SCREENSHOT_DIR` |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 70s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
