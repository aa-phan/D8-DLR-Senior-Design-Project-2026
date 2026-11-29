---
phase: 02-overview-page
verified: 2026-11-29T23:30:00Z
status: human_needed
score: 4/5 must-haves verified
covered_files:
  - .planning/workstreams/software-dashboard/phases/02-overview-page/02-01-PLAN.md
  - .planning/workstreams/software-dashboard/phases/02-overview-page/02-01-SUMMARY.md
  - .planning/workstreams/software-dashboard/phases/02-overview-page/02-02-PLAN.md
  - .planning/workstreams/software-dashboard/phases/02-overview-page/02-02-SUMMARY.md
  - .planning/workstreams/software-dashboard/phases/02-overview-page/02-03-PLAN.md
  - .planning/workstreams/software-dashboard/phases/02-overview-page/02-03-SUMMARY.md
  - .planning/workstreams/software-dashboard/phases/02-overview-page/02-04-PLAN.md
  - .planning/workstreams/software-dashboard/phases/02-overview-page/02-04-SUMMARY.md
  - .planning/workstreams/software-dashboard/phases/02-overview-page/02-05-PLAN.md
  - .planning/workstreams/software-dashboard/phases/02-overview-page/02-05-SUMMARY.md
  - .planning/workstreams/software-dashboard/phases/02-overview-page/02-06-PLAN.md
  - .planning/workstreams/software-dashboard/phases/02-overview-page/02-06-SUMMARY.md
  - .planning/workstreams/software-dashboard/phases/02-overview-page/02-07-PLAN.md
  - .planning/workstreams/software-dashboard/phases/02-overview-page/02-07-SUMMARY.md
  - frontend/README.md
  - frontend/dlrcore/formatting.py
  - frontend/dlrcore/payload.py
  - frontend/dlrcore/states.py
  - frontend/dlrcore/static/dlrcore/live.js
  - frontend/dlrcore/templates/dlrcore/_city_panel.html
  - frontend/dlrcore/templates/dlrcore/_state_badge.html
  - frontend/dlrcore/templates/dlrcore/base.html
  - frontend/dlrcore/tests/axe.py
  - frontend/dlrcore/tests/test_axe_vendor.py
  - frontend/dlrcore/tests/test_contrast.py
  - frontend/dlrcore/tests/test_summary.py
  - frontend/frontend/urls.py
  - frontend/homepage/static/css/style.css
  - frontend/homepage/templates/overview.html
  - frontend/homepage/test_overview.py
  - frontend/homepage/test_overview_browser.py
  - frontend/homepage/views.py
covered_digest: "v3:sha256:ec424015ef8f05fc81c0526107f1168f481f2ad30e20dff25449e39579dafb5d"
behavior_unverified: 0
overrides_applied: 0
gaps: []
deferred:
  - truth: "UI-06 unit conversions (30 C to 86 F, 5 m/s to 11 mph) and the UI-07 sentence 'Times in Central Time' on the El Paso detail view"
    addressed_in: "dashboard-detail workstream, Phase 1 (DET-01 weather drivers)"
    evidence: "dashboard-detail/REQUIREMENTS.md lists 'units and times (UI-06, UI-07)' as rules its phases follow, and its Phase 1 owns the weather drivers that show F and mph. The overview shows neither value."
