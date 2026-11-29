---
status: testing
phase: 02-overview-page
source: [02-VERIFICATION.md]
started: 2026-11-29T23:20:00Z
updated: 2026-11-29T23:20:00Z
---

## Current Test

number: 1
name: Greyscale read (success criterion 3, STA-01)
expected: |
  On overview-greyscale-1366.png each card's state can be named from its words and icon alone:
  Austin Weather-based rating, Corpus Christi Below normal, Midland Normal rating in use, El Paso Data late.
awaiting: user response

## Tests

### 1. Greyscale read (success criterion 3, STA-01)
expected: Each of the four states is identifiable on the greyscale screenshot from words and icon; the top bands all look the same grey, so they carry nothing. Screenshot: /private/tmp/claude-501/-Users-aphan-Senior-Design--claude-worktrees-dashboard-dev/8a63a1f0-d936-4390-b6c3-0452bd1be898/scratchpad/shots/overview-greyscale-1366.png (regenerate with `DLR_SCREENSHOT_DIR=<dir> .venv/bin/python manage.py test homepage.test_overview_browser --tag browser`)
result: [pending]

### 2. Layout shift on a state change (code review WR-01, WR-02)
expected: Owner decides to fix or accept. Card tops never move, but card heights grow when a city's state changes: at 1366 px a fallback reason grows every card from 441 to 465 or 489 px; at 1100 to 1280 px a late flip or the amps line wraps. The stability test cannot detect this. Suggested fix: reserve the reason block at 72 px and the amps line at two lines, move the four-column breakpoint to about 1340 px, add a test across 1100, 1200, 1280 and 1366 px with a one-city change.
result: [pending]

### 3. Name Data unavailable cities in the summary (code review WR-03)
expected: Owner decides: name them in the summary's second line (one edit to SUMMARY["named"] plus a vector), or record in D-17 that they stay unnamed. Today one such city reads "3 weather-based · 1 data unavailable" with an empty named line.
result: [pending]

### 4. Summary wraps below 768 px (UI-SPEC E10)
expected: Owner accepts or rejects that at 390 px the two summary lines wrap to four and push the cards down when the wording changes. Screenshot: /private/tmp/claude-501/-Users-aphan-Senior-Design--claude-worktrees-dashboard-dev/8a63a1f0-d936-4390-b6c3-0452bd1be898/scratchpad/shots/overview-390x844.png
result: [pending]

### 5. Keyboard-only walk
expected: With only the keyboard, Tab reaches the nav and all four cards in order with a visible focus ring, Enter on a card opens /city/<slug>/ (currently redirected to History per D-01), and the "Overview" nav link returns to /.
result: [pending]

## Summary

total: 5
passed: 0
issues: 0
pending: 5
skipped: 0
blocked: 0

## Gaps
