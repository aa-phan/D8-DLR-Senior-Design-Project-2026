---
phase: 05-hourly-workflow-dry-run-and-live-soak
verified: 2026-11-28T23:45:00Z
status: passed
score: 5/5 must-haves verified
covered_files:
  - ".github/workflows/pandapower_hourly.yml"
  - ".planning/workstreams/pandapower-solver/phases/05-hourly-workflow-dry-run-and-live-soak/05-01-PLAN.md"
  - ".planning/workstreams/pandapower-solver/phases/05-hourly-workflow-dry-run-and-live-soak/05-01-SUMMARY.md"
  - ".planning/workstreams/pandapower-solver/phases/05-hourly-workflow-dry-run-and-live-soak/05-02-PLAN.md"
  - ".planning/workstreams/pandapower-solver/phases/05-hourly-workflow-dry-run-and-live-soak/05-02-SUMMARY.md"
  - ".planning/workstreams/pandapower-solver/phases/05-hourly-workflow-dry-run-and-live-soak/05-03-PLAN.md"
  - ".planning/workstreams/pandapower-solver/phases/05-hourly-workflow-dry-run-and-live-soak/05-03-SUMMARY.md"
  - ".planning/workstreams/pandapower-solver/phases/05-hourly-workflow-dry-run-and-live-soak/05-04-PLAN.md"
  - ".planning/workstreams/pandapower-solver/phases/05-hourly-workflow-dry-run-and-live-soak/05-04-SUMMARY.md"
  - ".planning/workstreams/pandapower-solver/phases/05-hourly-workflow-dry-run-and-live-soak/05-05-PLAN.md"
  - ".planning/workstreams/pandapower-solver/phases/05-hourly-workflow-dry-run-and-live-soak/05-05-SUMMARY.md"
  - ".planning/workstreams/pandapower-solver/phases/05-hourly-workflow-dry-run-and-live-soak/05-06-PLAN.md"
  - ".planning/workstreams/pandapower-solver/phases/05-hourly-workflow-dry-run-and-live-soak/05-06-SUMMARY.md"
  - ".planning/workstreams/pandapower-solver/phases/05-hourly-workflow-dry-run-and-live-soak/05-07-PLAN.md"
  - ".planning/workstreams/pandapower-solver/phases/05-hourly-workflow-dry-run-and-live-soak/05-08-PLAN.md"
  - "backend/pandapower_hourly.py"
  - "backend/pandapower_job/hourly.py"
  - "backend/pandapower_job/soak.py"
  - "docs/data-science/decisions/pandapower_hourly_runbook.md"
  - "docs/data-science/decisions/pandapower_live_write_decision.md"
covered_digest: "v3:sha256:7b9995a219514935830d466e161e57124d212636f99e30acbfe695ab1cfa20ab"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 5: Hourly Workflow, Dry Run and Live Soak Verification Report

**Phase Goal:** The pandapower job runs every hour in GitHub Actions with no laptop involved, first as a dry run that writes nothing, then, once the gate has passed, writing live results for 24 consecutive hours without anything private reaching the public log.
**Verified:** 2026-11-28T23:45:00Z
**Status:** passed
**Re-verification:** No, initial verification

## Goal Achievement