behavior_unverified_items: []
coincidental_reliance_items: []
human_verification:
  - test: "Greyscale read (success criterion 3, STA-01)"
    expected: "Open /private/tmp/claude-501/-Users-aphan-Senior-Design--claude-worktrees-dashboard-dev/8a63a1f0-d936-4390-b6c3-0452bd1be898/scratchpad/shots/overview-greyscale-1366.png and name each card's state from words and icon alone: Austin Weather-based rating, Corpus Christi Below normal, Midland Normal rating in use, El Paso Data late."
    why_human: "Distinguishability on a greyscale picture is a visual judgment. The executor's read and my own read agree, but neither is the owner's. The four top bands look the same grey, so only words and icons carry it."
  - test: "Owner decision on layout shift (WR-01, WR-02, and the 1366 px case found here)"
    expected: "Accept the shift as a known limit for Phase 3, or ask for a small fix plan (see Gaps Summary). The overview should not resize the cards or move the estimate label when a city changes state."
    why_human: "UI-04's written Done-when (no card position moves) passes. Whether a card growing 24 px at 1366 px, or 48 px at 1100 to 1320 px, is acceptable for an operator display is a design call for the owner."
  - test: "Owner decision on WR-03 (one Data unavailable city is counted but not named)"
    expected: "Either add Data unavailable to the summary's named line (one-line data edit, D-17) or record in D-17 that it stays unnamed."
    why_human: "OVR-02 names only late and below-normal cities, so the written requirement passes. Whether an unnamed 'Data unavailable' city is acceptable for a five-second read is a product call."
  - test: "E10 summary wrap below 768 px (UI-SPEC row, unresolved)"
    expected: "Owner accepts that the summary lines may wrap and move the cards down once on a narrow screen (see overview-390x844.png, four summary lines)."
    why_human: "Planner assumption awaiting owner acceptance. UI-01 only requires that nothing overlaps or is cut off below 768 px, which holds."
  - test: "Keyboard-only walk by hand (VALIDATION manual-only row, UI-16)"
    expected: "Tab through the nav and four cards, Enter on each, return with the Overview link."
    why_human: "Automated Tab-order, Enter and focus-ring tests pass (CardNavigationTests), but the manual row was not done by a person."
---

# Phase 2: Overview page Verification Report

**Phase Goal:** An operator who does not know the system can tell from the overview, in five seconds, which cities are above or below normal, which are on their normal rating, and which have late data.
**Verified:** 2026-11-29
**Status:** human_needed
**Re-verification:** No, initial verification.

## Summary

The overview exists, is wired and carries real data. I did not rely on the SUMMARY files. I read the views, templates, stylesheet and the diff of `live.js` since Phase 1, ran the full suite myself, opened the saved screenshots, and wrote my own Playwright probes (kept outside the repository) to measure layout and read the accessibility tree.

- Full suite, run once from `frontend/` at HEAD c7592d7: **559 tests OK in 132 s**, none skipped. Only planning documents changed since 10abb92, so this matches the orchestrator's run.
- No truth is FAILED and no must-have artifact is missing or a stub. Status is `human_needed` because five items need a person (greyscale confirmation, two owner design decisions on the open warnings, the E10 row, the by-hand keyboard walk).
- Of the four open code-review warnings, none breaks a success criterion or any of the 18 Phase 2 requirement IDs, but WR-01 is real and is larger than the review says (see Gaps Summary).
- Phase 1 regression: `live.js` changed by 172 lines, all additive (split headline, Provisional and Current until slots, `renderSummary`). The late flip, ageing and containment code is untouched, and every Phase 1 browser test in the 559 still passes.

## Goal Achievement

