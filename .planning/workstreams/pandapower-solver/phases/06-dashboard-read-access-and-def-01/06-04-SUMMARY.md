---
phase: 06-dashboard-read-access-and-def-01
plan: 04
subsystem: database
tags: [owner-apply, per-solver-view, exposure-checks]
status: complete

provides:
  - "The owner's live apply of the per-solver view migration and its read-back, in 06-APPLY-RECORD.md"
affects: [06-05]
---

# 06-04 summary: the live apply

**Done 2026-11-28 (UTC).** Counts and words only.

- **Precondition held:** `05-SOAK-RECORD.md` read `Soak verdict: pass` before the owner was asked to apply.
- **Applied** by the owner at 22:59:58 UTC, in the SQL editor: `20261126200000_latest_grid_study_per_solver.sql`. The CLI dry-run file list was not reported.
- **Checks:** `verify_solver_tag.sql` 6 of 6, `verify_psse_results.sql` 7 of 7, `verify_exposure.sql` 37 of 37, all ok.
- **The view:** `pandapower` 4 rows and `psse` 4 rows.
- **With the dashboard's publishable key** (read on the Data Science side): the view returned 8 rows, 4 per solver (`pandapower` fresh, `psse` stale while that job is paused); a read of `psse_run` returned HTTP 401.
