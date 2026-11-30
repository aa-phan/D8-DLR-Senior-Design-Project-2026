---
phase: 03-integration-and-usability-review
reviewed: 2026-11-30T00:00:00Z
depth: standard
files_reviewed: 17
files_reviewed_list:
  - frontend/dlrcore/management/commands/check_results.py
  - frontend/dlrcore/management/commands/observe_refresh.py
  - frontend/dlrcore/management/commands/usability_session.py
  - frontend/dlrcore/management/commands/value_match.py
  - frontend/dlrcore/management/__init__.py
  - frontend/dlrcore/management/commands/__init__.py
  - frontend/dlrcore/tests/observation.py
  - frontend/dlrcore/tests/usability_fixtures.py
  - frontend/dlrcore/tests/usability_results.py
  - frontend/dlrcore/tests/valuematch.py
  - frontend/dlrcore/tests/test_docs.py
  - frontend/dlrcore/tests/test_live_commands.py
  - frontend/dlrcore/tests/test_phase3_docs.py
  - frontend/dlrcore/tests/test_usability_fixtures.py
  - frontend/dlrcore/tests/test_usability_results.py
  - frontend/dlrcore/tests/test_valuematch.py
  - frontend/homepage/test_fault_injection_browser.py
findings:
  critical: 2
  warning: 5
  info: 4
  total: 11
status: issues_found
---

# Phase 3: Code Review Report

**Reviewed:** 2026-11-30
**Depth:** standard
**Files Reviewed:** 17
**Status:** issues_found

## Summary

The four commands and the gate engine (`usability_results.py`) were read in full, as were `observation.py`, `usability_fixtures.py`, `valuematch.py` (lines 1-1129), `test_live_commands.py`, `test_docs.py`, `test_phase3_docs.py` and `test_fault_injection_browser.py`. `test_usability_results.py` was read in the gate, waiver, date-order and no-skeleton sections. `test_valuematch.py` and `test_usability_fixtures.py` were only skimmed (the independence test, the fixture and key tests); I did not trace each of their cases.

The things you asked me to check hold up:

- `usability_session` refuses unless `settings.DEBUG`, binds `127.0.0.1`, and patches `dlrcore.supabase.fetch`.
- `value_match` and `observe_refresh` never read the URL or key settings. `supabase.fetch` raises kind-only errors, and both commands record only the exception type name.
- The `valuematch.py` oracle imports only the standard library, and an AST test enforces that.
- `Evaluation.exit_code` cannot return 0 or 4 from a missing file, a blank file or a waiver alone. I found no path where a waiver yields 0.

The gate can still report 0 falsely through two other routes: how the bar commit time is computed, and how the live and observation evidence files are parsed.

## Critical Issues

### CR-01: The pre-registration check ignores uncommitted bar edits, so a loosened bar can yield exit 0

**File:** `frontend/dlrcore/tests/usability_results.py:221-244` (used at 640-642 and 982)
**Issue:** `bars_commit_time` returns the committer date of the last commit whose diff touched a `BAR-` line. `parse_bars` reads the working-tree file. A bar edited in the working tree and not committed is scored by the gate, but the date check still sees the old, pre-session commit. I reproduced it in a scratch repo: after `BAR-X: 10` was changed to `99` without committing, `git log -1 --format=%cI -G BAR- -- T.md` still printed the original commit date.

Concretely, a bar can be loosened after the sessions (for example `BAR-RT-MEDIAN-S: 10` to `30`, or `BAR-UI03-MIN-CORRECT: 4` to `3`). The gate then exits 0, which is exactly the UI-17 violation the date check exists to stop. Every date test in `test_usability_results.py` injects `bars_committed_at`, so this path is untested.

The committer date is also forgeable (`GIT_COMMITTER_DATE`, `commit --date`). It is a weak guard, but it can at least be noted in the docs.

**Fix:** Treat a working tree that differs from HEAD on a bar line as "bars changed now":
```python
def bars_commit_time(path):
    git = shutil.which("git")
    if git is None:
        return None
    cwd = Path(path).resolve().parent
    dirty = subprocess.run(
        [git, "diff", "--quiet", "HEAD", "-G", BAR_PREFIX, "--", str(path)],
        cwd=cwd, capture_output=True, check=False,
    )
    if dirty.returncode != 0:  # 1 = a bar line differs from HEAD; >1 = git failed
        return datetime.now(timezone.utc)  # never strictly before the first session
    ...  # existing git log logic
```
Also handle an untracked file (`git ls-files --error-unmatch`) the same way. I checked that `git diff --quiet HEAD -G BAR- -- file` exits 1 for a dirty bar line and 0 for a prose-only edit. Add a real-git test that edits a bar line without committing.

### CR-02: The live and observation evidence parsers accept missing or non-numeric integrity lines as "clean"