### Observable Truths (ROADMAP success criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Four cards in the fixed order visible without scrolling at 1366 by 768, summary counts states and never combines ratings | VERIFIED | `overview.html` renders cards from `payload["cities"]`, whose order is `states.CITIES` (Austin, Corpus Christi, Midland, El Paso). My probe: card order `['AUSTIN','CORPUS_CHRISTI','MIDLAND','EL_PASO']`; card top 243 px, bottom 707 px for the all-states fixture and 731 px for the worst case (two-line reason), inside 768. `OverviewLayoutTests` (10) and the E9 test (all four Data unavailable, bottom 755) pass. Summary reads "1 weather-based · 1 below normal · 1 normal rating in use · 1 data late" with named line "Data late: El Paso · Below normal: Corpus Christi". It holds counts and names only; `test_no_cross_city` finds no combining call, and the summary vectors contain no amps. |
| 2 | Each card shows state in words and icon, percentage headline with amps beneath, "Updated N min ago", "Current until" in Central Time, and the fixed estimate label | VERIFIED | Accessibility tree of the Austin card, read in Chromium: "Austin Provisional Weather-based rating +18% above normal 2,150 A per wire · normal 1,825 A Updated 12 min ago Current until 2:30 PM CST Model estimate · not a verified line limit". The Data late card shows "Use normal rating", "1,825 A per wire", "Last updated 1 h 31 min ago", no "Current until" (as FRESH-01 says). `FreshnessTests` pins CST and CDT; `test_formatting` pins 20:00Z to 2:00 PM CST and the July case to 3:00 PM CDT. The estimate label literal lives once in `homepage/views.py` and a test scans sources to keep it so. |
| 3 | Each state identifiable on a greyscale screenshot; below-normal uses the caution style | UNCERTAIN (human) for the greyscale half; VERIFIED for the caution half | Caution: computed band rgb(154, 103, 0) and caution badge colours asserted in `StateCuesTests`; I see the amber band and badge in `overview-1366x768.png`. Greyscale: `StateCuesTests` asserts four distinct (label, icon) pairs, and I read `overview-greyscale-1366.png` myself. Each card is named by its words and icon (circle-i, triangle-down, boxed bars, clock). The four bands do look alike in grey, so words and icons do all the work. This is a visual judgment, the owner has not confirmed it, so it is listed under Human Verification and not counted in the score. |
| 4 | Each card opens its city's detail view by mouse and keyboard | VERIFIED (against D-01) | Each card is one `<a class="city-link" href="/city/<slug>/">`. `CardNavigationTests` click Midland and see the request for `/city/midland/`, landing on Midland's one-city page; Tab reaches the four cards in order with a 3 px solid focus outline; Enter on Austin requests `/city/austin/`; the header "Overview" link and browser Back return to `/`. Under D-01 the route is a 302 to `/history/?category=<name>` until dashboard-detail takes it over, and an unknown slug goes to the overview. The destination today is a stand-in (History says "Rating history is not available on this page yet"), so the real detail view is not exercised. That is the locked decision and Phase 3 depends on the detail workstream's last phase, so I count the criterion met. |
| 5 | The overview passes the ISO 9241 items assigned to it in the Phase 1 traceability list | VERIFIED, with one weak row | Every row whose "Proved in" names SD-2 has a named check that exists and passes (map in 02-07-SUMMARY, cross-checked against the test names above). Learnability stays `partial` (the list itself says so; D-11 forbids "Details" text) and Conciseness waits for the Phase 3 five-second test. The weak row is Conformity with user expectations: its named check is "bounding-box test that nothing moves", and that test cannot see the shift measured under Gaps Summary. The check passes; its strength is lower than the list implies. |

**Score:** 4/5 truths verified. Truth 3 is pending a human on the greyscale half.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `frontend/homepage/templates/overview.html` | Summary block and four card links | VERIFIED | Substantive; extends `base.html`; includes `_state_badge.html`; one `<a>` per card, no `aria-label` (D-16). |
| `frontend/homepage/views.py` | `overview`, `city_redirect`, `ESTIMATE_LABEL` | VERIFIED | Redirect targets come from `CITY_SLUGS` by lookup, never request text; `never_cache` on all. |
| `frontend/frontend/urls.py` | `""` to overview, `city/<slug>/` | VERIFIED | Wired. `/city/` alone is a 404 (review IN-03). |
| `frontend/dlrcore/payload.py`, `formatting.py`, `states.py` | Headline split, summary block, slugs | VERIFIED | `SUMMARY` held as data (D-17); `split_headline`; `CITY_SLUGS`. |
| `frontend/dlrcore/static/dlrcore/live.js` | Split headline, Provisional, Current until, summary recount | VERIFIED | Diff read in full; additive; `renderSummary` runs after the tick, the all-late flip, the unavailable fallback and `applyPayload`. |
| `frontend/homepage/static/css/style.css` | Grid, band, hover, reserves, reduced motion | VERIFIED (see WR-01) | Only space tokens in the new rules (`OverviewStylesheetTests`); no animation or transition outside the reduce-motion guard. |
| `frontend/dlrcore/tests/vendor/axe.min.js` | axe-core 4.14.1, test-only, hash-pinned | VERIFIED | Hash pinned by `test_axe_vendor`; never served. Source is the npm tarball, owner-approved at the 02-02 checkpoint and recorded on D-19 (IN-07 fixed). |
| `frontend/homepage/test_overview.py`, `test_overview_browser.py`, `test_contrast.py`, `test_summary.py` | Proof for each requirement | VERIFIED | 50 server tests, 29 plus 14 plus 10 browser tests across the overview files; all pass. |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| Card `<a>` | `/city/<slug>/` | `reverse("city", ...)` from `CITY_SLUGS` | WIRED | Clicked and keyed in `CardNavigationTests`. |
| `/city/<slug>/` | History for that city | `city_redirect`, 302 | WIRED | `RedirectTests` (slug, unknown slug, nothing cached). |
| `/?category=<name>` | `/city/<slug>/` | `overview` | WIRED | Unknown or empty category renders the overview. |
| `overview` | `build_payload`, `summary_lines` | direct call | WIRED | First render of both summary lines. |
| `live.js` | summary slots | `renderSummary` from each card-state change | WIRED | Counts from each card's `data-state`, so the offline turn to Data late is counted (`LateFlipOverviewTests`). |
| Header nav | `/` | "Overview" link in `base.html` | WIRED | D-03, D-06. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| City cards | `card.city` | `get_latest_ratings`, then `build_payload`, then `decide_state` | Yes (Phase 1 shared layer, unchanged) | FLOWING |
| Summary lines | `summary_count`, `summary_named` | `payload["summary"]` and card states | Yes | FLOWING |
| Card slots after refresh | `headline_figure`, `headline_words`, `current_until_display` | `/api/ratings/`, written by `showVariant` | Yes | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Whole suite incl. Chromium | `.venv/bin/python manage.py test` in `frontend/` | Ran 559 tests, OK, 132 s | PASS |
| Card geometry, one-late and all-late rows, 1100 to 1366 px | own probe (scratchpad, not in repo) | see Gaps Summary | PASS with findings |
| Link accessible names | own probe, `aria_snapshot` of each card link | names carry city, state, headline, amps, age, label | PASS |
| One Data unavailable city in the summary | own probe | "3 weather-based · 1 data unavailable", named line empty | Confirms WR-03 |
| No debt markers, dialogs, sound, animation | grep over the phase's non-test files | none; only the reduce-motion guard | PASS |

