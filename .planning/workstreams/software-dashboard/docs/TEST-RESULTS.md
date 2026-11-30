# Dashboard test results (Phase 3)

## How to use this document

This is the one place Phase 3 writes its results (decision D-11). It is laid out to paste into the Software section of the Test and Evaluation report. It does not edit that report, which belongs to the whole team.

Every result section is filled. The two markers that held a place for a person's action or for automated output have all been replaced, and none remains. One marker is still used on purpose:

- PENDING-DETAIL: a detail-view check (decision D-02) that is reported and never blocks.

The owner chose on 2026-11-30 to go without the Software-section skeleton from the Test and Evaluation report, so no section here is laid out against it. The Paste map below lists one generic paste-ready table or section per criterion, and the owner maps them into the T&E report. That choice is recorded as OWNER-NO-SKELETON under Known limits and waivers.

## Paste map

No skeleton exists, so this map does not name T&E placeholders. Each row below is one criterion, the section of this document that holds its table or lines, and its status. Copy the tables as they stand; each states the command and the date that produced it.

| Criterion | Paste from | What it holds | Status |
| --- | --- | --- | --- |
| Criterion 1, value match | Criterion 1: displayed values match their source rows | The fixture twin run and the live run table | pass: 175 fields live, 0 mismatches |
| Criterion 2, injected faults | Criterion 2: injected faults show the documented display | Five fault rows with the proving test and the screenshot | pass |
| SW-F12, refresh observation | SW-F12 end to end: a new hourly row reaches the overview | The bar, the cities observed and the per-city lag table | pass: 4 of 4 cities within 300 s |
| Criterion 3, usability (UI-03, UI-17, UI-19) | Criterion 3: usability review | The domain review, five-second test and timed-task sections, each reading not run | waived by owner, not met |
| Findings | Findings by requirement ID | No table: the findings were waived, none were collected | waived by owner |
| ISO 9241 rows (SW-NF3) | ISO 9241 rows this evidence supports (SW-NF3) | Six rows, each saying what the evidence shows | partial, not claimed as met |
| Pending detail-view checks | Pending detail-view checks (D-02) | One line per check, to run when the detail view exists | pending by design, never blocking |
| Limits and waivers | Known limits and waivers | The owner records, the dependency waiver and every accepted limit | for the report author to cite |

## Pre-registered bars

These bars were written before the first tester session, as UI-17 requires. If any bar line changes after the first session start, UI-17 is invalid. The command `manage.py check_results` compares the time of the last commit that changed a bar line with the first session start, and refuses a bar that is not strictly earlier. This paragraph holds no bar line, so editing prose never looks like a change to a bar.

