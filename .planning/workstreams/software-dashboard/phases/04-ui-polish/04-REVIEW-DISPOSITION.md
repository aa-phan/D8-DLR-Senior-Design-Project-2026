---
phase: 04-ui-polish
source: 04-REVIEW.md
updated: 2026-11-30
open: 7
total: 7
---

# Phase 4: Review Disposition

One row per finding in 04-REVIEW.md. Every finding starts `open`; none was fixed in this run (review is advisory and no `--fix` pass ran). None is critical. Fix path: `/gsd-code-review 04 --fix --ws software-dashboard`.

| ID | Title | Decision | Note |
|----|-------|----------|------|
| WR-01 | Forecast table container clips instead of scrolling from 768 px up | open | Latent: not reproducible even with WCAG 1.4.12 spacing and widest content; `ForecastNoClipTests` measured no clip at 768-1920. Candidate fix: `overflow-x: auto` |
| WR-02 | Browser tests skip silently, and nothing in the repo runs them | open | Pre-existing harness behaviour (`PlaywrightTestCase` SkipTest); all phase 4 runs here had Chromium and 0 skips |
| WR-03 | The History panel band is claimed to follow live state changes, but no test changes state live | open | Docstring overclaims; static role pages are tested |
| WR-04 | The "no shadow, no sticky" guards are easy to bypass | open | Add `filter`/`drop-shadow` and whitespace-tolerant sticky checks |
| IN-01 | No-op declaration left in the nav rule | open | |
| IN-02 | Coverage gaps around widths the spec names | open | Header height below 768, 320 px wrap, 1600x900 fit |
| IN-03 | Stale docstring and duplicated helpers | open | |
