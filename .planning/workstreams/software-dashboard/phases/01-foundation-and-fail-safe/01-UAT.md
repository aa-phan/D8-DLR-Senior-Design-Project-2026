---
status: complete
phase: 01-foundation-and-fail-safe
source: [01-VERIFICATION.md]
started: 2026-11-28T07:06:00Z
updated: 2026-11-28T07:35:00Z
---

## Current Test

number: 3
name: "Layout backstops E1, E6, E7 (UI-SPEC)"
expected: |
  Banner moves nothing at 1024 and wider; Forecast table scrolls inside its wrapper with vertical page scroll only; a third reason line extends the panel downward only
awaiting: user response

## Tests

### 1. WR-01 owner decision: a computer that suspends with the tab still visible
expected: A recorded choice next to the existing sleep decision: accept and document the visible-tab case in the README, or close it (treat every failed refresh as late, or treat a late 15 s tick as a wake signal)
result: pass
note: Owner accepted the case on 2026-11-28. Recorded in docs/ISO-9241-TRACEABILITY.md Residual risks and frontend/README.md.

### 2. WR-05: fix now or accept (applyPayload / showUnavailable have no per-card containment; fetchOnce cleanup runs after .catch)
expected: Either a small fix (set payload and baseline after the card loop with per-card try/catch; move the cleanup into .finally) or a recorded acceptance
result: pass
note: Owner chose fix. applyPayload and showUnavailable contain each card, payload and baseline are set after the loop from the cards that applied, and the fetchOnce failure handler cannot throw, so polling continues. ApplyRobustnessTests went RED first, then GREEN; full suite 423 OK.

### 3. Layout backstops E1, E6, E7 (UI-SPEC)
expected: Banner moves nothing at 1024 and wider; Forecast table scrolls inside its wrapper with vertical page scroll only; a third reason line extends the panel downward only
result: pass
note: Measured by LayoutBackstopTests (test_live_browser.py), now permanent. E1 at 1366 and 1024: card and banner-slot boxes identical before and after the database banner. E6 at 390x844: no sideways page scroll, wrapper overflow-x auto. E7: 1 vs 3 reasons, card x/y/width and label box unchanged, height grows. Screenshots in 01-UAT-screenshots/. Side note: at 390 the table caption is cut at the wrapper edge and needs a sideways scroll to read.

### 4. DATA-06 and DATA-07 code review (no cross-city combination, no rating arithmetic beyond whole percent and amps display)
expected: None found
result: pass
note: Read states.py, payload.py, formatting.py, homepage/views.py and live.js. Only rating arithmetic is whole_percent(rating, normal); forecast amps are formatted only; all other math is on seconds and minutes; the one cross-city access selects a single entry by key.

### 5. FOUNDATION-INTERFACE.md sufficiency for a dashboard-detail reader
expected: Nothing is missing
result: pass
note: First cold read (2026-11-28) raised 11 questions and 3 contradictions. The document was corrected from the code (worked view with both Loading and normal branches, single-flight waiter behaviour, age_text rule, data-api-url source, test ownership). A second cold read by a fresh agent wrote the view with zero guesses; its 6 remaining questions about testing and panel markup were then answered in the document too. One design limit is recorded rather than fixed: the script offers no hook for refreshing fields outside the panel.

## Summary

total: 5
passed: 5
issues: 0
pending: 0
skipped: 0
blocked: 0

## Gaps

- truth: "Someone from the dashboard-detail workstream can build one call against FOUNDATION-INTERFACE.md without asking questions"
  status: resolved
  reason: "Cold read 2026-11-28 by an agent given only the document: 11 questions, 3 contradictions. Resolved by the document fixes below; second cold read built the view with zero guesses."
  severity: major
  test: 5
  artifacts: [.planning/workstreams/software-dashboard/docs/FOUNDATION-INTERFACE.md]
  missing:
    - "Loading shell wiring (step 3 of Opting a page in): say that build_payload is always called and, for a Loading shell, its result is passed as unavailable_payload, not payload; generated_display and city come from it. Code: homepage/views.py _city_page. Questions 1-4."
    - "Show the _city_page worked example, or state URL, unknown-city and template conventions for a new app (questions 5, 6)."
    - "State whether build_payload, banner_for and build_unavailable_payload can raise (question 8)."
    - "State what a single-flight waiter gets for timed_out and its worst-case wait (question 7)."
    - "Resolve test ownership: Page-wide guards say a new page edits test_wording.py and test_no_cross_city.py, while Files dlrcore owns says detail does not edit dlrcore (question 9, contradiction 2)."
    - "Fix the age_text null rule versus data_unavailable for a row with no usable normal rating (contradiction 3)."
    - "Say where data-api-url comes from and whether page views use require_GET (questions 10, 11)."