**File:** `frontend/dlrcore/tests/usability_results.py:1055-1066` and `1088-1103`
**Issue:** The gate's stated rule is "never from missing data", but:
- `_read_live` computes `unreviewed = (_line_count(text, "Unclaimed") or 0) + (_line_count(text, "Indeterminate") or 0)`. `_line_count` returns `None` for a missing line and for any non-digit value ("none", "n/a"), and `or 0` turns both into 0. A file containing only `Source: live` and `Mismatches: 0` therefore gives `Live value match: pass`.
- `Fields checked` is never read. `Fields checked: 0` with `Mismatches: 0` passes. That report can really be produced: `value_match` writes the report before it raises exit 1 on an empty result set, and `--out` keeps the file.
- A truncated `--out` file, or a hand-trimmed one, passes the same way.
- `_read_observation` takes `Observed: (\d+) of (\d+)` but never checks the denominator, so `Observed: 4 of 9` passes with `Result: pass`. It also trusts the `Result:` line and never checks the per-city table rows (all four must read `within bar`).

Both files feed a verdict that can close the gate at exit 0, and `usability_results.py:1048` treats only the literal `PENDING-HUMAN` as unfinished.

**Fix:**
```python
def _require_count(text, label, items, file):
    n = _line_count(text, label)
    if n is None:
        items.append(("human", f"{file} has no numeric '{label}' line"))
    return n

mism, uncl, indet, fields = (_require_count(text, k, items, LIVE_FILE)
                             for k in ("Mismatches", "Unclaimed", "Indeterminate", "Fields checked"))
if None in (mism, uncl, indet, fields):
    return found           # NOT_RUN, never PASS
if fields == 0:
    items.append(("human", f"{LIVE_FILE} checked zero fields")); return found
```
In `_read_observation`, require the denominator to equal `CITY_COUNT` and count the `within bar` table rows (exactly four) before accepting `pass`. Add tests with a missing `Unclaimed` line, `Unclaimed: none`, `Fields checked: 0`, and `Observed: 4 of 9`.

## Warnings

### WR-01: A single UI-19 waiver lets real tester sessions skip their findings

**File:** `frontend/dlrcore/tests/usability_results.py:930-933` (with 810-828)
**Issue:** `parsed.waived and not declared` only requires that some waiver record exists. With the sheet holding real sessions and only `OWNER-WAIVER ... | UI-19 |`, a `WAIVED-BY-OWNER:` line in "Findings by requirement ID" satisfies `_read_findings`. The "findings were collected" check is skipped and the gate exits 4 ("everything recorded") when it should be 1. The test `test_a_waiver_never_yields_exit_zero_in_any_combination` (`test_usability_results.py:1004-1006`, case "review waived, sessions real") encodes this: it builds `waived_results(WAIVE_REVIEW)` with the default `FINDINGS_WAIVED` over real sessions and expects 4.
**Fix:** Accept the waived findings line only when every human check the findings cover is recognised as waived: `if parsed.waived and not set(WAIVABLE) <= set(result.waivers): items.append(("invalid", ...))`. Update the test so that case exits 1, or uses real findings.

### WR-02: Task verdicts ignore the failure count, so a task most testers fail can pass

**File:** `frontend/dlrcore/tests/usability_results.py:584-610`
**Issue:** The verdict per task is `PASS if median(successful times) <= limit`. Failures are excluded from the median and only counted beside it. With one success out of five attempts at 6 s, that task passes, and so can the whole UI-17 response-time verdict, producing exit 0. The pre-registered rule (`BAR-RULE-TASKS`) says failures "count against task success", but no success threshold exists anywhere, so that counting never affects the verdict.
**Fix:** Add a pre-registered bar before the sessions (for example `BAR-TASK-MIN-SUCCESS: 4`). Require `len(times) >= minimum` per task in `score_tasks`, and add the bar to the required-bar validation (WR-03). If the owner decides the median alone is the bar, say so explicitly in TEST-RESULTS.md and the report text.

### WR-03: Missing or non-numeric bars crash the gate instead of becoming an invalid item, and bar values are not sanity-checked

**File:** `frontend/dlrcore/tests/usability_results.py:541, 581-582, 618, 521-526`
**Issue:** `evaluate` never validates that the required bars exist and are numeric. A missing `BAR-UI03-MIN-CORRECT`, a bar in the `(words)` form (value `""`), or a value like `4 of 5` or `4 stars` raises `KeyError`, `ValueError` or `decimal.InvalidOperation` out of `score_*` and `at_least`/`at_most`. The user gets a traceback instead of `[invalid]` items. The exit status is 1, so it fails safe, but `--report` is also lost. A value such as `BAR-UI03-MIN-CORRECT: 0` (always passes), `6` or a negative number is accepted as a bar.
**Fix:** In `evaluate`, after `parse_bars`, check the required keys (`BAR-STATUS`, `BAR-UI03-MIN-CORRECT`, `BAR-RT-MEDIAN-S`, `BAR-SAT-MEAN`, `BAR-TASK-CAP-S`, `BAR-LAG-S`). Require the integers to fall in a sane range (1 to 5 for the UI-03 count) and the decimals to be positive. On failure, append `("invalid", ...)` and return early.

