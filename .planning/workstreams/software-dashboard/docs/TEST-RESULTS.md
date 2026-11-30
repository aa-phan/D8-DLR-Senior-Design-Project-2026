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
