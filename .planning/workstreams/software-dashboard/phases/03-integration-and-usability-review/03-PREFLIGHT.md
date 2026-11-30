# Phase 3 pre-flight (plan 03-07, Task 1)

Date: 2026-11-29
Checkout: branch feature/dashboard, repository root of the dashboard-dev worktree

Everything automatable is done and green. What is left needs a person.

## Suite

Command: `cd frontend && .venv/bin/python manage.py test`

Ran 795 tests in 267.072s
OK

No skipped tests reported.

## Session runner, started with the protocol's own start lines

Both lines are the "Setup" lines of USABILITY-PROTOCOL.md with `--headless --no-wait --browser chromium` appended.

Fixture A (five-second view):

```
Browser: chromium
Exposure: 5.02 s
Screen hidden. Ask the three questions.
```

Exposure: 5.02 s

Fixture B (timed tasks):

```
Browser: chromium
Fixture B on screen. Press Enter after the last task to close.
```

Fixture B on screen. Press Enter after the last task to close.

## Live value match

03-VALUE-MATCH-LIVE.md has no PENDING-HUMAN line. It shows "Source: live" and "Mismatches: 0" (run in plan 03-04, 175 fields). Nothing to do for it.

## check_results (offline prefix)

Command: `cd frontend && DJANGO_DEBUG=1 SUPABASE_URL=https://supabase.invalid SUPABASE_PUBLISHABLE_KEY=offline-not-a-key .venv/bin/python manage.py check_results`

It exits 1 (criterion 3 open: 21 items), as expected before any human work. No item is tagged as malformed. Bars are `BAR-STATUS: proposed`, `BAR-LAG-S: 120`. Live value match: pass.

Items it printed:

```
[human] bars not confirmed by the owner (BAR-STATUS is proposed)
[human] T1: session not recorded (PENDING-HUMAN)
[human] T2: session not recorded (PENDING-HUMAN)
[human] T3: session not recorded (PENDING-HUMAN)
[human] T4: session not recorded (PENDING-HUMAN)
[human] T5: session not recorded (PENDING-HUMAN)
[human] R1: session not recorded (PENDING-HUMAN)
[human] UI-03 not run: 0 of 5 valid tester rows complete
[human] UI-17 not run: 0 of 5 valid tester rows complete
[human] DOMAIN-REVIEW.md: Reviewer is not filled in
[human] DOMAIN-REVIEW.md: Reviewer role is not filled in
[human] DOMAIN-REVIEW.md: Review start is not filled in
[human] DOMAIN-REVIEW.md: Findings is not filled in
[human] TEST-RESULTS.md section 'Findings by requirement ID' still holds PENDING-HUMAN
[human] 03-OBSERVATION.md not written (the hourly write has not been observed)
[human] 03-TE-SKELETON.md not provided by the owner (plan 03-07)
```

The remaining [results] and [detail] items belong to plan 03-08 and the detail-view workstream. They are not for the owner now.

## To-do list for the owner

Written to be read on any device. No link on this page points at a local address. Do the steps in this order. Paths are from the repository root.

1. Pick the lag bar and confirm the other bars (plan 03-07 Task 2). Reply 300, 240 or 120, plus "as written" or the bar changes you want. Recommended: 300. Why: the dashboard can legitimately take about 240 s to show a new hourly row (server cache 120 s plus browser refresh 120 s), so 120 s can fail a correct dashboard. This must happen before any session. After session 1 starts the bars cannot change (UI-17). Proof: a commit that changes only bar lines of `.planning/workstreams/software-dashboard/docs/TEST-RESULTS.md`, with `BAR-STATUS: confirmed`.
2. Recruit five testers who are non-technical, not on the project team and have never used the dashboard. Number them T1 to T5. Keep the name list outside the repository. Arrange R1 (the small-screen repeat, USABILITY-PROTOCOL.md "Recruit"). Name the domain reviewer: a grid operator, or a Power Systems team member acting as one. Proof: the later files.
3. Copy the T&E report's Software-section headings and placeholder text, and nothing else, into `.planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-TE-SKELETON.md`. Proof: that file exists and is not empty.
4. Hourly observation (SW-F12). Ask the Data Science owner to confirm the hourly pipeline is running. About 10 minutes before an hour, on a computer whose repo-root `.env` holds the real database address and publishable key, run `cd frontend && .venv/bin/python manage.py observe_refresh --bar-s N --out ../.planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-OBSERVATION.md` with N the confirmed lag bar. Prefix with `DJANGO_DEBUG=1` if `DJANGO_SECRET_KEY` is not set. It stops by itself after 75 minutes or when all four cities have updated. If it says "Result: not observed", run it again across the next hour. Proof: 03-OBSERVATION.md with "Bar: N s" and "Result: pass" or "Result: over bar".
5. Domain review. Before the first tester session, hold the review as DOMAIN-REVIEW.md "How to run the review" says. Fill Reviewer, Reviewer role, Review start and the findings table (or the line "No findings."). The Review start must be earlier than every session start. Proof: `.planning/workstreams/software-dashboard/docs/DOMAIN-REVIEW.md` with no PENDING-HUMAN.
6. Rehearse once with a team member as the tester on the real session monitor (1920 by 1080, scaling 100 percent, Chrome). Check the kiosk window fills the screen with no address bar or notification, and all four cards show without scrolling. This is the only part not exercised headed in automation.
7. Run the five sessions and R1 exactly as USABILITY-PROTOCOL.md says, using the offline start lines (`DJANGO_DEBUG=1 SUPABASE_URL=https://supabase.invalid SUPABASE_PUBLISHABLE_KEY=offline-not-a-key`). Never put the real key on the session computer. After each session fill its row of `.planning/workstreams/software-dashboard/docs/USABILITY-RECORDING-SHEET.csv` (status `valid`, or `discarded` with a replacement row). Write debrief findings into the "Findings by requirement ID" table of TEST-RESULTS.md with Source set to the tester number, or replace the table with "No findings.". Proof: five valid T rows and one valid R1 row, plus the findings table.
8. Do not edit any bar line after step 1. Do not write any name except the reviewer's. Reply "done".

The live value match is not on this list. It already ran (03-04).

## Bars decision

Bars decision: option-300, other bars as written, commit 2c44a9e at 2026-11-30T05:54:38Z (2026-11-29 23:54 America/Chicago).

- Owner reply on 2026-11-29: "300". BAR-LAG-S is now 300 s; the other bars stand unchanged. BAR-STATUS is `confirmed`.
- To-do step 1 above is done. In step 4 use `--bar-s 300`.
- The offline `check_results` no longer prints "bars not confirmed" (20 items remain, all human work or plan 03-08 results). `git log -G BAR-` on TEST-RESULTS.md shows exactly 2 commits.
- Do not edit any bar line from here on.
