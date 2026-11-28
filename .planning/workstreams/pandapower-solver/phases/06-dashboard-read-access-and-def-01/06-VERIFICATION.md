---
phase: 06-dashboard-read-access-and-def-01
verified: 2026-11-28T23:59:00Z
status: passed
score: 5/5 must-haves verified
covered_files:
  - ".planning/workstreams/pandapower-solver/phases/06-dashboard-read-access-and-def-01/06-01-PLAN.md"
  - ".planning/workstreams/pandapower-solver/phases/06-dashboard-read-access-and-def-01/06-01-SUMMARY.md"
  - ".planning/workstreams/pandapower-solver/phases/06-dashboard-read-access-and-def-01/06-02-PLAN.md"
  - ".planning/workstreams/pandapower-solver/phases/06-dashboard-read-access-and-def-01/06-02-SUMMARY.md"
  - ".planning/workstreams/pandapower-solver/phases/06-dashboard-read-access-and-def-01/06-03-PLAN.md"
  - ".planning/workstreams/pandapower-solver/phases/06-dashboard-read-access-and-def-01/06-03-SUMMARY.md"
  - ".planning/workstreams/pandapower-solver/phases/06-dashboard-read-access-and-def-01/06-04-PLAN.md"
  - ".planning/workstreams/pandapower-solver/phases/06-dashboard-read-access-and-def-01/06-05-PLAN.md"
  - "backend/grid_study_contract.py"
  - "backend/tests/grid_study_def01_text_test.py"
  - "backend/tests/grid_study_per_solver_test.py"
  - "docs/data-science/decisions/grid_study_def01_replacement.md"
  - "supabase/migrations/20261126200000_latest_grid_study_per_solver.sql"
  - "supabase/ops/verify_exposure.sql"
  - "supabase/ops/verify_solver_tag.sql"
covered_digest: "v3:sha256:81150322bdc4431707604c741eea7178ded0b375829666f654d4bcb23fcc247e"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 6: Dashboard Read Access and DEF-01 Verification Report

**Phase Goal:** The dashboard's key can read the newest complete result for each city and solver through one read-only view and nothing else, and the dashboard requirements say the blockers are cleared.
**Verified:** 2026-11-28
**Status:** passed
**Re-verification:** No (initial verification)

## Goal Achievement

### Observable Truths (ROADMAP success criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | With the dashboard's key the view returns, per city and solver, the newest complete result: dispatched capacity, limiting factor, solver, study time, age, stale flag | VERIFIED | Migration `20261126200000_latest_grid_study_per_solver.sql`: `distinct on (r.solver)` over `psse_run` with outcome in (ok, fallback), joined to `psse_dispatched_capacity`; selects `dispatched_mva`, `dispatched_mw`, `limiting_factor`, `solver` (from `psse_run.solver`), `slot_time`, `study_finished_at`, `age_minutes`, `is_stale`. Local tests `test_db_tracer_anon_reads_one_row_per_city_per_solver`, `test_db_one_solver_gives_its_four_city_rows`, `test_db_a_newer_failed_run_of_a_solver_is_skipped`, `test_db_two_runs_of_one_solver_in_one_hour_the_later_finish_wins` pass. Live (recorded, owner-reported and publishable-key read): 8 rows, 4 `pandapower` and 4 `psse`. |
| 2 | A result older than the threshold shows the stale flag; a fresh one does not | VERIFIED | View: `is_stale = slot_time < now() - interval '90 minutes'`. Test asserts stale True and fresh False per solver (per-solver test lines ~309-313); `grid_study_expose_test.py::test_usable_pct_limiting_factor_age_and_stale` passes; `verify_exposure.sql` check `latest_grid_study_is_stale_matches_age_minutes`. Live: pandapower rows fresh (False), psse rows stale (True, job paused). |
| 3 | The view exposes no run ids, hashes, bus numbers or detail fields; a test compares the column list to a whitelist | VERIFIED | The select list has exactly the 20 approved columns, same names and order as `backend/grid_study_contract.py::COLUMNS`; `FORBIDDEN` lists run_id, case_id, hashes, ratings_used, error, details, critical_bus, job_version. Tests assert `tuple(row) == contract.COLUMNS` and no overlap with `FORBIDDEN` (anon and authenticated), plus `test_text_select_items_match_the_phase3_view_except_solver` and `test_db_the_replacement_keeps_columns_types_comments_and_privileges`. All pass. |
| 4 | With the same key, reading any of the four result tables is refused; the exposure checks are updated and pass | VERIFIED | Migration grants only on the view (`revoke all ... grant select ... to anon, authenticated`); no grant on any psse_ table. `test_db_public_roles_read_the_view_not_the_tables_with_both_solvers` expects `InsufficientPrivilege` for all four tables as anon and authenticated: passes. `verify_exposure.sql` has a `psse_readable` check over the four tables and the new check `latest_grid_study_has_each_solvers_newest_complete_run` (37 checks). Live (recorded): `verify_exposure.sql` 37 of 37 ok, `verify_solver_tag.sql` 6 of 6, `verify_psse_results.sql` 7 of 7; read of `psse_run` with the publishable key returned HTTP 401. |
| 5 | DEF-01 in the software-dashboard requirements says the blockers are cleared and names the view and its columns | VERIFIED | `git show 6993d7c` (Aaron Phan, 2026-11-28, ancestor of `origin/feature/dashboard`): `REQUIREMENTS.md` Deferred DEF-01 now reads "Blockers cleared on 2026-11-28", names `latest_grid_study`, the migration, one row per city per solver (filter on `solver`), all 20 columns in order, preliminary and 90 minute stale wording. `STATE.md` has the 2026-11-28 line and chapter 10 of `DASHBOARD-REQUIREMENTS.md` is updated. `grid_study_def01_text_test.py` passes with `DEF01_REQUIRE_BRANCH=1 DEF01_EXPECT=committed`. |