### Probe Execution

Step 7c: SKIPPED. The plans declare no `probe-*.sh` scripts and none exist for this phase.

### Requirements Coverage

All 18 IDs on the ROADMAP Phase 2 line appear in at least one plan's `requirements:` frontmatter (union checked per plan: 02-01 OVR-01; 02-02 UI-05, UI-16; 02-03 HEAD-01, OVR-02, OVR-03, STA-01; 02-04 all 17 server-side IDs; 02-05 OVR-02, FRESH-01, STA-05, HEAD-01, UI-12, UI-16; 02-06 OVR-01, OVR-03, UI-08; 02-07 OVR-01, OVR-03, STA-01, STA-04, UI-01, UI-02, UI-05, UI-11, UI-16). No orphans: REQUIREMENTS.md assigns no other ID to Phase 2.

| Requirement | Box | Done-when check (DASHBOARD-REQUIREMENTS) | Status | Evidence |
|-------------|-----|------------------------------------------|--------|----------|
| OVR-01 | [x] | Four cards visible at 1366x768 for each state fixture, in order | SATISFIED | `OverviewLayoutTests`, my probe (bottoms 707, 731, 755). |
| OVR-02 | [x] | Fixture with one late and one below-normal city names both; no combined value | SATISFIED | `SummaryTests`, vectors, `test_no_cross_city`. Data unavailable is not named (WR-03); OVR-02 names only below-normal and late cities. |
| OVR-03 | [x] | Each card opens its city by mouse and keyboard; a back control returns | SATISFIED against D-01 | `CardNavigationTests`; stand-in destination, see truth 4. |
| STA-01 | [x] | Each state identifiable on a greyscale screenshot | SATISFIED for the automated cues; the greyscale read is a human item | `StateCuesTests`, screenshot. |
| STA-04 | [x] | 1,500 vs 1,825 shows "18% below normal" in caution; 1,824 shows "Same as normal" | SATISFIED | `test_below_normal_and_same_as_normal`; amber band in screenshot. |
| STA-05 | [x] | Badge for a provisional row, not for a current one | SATISFIED | `ProvisionalTests`, browser flip test keeps it on a late card. Placed in the name row above the state badge (D-18, owner decision), not "beside the state label" as the requirement text says; the Done-when is unaffected. |
| HEAD-01 | [x] | 2,150 and 1,825 show "+18% above normal" and "2,150 A per wire · normal 1,825 A"; every amp figure says "per wire" with the tooltip | SATISFIED | `CardStateTests`; accessibility tree above; tooltip `title` on the amps slot. |
| FRESH-01 | [x] | 20:00Z shows "Current until 3:30 PM CST"; card turns Data late after that without reload | SATISFIED | `FreshnessTests`, `LateFlipOverviewTests`. |
| LBL-01 | [x] | Label on all four cards (detail-view text is DET-05) | SATISFIED for the overview | `EstimateLabelTests`. Open question Q1 (Data Science owner) stays an open dependency (D-10). |
| UI-01 | [x] | 1920x1080 and 1366x768 without scrolling; 390x844 vertical scrolling only | SATISFIED | `OverviewLayoutTests`; screenshots read. |
| UI-02 | [x] | Headline largest and at least 40 px; no body text under 16 px | SATISFIED | `HierarchyTests` (44 px figure, nothing under 16 px, rows in order). |
| UI-05 | [x] | Automated contrast check passes for every state | SATISFIED | `test_contrast` plus axe `color-contrast` in six states. The pair list is hand-written (IN-04), axe covers the computed colours. |
| UI-06 | [x] | 2150.4 A, 18.6%, 30 C, 5 m/s show "2,150 A", "+19% above normal", "86 F", "11 mph" | PARTIAL, box over-claims | Amps and percent cases pass (`test_formatting`, `CardStateTests`). No F or mph conversion exists anywhere in the application code (grep clean); the overview shows neither value. It belongs to the dashboard-detail workstream. |
| UI-07 | [ ] | 20:00Z shows 2:00 PM CST; July value shows 3:00 PM CDT | SATISFIED for the overview, box not ticked | `test_formatting` lines 37 and 52, `FreshnessTests` (CST and CDT "Current until"). The El Paso detail sentence "Times in Central Time" belongs to the detail view. Nothing in the 02-05 to 02-07 summaries explains the unticked box. |
| UI-08 | [x] | Missing value shows a dash, never 0 | SATISFIED | `test_a_missing_value_shows_a_dash_never_zero_or_none`, extreme-value matrix on the overview. |
| UI-11 | [x] | No CSS animation or transition on a state change with reduce motion; none loops | SATISFIED | `ReducedMotionTests` (`document.getAnimations()` empty after load, refresh, flip, hover); stylesheet has only the reduce-motion guard. |
| UI-12 | [x] | State change to Data late plays no sound and opens no dialog | SATISFIED | `test_a_flip_opens_no_dialog_and_plays_no_sound`; script static scan forbids `alert`, `confirm`, `prompt`, `Audio`. |
| UI-16 | [x] | No level A or AA axe failures; keyboard walk reaches every card (detail view and Technical details belong to the detail workstream) | SATISFIED for the overview | `AccessibilityTests`: zero violations in six states; names from visible content; announcer speaks once. By-hand walk is a human item. |

