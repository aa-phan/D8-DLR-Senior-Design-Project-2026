---
phase: 04-ui-polish
verified: 2026-11-30T17:00:00Z
status: human_needed
score: 5/5 must-haves verified
covered_files:
  - .planning/workstreams/software-dashboard/phases/04-ui-polish/04-01-PLAN.md
  - .planning/workstreams/software-dashboard/phases/04-ui-polish/04-01-SUMMARY.md
  - .planning/workstreams/software-dashboard/phases/04-ui-polish/04-02-PLAN.md
  - .planning/workstreams/software-dashboard/phases/04-ui-polish/04-02-SUMMARY.md
  - .planning/workstreams/software-dashboard/phases/04-ui-polish/04-03-PLAN.md
  - .planning/workstreams/software-dashboard/phases/04-ui-polish/04-03-SUMMARY.md
  - .planning/workstreams/software-dashboard/phases/04-ui-polish/04-04-PLAN.md
  - .planning/workstreams/software-dashboard/phases/04-ui-polish/04-04-SUMMARY.md
  - frontend/dlrcore/tests/test_contrast.py
  - frontend/homepage/static/css/style.css
  - frontend/homepage/test_overview_browser.py
  - frontend/homepage/test_polish.py
  - frontend/homepage/test_polish_browser.py
covered_digest: "v3:sha256:791e7b9069d0b1381eb137fc7d6de680cfb297240883c3fc369d2f1e2b1806b0"
behavior_unverified: 0
overrides_applied: 0
human_verification:
  - test: "Open the regenerated screenshots in 04-screenshots (overview-1366x768, overview-1920x1080, overview-e9-unavailable-1366x768, history-1366x768, forecast-1366x768, forecast-1920x1080) or the live pages, and judge whether the macOS-HIG look reads as finished and presentation-ready."
    expected: "The owner accepts the visual direction as built: toolbar with segmented nav, 12px cards, system-blue ring and button, boxed empty states, rounded Forecast table. In particular: the 12px card corner meeting the 4px role band (UI-SPEC assumption A3, fall back to 8px if it reads as a defect), the roughly 48px empty gap above the Overview summary line (reserved banner slot), and the empty lower third of the screen at 1920x1080."
    why_human: "Visual taste and 'presentation-ready' are not assertable by any test. Every measurable contract item passes; only the owner can accept the look."
---

# Phase 4: UI Polish Verification Report

**Phase Goal:** The existing pages (overview, plus the shared header, navigation and the History and Forecast shells) look finished and presentation-ready, with every UI requirement still met.
**Verified:** 2026-11-30
**Status:** human_needed
**Re-verification:** No, initial verification

All five ROADMAP success criteria are met on measurable evidence. The status is `human_needed` only because "looks finished and presentation-ready" has a taste component no test asserts. No gap, no blocker.

## Goal Achievement

