---
phase: 01
review: 01-REVIEW.md
titles: json
findings:
  - id: WR-01
    severity: warning
    disposition: open
    title: "Unparseable `valid_time` raises AttributeError and 500s the page and the endpoint"
  - id: WR-02
    severity: warning
    disposition: open
    title: "An empty \"Raw alerts\" list is shown as \"No data\""
  - id: WR-03
    severity: warning
    disposition: open
    title: "Technical-details numeric helpers lack the magnitude and finite guard and can raise"
  - id: WR-04
    severity: warning
    disposition: open
    title: "The \"detail reader not shipped\" guard is dead code (necessity: phantom requirement)"
  - id: IN-01
    severity: info
    disposition: open
    title: "Comments and docstring misstate the unavailable-card behaviour"
  - id: IN-02
    severity: info
    disposition: open
    title: "Page view and endpoint are inconsistent on method and refresh interval"
  - id: IN-03
    severity: info
    disposition: open
    title: "`.details-time` \"always takes its height\" claim does not hold when hidden"
open: 7
total: 7
recorded: 2026-12-03T00:54:14.974418Z
---

# Phase 01: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| WR-01 | warning | open | - |
| WR-02 | warning | open | - |
| WR-03 | warning | open | - |
| WR-04 | warning | open | - |
| IN-01 | info | open | - |
| IN-02 | info | open | - |
| IN-03 | info | open | - |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved.
