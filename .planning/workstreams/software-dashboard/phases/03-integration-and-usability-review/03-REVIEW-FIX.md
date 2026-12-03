---
phase: 03-integration-and-usability-review
fixed_at: 2026-11-30T00:00:00Z
review_path: .planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-REVIEW.md
iteration: 1
findings_in_scope: 7
fixed: 7
skipped: 0
status: all_fixed
---

# Phase 3: Code Review Fix Report

**Fixed at:** 2026-11-30
**Source review:** .planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 7 (CR-01, CR-02, WR-01 to WR-05; Info findings out of scope)
- Fixed: 7
- Skipped: 0

**Verification ran in:** the existing `dashboard-dev` git worktree (no second worktree was created). Offline `check_results` from `frontend/` exits 4 on the real documents. The full suite (`cd frontend && .venv/bin/python manage.py test`) ran 891 tests, all green, after the last fix commit.

No `BAR-` line in `TEST-RESULTS.md` was changed (the diff of `.planning` and `.impeccable` against the start of the run is empty). `.impeccable/`, the workstream `config.json` and `milestone.lock` are untouched.

## Fixed Issues

### CR-01: The pre-registration check ignores uncommitted bar edits, so a loosened bar can yield exit 0

**Files modified:** `frontend/dlrcore/tests/usability_results.py`, `frontend/dlrcore/tests/test_usability_results.py`
**Commit:** 94dba3f
**Status:** fixed: requires human verification (date and state logic)
**Applied fix:** `bars_uncommitted(path)` runs `git diff --quiet HEAD -G BAR-` (after checking there is a repository with a HEAD, because outside a repository `git diff` falls back to comparing plain files and answers "differs"). A bar line that differs from HEAD, staged or not, sets `Evaluation.bars_dirty`, and `_check_dates` then reports an `[invalid]` UI-17 item and marks the three usability verdicts invalid whatever the times are. `bars_commit_time` returns the current time for a dirty bar. A flag was needed on top of the "changed now" timestamp because a first session dated in the future would otherwise still sit after "now". Git being unavailable or unable to answer reads as unknown, never clean. New `UncommittedBarTests` build a scratch git repo: a slow-task sheet fails the committed 10 s bar (exit 3), the bar is loosened to 30 without committing (the old code gave exit 0 there, and the test also asserts the old `git log` date is still pre-session), and the new code gives exit 1. Further tests cover a staged edit, committing the edit, a prose-only edit (not a bar change), and not-a-repository. The forgeable committer date is noted in the `bars_commit_time` docstring.

### CR-02: The live and observation evidence parsers accept missing or non-numeric integrity lines as "clean"

**Files modified:** `frontend/dlrcore/tests/usability_results.py`, `frontend/dlrcore/tests/test_usability_results.py`
**Commit:** 6da5853
**Status:** fixed: requires human verification (evidence-parsing logic)
**Applied fix:** `_read_live` requires numeric `Mismatches`, `Unclaimed`, `Indeterminate` and `Fields checked` lines (ASCII digits only) and `Fields checked` above zero. A missing or non-numeric line is an `[invalid]` item with verdict `invalid`, never 0. The only exception is a report that says `Result: no observation`, which stays a human item with `not run`, as before. `_read_observation` now needs `Observed N of M` with M equal to the four cities and N equal to M for a pass, and the table must list each of the four cities exactly once, all `within bar`, as many as N. An `over bar` result needs `Observed 4 of 4`. Tests cover each missing line, `Unclaimed: none`, non-numeric and negative values, `Fields checked: 0`, `Observed: 4 of 9`, a missing Observed line, a table that disagrees, a duplicated or unknown city, and any city order. The test fixtures `LIVE_OK` and `OBSERVATION_OK` now carry the full report shape. The real documents still read as pass.

### WR-01: A single UI-19 waiver lets real tester sessions skip their findings

**Files modified:** `frontend/dlrcore/tests/usability_results.py`, `frontend/dlrcore/tests/test_usability_results.py`
**Commit:** c1d16cd
**Status:** fixed: requires human verification (waiver logic)
**Applied fix:** A `WAIVED-BY-OWNER:` findings line is accepted only when both session waivers (UI-03 and UI-17) are on record. Otherwise an `[invalid]` item says there is no owner waiver record for the sessions. The test `test_a_waiver_never_yields_exit_zero_in_any_combination` and `test_an_open_item_or_a_recorded_failure_outranks_a_waiver` now give the review-only-waiver cases written findings (`No findings.`), and new tests show that review-only over real sessions with a waived findings line exits 1 (it was 4), that one of the two session IDs is not enough, and that the sessions waiver still explains the line. A waiver never yields 0 and blank data never waives; both are unchanged.

### WR-02: Task verdicts ignore the failure count, so a task most testers fail can pass

