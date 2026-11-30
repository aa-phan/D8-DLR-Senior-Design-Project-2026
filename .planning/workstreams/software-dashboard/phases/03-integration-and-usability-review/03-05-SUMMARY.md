---
phase: 03-integration-and-usability-review
plan: 05
subsystem: testing
tags: [django, management-command, usability, pre-registered-bars, gate, ui-03, ui-17, ui-19]

requires:
  - phase: 03-integration-and-usability-review
    provides: "03-03 usability_fixtures (answer_key, QUESTIONS_A, TASKS_B) and the dlrcore/management package; 03-04 03-VALUE-MATCH-LIVE.md and the 03-OBSERVATION.md format"
provides:
  - "TEST-RESULTS.md: pre-registered bars committed alone, then the paste-ready pending sections and the findings table"
  - "USABILITY-RECORDING-SHEET.csv: blank per-tester sheet (T1 to T5, R1), tester numbers only"
  - "usability_results.py: parse_bars, bars_commit_time, load_sheet, the three scorers, parse_domain_review, parse_findings, check_findings, known_requirement_ids, evaluate, summary_lines, report_markdown"
  - "manage.py check_results [--report]: the criterion 3 gate, exit 0, 1 or 3"
affects: [03-06, 03-07, 03-08]

plan_head_before: f41b972b15fd3ea9a8794b4e2748f81bc173932e
plan_head_after: 88181f4f1f09c28186e5dfe02a26d72729976b05

actuals:
  tokens: 25800
  tasks: 3
  commits: 7

tech-stack:
  added: []
  patterns:
    - "Bar lines live only inside one section, so git log -G on the bar prefix dates the bars and prose edits never move the date"
    - "Verdict vocabulary pass, fail, not run, invalid; only the first two can exit 0 or 3, the last two always read as open"
    - "Pending markers are scanned per section outside the how-to and bars sections, so the legend never counts"
    - "Gate tests build a complete evidence set in a temporary folder and break one part per test"

key-files:
  created:
    - .planning/workstreams/software-dashboard/docs/TEST-RESULTS.md
    - .planning/workstreams/software-dashboard/docs/USABILITY-RECORDING-SHEET.csv
    - frontend/dlrcore/tests/usability_results.py
    - frontend/dlrcore/tests/test_usability_results.py
    - frontend/dlrcore/management/commands/check_results.py
  modified: []

key-decisions:
  - "Exactly five valid T rows decide UI-03 and UI-17; a sixth valid row is [invalid] ('mark the extras discarded') rather than silently changing what 'four of five' means"
  - "R1 may record n/a for the satisfaction rating as well as for the five-second columns (a timed-only repeat has no rating); T rows may not"
  - "A live value-match report with unclaimed or indeterminate fields is a [human] item even at zero mismatches, so a pass cannot hide fields nobody judged"
  - "bars_commit_time runs git in the file's own directory, so it works in the real repository and in a temporary one under test"
  - "--report prints only the Markdown (no bars, no item list) so it can be redirected into TEST-RESULTS.md; the exit status is the same as without it"
  - "parse_domain_review returns a DomainReview dataclass (reviewer, role, start, findings, no_findings, items); plan 03-06 reads its .items"
  - "Bars stay at status proposed and BAR-LAG-S stays 120 as D-12 states it; the owner decides both at plan 03-07 (recommendation 300 s, a correct system can take about 240 s)"

patterns-established:
  - "check_results is application code with no arithmetic: every comparison lives in tests/usability_results.py"
  - "report_markdown output never contains the bar prefix, a PENDING marker or a dash the document forbids, and a test pins that"

requirements-completed: [UI-03, UI-17, UI-19, SW-NF3]

coverage:
  - id: D1
    description: "The bars are pre-registered in their own commit and parse with the D-08 values; BAR- lines exist only in the bars section"
    requirement: UI-17
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_usability_results.py#BarsTests"
        status: pass
      - kind: other
        ref: "git log --reverse -G BAR- on TEST-RESULTS.md: first commit dede294 'docs(03-05): pre-register the usability bars' touches that file only; no later commit changes a bar line"
        status: pass
    human_judgment: false
  - id: D2
    description: "The recording sheet loads with per-cell problems and the UI-03 and UI-17 figures follow the pre-registered rules at every boundary"
    requirement: UI-03
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_usability_results.py#SheetTests, ScoringTests, SheetEvaluationTests"
        status: pass
    human_judgment: false
  - id: D3
    description: "The gate rejects late bars, late reviews and unknown IDs, separates a recorded failure (3) from a pass (0) and from open work (1)"
    requirement: UI-19
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_usability_results.py#DomainReviewTests, FindingsTests, DateOrderTests, PhaseFileTests, MarkerTests, FullGateTests, CommandTests"
        status: pass
    human_judgment: false
  - id: D4
    description: "check_results --report prints Markdown tables that paste into TEST-RESULTS.md"
    requirement: SW-NF3
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_usability_results.py#ReportTests, CommandTests.test_report_prints_markdown_tables"
        status: pass
    human_judgment: false
  - id: D5
    description: "Criterion 3 itself: the owner confirms the bars, the domain review is written, five testers run the sessions"
    requirement: UI-17
    verification: []
    human_judgment: true
    rationale: "D-13 defers recruiting and review to people; the gate reports exit 1 with 21 open items today and is the proof that nothing is claimed early"

