# Usability session protocol (UI-03, UI-17)

This is the facilitator's script and rulebook. Read the script the same way to every tester. Do not improvise, explain or help beyond what is written here.

## Purpose and scope

The sessions give the evidence for UI-03 (the five-second test), UI-17 (a satisfaction rating and an operator response time against bars set before the first session), the usability review of SW-F12 and the human-centred design acceptance of SW-NF3. Phase 3 runs on what exists, so the sessions cover the overview and the History page only (decision D-01); the detail view is not built.

The pass bars live in the "Pre-registered bars" section of TEST-RESULTS.md. They were committed before any session and are not changed after session 1; if one changes after the first session starts, UI-17 is invalid.

What the five-second view measures: the summary line plus the four cards. The summary line above the cards names cities by state, for example "Data late: El Paso" and "Below normal: Corpus Christi", so a tester can read some answers off that line. That is part of what the test measures. Do not hide it, point to it or explain it.

With five testers every figure is descriptive, not statistical. The results say so.

## Recruit

- Five people, recruited by the team: non-technical, not on the project team, and who have never used the dashboard.
- Their numbers are T1 to T5, in the order they sit the session.
- The 1366 by 768 repeat is row R1. It is a sixth person who meets the same criteria, if one is available; otherwise it is the timed tasks only, with one of the five testers after their main session. R1 is reported separately and is not part of the UI-03 or UI-17 figures.
- A tester whose session is discarded is replaced by a new person who takes the next number (T6, then T7, and so on).

## Privacy

- Testers are numbers only in the repository: no name, no contact detail, no description that could identify a person, in any file or any commit message.
- The list that links numbers to names stays outside the repository, with the team.
- No audio, no video, no screen recording and no photo of a tester or of their screen during a session.
- The facilitator's debrief notes name no one. A finding says what was unclear, under the tester's number.
- The reviewer of the domain review (DOMAIN-REVIEW.md) is the one person named in the repository, and only with their agreement.

## Setup

Prepare the room once, rehearse once, then repeat the start line for every tester.

- In person, on a desk monitor at 1920 by 1080 with display scaling at 100 percent. Google Chrome. Notifications off, and no other window visible.
- Rehearse the whole session once before session 1 with a team member as the tester. The rehearsal must cover the headed kiosk window: the runner opens Chrome with `--kiosk`, which was exercised only headless in automation. Check that the window fills the monitor, that no address bar, notification or key is visible, and that all four cards show without scrolling.
- Start line for fixture A, the five-second view:

  `cd frontend && DJANGO_DEBUG=1 SUPABASE_URL=https://supabase.invalid SUPABASE_PUBLISHABLE_KEY=offline-not-a-key .venv/bin/python manage.py usability_session --fixture a`

- Start line for fixture B, the timed tasks:

  `cd frontend && DJANGO_DEBUG=1 SUPABASE_URL=https://supabase.invalid SUPABASE_PUBLISHABLE_KEY=offline-not-a-key .venv/bin/python manage.py usability_session --fixture b`

- For R1, the same fixture B line with the small screen: `cd frontend && DJANGO_DEBUG=1 SUPABASE_URL=https://supabase.invalid SUPABASE_PUBLISHABLE_KEY=offline-not-a-key .venv/bin/python manage.py usability_session --fixture b --viewport 1366x768`. A sixth person who also does the five-second part adds `--viewport 1366x768` to the fixture A line.
- If Chrome is missing the runner says so and stops. Add `--browser chromium` to the line, and record `chromium` in the `browser` column.
- The dummy values are not secrets; they only let the dashboard start. Never put a real key on the session computer. The runner serves fixed test ratings and never contacts a database.
- Start the runner fresh for each tester, so every tester sees the same states and the same ages.
- The runner prints a "Browser:" line when it starts. Check it matches what you will record.

## Before session 1

1. The domain review in DOMAIN-REVIEW.md is done, with its start time written first. Its start must be earlier than the first session start.
2. The owner has confirmed the bars in the "Pre-registered bars" section of TEST-RESULTS.md.
3. The recording sheet (USABILITY-RECORDING-SHEET.csv) has one row for each of T1 to T5 and R1, all marked PENDING-HUMAN.

## Script

Read every word in quotation marks as written. Keep the same pace for every tester.

### Welcome

"Thank you for helping. I am testing the screen, not you, so there are no wrong answers to be judged on. I will read everything from this page so that everyone hears the same words. I cannot answer questions while you work. If you ask me one, I will say: please do what you think is best. I am not recording sound, video or your screen. I write down your answers and the times under a number, not your name. You can stop at any time."

### Part 1: the five-second view (fixture A)

1. Start the fixture A line. Wait for the runner to show the screen is ready.
2. Say: "I will show you a screen for five seconds, then hide it and ask three questions."
3. Press Enter. The runner shows the overview for exactly five seconds and then blanks the screen. Its output line "Exposure: N.NN s" is the exposure time to record.
4. Ask the three questions exactly, one at a time, and write the answers as spoken:
   - "Which cities are on the normal rating?"
   - "Which cities are late?"
   - "Which cities are above normal?"
5. Give no feedback on any answer. Do not show the screen again. Then press Enter to close the runner.

