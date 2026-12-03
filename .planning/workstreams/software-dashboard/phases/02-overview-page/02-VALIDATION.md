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

Task IDs, plans and waves come from the final plans (02-01 to 02-07, revised 2026-11-28: 02-03 depends on 02-01, so the waves are 1: 02-01, 02-02; 2: 02-03; 3: 02-04; 4: 02-05, 02-06; 5: 02-07). Each command below is copied from that task's `<automated>` block; `...` stands for `cd frontend && .venv/bin/python manage.py test`. The test class each command proves is named in brackets after it. `homepage/test_overview.py` is created by 02-04-T1 and `homepage/test_overview_browser.py` by 02-05-T1; there is no separate wave 0.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 02-01-T1, 02-01-T2 | 02-01 | 1 | (retarget, enables D-05) | T-02-01 | One-card tests never pass through a redirect | server + browser | `... dlrcore.tests.test_live_browser --tag browser -v 2` / `... dlrcore homepage --exclude-tag browser -v 2` / `...` [OneCardTracerTests, UnavailablePayloadTests key set tied to build_unavailable_payload] | ✅ edit | ⬜ pending |
| 02-04-T1, 02-04-T3, 02-07-T1 | 02-04, 02-07 | 3, 5 | OVR-01, UI-01 | — | N/A | server + browser | `... homepage.test_overview dlrcore.tests.test_wording dlrcore.tests.test_no_secret_in_output -v 2` [OverviewTracerTests] / `... homepage -v 2` [OverviewStylesheetTests grid and breakpoints] / `... homepage.test_overview_browser.OverviewLayoutTests --tag browser -v 2` [OverviewLayoutTests] | ❌ new (02-04-T1) | ⬜ pending |
| 02-03-T1, 02-03-T2, 02-04-T2 | 02-03, 02-04 | 2, 3 | OVR-02 | T-02-04, T-02-05 | No combined ratings (DATA-06); summary block holds no number | server + vectors + AST | `... dlrcore.tests.test_api dlrcore.tests.test_interface_doc -v 2` [summary block keys] / `... dlrcore.tests.test_summary dlrcore.tests.test_interface_doc dlrcore.tests.test_no_cross_city -v 2` [SummaryVectorTests] / `... homepage.test_overview dlrcore.tests.test_wording -v 2` [SummaryTests] | ❌ new (02-03-T2) | ⬜ pending |
| 02-05-T1, 02-05-T2 | 02-05 | 4 | OVR-02 (live) | T-02-10, T-02-11, T-02-12 | Summary never says current for a late card | browser | `... homepage.test_overview_browser --tag browser -v 2` [SummaryLiveTests, SummaryVectorScriptTests, LateFlipOverviewTests] | ❌ new (02-05-T1) | ⬜ pending |
| 02-03-T2, 02-04-T1, 02-06-T3, 02-07-T2 | 02-03, 02-04, 02-06, 02-07 | 2, 3, 4, 5 | OVR-03 | T-02-06, T-02-08 | Unknown slug is no city, not an error; redirect targets built only from CITIES and CITY_SLUGS | server + browser | `... dlrcore.tests.test_summary dlrcore.tests.test_interface_doc dlrcore.tests.test_no_cross_city -v 2` [CitySlugTests] / `... homepage.test_overview dlrcore.tests.test_wording dlrcore.tests.test_no_secret_in_output -v 2` [RedirectTests] / `... dlrcore.tests.test_interface_doc -v 2` [ReadmeAndHandoffTests] / `... homepage.test_overview_browser.StateCuesTests homepage.test_overview_browser.HierarchyTests homepage.test_overview_browser.CardNavigationTests --tag browser -v 2` [CardNavigationTests] | ❌ new (02-03-T2) | ⬜ pending |
| 02-03-T3, 02-04-T1, 02-07-T2 | 02-03, 02-04, 02-07 | 2, 3, 5 | STA-01, STA-04 | — | N/A | server + browser | `... dlrcore.tests.test_interface_doc homepage -v 2` [InterfaceCoverageTests.test_the_panel_includes_the_shared_badge] / `... homepage.test_overview dlrcore.tests.test_wording dlrcore.tests.test_no_secret_in_output -v 2` [CardStateTests] / `... homepage.test_overview_browser.StateCuesTests homepage.test_overview_browser.HierarchyTests homepage.test_overview_browser.CardNavigationTests --tag browser -v 2` [StateCuesTests] | ❌ new (02-04-T1) | ⬜ pending |
| 02-04-T2, 02-05-T1 | 02-04, 02-05 | 3, 4 | STA-05 | — | N/A | server + browser | `... homepage.test_overview dlrcore.tests.test_wording -v 2` [ProvisionalTests, CheckerTests allow list] / `... homepage.test_overview_browser --tag browser -v 2` [SummaryLiveTests tracer: Provisional written in place] | ❌ new (02-04-T1) | ⬜ pending |
| 02-03-T1, 02-03-T2, 02-04-T1, 02-05-T1 | 02-03, 02-04, 02-05 | 2, 3, 4 | HEAD-01, UI-06 | T-02-04 | Keys only added; schema stays 1 | server + payload + browser | `... dlrcore.tests.test_api dlrcore.tests.test_interface_doc -v 2` [test_headline_split_for_each_state] / `... dlrcore.tests.test_summary dlrcore.tests.test_interface_doc dlrcore.tests.test_no_cross_city -v 2` [SplitHeadlineTests] / `... homepage.test_overview dlrcore.tests.test_wording dlrcore.tests.test_no_secret_in_output -v 2` [CardStateTests: HEAD-01 and the 2,150.4, 2,150.5, 2,164.45 format cases] / `... homepage.test_overview_browser --tag browser -v 2` [SummaryLiveTests] | partly | ⬜ pending |
| 02-04-T2, 02-05-T1, 02-05-T2 | 02-04, 02-05 | 3, 4 | FRESH-01, UI-07 | T-02-10 | Late card never shows "Current until" | server + browser | `... homepage.test_overview dlrcore.tests.test_wording -v 2` [FreshnessTests] / `... homepage.test_overview_browser --tag browser -v 2` [LateFlipOverviewTests] | ❌ new (02-04-T1) | ⬜ pending |
| 02-04-T2 | 02-04 | 3 | LBL-01 | — | N/A | server + source scan | `... homepage.test_overview dlrcore.tests.test_wording -v 2` [EstimateLabelTests] | ❌ new (02-04-T1) | ⬜ pending |
| 02-04-T1, 02-07-T2 | 02-04, 02-07 | 3, 5 | UI-02 | — | N/A | server + browser | `... homepage.test_overview dlrcore.tests.test_wording dlrcore.tests.test_no_secret_in_output -v 2` [02-04-T1 builds the rows in UI-02 order; OverviewTracerTests checks each card's contents] / `... homepage.test_overview_browser.StateCuesTests homepage.test_overview_browser.HierarchyTests homepage.test_overview_browser.CardNavigationTests --tag browser -v 2` [HierarchyTests] | ❌ new (02-04-T1) | ⬜ pending |
| 02-02-T1, 02-04-T3, 02-07-T2 | 02-02, 02-04, 02-07 | 1, 3, 5 | UI-05 | — | N/A | unit + static + browser | `... dlrcore.tests.test_contrast -v 2` [ContrastTests] / `... homepage -v 2` [OverviewStylesheetTests band and hover tokens] / `... homepage.test_overview_browser.StateCuesTests homepage.test_overview_browser.HierarchyTests homepage.test_overview_browser.CardNavigationTests --tag browser -v 2` [StateCuesTests computed band colour] | ❌ new (02-02-T1) | ⬜ pending |
| 02-04-T1, 02-06-T2 | 02-04, 02-06 | 3, 4 | UI-08 | T-02-14 | A bad value in one city never blanks the page or shows 0 | server | `... homepage.test_overview dlrcore.tests.test_wording dlrcore.tests.test_no_secret_in_output -v 2` [CardStateTests missing-value cases] / `... dlrcore.tests.test_no_secret_in_output dlrcore.tests.test_extreme_values -v 2` [OverviewExtremeTests] | ❌ new (02-04-T1) | ⬜ pending |
| 02-04-T3, 02-05-T1, 02-05-T2, 02-07-T3 | 02-04, 02-05, 02-07 | 3, 4, 5 | UI-11, UI-12 | — | No dialog, no sound, no motion | static + browser | `... homepage -v 2` [StylesheetTests, OverviewStylesheetTests, NoControlsTests] / `... dlrcore.tests.test_script_static dlrcore.tests.test_interface_doc -v 2` [forbidden alert, confirm, prompt, new Audio] / `... homepage.test_overview_browser --tag browser -v 2` [LateFlipOverviewTests.test_a_flip_opens_no_dialog_and_plays_no_sound] / `... homepage.test_overview_browser.AccessibilityTests homepage.test_overview_browser.ReducedMotionTests --tag browser -v 2` [ReducedMotionTests] | exists, extend | ⬜ pending |
| 02-02-T2, 02-02-T3, 02-07-T3 | 02-02, 02-07 | 1, 5 | UI-16 | T-02-02, T-02-03, T-02-16, T-02-17 | axe file pinned to the release hash and never served to operators | checkpoint + static + browser (axe) | 02-02-T2 is the blocking owner checkpoint (no command) / `... dlrcore.tests.test_axe_vendor --exclude-tag browser -v 2` [AxeVendorTests] / `... dlrcore.tests.test_axe_vendor --tag browser -v 2` [AxeHelperBrowserTests] / `... homepage.test_overview_browser.AccessibilityTests homepage.test_overview_browser.ReducedMotionTests --tag browser -v 2` [AccessibilityTests] | ❌ new (02-02-T3) | ⬜ pending |
| 02-04-T3, 02-05-T2 | 02-04, 02-05 | 3, 4 | UI-04 (carried) | — | N/A | static + browser | `... homepage -v 2` [OverviewStylesheetTests reserved min-heights] / `... homepage.test_overview_browser --tag browser -v 2` [StabilityTests] | ❌ new (02-05-T1) | ⬜ pending |
| 02-03-T1, 02-04-T1, 02-04-T2, 02-06-T2 | 02-03, 02-04, 02-06 | 2, 3, 4 | Guards | T-02-07, T-02-13 | Key and DB host never in output, redirects included; no request text reflected | server | `... dlrcore.tests.test_api dlrcore.tests.test_interface_doc -v 2` / `... homepage.test_overview dlrcore.tests.test_wording dlrcore.tests.test_no_secret_in_output -v 2` [WordingTests over every_page_response] / `... dlrcore.tests.test_no_secret_in_output dlrcore.tests.test_extreme_values -v 2` [NoSecretInResponsesTests.test_the_redirects_carry_neither_the_key_nor_the_host] | exists, extend | ⬜ pending |
| 02-01-T2, 02-06-T1 | 02-01, 02-06 | 1, 4 | UI-18 (carried) | T-02-15 | Overview answers within 5 s against a slow database; redirects read nothing | server | `... dlrcore homepage --exclude-tag browser -v 2` [one-card tests renamed test_ui_18_one_card_page_...] / `... dlrcore.tests.test_page_time_bound -v 2` [UI18PageTimeTests, UI18PageDeadlineTests overview cases] | exists, extend | ⬜ pending |
| 02-07-T3 | 02-07 | 5 | Phase gate | — | N/A | full suite | `...` (the full suite with the browser tests, no "skipped=") | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

Each item is owned by the task named after it (no separate wave 0 plan; the owning task creates the file before its own verify runs).

- [ ] Retarget the ~87 one-card tests from `/?category=...` to `/history/?category=...` behind one URL constant in `dlrcore/tests/browser.py` (02-01-T1, 02-01-T2)
- [ ] `dlrcore/tests/fixtures.py`: `rows_all_states()` (weather-based provisional, below normal, normal in use with G4, late) (02-03-T1)
- [ ] `dlrcore/tests/summary_vectors.json` and `dlrcore/tests/test_summary.py` (02-03-T2)
- [ ] `dlrcore/tests/test_contrast.py` over the `:root` tokens (02-02-T1)
- [ ] `homepage/test_overview.py` (02-04-T1) and `homepage/test_overview_browser.py` (02-05-T1)
- [ ] Vendored `dlrcore/tests/vendor/axe.min.js` 4.14.1 + license, hash-checked against the dequelabs GitHub tag's sri-history.json after the owner's checkpoint (D-19; 02-02-T1 to 02-02-T3)
- [ ] Raise `MAX_BYTES` in `test_script_static.py`; add `alert(` and `new Audio` to forbidden tokens (02-05-T1)
- [ ] Extend `every_page_response` (02-04-T1), `test_extreme_values` (02-06-T2), `test_page_time_bound` (02-06-T1), `test_interface_doc` (02-03, 02-05-T1, 02-06-T3) to the overview

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Greyscale screenshot read | STA-01 | Distinguishability is a visual judgment on top of the automated cue checks | Open the achromatopsia screenshot saved under `DLR_SCREENSHOT_DIR`; name each card's state; recorded as the mandatory "Greyscale read:" line in 02-07-SUMMARY.md (02-07-T3) |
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