**Files modified:** `frontend/dlrcore/tests/usability_results.py`, `frontend/dlrcore/tests/test_usability_results.py`
**Commit:** 4a3c850
**Status:** fixed: requires human verification (scoring rule)
**Applied fix:** No new bar was added. The rule is implemented from existing bars: a timed task is met only with at least `BAR-UI03-MIN-CORRECT` successes (4 of 5), scaled up and rounded up to the number of testers, so the R1 repeat needs its one success (`min_successes`). BAR-RULE-TASKS already says failures count against task success. A task with fewer successes fails whatever its median. The terminal summary and the pasted report state the minimum. If the owner prefers the median alone, or a separate success bar, that needs a new pre-registered bar before the sessions; none was written here. Tests: one success of five at 6 s fails, four meet it and three do not, the gate exits 3, R1 needs its one success and stays out of the T verdict.

### WR-03: Missing or non-numeric bars crash the gate instead of becoming an invalid item

**Files modified:** `frontend/dlrcore/tests/usability_results.py`, `frontend/dlrcore/tests/test_usability_results.py`
**Commit:** 05175b8
**Status:** fixed: requires human verification (validation ranges)
**Applied fix:** `validate_bars` runs right after parsing. Every required bar must exist (`BAR-STATUS`, `BAR-UI03-MIN-CORRECT`, `BAR-RT-MEDIAN-S`, `BAR-SAT-MEAN`, `BAR-TASK-CAP-S`, `BAR-LAG-S`) and be numeric, and `evaluate` returns early with `[invalid]` items instead of raising. Sane ranges chosen by the fixer (the review gave only examples): UI-03 count 1 to 5; median bar above 0, below the cap and at most 3600 s; cap above 0 and at most 3600 s; satisfaction mean above 1 and at most 5; lag bar a whole number from 1 to 3600 s. The upper bound also stops absurd values such as `1e999999` from reaching `Fraction`. A `BAR-STATUS` in the words form still reads as "not confirmed" (an open item), not invalid. The real bars validate. Check these ranges against what the owner considers sane.

### WR-04: Repository-state tests will fail for reasons unrelated to the code

**Files modified:** `frontend/dlrcore/tests/usability_results.py`, `frontend/dlrcore/tests/test_usability_results.py`, `frontend/dlrcore/tests/test_phase3_docs.py`
**Commit:** 6479e73
**Status:** fixed: requires human verification (which pins to relax)
**Applied fix:** New `bar_history_gap(path)` names why the bar history cannot be read (no git, not a checkout, shallow clone, no commit touched a bar line). The commit-count test is now `test_the_bar_lines_have_a_commit_history`: it skips on those grounds and asserts at least one commit instead of exactly two. `test_the_bars_have_a_commit_time` skips on the same grounds. Waived-state pins became state-agnostic: the real sheet, real gate, real report and DOMAIN-REVIEW tests hold both while waived and once real data is recorded, and the wording tests read the recorded waiver dates instead of the literal `2026-11-29` (and no longer pin `0 of 2`, `4 of 4` or `300`). One test, `RealDocumentTests.test_the_real_documents_are_in_the_owners_waived_state`, pins the real waived state and is the only one to change when sessions, the review or the skeleton are recorded.

### WR-05: `usability_session` and the other commands do not check that the server actually started, and one launch error is mislabelled

**Files modified:** `frontend/dlrcore/management/commands/usability_session.py`, `frontend/dlrcore/management/commands/observe_refresh.py`, `frontend/dlrcore/management/commands/value_match.py`, `frontend/dlrcore/tests/liveserver.py` (new), `frontend/dlrcore/tests/test_liveserver.py` (new), `frontend/dlrcore/tests/test_live_commands.py`
**Commit:** 798486f
**Applied fix:** The shared checks live in `dlrcore/tests/liveserver.py` so the commands stay thin. `wait_for_server` raises `CommandError("The local server did not start within 10 seconds.")` when `is_ready.wait(10)` times out (a start-up error is raised unchanged and wins over the timeout). `launch_chromium` reports a failed launch as "Chromium could not be started ... run playwright install chromium" and does not echo the original error text. It replaces the mislabelled `NO_PLAYWRIGHT` in `usability_session` and the unguarded launch in `observe_refresh` and `value_match`. The missing-package message stays for a real `ImportError`. `stop_server` skips `terminate()` for a server that never became ready, because Django's `terminate()` would wait on that thread forever. New tests cover each helper and, for all three commands, a silent server, a failing launch and a missing package, with no real browser.

## Skipped Issues

None. All seven in-scope findings were fixed. The four Info findings (IN-01 to IN-04) were out of scope for this run. One IN-02 item was done incidentally inside CR-02: `_line_count` now uses ASCII digits only instead of `isdigit()`.

---

_Fixed: 2026-11-30_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