### Observable Truths (ROADMAP success criteria are the contract)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | UI-SPEC records the visual direction and maps each change to a kept requirement | VERIFIED | `04-UI-SPEC.md` is `status: approved`. It states "macOS HIG adapted for web", has a 20-row adopted/rejected convention table and a "Requirement map" table pairing every change with the requirement it keeps and the test that proves it. Its checker sign-off is complete. |
| 2 | Polished pages match the contract at 1920x1080 and 1366x768 by real-browser screenshots; all four cards visible without scrolling at 1366x768 | VERIFIED (look: see Human Verification) | 40 PNGs in `04-screenshots`. I opened overview-1366x768, overview-1920x1080, overview-e9-unavailable-1366x768, history-1366x768, forecast-1366x768 and nav-320x568. Title and first card share the left edge at 1920 (x=240), nothing is clipped, and card bottoms sit at about 690 px (all states), 714 px (worst case) and 738 px (database never reached) against the 752 px budget. `OverviewFitTests` (4), `test_four_cards_fit_1366_by_768` and `test_four_cards_fit_1920_by_1080` passed in my run. |
| 3 | Contrast, axe, keyboard walk and full suite pass with no test weakened or removed | VERIFIED | I ran `manage.py test -v 2` from `frontend/`: `Ran 956 tests`, `OK`, exit 0, no `skipped=` and no FAIL or ERROR line (the one "skipped" hit is the DST test description). `ContrastTests` (3 contrast tests plus formula), `AccessibilityTests` (6 axe tests), `ToolbarTests`, `HistoryShellTests`, `ForecastShellTests`, `ShellControlTests` and `CardNavigationTests.test_tab_order_and_enter` all ran and passed. The diff against c51ac6c touches 5 frontend files: `test_contrast.py` is +12/-0, `test_overview_browser.py` is 2 insertions and 2 deletions (the focus-ring colour `rgb(17, 24, 39)` to `rgb(0, 102, 204)`, with width, style and offset still asserted exactly), and `test_polish.py` and `test_polish_browser.py` are new. Test methods are 956 now against 891 at c51ac6c (65 new, counted from the two new files), so none was removed. |
| 4 | Value-match twin and fault-injection tests pass on the polished pages and screenshots are regenerated | VERIFIED | `ValueMatchTwinTests` (12) and `FaultDisplayTests` (5) passed in my full run, as did `test_usability_fixtures`. `04-screenshots` holds 40 PNGs, including `fault-*` and `fixture-a/b-*` at both sizes. `git diff --name-only c51ac6c HEAD` over the Phase 3 phase directory prints nothing, so the Phase 3 originals are untouched. |
| 5 | No new motion, sound or layout shift (UI-04, UI-11, UI-12); status colour roles as UI-05 defines | VERIFIED | `grep` for transition, animation, `@keyframes`, `backdrop-filter`, `box-shadow`, `scroll-behavior`, sticky, `filter:`, `drop-shadow`, `@font-face`, `@import` and `url(` over `style.css` matches only `animation: none` and `transition: none` in the reduced-motion guard, which is the last block. `test_nothing_animates`, `ReducedMotionTests` and `test_no_colour_size_or_shadow_outside_the_tokens` pass. Templates and `live.js` are unchanged from c51ac6c (the diff for `frontend/homepage/templates` and `frontend/dlrcore` lists only `test_contrast.py`), so no string, hook, id, ARIA attribute or element order moved. The status tokens, band rules and error-token-only-in-banner rule are covered by existing tests that pass unedited. In the screenshots the status colours are unchanged. System blue appears only on the focus ring, the primary button and the current-nav underline (`PolishGuardTests` pins this). |

**Score:** 5/5 truths verified (0 present, behavior-unverified)

PLAN-level truths and prohibitions were also checked and are subsumed by the above: the four new tokens are additions only, `--color-accent` stays `#111827` (`PolishTokenTests`, `test_root_declares_every_token_with_the_ui_spec_value`), the header is one 57 px row, the History panel has a role-keyed 4 px band driven by `data-role`, the Forecast container is 12px-rounded and at most 960 px, and the empty states are boxed with the copy unchanged (`test_wording.py` passes).

### Deferred Items

None.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `frontend/homepage/static/css/style.css` | System-blue and radius tokens, toolbar, segmented nav, rounded cards, summary line, banner, panel band, form, table, large-monitor tier | VERIFIED | The diff shows every item. Contains `--color-system-blue: #0066CC` and the `@media (min-width: 1600px) and (min-height: 900px)` tier. |
| `frontend/dlrcore/tests/test_contrast.py` | New contrast pairs, additions only | VERIFIED | +12/-0. All contrast tests pass. |
| `frontend/homepage/test_polish.py` | Static Phase 4 stylesheet contract | VERIFIED | 40 tests across 6 classes, all ran in my run. |
| `frontend/homepage/test_polish_browser.py` | Browser checks for the shell, fit, summary, banner and axe | VERIFIED | 25 tests across 7 classes, all ran with no skip. |
| `04-screenshots/` (40 PNGs) | Regenerated evidence | VERIFIED | 40 files; the three named artifacts of 04-04 exist. |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `style.css` focus rule | `:root` `--color-system-blue` | `outline: 3px solid var(--color-system-blue)` | WIRED | Present in the diff; `test_tab_order_and_enter` reads the computed ring as `rgb(0, 102, 204)`. |
| `test_contrast.py` | `style.css :root` | `root_colours()` reads the named tokens | WIRED | `test_every_named_token_is_in_root` passes. |
| `.city-panel[data-role]` rules | `live.js` `setAttr(panel, 'data-role', ...)` | attribute selector | WIRED (static) | Rules exist for info, neutral and caution; `live.js` already sets the attribute. A live recolour is not exercised by a test (see WR-03 below). |
| Card and banner rules | `--radius-card` / `--radius-control` | `border-radius` | WIRED | Present in the diff. |
| `shot()` | `04-screenshots/` | `DLR_SCREENSHOT_DIR` | WIRED | 40 PNGs present. |