### Observable Truths (ROADMAP success criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Workflow poked by cron-job.org runs hourly at :20 UTC, main only, own concurrency group, timeout under one hour; a branch dispatch does not execute | VERIFIED | `.github/workflows/pandapower_hourly.yml`: `on: workflow_dispatch` only (no scheduler), `concurrency.group: pandapower-hourly` with `cancel-in-progress: false`, job `if: github.ref == 'refs/heads/main'`, `timeout-minutes: 30`. `gh run list` (read-only) shows 50 runs: 49 `success` on `main`, 1 `skipped` on `feature/pandapower-solver` (the branch dispatch, not executed). From 2026-11-27 01:20 UTC to 2026-11-28 23:20 UTC every run starts at :20:06 to :20:08, one per hour, no gap. Workflow text test passes (11 tests). |
| 2 | Writer connection, ratings read settings and private mapping come from GitHub secrets; mapping only in the runner temp folder; leak check over a captured public log finds nothing | VERIFIED | Workflow passes the secrets through `env:` of one step; `hourly.materialize` decodes the four base64 secrets only into `tempfile.mkdtemp(dir=RUNNER_TEMP)`, removed in `finally`, plus a last `rm -rf` step. All output goes through `_Printer.say`, which raises on any line outside `HOURLY_LINE_PATTERNS` (counts and fixed words only); `OutputSink` sends fds 1 and 2, `sys.stdout/stderr`, logging and warnings to the null device. Leak and owner tests (planted identifiers over every output) pass. Real-log evidence: `scan-log` over a real downloaded dry-run log (306 lines) and over the first live log (309 lines), both `findings=0` (decision record "Dry-run evidence", soak record). I read the latest run's log for the lines it prints (`mode`, `inputs`, `ratings`, `study`, `outcome`, `rows`, `run status`, `gap check`, `soak`): only counts and fixed words. |
| 3 | First runs as a dry run that writes nothing (four tables unchanged), live switched on only after NET-03 and AGR-02 passed, as a recorded owner decision | VERIFIED | Dry by default: `decide_mode` is live only for the exact text `true`; the dry path has no connect parameter and imports the writer side only inside `live_run`; the writer value reaches the study step only when `vars.PANDAPOWER_LIVE == 'true'`. Run history: dry runs 2026-11-27 00:51 to 08:20 UTC (`mode: dry` recorded for the scheduled ones), live from 09:20. Independent evidence that dry runs wrote nothing: the owner's count of `psse_run` by solver at 22:55 UTC on 11-28 is pandapower 38 and psse 19, and 38 equals the number of live runs from 09:20 on 11-27 to 22:20 on 11-28 (dry runs added none; the psse count stayed at the 19 read before). Gate: NET-03 (`01-VERIFICATION.md` status passed) and AGR-02 (`04-VERIFICATION.md` status passed, 19 of 19) are cited in `pandapower_live_write_decision.md`, which reads `Accepted` and `Decided: go live, by Tejaswini Kalikiri, on 2026-11-27 (UTC)`. Variable set 08:25 UTC, after the decision; first live slot 09:20. Placeholder backend refused in live mode before any read or connection (`hourly.py` lines 936-938). Tests: 131 passed, 6 skipped here (see Behavioral Spot-Checks). |
| 4 | Written retention decision for the permanent result rows exists before the first live write | VERIFIED | `05-RETENTION-DECISION.md`, Status Accepted: keep every row, about 5,100 rows a day, review limit 250 MB named by the owner, size read before the first live write (4,066 rows, 1,744 kB). Git: the decision was first committed 2026-11-26 00:30 CST (commit 062b409) and the owner's limit and size were committed 2026-11-27 02:21 CST (commit 57cebc8, about 08:21 UTC), before `PANDAPOWER_LIVE` was set (08:25 UTC) and before the first live run (09:20 UTC). |
| 5 | Per-solver gap check shows a pandapower result for 24 consecutive hourly slots | VERIFIED | Independent read of the latest hourly run's Actions log (read-only `gh run view --log`, 23:20 UTC run): `mode: live`, `outcome: ok`, `rows: run=1 dispatch=4 margin=4 contingency=205`, `run status: written`, `gap check: solver pandapower runs=39 gaps=0`, `soak: consecutive_slots=38 of 24 fallback_slots=0`, `soak: pass`. Run history shows 38 contiguous green live slots from 11-27 09:20 to 11-28 22:20 plus the 23:20 run. Soak record: owner's `soak --since 2026-11-27T09:00:00Z` exited 0 with pandapower runs=38 gaps=0, consecutive_slots=37, fallback_slots=0. No manual dispatch inside the window (all runs start at :20), so no hour was back-filled. The count code (`soak.trailing_slots`, per-solver, starts at the hour before the current one, any missed or all-failed hour ends the walk) matches the runbook. |

**Score:** 5/5 truths verified (0 present, behavior-unverified)

Prohibition from plan 05-08 (OPS-05: must not report the soak passed on anything but 24 consecutive slots, no back-fill, re-run or relabel): not violated. The record's verdict rests on 37 and 38 consecutive slots from the per-solver check, there are no extra or manual runs in the window, and the record states the PSS/E gaps separately.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `.github/workflows/pandapower_hourly.yml` | dispatch-only, main-only, own group, 30 min | VERIFIED | Read in full; wired to `backend/pandapower_hourly.py run` and `soak`; live in GitHub (50 runs). |
| `backend/pandapower_hourly.py`, `backend/pandapower_job/hourly.py` (1020 lines) | `run`, `soak`, `bundle`, `scan-log`, closed output vocabulary | VERIFIED | Substantive; `live_run` calls `job.run_once(..., solver=engine.SOLVER)` (the `solver` parameter exists in `psse_job/job.py` line 78); `run_soak` calls `gaps.run_by_solver(expected=(engine.SOLVER,))`. |
| `backend/pandapower_job/soak.py` | 24-slot count | VERIFIED | Stdlib only; used by `hourly.run_soak`. |
| `docs/data-science/decisions/pandapower_hourly_runbook.md` | owner runbook | VERIFIED | Sections for secrets, cron (:20), dry-run observation, go-live, soak, pause, rotation, retention; runbook test passes. |
| `docs/data-science/decisions/pandapower_live_write_decision.md` | recorded OPS-03 decision | VERIFIED | Status Accepted, `Decided:` line present. |
| `05-RETENTION-DECISION.md` | OPS-04 decision | VERIFIED | See truth 4. |
| `05-SOAK-RECORD.md` | counts-only OPS-05 record | VERIFIED | `Soak verdict: pass`, counts and words only. |

