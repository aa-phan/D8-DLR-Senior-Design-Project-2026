---
phase: 05-hourly-workflow-dry-run-and-live-soak
plan: 07
subsystem: ops
tags: [owner-hand-off, dry-run, scan-log, count-comparison, go-live-gate]
status: complete

provides:
  - "The hand-off check at the commit the owner pulled (recorded in the decision record, Local evidence)"
  - "The owner's merge, seven secrets, first dispatches and cron job, all confirmed from GitHub"
  - "Dry-run evidence: 3 consecutive green scheduled runs, one scanned real log, an identical local count comparison"
affects: [05-08]
---

# 05-07 summary: hand-off, owner steps and the dry-run observation

**Done 2026-11-26 to 2026-11-27 (UTC).** Counts and words only.

- **Hand-off check:** the Phase 5 test sets passed at the commit the owner pulled (103, 25, 9 and 53 tests, none skipped) and the tree leak scan found nothing.
- **Owner steps:** Aaron merged the branch into `main` (merge commit `a02332e`), created the seven secrets in the `production` environment and deleted his copies of the four bundle files. The cron-job.org job (`20 * * * *` UTC) was created after the first manual dispatch was green, and its own test dispatch returned 204.
- **First dispatches:** a dispatch from `main` was green in 57 seconds as a dry run; a dispatch from the feature branch was skipped by the main-only `if`.
- **Three green scheduled dry runs:** 01:20, 02:20 and 03:20 UTC on 2026-11-27, consecutive.
- **Real-log scan:** `scan-log: lines=306 findings=0`, exit 0; the downloaded copy was deleted.
- **Local count comparison:** identical to the runner's lines (`ratings: city_rating=4 static=0`, `rows: run=1 dispatch=4 margin=4 contingency=205`). The 33,588 character network secret is above Windows' limit of about 32,700 characters for one environment variable, so the local run held the four values in memory through a small launcher outside the repository; the job's code was unchanged.
- **Not recorded:** the state of the `DLR-PSSE-Hourly` laptop task. It does not block anything (minute 15 against minute 20; its rows never count toward the pandapower soak).

Recorded in `pandapower_live_write_decision.md` ("Dry-run evidence"), commit `a8cb6ab`.
