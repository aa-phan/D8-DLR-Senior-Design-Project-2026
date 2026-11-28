---
phase: 05-hourly-workflow-dry-run-and-live-soak
plan: 08
subsystem: ops
tags: [go-live, retention, soak, owner-flip]
status: complete

provides:
  - "The retention decision with the owner's limit and the size before the first live write"
  - "The go-live decision, Status Accepted"
  - "05-SOAK-RECORD.md, Soak verdict: pass"
affects: [06-04]
---

# 05-08 summary: go-live and the 24-hour soak

**Done 2026-11-27 to 2026-11-28 (UTC).** Counts and words only.

- **Retention:** the owner (Aaron) read the sizes on 2026-11-27 at 05:17 UTC (all four result tables 4,066 rows, 1,744 kB; whole database 22 MB) and named a review limit of 250 MB, about 3.5 months at about 5,100 rows a day. Recorded in `05-RETENTION-DECISION.md`.
- **Go-live decision:** "Decided: go live, by Tejaswini Kalikiri, on 2026-11-27 (UTC)"; Status changed to Accepted (commit `57cebc8`).
- **The flip:** Aaron set `PANDAPOWER_LIVE` to `true` at repository level at 08:25:20 UTC; read back from GitHub (the production environment holds no variables).
- **First live run:** 09:20 UTC, `mode: live`, `outcome: ok`, rows run=1 dispatch=4 margin=4 contingency=205, `scan-log` 0 findings on its log.
- **Soak:** 38 consecutive green live runs by the closing check, no restart, no fallback slot. The owner's `soak --since 2026-11-27T09:00:00Z` exited 0 with `consecutive_slots=37 of 24 fallback_slots=0`, `soak: pass`. The owner's count by solver: `pandapower` 38, `psse` 19.
- **Not taken:** an end-of-soak size reading. The job is still live and keeps adding rows.

Recorded in `05-SOAK-RECORD.md` (`Soak verdict: pass`), commit `cca83da`.