**Score:** 5/5 truths verified (0 present, behavior-unverified)

### Requirements Coverage

| Requirement | Description | Status | Evidence |
|-------------|-------------|--------|----------|
| VIEW-01 | Read-only per-city per-solver view: newest complete result, no run ids, hashes, bus numbers or detail fields | SATISFIED | Truths 1 to 3. Migration, contract whitelist, local DB tests, live row counts. |
| VIEW-02 | Dashboard key reads the view and nothing else of the four tables; exposure checks updated | SATISFIED | Truth 4. Local role tests, `verify_exposure.sql` (37 checks), live 37 of 37 and HTTP 401 on `psse_run`. |
| VIEW-03 | DEF-01 section updated: blockers cleared, view and columns named | SATISFIED | Truth 5. Commit 6993d7c on `origin/feature/dashboard`. |

No orphaned requirements: ROADMAP maps only VIEW-01 to VIEW-03 to Phase 6.

### Required Artifacts

| Artifact | Status | Details |
|----------|--------|---------|
| `supabase/migrations/20261126200000_latest_grid_study_per_solver.sql` | VERIFIED | Substantive, additive, `security_invoker = false`, revoke then grant, 20 columns, comments; applied live 2026-11-28 22:59:58 UTC. |
| `supabase/ops/verify_exposure.sql` | VERIFIED | 37 checks including the per-solver check; psse tables not readable by anon/authenticated. |
| `supabase/ops/verify_solver_tag.sql` | VERIFIED | 6 checks (old check 7 retired per D-05). |
| `backend/grid_study_contract.py` | VERIFIED | `COLUMNS` (20), `FORBIDDEN`, `STALE_AFTER_MINUTES = 90`, `SOLVERS`, `MAX_ROWS = 8`. |
| `backend/tests/grid_study_per_solver_test.py` and the updated Phase 3 tests | VERIFIED | Pass (below). |
| `docs/data-science/decisions/grid_study_def01_replacement.md` and the dashboard-branch edit | VERIFIED | Committed text matches the hand-over blocks. |
| `docs/integration/rest-api.md` | VERIFIED | Names the per-solver rows, says filter on `solver`, and the four tables are not readable with the key. |

### Behavioral Spot-Checks and Tests (run by the verifier, Git Bash, throwaway local Postgres 17)

| Set | Command (env as given) | Result | Status |
|-----|------------------------|--------|--------|
| `grid_study_per_solver_test.py`, `grid_study_def01_text_test.py` (`DEF01_REQUIRE_BRANCH=1 DEF01_EXPECT=committed`), `solver_tag_owner_check_test.py`, `grid_study_expose_test.py` | `pytest -q -p no:cacheprovider -rs` | 55 passed, 0 skipped | PASS |
| `psse_results_migration_test.py`, `expose_migration_test.py`, `day_ahead_expose_test.py` | same | 83 passed, 4 failed | PASS (the 4 failures are exactly the known Windows-only ones) |
| Applied migrations inert since phase start | `git diff --quiet bce1c3b -- <3 applied migrations>` | exit 0 | PASS |

The four failures are `test_psse_migration_is_unchanged_after_apply`, `test_phase6_migrations_are_unchanged_after_apply`, `test_expose_migration_is_unchanged_after_apply` (CRLF byte hashes) and `test_is_provisional_reads_the_real_labels` (matplotlib missing). Not defects; the inertness diff covers the same risk.

### Probe Execution

SKIPPED: the phase declares no `probe-*.sh` scripts.

### Anti-Patterns Found

No TBD, FIXME or XXX marker, stub or hollow data path was found in the migration, the ops SQL or the contract file. Not run: a full grep over every file, because the phase's changes are SQL and tests whose content was read.

### Notes (not blocking)

1. **Live evidence is recorded, not independently re-run.** The verifier was told not to call the live project, so the live results (apply time, 6/7/37 checks, 8 rows, HTTP 401) rest on `06-APPLY-RECORD.md`, attributed to the owner and to the Data Science side's publishable-key read. They are consistent with the migration text and with the local tests, which prove the same behavior on a throwaway database.
2. **Uncommitted working-tree changes** at verification time: `06-APPLY-RECORD.md` (owner live apply and hand-over sections), `backend/tests/grid_study_def01_text_test.py`, `docs/data-science/decisions/grid_study_def01_replacement.md` (status and date filled in), and `state.json`; plus untracked `milestone.lock`. The test and doc pass in this state. They need committing by the orchestrator, or the repository will not carry the apply record and the filled hand-over text.
3. **Bookkeeping left to the orchestrator:** REQUIREMENTS.md still shows VIEW-01 to VIEW-03 unticked and Pending; ROADMAP shows Phase 6 as 3/5 plans; plans 06-04 and 06-05 have no SUMMARY.md.
4. The four PSS/E rows are stale by design while the PSS/E job is paused. This is the documented 90 minute rule, not a defect.
5. `docs/data-science/decisions/dlr_live_runbook.md` line 673 still says `verify_exposure.sql` returns "29 rows, all ok" (live count is 37). Pre-existing documentation drift, outside the phase requirements; the apply record already flags it.
6. The owner did not report the CLI dry-run file list (apply was done in the SQL editor); the three read-back checks cover the result.

## Gaps Summary

No gaps. All five roadmap success criteria and VIEW-01 to VIEW-03 are met in code, tests, the recorded live evidence and the committed dashboard text. No human verification items remain.

---

_Verified: 2026-11-28_
_Verifier: Claude (gsd-verifier)_