### WR-04: Repository-state tests will fail for reasons unrelated to the code

**File:** `frontend/dlrcore/tests/test_phase3_docs.py:399-410`, `test_usability_results.py:69-74`, `test_phase3_docs.py:44-54, 363-376, 412-420`
**Issue:**
- `test_the_bar_lines_were_changed_by_exactly_two_commits` runs `git log` with `check=True` and asserts exactly two commits. It fails on a shallow clone, after a squash or rebase, after a legitimate third bar-line commit, and from a tarball (no repository).
- `test_the_bars_have_a_commit_time` hard-asserts a commit exists, skipping only when git is absent.
- Many other tests pin the owner's current waived state: the domain review is waived, no skeleton is expected, and wording such as "Not run" and "waived by owner, 2026-11-29". Recording the real review or sessions would break them, even though that is the intended workflow.

These tests check the evidence, not the code, and mix the two into one suite.
**Fix:** Move evidence-state assertions into a separate tag or command (they are what `check_results` already does). Make the git tests skip when `git rev-parse --is-shallow-repository` is true or the history is unavailable, and replace the exact-count assertion with "at most N" or "at least one".

### WR-05: `usability_session` and the other commands do not check that the server actually started, and one launch error is mislabelled

**File:** `frontend/dlrcore/management/commands/usability_session.py:98-101, 133-136` (same pattern in `observe_refresh.py:161-164` and `value_match.py:153-156`)
**Issue:** The result of `server.is_ready.wait(10)` is ignored. If the server is not ready in 10 s and has no `error`, the command builds `http://127.0.0.1:0` and fails later with an unrelated Playwright error. In `_launch`, any failure to start bundled Chromium (missing browser binary, sandbox error) is reported as `NO_PLAYWRIGHT` ("Playwright is not installed"), which sends the facilitator down the wrong path.
**Fix:**
```python
if not server.is_ready.wait(10):
    raise CommandError("The local server did not start within 10 seconds.")
```
For the Chromium branch, use a message such as "Chromium could not be started; run `playwright install chromium`".

## Info

### IN-01: Dead timing code in `_run_a`

**File:** `frontend/dlrcore/management/commands/usability_session.py:156-160`
**Issue:** `start` is set and `remaining = EXPOSURE_S - (time.monotonic() - start)` is computed on the next line, so `remaining` is always about 5.0 and the subtraction does nothing. The printed exposure also includes the `page.goto("about:blank")` navigation time, which should be understood when comparing it with the 4.9 to 5.6 s sheet range.
**Fix:** Use `time.sleep(EXPOSURE_S)` and note in the protocol that the printed figure includes the navigation to the blank page.

### IN-02: Redundant aliases and wrappers

**File:** `frontend/dlrcore/management/commands/check_results.py:29-31`; `usability_results.py:417-418`
**Issue:** `OPEN = EXIT_OPEN`, `MISSED = EXIT_MISSED` and `WAIVED = EXIT_WAIVED` duplicate names that are already imported. `_answer` is a pass-through wrapper for `answer_set`. `str.isdigit()` at `usability_results.py:1013` and `1082` returns True for characters such as superscript two that `int()` rejects, so a malformed evidence file raises `ValueError` instead of reading as invalid.
**Fix:** Use the imported names directly, delete `_answer`, and replace `isdigit()` with `re.fullmatch(r"[0-9]+", value)`.

### IN-03: Silent loss of extra CSV cells and a skeleton that counts as provided with any non-blank text

**File:** `frontend/dlrcore/tests/usability_results.py:493-494, 1022-1023`
**Issue:** `csv.DictReader` puts cells beyond the header under the `None` key, and `load_sheet` never looks at it. A free-text note in a 17th column (against D-03, which says there is no notes column) passes unnoticed. Separately, a skeleton file containing only a heading or a placeholder line counts as "provided" and clears the open item, and `GateCase` tests use `"# T&E skeleton\n"` as the passing case.
**Fix:** Report an `[invalid]` item when `source.get(None)` is truthy. Optionally require the skeleton to have non-heading content and no `PENDING-` marker.

### IN-04: `value_match` stamps "Source: live" without checking where it read from

**File:** `frontend/dlrcore/management/commands/value_match.py:181`
**Issue:** The report's `source` is hard-coded to `"live"`. If `SUPABASE_URL` points at a local stub or a non-production project, the report is still accepted by the gate as live evidence (`_read_live` checks the string only). The offline prefix (`supabase.invalid`) is rejected because the read fails, but nothing else is.
**Fix:** Record the target class without printing it (for example refuse a loopback or `.invalid` host and print only "host class: remote"). Alternatively, state in TEST-RESULTS.md that the live label is the operator's assertion.

---

_Reviewed: 2026-11-30_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