The ten items the planner flagged "unclassified, review manually" (UI-05, STA-05, UI-07, UI-08, UI-12, OVR-01, OVR-03, UI-01, UI-11, UI-16) each have an explicit truth, a named test and, where relevant, axe or screenshot evidence in the rows above. None was left to chance.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| Phase 2 non-test files | n/a | `TBD`, `FIXME`, `XXX`, `TODO`, `HACK`, `print(`, stubs | none | Clean. |
| `frontend/homepage/static/css/style.css` | 296-330, 387, 491-ish (`.headline-row`, `.amps-line`, `.city-grid`) | Reserved heights too small for the content at some widths | Warning | WR-01, measured below. |
| `frontend/dlrcore/payload.py` | 34-37 | `named` omits `data_unavailable` | Warning | WR-03, confirmed. |
| `frontend/dlrcore/static/dlrcore/live.js` | ~646-652 | "no time left means late" guard has no test | Warning | WR-04; Phase 1 code, server never sends such an entry. |
| `frontend/homepage/templates/history.html` | 4 | "Rating history is not available on this page yet." | Info | The card destination until dashboard-detail ships (D-01). |

### Human Verification Required

See the `human_verification` list in the frontmatter. In order of weight:

1. **Greyscale read** (criterion 3): confirm each state from words and icon on `overview-greyscale-1366.png`.
2. **Layout shift decision**: accept or fix (below).
3. **WR-03 decision**: name Data unavailable cities in the summary or record that they stay unnamed.
4. **E10**: accept that the summary may wrap below 768 px.
5. **Keyboard walk by hand**: the automated walk passes.