duration: 19min
completed: 2026-11-30
status: complete
---

# Phase 3 Plan 05: Results document, recording sheet and the criterion 3 gate Summary

**Bars pre-registered in a commit of their own, a recording sheet by tester number, and `manage.py check_results`, which exits 1 while any human, results or invalid item is open, 3 when everything is recorded but a bar is missed, and 0 only when every bar is met.**

## Performance

- **Duration:** 19 min (start 2026-11-30T04:46Z, end 05:05Z)
- **Tasks:** 3 (one tracer, two tdd auto)
- **Commits:** 7 (measured from the HEAD recorded before the first commit)
- **Files:** 5 created, 0 modified

## Accomplishments

- TEST-RESULTS.md opens with the 11 bar lines, committed alone as `dede294` before any code. Its prose holds no bar prefix, so editing prose never moves the bars date. `BAR-LAG-S` reads 120 as D-12 states, with the owner decision and the 300 s recommendation on the same line; `BAR-STATUS` is `proposed`.
- The gate reads TEST-RESULTS.md, the sheet, DOMAIN-REVIEW.md, REQUIREMENTS.md and the three phase files. Today it exits 1 with 21 open items: bars unconfirmed, six PENDING-HUMAN sessions, UI-03 and UI-17 not run, no review file, eight PENDING-RESULTS sections, the findings placeholder, no 03-OBSERVATION.md and no 03-TE-SKELETON.md. The live value match (03-04) reads as a pass: 0 mismatches. No item is [invalid].
- Scoring follows the rules in the bars: a tester is correct only with all three answers right (set comparison, trimmed and case-folded); the median is over successes; a median of exactly 10.0 passes and 10.1 fails; a mean of exactly 4.0 passes (exact Fraction comparison); fewer than five valid T rows is "not run", never pass or fail; R1 is scored apart with `group="R"`.
- Date order: the commit that last changed a bar line and the review start must both be strictly earlier than the first valid `session_start` (across offsets, R1 included, discarded rows excluded). Equal is [invalid]. When it fails, the three usability verdicts read "invalid"; when the bars are unconfirmed they read "not run". This is the test the plan-check note asked for: `DateOrderTests.test_the_commit_that_last_changed_a_bar_line_must_precede_the_first_session`, plus a temporary-git-repo test proving prose edits do not move the bars time and a bar edit does.
- Findings in TEST-RESULTS.md and DOMAIN-REVIEW.md must name a requirement ID that exists in REQUIREMENTS.md exactly (`ui-03` and an en-dash `UI–03` are unknown); every bad finding is listed, in any order.
- `report_markdown` produces the verdict table, five-second tables per tester and per question (x of N), the timed-task table with failures counted beside the median, satisfaction with the mean, R1 reported separately, the review summary, and the live and observation tables. A test pins that it contains no bar prefix, no PENDING marker and no em or en dash.

## Task Commits

1. **Task 1 (tracer):** `dede294` docs (bars alone), `a10ab5f` feat (parse_bars, bars_commit_time, check_results, tests)
2. **Task 2 (tdd):** `8d02829` test RED (sheet CSV and edge tests), `244ddaf` feat GREEN (load_sheet and the scorers)
3. **Task 3 (tdd):** `28a318f` docs (result sections), `3c62d4b` test RED, `88181f4` feat GREEN (full gate and --report)

Tracer gate: auto mode off, `human_verify_mode` end-of-phase, tracer `<verify>` automated-only; both commands re-ran green, so expansion continued.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing critical] More than five valid tester rows**
- **Found during:** Task 2
- **Issue:** The plan says fewer than five is "not run" but is silent on six or more. Scoring "four of five" over six rows would quietly change the bar.
- **Fix:** Six or more valid T rows is an [invalid] item ("mark the extra rows discarded") and the figures read "not run". A replacement tester takes the next number and the dropped one is marked discarded.
- **Files modified:** frontend/dlrcore/tests/usability_results.py, test_usability_results.py
- **Commit:** 244ddaf

