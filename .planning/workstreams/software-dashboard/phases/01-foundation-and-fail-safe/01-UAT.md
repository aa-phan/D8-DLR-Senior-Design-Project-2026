---
status: testing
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
result: [pending]

### 4. DATA-06 and DATA-07 code review (no cross-city combination, no rating arithmetic beyond whole percent and amps display)
expected: None found
result: [pending]

### 5. FOUNDATION-INTERFACE.md sufficiency for a dashboard-detail reader
expected: Nothing is missing
result: [pending]

## Summary

total: 5
passed: 2
issues: 0
pending: 3
skipped: 0
blocked: 0

## Gaps
