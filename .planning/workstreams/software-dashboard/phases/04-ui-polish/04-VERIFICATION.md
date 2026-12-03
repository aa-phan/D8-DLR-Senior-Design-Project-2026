---
phase: 04-ui-polish
verified: 2026-11-30T23:30:00Z
status: passed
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
  - .planning/workstreams/software-dashboard/phases/04-ui-polish/04-05-SUMMARY.md
  - frontend/dlrcore/tests/test_contrast.py
  - frontend/homepage/static/css/style.css
  - frontend/homepage/test_fault_injection_browser.py
  - frontend/homepage/test_overview.py
  - frontend/homepage/test_overview_browser.py
  - frontend/homepage/test_polish.py
  - frontend/homepage/test_polish_browser.py
  - frontend/homepage/tests.py
covered_digest: "v3:sha256:ef4c73270cf7b7207260fa8b5c2999559ece1954d88bfa28f068a1f90496acfc"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: human_needed
  previous_score: 5/5
  gaps_closed:
    - "Owner look: the first pass 'doesn't look any different'. Closed by plan 04-05 (macOS redesign, owner-approved prototype b7d793c plus three decisions, 2026-12-01)."
  gaps_remaining: []
  regressions: []
---

# Phase 4: UI Polish Verification Report

**Phase Goal:** The existing pages (overview, plus the shared header, navigation and the History and Forecast shells) look finished and presentation-ready, with every UI requirement still met.
**Verified:** 2026-11-30
**Status:** passed
**Re-verification:** Yes, after gap closure plan 04-05 (commits 92d0cbf to 9672951 on top of 3a40106). The prior status was `human_needed` (owner look).

The owner's complaint was that the first pass did not look different. The change is now plainly visible and reads as a macOS app. Every requirement-level assertion was kept and the suite is green on my own runs. One intermittent full-suite error reported by the caller (run 1 of 3) could not be reproduced in five runs of mine; it is recorded below as an open warning, not masked.

## Goal Achievement

