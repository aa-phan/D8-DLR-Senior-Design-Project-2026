---
status: complete
phase: 01-detail-view-and-current-conditions
source: [01-VERIFICATION.md]
started: 2026-12-03T00:57:53Z
updated: 2026-12-03T04:16:51.489Z
---

## Current Test

[testing complete]

## Tests

### 1. Open /city/<slug>/ for a city whose rating_basis is very long (or inject one), set browser zoom to 200% at 1366 px wide.
expected: About this rating wraps inside the 640 px column; no horizontal scrollbar; text never truncated.
result: pass

### 2. At 390x844, open Technical details on a populated city.
expected: Label and value stack; the page scrolls vertically only.
result: pass

### 3. Against the live read-only key, open one city's overview card and its detail page side by side.
expected: Same state, headline and freshness; drivers, forecast, rating_basis and the 19 fields match the city_rating newest row.
result: skipped
reason: "User has no access to view the Supabase database, so the live city_rating comparison cannot be made."

### 4. Install Playwright Chromium and run python manage.py test citydetail.tests.test_detail_browser.
expected: 20 tests pass (they skip here without Chromium).
result: pass

## Summary

total: 4
passed: 3
issues: 0
pending: 0
skipped: 1
blocked: 0

## Gaps
