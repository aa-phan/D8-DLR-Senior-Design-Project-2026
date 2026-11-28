---
phase: 01
review: 01-REVIEW.md
titles: json
findings:
  - id: WR-01
    severity: warning
    disposition: skipped
    title: "A failed refresh after sleep is only treated as late when `visibilitychange` or `pageshow` fires"
  - id: WR-02
    severity: warning
    disposition: fixed
    title: "One exception in `tick()` kills the ticker, and the initial and refreshed payloads are not fully validated"
  - id: WR-03
    severity: warning
    disposition: fixed
    title: "\"Never raises\" is false: absurd numbers or timestamps in one row give a 500 for the page, the JSON endpoint and the forecast"
  - id: WR-04
    severity: warning
    disposition: fixed
    title: "A Loading card whose first browser refresh fails stays \"Loading\" indefinitely, under a banner that talks about \"ratings below\""
  - id: WR-05
    severity: warning
    disposition: fixed
    title: "One exception inside `applyPayload` or `showUnavailable` leaves a mixed screen, and an exception in the `.catch` handler of `fetchOnce` ends refreshing for good"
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
    disposition: fixed
    title: "A fallback row with no normal rating flips to \"Data late\", not the \"Data unavailable\" the contract describes"
  - id: IN-05
    severity: info
    disposition: open
    title: "`TESTING = \"test\" in sys.argv` is a fragile guard for \"tests never see a real key\""
  - id: IN-06
    severity: info
    disposition: open
    title: "README says an abandoned database worker \"ends ... when its own wait runs out\"; a trickling server never makes that true"
  - id: IN-07
    severity: info
    disposition: open
    title: "A rating at or below zero, or one that rounds to 0 A, is shown as a normal weather-based number"
  - id: IN-08
    severity: info
    disposition: open
    title: "`validPayload` checks structure but not the fields that carry the wording"
  - id: WR-06
    severity: warning
    disposition: fixed
    title: "A card that fails both the normal write and the late fallback is dropped from `payload.cities`, so it is never aged and never turned late"
  - id: IN-09
    severity: info
    disposition: fixed
    title: "`panel` is function-scoped in `applyPayload`, so the fallback can write one card's late text into the previous card's panel"
  - id: IN-10
    severity: info
    disposition: open
    title: "`bannerForPayload` and the `lastGenerated` update run outside the per-card containment, so a banner failure reports a successful apply as a failed refresh"
open: 8
total: 16
recorded: 2026-11-28T07:02:00Z
---

# Phase 01: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| WR-01 | warning | skipped | accepted by owner 2026-11-28; recorded in ISO-9241-TRACEABILITY.md Residual risks and README |
| WR-02 | warning | fixed | plan 01-12 (22ec98a, 40e5080); re-review 2026-11-28 confirms resolved |
| WR-03 | warning | fixed | plan 01-10 (eae2f59, 7c50c0f, 0bfb034); re-review 2026-11-28 confirms resolved |
| WR-04 | warning | fixed | plan 01-12 (177566f); re-review 2026-11-28 confirms resolved |
| WR-05 | warning | fixed | 2f1d77e (RED), 1488481 and the showUnavailable containment commit; ApplyRobustnessTests |
| IN-01 | info | open | - |
| IN-02 | info | open | - |
| IN-03 | info | open | - |
| IN-04 | info | fixed | plan 01-12 (76c5030); no longer reported by the re-review |
| IN-05 | info | open | - |
| IN-06 | info | open | new in re-review 2026-11-28 |
| IN-07 | info | open | new in re-review 2026-11-28 |
| IN-08 | info | open | new in re-review 2026-11-28 |
| WR-06 | warning | fixed | introduced by the WR-05 fix; 698aede (RED), 2135e21; ApplyRobustnessTests |
| IN-09 | info | fixed | 2135e21 (panel reset per iteration) |
| IN-10 | info | open | new in incremental re-review 2026-11-28; fails in the safe direction |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