## Gaps Summary

There are no gaps against the ROADMAP success criteria or the 18 requirement IDs. The status is `human_needed`, not `passed`, for the five items above.

**WR-01 and WR-02 (layout shift), my judgment.** The review is right and understates it. I measured card sizes with my own probe (card tops stayed at 243 px in every case, so UI-04's written Done-when, "moves no card's position", passes):

| Case | Card height before, after | What moves |
|------|---------------------------|------------|
| 1366 px, all weather-based to Midland on the normal rating with a one-reason row (G4) | 441 px to 465 px | The estimate label on all four cards moves 24 px down. The reason text wraps to two lines at a 307 px card, and the reserve is 48 px against about 72 px used. A second wrapped line (G6) makes it 489 px. |
| 1280 px, all weather-based to all late | 489 px to 441 px | The amps line wraps to two lines on weather-based cards but one on late cards, so the freshness lines under it shift 24 px. |
| 1100 px, one city turns Data late | 489 px to 517 px | The "Use normal rating" headline needs three lines (158 px) against 106 px reserved, so every card grows. |
| 1340 px and wider, no reason line | no change | Stable. |

The 1366 case is not in the review: it happens at the primary resolution with the most ordinary state change (a city falls back and shows its reason). The stability test cannot see any of this, because it swaps between two fixtures that contain the same set of states (the grid stretches every card to the tallest, so equal heights are guaranteed by construction). UI-SPEC line 61 ("reserved heights so a state change does not resize a card") is not true for these cases.

Why I do not call it a gap: it moves nothing that carries the state at 1366 (badge, headline, amps and freshness stay put; only the card's bottom edge and the estimate label move), the five-second goal and all five criteria hold at the stated viewports, UI-04 is not one of the 18 Phase 2 IDs, and its literal test passes. It does weaken the "Conformity with user expectations" ISO row and could be noticed by testers in Phase 3 (UI-03 on a 1280 px monitor, for instance). A small fix plan would close it cheaply: reserve the reason block at two wrapped lines plus its label (72 px), reserve the amps line at two lines, and move the four-column breakpoint from 1100 px to about 1340 px; then add the WR-02 test across 1100, 1200, 1280 and 1366 px with a one-city state change. If the owner accepts the limit instead, record it next to the WR-01 acceptance in the traceability residual risks.

**WR-03.** Confirmed with a one-row fixture: "3 weather-based · 1 data unavailable" with an empty named line. A city reaches that state alone whenever its normal rating is missing. OVR-02 as written names only below-normal and late cities, so the requirement passes; the card itself still says "Data unavailable" with the caution style. Naming it is a one-line edit to `SUMMARY["named"]`, as D-17 intends.

**WR-04.** Real but pre-existing Phase 1 code that no server path can reach today; I treat it as a test gap, not a defect. Add the `late_in_s: 0` browser test when convenient.

**Bookkeeping (needs the orchestrator or owner).**
- UI-06 is ticked but only half its Done-when exists in the code (no F or mph conversion). Either untick it or annotate that the conversions ride with the detail workstream.
- UI-07 is unticked though its two Done-when cases pass for the overview. Tick it, or annotate that the El Paso "Times in Central Time" sentence waits for the detail view.
- `02-VALIDATION.md` is still `status: draft`, `nyquist_compliant: false`, sign-off unchecked.
- The dashboard-detail `HANDOFF.md` does not mention `/city/<slug>/`; the contract is only in `FOUNDATION-INTERFACE.md` (lines 258 and 315) and the README. D-01 calls that URL a contract with the other workstream, so the HANDOFF should point to it.
- The UI-SPEC was amended after the checker approved it (016c4e5, 90aa098). I compared the edits with the stylesheet: they record the as-built padding, gaps and the 755 px measurement, use only existing space tokens (enforced by `OverviewStylesheetTests`), and add nothing new. The amendment is marked "not re-checked"; I found no mismatch with the code.

Q1 (fixed label against full `rating_basis`) and Q9 remain open with the Data Science owner, as D-10 allows. They are dependencies, not blockers.

---

_Verified: 2026-11-29_
_Verifier: Claude (gsd-verifier)_