### Part 2: the timed tasks (fixture B, screen visible)

1. Start the fixture B line. Say: "Now the screen will stay on. I will ask you to do three things, one at a time. Please work quietly and say your answer when you have it. Do not think aloud."
2. Read each task exactly, then start the stopwatch at the end of the sentence:
   - "Which city should you not trust right now?"
   - "Which city has the most extra capacity?"
   - "Open El Paso's details and come back."
3. Stop the stopwatch at the spoken answer for tasks 1 and 2, and at the moment the overview is on screen again for task 3.
4. The timing and failure rules apply to every task:
   - The stopwatch runs from the end of the question to the spoken answer (tasks 1 and 2), or to the overview on screen again (task 3).
   - The cap is 60 seconds. At 60 seconds, say "Thank you, that is the time" and write `cap` in the time column for that task (and in the answer column for tasks 1 and 2; write `no` in `t3_done` for task 3).
   - A wrong answer, an unfinished task or one over the cap is a failure. Record what was said and the time anyway; the scoring counts failures against task success and leaves them out of the median.
   - For task 3 the tester may come back with the Overview link in the page header or with the browser's Back. Either counts. Do not point to either.
5. Press Enter after the last task to close the runner.

### Part 3: satisfaction

Say: "Last, one question about the whole screen."

Ask: "How easy was it to understand the dashboard?"

Say: "1 means very hard, 5 means very easy"

Write the whole number the tester gives, from 1 to 5.

### Part 4: debrief

Ask: "Was anything on the screen unclear or surprising?" Write each point as a short note under the tester's number, with no names. Each note becomes a finding against a requirement ID (see Recording). Then thank the tester.

## Help rule

The only answer to any question from a tester, at any point, is: "Please do what you think is best."

The facilitator gives no other help: no hints, no reading of the screen, no confirming that an answer is right or wrong, no explaining a word, and no reaction to a good or a bad answer.

## Things a tester may notice

Do not explain any of these during the session. If a tester comments, say the help sentence, then record it in the debrief.

- Ages count up while a tester works ("Updated 42 min ago" becomes "Updated 43 min ago"), because the runner keeps the ages truthful from its start time. This is expected.
- Task 3 ("Open El Paso's details and come back.") lands on the History page, which says "Rating history is not available on this page yet." because the detail view is not built (D-01). A tester finding about this is filed against OVR-03 or DET-03. The task wording is not changed.
- A card may grow taller when its state changes (WR-01 and WR-02, owner-accepted Phase 2 limits). File a finding under UI-04.
- A city in the Data unavailable state is counted in the summary line but not named in it (WR-03, an owner-accepted Phase 2 limit). File a finding under OVR-02.

## Interruption rule

A crash, a stopped runner, a tester leaving or any interruption makes the session discarded. Set the row's `status` to `discarded`, keep the row on the sheet and fill only what was recorded. Recruit a replacement, who takes the next number (T6, then T7, and so on). Never reuse a number and never delete a row. If R1 is interrupted, mark it `discarded` and tell the owner, who decides whether to repeat it.

## Recording

One row per session in USABILITY-RECORDING-SHEET.csv, filled by the facilitator straight after the session. The columns are, in order:

- `tester`: T1 to T5 (or T6 and up for a replacement), or R1. Never a name.
- `status`: `valid` for a completed session, `discarded` for an interrupted one, or leave PENDING-HUMAN while it has not been run.
- `session_start`: the session start, ISO 8601 with the offset, for example 2026-12-04T10:30-06:00. It must be later than the review start and the bars commit.
- `viewport`: `1920x1080`, or `1366x768` for R1.
- `browser`: `chrome` or `chromium`, as the runner's "Browser:" line printed.
- `exposure_s`: the number from the runner's "Exposure: N.NN s" line, without the unit. It must be between 4.9 and 5.6. For R1 timed tasks only, write n/a.
- `q_normal`, `q_late`, `q_above`: the tester's answers to the three five-second questions, as city names separated by ";" (for example Austin;El Paso), or "none" for no city. For R1 timed tasks only, write n/a.
- `t1_answer`, `t2_answer`: the city the tester named, or "cap" for a task over the cap.
- `t1_s`, `t2_s`: the time in seconds from the stopwatch, or "cap".
- `t3_done`: `yes` if the tester opened El Paso's details and came back, `no` if not or over the cap.
- `t3_s`: the time in seconds, or "cap".
- `satisfaction`: the whole number from 1 to 5. For R1 timed tasks only, write n/a.

Findings from the debrief go into the "Findings by requirement ID" table of TEST-RESULTS.md, one row each, with Source set to the tester number (T1 to T9 or R1), the Requirement ID exactly as written in REQUIREMENTS.md, the finding in plain words and a disposition. A finding that fits no ID goes under the nearest ID.

## After the sessions

Run the gate and read what is still open:

`cd frontend && DJANGO_DEBUG=1 SUPABASE_URL=https://supabase.invalid SUPABASE_PUBLISHABLE_KEY=offline-not-a-key .venv/bin/python manage.py check_results`

The executor runs `check_results`, and plan 03-08 writes the results into TEST-RESULTS.md from `check_results --report`. Do not type a figure into the results by hand.