**2. [Rule 2 - Missing critical] Unclaimed or indeterminate live fields**
- **Found during:** Task 3
- **Issue:** The plan makes only "Mismatches: N above 0" a missed bar. A live report of "Mismatches: 0" with unclaimed fields would read as a clean pass.
- **Fix:** Unclaimed plus Indeterminate above 0 is a [human] item; the verdict stays pass or fail on mismatches alone.
- **Commit:** 88181f4

**3. [Rule 2 - Missing critical] A verdict that is neither pass nor fail must not close the gate**
- **Found during:** Task 3
- **Issue:** With no open item but a verdict of "not run" or "invalid", exit 0 would have been possible.
- **Fix:** `Evaluation.exit_code` treats those verdicts as open (1), and an item is added if none exists.
- **Commit:** 88181f4

**4. [Process] R1 satisfaction may be n/a**
- The plan's n/a allowance names the five-second columns only. A timed-only R1 has no rating to give, so R1 may write n/a there too; T rows still need 1 to 5. R1 never enters the T figures.

**5. [Process] Task 3 has an extra docs commit before its RED commit**
- Tasks 2 and 3 each have a `test(03-05)` RED commit (new tests failing for missing functions) followed by a `feat(03-05)` GREEN commit. Task 3's appended results-document sections went in their own docs commit (`28a318f`) first, because the real-document tests need them; it touches no bar line, so `git log -G BAR-` still lists only `dede294`.

**Total deviations:** 3 auto-fixed (Rule 2), 2 process notes. **Impact:** all tighten the gate; no scope added beyond it.

## Issues Encountered

- A first attempt to append the Task 3 tests with a shell heredoc and an inline Python edit was denied by the permission classifier; nothing was applied. The tests were written with the Write and Edit tools instead.
- The plan commit ledger (protocol 0c) was not written under `.git`; `plan_head_before` above is the HEAD read before the first commit (`git rev-list --count f41b972..HEAD` was 7 before this SUMMARY).
- Not verified: `check_results` was run only against the repository's own pending documents and synthetic evidence sets. No real session, review or hourly observation exists yet (D-13).

## Next Phase Readiness

- Plan 03-06 writes DOMAIN-REVIEW.md in the format `parse_domain_review` reads (`DomainReview.items` is the list it should expect to hold only [human] items for the template) and the protocol; plan 03-07 asks the owner to confirm the bars, decide `BAR-LAG-S` and supply 03-TE-SKELETON.md; plan 03-08 pastes `check_results --report` into the pending sections.
- When the owner confirms the bars, the confirmation is a change to a bar line, so it must be committed before the first session starts. The gate enforces this.
- `.planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-OBSERVATION.md` is not written yet; the gate lists it as [human] until the owner runs `observe_refresh` across an hourly write.

## Known Stubs

None in code. The PENDING-RESULTS, PENDING-HUMAN and PENDING-DETAIL lines in TEST-RESULTS.md are the gate's markers, filled by plans 03-06 and 03-08 or by people (D-13), and `check_results` reports each one by section.

## Threat Flags

None. T-03-12 (bars edited after a session) is mitigated by the git-dated bar lines and the strictly-earlier rule, T-03-13 by the number-only sheet (no name, contact or notes column; a test pins the header), T-03-14 by per-cell problems that keep the gate at exit 1, and T-03-SC by using only the standard library.

## Self-Check: PASSED

- Files present: TEST-RESULTS.md, USABILITY-RECORDING-SHEET.csv, usability_results.py, test_usability_results.py, check_results.py.
- Commits on this branch: dede294, a10ab5f, 8d02829, 244ddaf, 28a318f, 3c62d4b, 88181f4.
- `manage.py test dlrcore.tests.test_usability_results`: 117 tests OK. `manage.py test dlrcore homepage --exclude-tag browser`: 657 tests OK.
- Acceptance: 11 `- BAR-` lines, `BAR-LAG-S: 120` line holds 300, `git log -G BAR-` on TEST-RESULTS.md lists 1 commit, first bar commit touches only that file, sheet header exact with 6 PENDING-HUMAN rows, 4 scorer functions present, PENDING-DETAIL present, `check_results` exits 1 with only [human], [results] and [detail] items and no [invalid], `--report` shows "not run" for UI-03 and the response-time and satisfaction checks.