- BAR-STATUS: confirmed | by the owner on 2026-11-29
- BAR-UI03-MIN-CORRECT: 4 | of 5 testers answer all three five-second questions correctly on fixture A (UI-03, fixed by the requirement)
- BAR-RT-MEDIAN-S: 10 | median response time per timed task across the five testers, at most this many seconds (D-08, proposed)
- BAR-SAT-MEAN: 4.0 | mean answer to the satisfaction question, 1 means very hard and 5 means very easy, at least this (D-08, proposed)
- BAR-TASK-CAP-S: 60 | a timed task not finished within this many seconds is a failure
- BAR-LAG-S: 300 | SW-F12, a new hourly row shows on the overview within this many seconds of its computed_at (owner chose option 1 on 2026-11-29: 300 s end to end, because a correct system can take up to about 240 s; D-12's original text said 120 s within one 2-minute refresh)
- BAR-RULE-UI03 (all three answers must name exactly the right cities, any order; each question also reported)
- BAR-RULE-TASKS (a wrong answer, an unfinished task or one over the cap is a failure; failures count against task success, shown as correct out of N attempts, are left out of the median, and their count is shown beside it)
- BAR-RULE-TIMING (stopwatch from the end of the question to the spoken answer for tasks 1 and 2, or to the overview on screen again for task 3; the five-second view is timed by the runner)
- BAR-RULE-REPEAT (the 1366 by 768 session is row R1, with a sixth person meeting the recruit criteria if available, else the timed tasks only with one of the five testers after their main session; R1 is reported separately and is not part of the UI-03 or UI-17 figures)
- BAR-RULE-FIXTURES (fixture A is one city per state; fixture B puts every city in a different state; ages and Current until follow the runner's start time)

Bars dated: 2026-11-29

## Criterion 1: displayed values match their source rows

The value-match checker compares every displayed value, unit label and Central Time label with what the source row implies. Its oracle is written from the requirement text and shares no code with the dashboard. It has two runs: a fixture twin that lives in the test suite (so it cannot silently rot), and a run against the live database.

| Run | Scope | Result |
| --- | --- | --- |
| Fixture twin (plan 03-01) | 42 tests: 12 in headless Chromium, 30 without a browser | OK, none skipped |
| Live run (plan 03-04) | 175 fields over the overview, History and Forecast pages for four cities, at 1366 by 768 | 0 mismatches, 0 unclaimed, 0 indeterminate: pass |

The live figures are copied from 03-VALUE-MATCH-LIVE.md and the verdict matches `manage.py check_results --report`, generated on 2026-11-30.

### Fixture twin (plan 03-01)

- Command: `cd frontend && .venv/bin/python manage.py test dlrcore.tests.test_valuematch`
- Run on 2026-11-30 (UTC): 42 tests, OK, none skipped (12 browser tests in headless Chromium, 30 without a browser).
- Fields checked: every browser test requires each checked field to MATCH, with no MISMATCH, no UNCLAIMED slot and nothing INDETERMINATE. The overview alone has at least 30 fields and the full runs over the overview, History and Forecast pages have at least 100.
- Pages: the overview (card fields, card order, summary line, banners), the History page and the Forecast page for each of the four cities.
- Time zones: CST on winter rows, CDT on a July row (3:00 PM CDT, Current until 4:30 PM CDT) and the March DST change (2027-03-14, 1:00 AM CST plus 90 minutes reads 3:30 AM CDT).
- Proof that the checker can fail (the negative controls): each of these wrong displays is fed to the comparer and must be reported as a MISMATCH or UNCLAIMED: amps off by one, "per wire" missing, CST shown for CDT, a late row shown with its dynamic value, a wrong thousands separator, a wrong middle dot, a visible slot nobody claims, a missing card, a repeated card, and a page edited after it was rendered.
- Independence: `test_oracle_imports_nothing_from_the_dashboard` fails if the oracle ever imports dashboard code.

### Live run (plan 03-04, 03-VALUE-MATCH-LIVE.md)

Live run: 175 fields checked, 0 mismatches, 0 unclaimed, 0 indeterminate. The run read the real database through the dashboard's data layer, read-only, on 2026-11-30 at 04:38 UTC (Nov 29, 10:38 PM CST). It read 4 `latest_rating` rows and 12 `day_ahead_upcoming` rows and checked the overview, the History page and the Forecast page for each city at 1366 by 768. The two slots left out by name are the screen-reader announcer and the loading placeholder, and the report lists them. No mismatch was found, so no finding is filed against DATA-04 or UI-06.

Command: `cd frontend && .venv/bin/python manage.py value_match`, with `DJANGO_DEBUG=1` in front when no `DJANGO_SECRET_KEY` is set. The report is kept as 03-VALUE-MATCH-LIVE.md (the `--out` option writes it); if the dashboard changes before the report is pasted, run the command again with `--out` and update the figures here. The detail page is not part of this run; its share is listed under Pending detail-view checks.

## Criterion 2: injected faults show the documented display

Faults are injected only at the data-layer boundary, by patching `dlrcore.supabase.fetch` in automated browser tests. The real database is never changed. Each fault is shown on the overview at 1366 by 768 beside three healthy cities, asserted in the displayed words and saved as a full-page screenshot. The five tests are `FaultDisplayTests` in `frontend/homepage/test_fault_injection_browser.py`; they ran OK on 2026-11-30 (UTC) as part of plan 03-02. Screenshot paths are relative to `.planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/`.

| Fault | Injection | Documented display | Where documented | Proved by | Screenshot |
| --- | --- | --- | --- | --- | --- |
| Stale row | El Paso row 91 minutes old (`ROW_LATE_91`) | Data late, "Use normal rating", 1,825 A per wire, "Last updated 1 h 31 min ago", clock icon, caution role, no Current until, the old 2,150 A nowhere on the card | ch. 5.2 order 1 and STA-02 | `FaultDisplayTests.test_stale_row_shows_data_late_and_the_normal_rating`; earlier unit proof in `dlrcore/tests/test_states.py` (the `ROW_LATE_91` cases) and `test_wording.py` | `03-screenshots/fault-stale-row.png` |
| Fallback row | El Paso row with status fallback and reason G4 (`ROW_FALLBACK_G4`) | Normal rating in use, "At normal rating", 1,825 A per wire, the G4 reason sentence, equal icon, neutral role, none of the error colours | ch. 5.2 order 2 and STA-03 | `FaultDisplayTests.test_fallback_row_shows_normal_rating_in_use_without_error_style`; earlier proof in `homepage/tests.py` `FallbackPageTests.test_fallback_is_neutral_and_never_an_error` | `03-screenshots/fault-fallback.png` |
| Row with no status | El Paso row with the `status` field absent (`ROW_STATUS_MISSING`) | Data late on the normal rating, "Use normal rating", 1,825 A per wire, "Last updated 12 min ago", caution role | `FOUNDATION-INTERFACE.md` state code `data_late` ("a row the table cannot place") and the sentence under the ch. 5.2 table added by plan 03-02 | `FaultDisplayTests.test_missing_status_row_shows_data_late`; earlier proof in `MalformedRowTests.test_unknown_or_missing_status_is_data_late_with_normal_amps` and the wording check `RequirementsDocumentTests.test_ch_5_2_documents_a_row_the_table_cannot_place` | `03-screenshots/fault-missing-status.png` |
| Database never reached | Every read fails with no earlier success | Four Data unavailable cards and one banner, "Can't reach the rating database. No ratings have been received yet." | ch. 6.8, UI-14 and UI-15 | `FaultDisplayTests.test_database_never_reached_shows_four_unavailable_cards_and_the_never_banner`; earlier proof for one card in `DatabaseBannerTests.test_never_had_data_shows_the_never_banner_and_unavailable_cards` | `03-screenshots/fault-database-never.png` |
| Database lost after a success | One good read, then every read fails | The one database banner with the time of the last successful read; every card keeps its label and headline | ch. 6.8, UI-14 and UI-15 | `FaultDisplayTests.test_database_lost_after_success_keeps_the_cards_and_shows_the_database_banner`; earlier proof for one card in `DatabaseBannerTests.test_database_down_shows_the_database_banner` | `03-screenshots/fault-database-after-success.png` |

Plan 03-02 recorded that all five screenshots were viewed and show the named display with no address bar, host or key visible. A person reads a picture, so the report author makes the final choice of which pictures to include.

## Criterion 3: usability review

What goes here: the evidence for UI-03, UI-17 and UI-19, one sub-section each. Every figure comes from `manage.py check_results --report`, never typed by hand.

### Domain review (UI-19)

The ISO 9241 domain review (UI-19) was not run: waived by owner, 2026-11-29. No reviewer, role, review start or finding exists, and none is invented. A waived check is not passed and not met.

| Field | Value |
| --- | --- |
| Reviewer | waived by owner (2026-11-29) |
| Reviewer role | waived by owner (2026-11-29) |
| Review start | waived by owner (2026-11-29) |
| Findings | waived by owner (2026-11-29) |

Generated by `manage.py check_results --report` on 2026-11-30, from DOMAIN-REVIEW.md.

### Five-second test (UI-03)

Not run: waived by owner (2026-11-29). No tester saw the overview, so there is no count of testers who answered correctly, no per-question count and no verdict. The pre-registered bar (4 of 5 testers) was never tested. UI-03 is not met.

Generated by `manage.py check_results --report` on 2026-11-30, from USABILITY-RECORDING-SHEET.csv.

### Timed tasks and satisfaction (UI-17)

Timed tasks: not run, waived by owner (2026-11-29). No attempt, time, correct answer or failure exists, so there is no median and no verdict against the response-time bar.

Satisfaction: not run, waived by owner (2026-11-29). No rating exists, so there is no mean and no verdict against the satisfaction bar.

Repeat at 1366 by 768 (R1, reported separately): R1 not run, waived by owner (2026-11-29).

UI-17 is not met. Generated by `manage.py check_results --report` on 2026-11-30, from USABILITY-RECORDING-SHEET.csv.

## Findings by requirement ID

What goes here: one row per finding from a tester debrief, from the domain review, or from the aggregated figures. Source is T1 to T9, R1, Review or Results. Requirement ID is exactly as written in REQUIREMENTS.md (for example UI-04, with an ASCII hyphen and capital letters). Write "No findings." instead of a table if there are none.

WAIVED-BY-OWNER: no tester debriefs and no domain review took place (owner waiver of 2026-11-29, recorded under Known limits and waivers), so no findings were collected from them. This is not a result of no findings: nothing was tested. Plan 03-08 found no missed bar, so it added no row with Source Results.

## SW-F12 end to end: a new hourly row reaches the overview

The dashboard-side observation of one hourly write (03-OBSERVATION.md, plan 03-07). The bar is 300 s end to end, confirmed by the owner before the observation. The observation window ran from 2026-11-30 05:55:29 to 06:09:37 (UTC) and caught the hourly write for valid time 06:00 UTC. All 4 of 4 cities were observed, and each reached the page within the bar.

| Bar (s) | Cities observed | Result | Verdict |
| --- | --- | --- | --- |
| 300 | 4 of 4 | pass | pass |

Generated by `manage.py check_results --report` on 2026-11-30. The per-city lag below is copied from 03-OBSERVATION.md. The column "write to page (s)" runs from the row's `computed_at` to the moment the page showed it.

| city | new valid time | written (computed_at) | server read it | page showed it | write to server (s) | server to page (s) | write to page (s) | verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Austin | 2026-11-30T06:00:00+00:00 | 06:06:00 | 06:07:33 | 06:07:36 | 94 | 3 | 97 | within bar |
| Corpus Christi | 2026-11-30T06:00:00+00:00 | 06:07:10 | 06:07:33 | 06:07:36 | 24 | 3 | 27 | within bar |
| Midland | 2026-11-30T06:00:00+00:00 | 06:08:19 | 06:09:34 | 06:09:37 | 76 | 3 | 79 | within bar |
| El Paso | 2026-11-30T06:00:00+00:00 | 06:09:27 | 06:09:34 | 06:09:37 | 8 | 3 | 11 | within bar |

One hourly write is one observation, so this shows that write cycle met the bar, not that every future write will.

## ISO 9241 rows this evidence supports (SW-NF3)

SW-NF3 asks that operators interpret ratings and alerts without additional guidance, and its acceptance is the SW-F12 usability review. The rows below are the ISO 9241-11 outcomes (effectiveness, efficiency, satisfaction) and the ISO 9241-210 rows (users involved, design driven by evaluation, whole user experience) that this evidence supports. The status column repeats the status in ISO-9241-TRACEABILITY.md; the result column says what is shown so far. The owner waived the sessions and the review on 2026-11-29, so the cells that depend on them say not run and claim nothing. The cells were filled on 2026-11-30 from the tables above, which come from `manage.py check_results --report`. No row is claimed as more complete than its evidence.

| Principle | Part | Requirement IDs | Status in ISO-9241-TRACEABILITY.md | Result |
| --- | --- | --- | --- | --- |
| Effectiveness | ISO 9241-11 | UI-03 | covered | Not run (waived by owner, 2026-11-29). No tester answered the five-second questions or the timed tasks, so no effectiveness result exists. The value match (175 fields live, 0 mismatches) shows the displayed values equal their source rows. That is evidence about the display, not about testers. |
| Efficiency | ISO 9241-11 | UI-17 (response time) | gap (approved) | Not run (waived by owner, 2026-11-29). No task was timed, so there is no median against the response-time bar. The only timing evidence is the SW-F12 data lag (97, 27, 79 and 11 s write to page, against 300 s). That measures data timeliness, not how fast a person completes a task. |
| Satisfaction | ISO 9241-11 | UI-17 (satisfaction rating) | gap (approved) | Not run (waived by owner, 2026-11-29). No rating was collected, so there is no mean against the satisfaction bar. |
| Users involved throughout design and development | ISO 9241-210 | UI-03, UI-19 | partial | Not run (waived by owner, 2026-11-29). No domain review took place and no tester took part, so the row shows no user involvement and stays partial. |
| Design driven and refined by user-centred evaluation | ISO 9241-210 | UI-03 | process evidence | No findings were collected, because the review and the sessions did not run, and the findings table says so. Only automated checks (the value match and the five fault displays) are on record; nothing here comes from user evaluation. |
| Whole user experience | ISO 9241-210 | UI-03, UI-16 | partial | The overview, History and Forecast pages are reviewed in SD-3. The detail view's share is pending until dashboard-detail Phase 2 completes (D-02), so this row stays partial; it was process evidence before Phase 3. |

The Efficiency and Satisfaction rows keep the status gap (approved), which the owner approved at plan 01-03. The traceability list needs at least three gap rows, and the third is the ISA-101 Performance row.

## Pending detail-view checks (D-02)

The detail view is not built in this release. The checks below stay open by design and never block the gate.

Each line below is one check, to run when Phase 2 of the dashboard-detail workstream completes. None of them is a defect today.

PENDING-DETAIL: DET-01 weather drivers in degrees F, mph and W/m2 equal the conversion of the `city_rating` values, and show "No weather reading" with no zeros when a value is missing.

PENDING-DETAIL: DET-02 the forecast text follows `forecast_status`, with a range when a forecast exists and no number for `cold_start` or `failed`.

PENDING-DETAIL: DET-03 the history chart points equal the `city_rating` rows for 24 hours and for 7 days.

PENDING-DETAIL: DET-04 the day-ahead rows show the band, the percentage and Central Time, with the label "Planning estimate, not validated. Does not affect the current rating."

PENDING-DETAIL: DET-05 "About this rating" equals `rating_basis` character for character.

PENDING-DETAIL: DET-06 "Technical details" is collapsed by default and lists every diagnostic field.

PENDING-DETAIL: DATA-03 the detail view reads the city's `city_rating` window every 10 minutes and when a newer hour arrives.

PENDING-DETAIL: DATA-04 the detail view reads `day_ahead_upcoming` and `day_ahead_status`.

PENDING-DETAIL: UI-09 the history chart shows the normal-rating line, the shading, the gaps and the settings-change markers.

PENDING-DETAIL: UI-10 the day-ahead outlook is kept separate from the history chart.

PENDING-DETAIL: the value match is extended to the detail page and run again, live and on the fixture twin.

PENDING-DETAIL: task 3 ("Open El Paso's details and come back.") is repeated on the real detail view instead of the History page.

PENDING-DETAIL: the keyboard walk is run again over the detail view (OVR-03, UI-16).

PENDING-DETAIL: the Whole user experience row of ISO-9241-TRACEABILITY.md is reviewed again with the detail view in scope, and moves from partial only if that review supports it.

## Known limits and waivers

Each limit has its reason and who accepted it. A bar that is missed after the sessions is written here as missed, with a finding against its requirement ID; plan 03-08 adds it.

Bars missed: none. `manage.py check_results` on 2026-11-30 reports no failed verdict: the live value match and the SW-F12 lag pass, and the three usability verdicts are waived, which is neither a pass nor a miss. Criterion 3 is not claimed as met.

- OWNER-WAIVER: 2026-11-29 | UI-03, UI-17, UI-19 | The owner waived the human usability work on 2026-11-29 ("we don't need testers and reviewers"): the five-second test (UI-03), the timed tasks and the satisfaction rating (UI-17) and the ISO 9241 domain review (UI-19) were not run, by the owner's decision and not because of any result. Their results read "not run (waived by owner)". A waived check is not passed and not met, and criterion 3 is not claimed as met. No tester session, rating, time, reviewer or finding exists, and none is invented. No bar line was changed by the waiver. check_results reports these checks as waived and exits 4 (complete with waivers) once everything else is complete, never 0. The waiver can be withdrawn: remove this line and the waiver markers in DOMAIN-REVIEW.md, USABILITY-RECORDING-SHEET.csv and the findings section below, then run the sessions. The T&E Software-section skeleton (D-11) and the hourly observation (SW-F12) were not part of this waiver: the observation was recorded on 2026-11-30 (see its section), and the skeleton has its own record on the next line.
- OWNER-NO-SKELETON: 2026-11-30 | The owner said "go without" the T&E Software-section skeleton, so 03-TE-SKELETON.md will not be provided and none is written. This document is not laid out against it: the Paste map lists generic paste-ready tables, one per criterion, and the owner maps them into the T&E report. The record is the owner's decision and not a result. check_results reads a missing skeleton as complete only because of this line, shows it as waived, and exits 4 at best, never 0. To withdraw it, remove this line and supply 03-TE-SKELETON.md.
- Dependency waiver (D-01). The ROADMAP says Phase 3 depends on the last phase of the dashboard-detail workstream. That dependency is unmet: 0 of 2 phases complete on 2026-11-30. The owner waived it on 2026-11-30, so Phase 3 runs on the overview, the History page and the Forecast page. The detail view's share of criterion 1 and criterion 3 is listed under Pending detail-view checks and does not block the gate (D-02). The waiver is deliberate and reversible: the detail view's share is added later without redoing these results.
- Task 3 lands on the History page. "Open El Paso's details and come back." opens the History page for El Paso, which says "Rating history is not available on this page yet.", because the detail view is not built. A tester finding about it is filed against OVR-03 or DET-03, and the task wording is not changed.
- Cards may grow taller when a state changes (WR-01 and WR-02, owner-accepted Phase 2 limits). Testers may notice; any finding is filed against UI-04 and not fixed in Phase 3.
- A Data unavailable city is counted in the summary line but not named (WR-03, an owner-accepted Phase 2 limit). Any finding is filed against OVR-02.
- The five-second view measures the summary line plus the cards. The summary line names cities by state, for example "Data late: El Paso" and "Below normal: Corpus Christi", so a tester can read some answers off that line. The UI-03 figure is therefore the result of the whole overview, not of the cards alone.
- Headed Chrome in `--kiosk` mode was not exercised in automation; the checks ran headless. The facilitator's dry run in USABILITY-PROTOCOL.md covers it.
- Browser: sessions run in Chrome. If the runner has to use Chromium (`--browser chromium`), that is recorded per tester in the `browser` column of the recording sheet.
- Five testers make every figure descriptive, not statistical. The results are stated as x of 5 and out of N attempts.
- The satisfaction rating is a single item on a 1 to 5 scale (an assumption recorded in the research, A5), not a validated questionnaire.
- The end-to-end lag bar (SW-F12) is decided by the owner at plan 03-07. The decision of D-12 was one 2-minute refresh, but a correct system can take about 240 seconds (server cache plus the page's own refresh), so a correct system can exceed a 2-minute figure. The lag bar is fixed before the observation, not after.
- The live value match covers one run (2026-11-30). It reads the live database at that moment, so it shows that those rows render correctly, not that every future row will.