### Data-Flow Trace (Level 4)

Phase 4 changed CSS only; no template, view or script that renders data was edited, so no data source changed. The value-match twin (12 tests) reads the same slots on Overview, History and Forecast and reports zero mismatches in value, unit label and timezone label.

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Whole suite including browser tests | `.venv/bin/python manage.py test -v 2` from `frontend/` | 956 tests, OK, 0 skipped, exit 0, 280 s | PASS |
| Four cards fit 1366x768 and 1920x1080 | `OverviewLayoutTests`, `OverviewFitTests` (in the run above) | ok | PASS |
| Focus ring colour and Tab order | `CardNavigationTests.test_tab_order_and_enter`, `ToolbarTests` | ok | PASS |
| Value-match twin | `ValueMatchTwinTests` (12) | ok | PASS |
| Fault display | `FaultDisplayTests` (5) | ok | PASS |
| axe on Overview, History, Forecast | `AccessibilityTests`, `HistoryShellTests`, `ShellControlTests`, `ForecastShellTests` | ok | PASS |

The full run included every tagged browser test, so I did not run `--tag browser` separately.

### Probe Execution

No `probe-*.sh` is declared by the phase. Step 7c: SKIPPED (no probes).

### Requirements Coverage

All 17 phase IDs appear in the plan frontmatter (04-04 lists all 17; the union of plans 01 to 03 covers the same set) and exist in REQUIREMENTS.md. REQUIREMENTS.md has no phase column, so no requirement can be orphaned by phase mapping. All 17 are marked `[x]` there.

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| UI-01 | 01, 02, 04 | Desk monitor first, fits 1366x768, stacks when narrow | SATISFIED | Fit tests pass; card bottoms 690/714/738 px of 768; nav wrap at 320 tested; screenshots |
| UI-02 | 02, 04 | Card hierarchy | SATISFIED | `HierarchyTests`, `test_rows_follow_the_ui_02_order` pass; four 44 px headlines, nothing under 16 px |
| UI-04 | 01, 02, 04 | In-place updates, no layout shift | SATISFIED | Banner and reserved-height tests pass; no template or `live.js` change |
| UI-05 | 01 to 04 | Four status roles, contrast | SATISFIED | Contrast tests, role colour tests, greyscale screenshot |
| UI-06 | 02, 03, 04 | Number and unit formatting | SATISFIED | `test_formatting.py`, value-match twin |
| UI-07 | 03, 04 | Central Time labels | SATISFIED | `test_wording.py`, value-match DST tests |
| UI-08 | 03, 04 | Dash for missing values | SATISFIED | Unavailable-card screenshot shows dash; formatting tests |
| UI-11 | 01, 02, 04 | Nothing blinks; reduced motion | SATISFIED | `test_nothing_animates`, `ReducedMotionTests`, guard grep |
| UI-13 | 02, 03, 04 | Loading shows no numbers | SATISFIED | Loading tests pass |
| UI-14 | 02, 03, 04 | Database banner, cards keep ageing | SATISFIED | Banner and fault tests pass |
| UI-15 | 03, 04 | No-row city shows Data late; empty-state wording | SATISFIED | `test_wording.py`, value-match test for a city with no row |
| UI-16 | 01, 03, 04 | WCAG 2.1 AA, keyboard, announcements | SATISFIED | axe on all three pages, ring tests, contrast pairs |
| OVR-01 | 02, 04 | Four cards, fixed order | SATISFIED | Order and fit tests |
| OVR-02 | 02, 04 | Summary counts | SATISFIED | `test_summary.py`; count line seen in screenshots |
| OVR-03 | 01, 04 | Card opens the city view; way back | SATISFIED | Tab order and Enter tests |
| DATA-06 | 02, 04 | Never combines cities | SATISFIED | `test_no_cross_city.py`, value-match twin |
| DATA-07 | 03, 04 | No calculation beyond display arithmetic | SATISFIED | Value-match twin; no data code changed |

