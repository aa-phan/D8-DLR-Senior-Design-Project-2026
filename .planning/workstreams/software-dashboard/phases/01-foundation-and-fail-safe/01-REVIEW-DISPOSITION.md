---
phase: 01
review: 01-REVIEW.md
titles: json
findings:
  - id: WR-01
    severity: warning
    disposition: open
    title: "A failed refresh after sleep is only treated as late when `visibilitychange` or `pageshow` fires"
  - id: WR-02
    severity: warning
    disposition: open
    title: "One exception in `tick()` kills the ticker, and the initial and refreshed payloads are not fully validated"
  - id: WR-03
    severity: warning
    disposition: open
    title: "\"Never raises\" is false: absurd numbers or timestamps in one row give a 500 for the page, the JSON endpoint and the forecast"
  - id: WR-04
    severity: warning
    disposition: open
    title: "A Loading card whose first browser refresh fails stays \"Loading\" indefinitely, under a banner that talks about \"ratings below\""
  - id: IN-01
    severity: info
    disposition: open
    title: "Late detection is up to about 25 s optimistic at the 90-minute boundary"
  - id: IN-02
    severity: info
    disposition: open
    title: "Supabase client hardening gaps (redirects, proxy and CA environment, URL shape)"
  - id: IN-03
    severity: info
    disposition: open
    title: "`current_until_display` and `late_in_s` use different clocks"
  - id: IN-04
    severity: info
    disposition: open
    title: "A fallback row with no normal rating flips to \"Data late\", not the \"Data unavailable\" the contract describes"
  - id: IN-05
    severity: info
    disposition: open
    title: "`TESTING = \"test\" in sys.argv` is a fragile guard for \"tests never see a real key\""
open: 9
total: 9
recorded: 2026-11-27T06:05:39.954Z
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
| IN-04 | info | open | - |
| IN-05 | info | open | - |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
