# Dashboard test results (Phase 3)

## How to use this document

This is the one place Phase 3 writes its results (decision D-11). It is laid out to paste into the Software section of the Test and Evaluation report. It does not edit that report, which belongs to the whole team.

Three markers show what is still open:

- PENDING-HUMAN: a person must act (run a session, write a review, confirm a bar). The gate stays open until it is gone.
- PENDING-RESULTS: plan 03-06 or 03-08 fills the section from automated output. The gate stays open until it is gone.
- PENDING-DETAIL: a detail-view check (decision D-02) that is reported and never blocks.

The section layout will be adapted to the Software-section skeleton from the Test and Evaluation report in plan 03-08, once the owner provides it in plan 03-07.

## Pre-registered bars

These bars were written before the first tester session, as UI-17 requires. If any bar line changes after the first session start, UI-17 is invalid. The command `manage.py check_results` compares the time of the last commit that changed a bar line with the first session start, and refuses a bar that is not strictly earlier. This paragraph holds no bar line, so editing prose never looks like a change to a bar.

- BAR-STATUS: proposed | owner confirmation pending at plan 03-07
- BAR-UI03-MIN-CORRECT: 4 | of 5 testers answer all three five-second questions correctly on fixture A (UI-03, fixed by the requirement)
- BAR-RT-MEDIAN-S: 10 | median response time per timed task across the five testers, at most this many seconds (D-08, proposed)
- BAR-SAT-MEAN: 4.0 | mean answer to the satisfaction question, 1 means very hard and 5 means very easy, at least this (D-08, proposed)
- BAR-TASK-CAP-S: 60 | a timed task not finished within this many seconds is a failure
- BAR-LAG-S: 120 | SW-F12, a new hourly row shows on the overview within this many seconds of its computed_at (D-12 as written, one 2-minute refresh); owner decision pending at plan 03-07, recommended 300 because a correct system can take up to about 240 s
- BAR-RULE-UI03 (all three answers must name exactly the right cities, any order; each question also reported)
- BAR-RULE-TASKS (a wrong answer, an unfinished task or one over the cap is a failure; failures count against task success, shown as correct out of N attempts, are left out of the median, and their count is shown beside it)
- BAR-RULE-TIMING (stopwatch from the end of the question to the spoken answer for tasks 1 and 2, or to the overview on screen again for task 3; the five-second view is timed by the runner)
- BAR-RULE-REPEAT (the 1366 by 768 session is row R1, with a sixth person meeting the recruit criteria if available, else the timed tasks only with one of the five testers after their main session; R1 is reported separately and is not part of the UI-03 or UI-17 figures)
- BAR-RULE-FIXTURES (fixture A is one city per state; fixture B puts every city in a different state; ages and Current until follow the runner's start time)

Bars dated: 2026-11-29

## Criterion 1: displayed values match their source rows

What goes here: the value-match result for the overview, from the automated fixture run (plan 03-01) and the live run (03-VALUE-MATCH-LIVE.md), with the count of fields checked and the count of mismatches.

PENDING-RESULTS: plan 03-06 or 03-08 fills this from the command output.

## Criterion 2: injected faults show the documented display

What goes here: one row per injected fault (database error, empty table, slow read, stale rows, missing city) with the display the requirements document names and the display observed.

PENDING-RESULTS: plan 03-06 or 03-08 fills this from the fault test output.

## Criterion 3: usability review

What goes here: the evidence for UI-03, UI-17 and UI-19, one sub-section each. Every figure comes from `manage.py check_results --report`, never typed by hand.

### Domain review (UI-19)

What goes here: the reviewer, the reviewer's role, the review start and the findings, read from DOMAIN-REVIEW.md. The review must start before the first tester session.

PENDING-RESULTS: plan 03-08 fills this from the check_results report.

### Five-second test (UI-03)

What goes here: how many of the five testers answered all three questions correctly on fixture A (x of 5), each question's count, and the verdict against the pre-registered bar.

PENDING-RESULTS: plan 03-08 fills this from the check_results report.

### Timed tasks and satisfaction (UI-17)

What goes here: for each timed task the attempts, the correct answers, the failures, the median of the successful times and the verdict, then the satisfaction ratings with their mean and verdict, then the 1366 by 768 repeat (R1) reported separately.

PENDING-RESULTS: plan 03-08 fills this from the check_results report.

## Findings by requirement ID

What goes here: one row per finding from a tester debrief, from the domain review, or from the aggregated figures. Source is T1 to T9, R1, Review or Results. Requirement ID is exactly as written in REQUIREMENTS.md (for example UI-04, with an ASCII hyphen and capital letters). Write "No findings." instead of a table if there are none.

| # | Source | Requirement ID | Finding | Disposition |
| --- | --- | --- | --- | --- |
| PENDING-HUMAN | PENDING-HUMAN | PENDING-HUMAN | PENDING-HUMAN | PENDING-HUMAN |

The facilitator fills this table after each session's debrief.

## SW-F12 end to end: a new hourly row reaches the overview

What goes here: the dashboard-side observation of one hourly write (03-OBSERVATION.md): the bar, how many of the four cities were observed, and the lag from the write to the screen.

PENDING-RESULTS: plan 03-08 fills this from 03-OBSERVATION.md.

## ISO 9241 rows this evidence supports (SW-NF3)

What goes here: the rows of ISO-9241-TRACEABILITY.md that the tester sessions and the review support (effectiveness, efficiency, satisfaction, users involved, design driven by evaluation), each with the figure that supports it.

PENDING-RESULTS: plan 03-08 fills this from the tables above.

## Pending detail-view checks (D-02)

The detail view is not built in this release. The checks below stay open by design and never block the gate.

PENDING-DETAIL: detail-view checks for DET-01 to DET-06 wait for the detail view.

## Known limits and waivers

What goes here: anything the evidence does not cover, each with its reason and who accepted it. A missed bar is written here as missed, with a finding against its requirement ID.

PENDING-RESULTS: plan 03-08 fills this once the figures are in.