### Anti-Patterns Found

No TBD, FIXME or XXX debt markers in the five changed frontend files' CSS; the guard grep found no forbidden construct outside the reduced-motion block. The review items below are advisory and none is a blocker.

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `style.css` | 626-630 | `.table-wrap { overflow: hidden }` from 768 px (WR-01) | Warning | Matches the approved UI-SPEC, and `ForecastNoClipTests` measures no clipping at 768, 1024, 1280, 1366 and 1920 with the widest content the formatter can produce. The risk is latent: if a future change widened a column, cells would clip silently. `overflow-x: auto` would round the corners equally well. Not a must-have failure. |
| `test_polish_browser.py` / `dlrcore/tests/browser.py` | - | Browser tests skip without Chromium (WR-02) | Warning | Pre-existing harness behaviour. In this verification Chromium was present and the full run had 0 skips, so the phase evidence is real. A machine without Chromium would show green with skips; nothing in the repo runs the suite in CI. |
| `test_polish.py` / `test_polish_browser.py` | 347 / 302 | Panel band "follows live state change" docstring overclaims (WR-03) | Warning | Only static role pages are tested, not a `live.js` poll that rewrites `data-role`. The CSS keys off the attribute `live.js` already sets, so the risk is a future regression, not a present defect. |
| `test_polish.py` | 141-151 | Shadow and sticky guards bypassable (WR-04) | Warning | No test forbids `filter` or `drop-shadow`, and the sticky check is whitespace-sensitive. My own grep found neither in the stylesheet today. |
| `style.css` | 122 | No-op `margin-top: 0` (IN-01) | Info | Harmless. |
| `test_polish_browser.py` | - | Header height asserted only at 1366 and 1920; 1600x900 fit and 320 px second nav row unasserted (IN-02) | Info | The review measured 57 px from 600 px up and 690 px card bottoms at 1600x900. |
| `test_polish.py` | 7 | Stale docstring, duplicated helpers (IN-03) | Info | Cosmetic. |

All seven review findings remain `open` in `04-REVIEW-DISPOSITION.md`. None contradicts a must-have. The owner may want WR-01 and WR-04 fixed before the next phase builds on this stylesheet (`/gsd-code-review 04 --fix --ws software-dashboard`).

### Human Verification Required

#### 1. Owner's look at the polished pages

**Test:** Open the regenerated screenshots (overview-1366x768, overview-1920x1080, overview-e9-unavailable-1366x768, history-1366x768, forecast-1366x768, forecast-1920x1080) or the running pages.
**Expected:** The macOS-HIG look reads as finished and presentation-ready. Specific points worth a glance:
- the 12px card corner meeting the 4px role band (UI-SPEC A3: if it looks wrong, lower `--radius-card` to 8px and change nothing else);
- the roughly 48px gap above the Overview summary line, which is the reserved banner slot (required by UI-04, so it cannot be removed);
- the empty lower third of the screen on the Overview at 1920x1080 (the 1440px content width is locked, so this is by contract, not a defect).
**Why human:** Visual taste is not assertable. The plan's own by-eye table was written by the executor, and my reading of six screenshots found no defect, but neither replaces the owner's acceptance.

### Gaps Summary

No gaps. Every ROADMAP success criterion is met on evidence I produced myself: a full 956-test run with 0 skips and Chromium present, a stylesheet and template diff against c51ac6c showing only additions plus the one permitted ring-colour re-pin, a motion/shadow/blur grep, and direct reading of the screenshots. The phase waits on the owner's own look at the screenshots; the four warning-level review items are open, advisory and not blocking.

---

_Verified: 2026-11-30_
_Verifier: Claude (gsd-verifier)_