### Observable Truths (ROADMAP success criteria are the contract)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | UI-SPEC records the visual direction and maps each change to a kept requirement | VERIFIED | `04-UI-SPEC.md` is revised ("04-05 macOS revision (owner-approved)"). It carries the owner-approval note, the token table, a requirement map and a "Supersedes" table (line 303 on) for every Phase 1, 2 and 4 rule now overridden, so no contradiction with earlier contracts is left silent. |
| 2 | Polished overview, header and History/Forecast shells match the contract at 1920x1080 and 1366x768 by real-browser screenshots; all four cards visible without scrolling at 1366x768 | VERIFIED | `04-screenshots/` regenerated (41 PNGs incl. `nav-current-1366x768.png`). I opened overview 1366 and 1920 (banner state), history, forecast, greyscale, nav-current and overview-390. Card bottoms 644.8 px at 1366x768 against the 752 budget (the SUMMARY's figure; the screenshot shows the card ending near y=645). `OverviewFitTests` and `test_four_cards_fit_*` passed in my full run. |
| 3 | Contrast, axe, keyboard walk and full suite pass with no test weakened or removed | VERIFIED (with a scoped reading, see below) | My full run: `Ran 974 tests ... OK`, exit 0. Contrast pairs all kept; nine text pairs and five non-text pairs added; none loosened. axe tests, `test_tab_order_and_enter` and the toolbar tests ran and passed. Design pins were re-pinned, not weakened; see "Test change audit". |
| 4 | Value-match twin and fault-injection tests pass on the polished pages; screenshots regenerated | VERIFIED | Twin, fault display and usability fixtures all in the green full run. The fault-injection test now asserts the neutral capsule tint, text, icon colour, white background and the shared card edge, plus the existing fallback-colour checks. `fault-*` and `fixture-*` PNGs regenerated. |
| 5 | No new motion, sound or layout shift; status colour roles as UI-05 defines | VERIFIED | `grep` of `style.css` for transition, animation, keyframes, scroll-behavior, sticky, fixed, font-face, import, TBD/FIXME/XXX/TODO: only `animation: none` and `transition: none` in the reduced-motion block (lines 806-807). The only `backdrop-filter` is the static toolbar (lines 150-151) and the only `url(` is the inline popup-chevron data-URI (line 278); each is pinned exactly by a test. `git diff 3a40106 -- frontend/homepage/templates frontend/dlrcore/templates frontend/dlrcore/static` is empty: no template, `data-*` hook, id, ARIA attribute, copy, element order or `live.js` change. Four roles still carry icon plus word; greyscale capture tells them apart. |

**Score:** 5/5 truths verified (0 present, behavior-unverified)

### Is the change visible, and does it read as macOS?

Yes to both. Side by side, before (`3a40106`) and after:

- Before: grey 1px bordered flat cards with a coloured 4px top band, boxed-border state pills and Provisional tag, nav right-aligned as a bordered segment, title in regular weight, History panel with a neutral top band.
- After: centred segmented control on a translucent light toolbar (raised white current segment with a 2px blue underline, thin dividers), white 14px-radius cards on a grouped grey page with soft layered shadows and a faint 1px edge, no role band, tinted borderless capsule pills with icon plus word, bold 44px headlines, a 32px popup-style select with a blue chevron well and a blue push button, and a striped rounded Forecast table.

The built result matches prototype `b7d793c` (I compared `macos-proto/overview-1366x768.png` with `overview-1366x768.png`) apart from exactly the three approved decisions: the faint card edge is kept (decision 2), the current nav segment is underlined in `#0066CC` (decision 3), and primary text such as the summary named line, notes, capsule and nav labels is 16 px, where the prototype had some at 13 to 15 px (decision 1, primary at least 16). No material departure from the approved prototype, so no owner re-check is needed. The owner's approval is on record (2026-12-01).

Observations, none a defect: secondary text (Updated/Current-until lines) is mid-grey `#636366` (contrast pairs measured and tested); the lower third of the 1920x1080 page is empty by the locked 1440 px content width; the roughly 48 px reserved banner slot above the summary line is required by UI-04.

### Test change audit ("no test weakened")

Reviewed `git diff 3a40106 -- frontend` (8 files, +976/-395) against the 04-05-SUMMARY removed-assertion list.

Requirement-level assertions, all kept:
- Contrast: every earlier pair kept; added toolbar over page (composited, with `test_compositing` unit test), nav text on track and hover, white on blue, stripe pairs, card edge on page and white at 3:1 (3.24 and 3.62). Nothing loosened.
- Motion: `test_nothing_animates`, `ReducedMotionTests` and the reduced-motion guard untouched; hover is pinned to an instant shadow change (`test_hover_deepens_the_shadow_only`, exact declaration set).
- Fit: `OverviewFitTests` and the 1366/1920 fit tests untouched in intent; header height 57 to 52 and segment 32 to 28 are design pins on a re-pinned value.
- Status meaning by icon plus word and role colour: `test_badge_and_background_colours_follow_the_role` now asserts the capsule tint, text and icon colour per role (info, caution, neutral), that the Normal-rating-in-use card never borrows caution or error colours, the identical 1px edge in every role, and the in-place offline flip Austin info to caution. The fault tests assert the same for the neutral fallback.
- axe on Overview (six states), History and Forecast; keyboard tab order and Enter; ring colour, width, style and offset; wording tests; value-match twin; no cross-city scans: untouched.
- Type floor: the "nothing under 16 px" test became "primary text at least 16 px, and the only text below 16 is the estimate label (13), the Reason caption (13) and the reasons (14), each at its exact size", with a `seen` set that fails if a secondary kind disappears. New `TypeFloorRuleTests` and a Forecast equivalent (caption 14, column headers 13, everything else at least 16). This is a narrowing of the design pin by owner decision 1, and WCAG 2.1 AA (UI-16) sets no minimum font size.
- Hygiene guards got stricter: whole font stack exact, exactly the contract tokens in `:root`, no `rgb()/hsl()` outside `:root`, every `box-shadow` a `--shadow-*` token, `position: fixed` newly forbidden.

Removals, each limited to something the approved design retired: card and History panel role bands (rules, `border-top`, per-role edge-token tests), the current segment's `border-color`, per-row hairlines and the `last-child` rule, band and badge-border colour reads, the old 12px/8px/40px/192px/20px values, the `backdrop-filter`/`url(` blanket bans (replaced by one-place pins). The role cue those band tests protected is covered by the capsule assertions above. I found no removed requirement-level assertion.

### Deferred Items

None.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `frontend/homepage/static/css/style.css` | Revised tokens (63), toolbar, segmented nav, cards, capsules, popup select, striped table | VERIFIED | Diff +441/-... against `3a40106`; guard greps above clean |
| `frontend/dlrcore/tests/test_contrast.py` | Added pairs, nothing loosened | VERIFIED | Diff reviewed: additions plus composite helper |
| `frontend/homepage/test_polish.py`, `test_polish_browser.py`, `test_overview.py`, `test_overview_browser.py`, `test_fault_injection_browser.py`, `tests.py` | Re-pinned, requirement assertions kept | VERIFIED | Diffs reviewed |
| `04-UI-SPEC.md` | Revised contract with Supersedes table and approval note | VERIFIED | Present; frontmatter `revision` set |
| `04-screenshots/` | Regenerated evidence | VERIFIED | 41 files incl. `nav-current-1366x768.png` |
| `04-05-SUMMARY.md` | Plan summary | VERIFIED | Claims cross-checked against the diff; the removed-assertion list matches |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| Focus ring rule | `--color-system-blue` | `outline: 3px solid var(--...)` | WIRED | Ring colour read by the tab-order test |
| `test_contrast.py` | `style.css :root` | `root_colours()` plus composited toolbar | WIRED | `test_every_named_token_is_in_root`, `test_the_toolbar_is_measured_over_the_page` pass |
| Capsule role colours | `data-role` set by `live.js` | attribute selectors, flip test | WIRED | The in-place offline flip is asserted in a browser test |
| Surface rule | card, panel, empty state, table container | shared rule | WIRED | `test_the_four_surfaces_share_one_card_rule` |

### Data-Flow Trace (Level 4)

CSS only. Templates, views and scripts are unchanged (empty diff), so no data source moved. The value-match twin passes.

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Whole suite | `.venv/bin/python manage.py test -v 2` from `frontend/` | `Ran 974 tests in 189.9s`, OK, exit 0, 0 FAIL/ERROR lines | PASS |
| Browser-tagged tests, 4 repeats | `manage.py test --tag browser -v 2` | `Ran 143 tests`, OK, exit 0, in all four runs (~147 s each) | PASS |

### Intermittent error (caller's run 1 of 3, errors=1): not reproduced, still open

I ran the full suite once and the 143 browser-tagged tests four times (five green results in all, about 15 minutes, serial, no other test process running) and saw no failure or error. The traceback of the failed run was not captured, so I cannot name the cause. What I can say:

- It is not a deterministic regression from 04-05: the same tests pass repeatedly.
- It was an error, not a failure. That fits a harness fault (a Playwright or live-server timeout or port race, or a timing-bound test such as the UI-18 5 s page-deadline tests under CPU contention), not a changed assertion. This is a hypothesis, not a finding.
- The suite needs Chromium; a machine without it skips browser tests silently (WR-02 in the review, pre-existing).

Recommendation: next time the suite errors, keep the log (`manage.py test -v 2 > file`) before rerunning. To hunt it, run the full suite in a loop while the machine is busy and stop on the first non-OK. Severity: WARNING, not a must-have failure.

### Probe Execution

None declared. Step 7c: SKIPPED.

### Requirements Coverage

All 17 IDs are declared across the plans (04-04 lists the full set), exist in REQUIREMENTS.md and are marked `[x]`. REQUIREMENTS.md has no phase column, so none can be orphaned.

| Requirement | Status | Evidence |
|-------------|--------|----------|
| UI-01 | SATISFIED | Fit tests pass; card bottoms 644.8 px of 752 px budget; narrow stacking seen in `overview-390x844.png` |
| UI-02 | SATISFIED | Order and hierarchy tests (headline largest, rows in order) pass |
| UI-04 | SATISFIED | Reserved banner and no-shift tests pass; no template or `live.js` change |
| UI-05 | SATISFIED | Role colour tests, icon plus word, greyscale screenshot, contrast pairs; red only in the banner |
| UI-06, UI-07, UI-08 | SATISFIED | Formatting, wording and value-match tests pass; copy untouched |
| UI-11 | SATISFIED | Motion tests and the guard grep |
| UI-13, UI-14, UI-15 | SATISFIED | Loading, banner, fault and no-row tests pass |
| UI-16 | SATISFIED | axe on all three pages, ring tests, tab order, contrast, aria untouched |
| OVR-01, OVR-02, OVR-03 | SATISFIED | Order, summary and navigation tests pass |
| DATA-06, DATA-07 | SATISFIED | Cross-city scans and twin pass; no data code changed |

### Anti-Patterns Found

None blocking. No debt marker in `style.css`. Earlier review items WR-01 to WR-04 and IN-01 to IN-03 remain open in `04-REVIEW-DISPOSITION.md`; WR-04 (shadow guard bypass) is partly mitigated now that every `box-shadow` must be a token and `rgb()/hsl()` are banned outside `:root`. Re-run `/gsd-code-review 04 --fix --ws software-dashboard` if the owner wants the rest closed.

### Housekeeping for the orchestrator (not gaps)

- `04-UAT.md` still says `status: testing`, test 1 `[pending]`. The owner's acceptance of the macOS look is on record, so it can be closed as passed.
- `ROADMAP.md` Phase 4 still reads "4/4 plans executed" and lists plans 01 to 04 with the old "12px cards, 20px summary line" wording. Plan 04-05 is not listed.
- 04-05-SUMMARY states 40 captures plus `nav-current`; the directory holds 41 PNGs, consistent.

### Human Verification Required

None. The owner approved the prototype and three decisions, and the built result matches them.

### Gaps Summary

No gaps. Phase goal achieved: the pages look finished and now visibly different, and every UI requirement still has a passing check.

---

_Verified: 2026-11-30_
_Verifier: Claude (gsd-verifier)_