### Key Link Verification

| From | To | Via | Status |
|------|----|-----|--------|
| workflow Run study step | `hourly.main` | `python -I -B backend/pandapower_hourly.py run` | WIRED |
| `hourly.live_run` | `psse_job.job.run_once` | `solver=engine.SOLVER` | WIRED |
| `hourly.run_soak` | `gaps.run_by_solver`, `soak.trailing_slots` | per-solver expected pandapower | WIRED |
| workflow Gap and soak step | `hourly.main soak` | read-only session with the writer URL | WIRED (confirmed by the soak lines in the live log) |
| soak record | `hourly.run_soak` printed lines | copied lines | WIRED (matches the latest log's format) |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Phase 5 test files | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` on the workflow, soak, hourly, leak, owner, runbook, pg and rehearsal files | 131 passed, 6 skipped in 385 s | PASS |
| Live run history | `gh run list --workflow pandapower_hourly.yml` (read-only) | 49 success on main, 1 skipped on the feature branch | PASS |
| Live DB soak count | `gh run view --log` of the latest run, grep of the vocabulary lines | `soak: consecutive_slots=38 of 24 ... soak: pass`, pandapower gaps=0 | PASS |

The 6 skips are in the database-tier file (`pandapower_hourly_pg_test.py`), which needs a local Postgres and flags that are not set on this machine. The decision record records the same file passing (9 passed with the database flags, 2026-11-26, commit 36df6bf), and the live tables themselves give the dry-run-writes-nothing evidence in truth 3. The six known Windows-only failures were not hit by this selection.

### Probe Execution

Step 7c: no `probe-*.sh` declared or present for this phase. SKIPPED.

### Requirements Coverage

| Requirement | Description | Status | Evidence |
|-------------|-------------|--------|----------|
| OPS-01 | Hourly workflow at :20 UTC via cron-job.org, main only, own group, timeout under one hour | SATISFIED | Truth 1. |
| OPS-02 | Secrets from GitHub, mapping only in the runner temp folder, nothing private in the public log | SATISFIED | Truth 2; two real logs scanned with 0 findings; closed printer vocabulary. |
| OPS-03 | Dry run first (no writes); live only after NET-03 and AGR-02 pass | SATISFIED | Truth 3. |
| OPS-04 | Written retention decision before live writes begin | SATISFIED | Truth 4. |
| OPS-05 | 24 consecutive hourly slots in Supabase, shown by the per-solver gap check | SATISFIED | Truth 5. |

No orphaned requirements: REQUIREMENTS.md maps exactly OPS-01 to OPS-05 to Phase 5, and plans 05-01 to 05-08 claim them.

### Anti-Patterns Found

None. No TODO, FIXME, TBD, XXX or HACK marker in `hourly.py`, `soak.py`, the workflow, the runbook, the decision records or the soak record. No stub or hollow data path found in the files read.

### Human Verification Required

None. The owner steps (merge, secrets, cron job, flip, soak, scans) are all recorded with evidence, and the latest live Actions log independently confirms the soak state from the database.

### Findings that do not change the status (bookkeeping, for the orchestrator)

1. Plans 05-07 and 05-08 have no `SUMMARY.md`, and ROADMAP.md still shows them unchecked ("6/8 plans executed"). REQUIREMENTS.md still marks OPS-01 to OPS-05 `[ ]` and "Pending" in the traceability table. These are planning records, not goal gaps; they need updating to match the evidence above.
2. The soak record's plan (05-08 must-have 5) asks for "the size after it". The record states that no end-of-soak size reading was taken. Not a goal failure (the retention decision's review trigger still applies), but the owner can run `supabase/ops/psse_result_size.sql` and append the counts when convenient.
3. `pandapower_live_write_decision.md` still says "state not recorded yet" for the `DLR-PSSE-Hourly` laptop task, and its header still says the deciding person and date "are recorded below when decided". Cosmetic; the decision itself is recorded.
4. The soak record reads "38 runs, 38 green" at 22:54 UTC; the run list now holds 39 green live runs (23:20 UTC run). No contradiction, only a later reading.
5. The job is still live and adds about 5,100 rows a day against the 250 MB review limit (about 3.5 months); the owner decides when to read the size again.

### Gaps Summary

No gaps. Every ROADMAP success criterion is backed by code, tests and recorded or independently re-read live evidence.

---

_Verified: 2026-11-28T23:45:00Z_
_Verifier: Claude (gsd-verifier)_
