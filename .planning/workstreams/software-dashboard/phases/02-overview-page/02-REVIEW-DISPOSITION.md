---
phase: 02
review: 02-REVIEW.md
titles: json
findings:
  - id: WR-01
    severity: warning
    disposition: open
    title: "Card height reservations fail at four-column widths below about 1300 px, so a state change resizes the cards (UI-04)"
  - id: WR-02
    severity: warning
    disposition: open
    title: "The stability and overflow tests cannot see WR-01"
  - id: WR-03
    severity: warning
    disposition: open
    title: "A single \"Data unavailable\" city is counted but never named in the summary"
  - id: WR-04
    severity: warning
    disposition: open
    title: "The \"no time left means late\" guard in `applyEntry` is untested"
  - id: IN-01
    severity: info
    disposition: open
    title: "`summary_lines` can raise or print \"None\", unlike the script and its documented contract"
  - id: IN-02
    severity: info
    disposition: open
    title: "The Loading guard in `renderSummary` is untested"
  - id: IN-03
    severity: info
    disposition: open
    title: "`/city/` without a slug is a 404"
  - id: IN-04
    severity: info
    disposition: open
    title: "The contrast test checks hand-listed token pairs, not the pairs the stylesheet uses"
  - id: IN-05
    severity: info
    disposition: open
    title: "`test_incomplete_rules_are_reported` reports nothing and duplicates six scans"
  - id: IN-06
    severity: info
    disposition: open
    title: "`page_title` is passed to templates that never read it"
  - id: IN-07
    severity: info
    disposition: fixed
    title: "The vendored axe-core came from the npm registry, not the GitHub release D-19 names"
---

# Phase 2 - Code review dispositions

IN-07 is fixed by recording the owner's checkpoint approval of the source change on D-19 in 02-CONTEXT.md. Every other finding is open.
