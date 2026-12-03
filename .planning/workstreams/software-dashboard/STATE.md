---
gsd_state_version: "1.0"
current_phase: 3
current_phase_name: Integration and usability review
status: verifying
stopped_at: Phase 04 complete, ready to verify Phase 3
last_updated: "2026-12-01T03:39:20.754Z"
last_activity: 2026-11-30
last_activity_desc: Phase 04 complete, transitioned to Phase 3
state_head: 4c65cb40f38b9ebd00a383928ed02775b8529598
progress:
  total_phases: 4
  completed_phases: 2
  total_plans: 31
  completed_plans: 31
  percent: 67
milestone_name: Operator Dashboard
milestone: null
---

# Project State

## Project Reference

See: .planning/PROJECT.md and this workstream's
.planning/workstreams/software-dashboard/REQUIREMENTS.md (defined 2026-11-11)

**Core value:** A grid operator who does not know the system can tell, in five seconds, which
city lines are rated above or below normal, which are on their normal rating, and which have late
data, and a late or untrusted dynamic rating never looks current.
**Current focus:** Phase 04 — UI polish

## Current Position

Phase: 3 — Integration and usability review
Plan: 8
Status: Phase complete — ready for verification
Last activity: 2026-11-30 — Phase 04 complete, transitioned to Phase 3

Progress: [███████░░░] 67%

## Accumulated Context

### Roadmap Evolution

- 2026-11-30: Phase 4 added: UI polish (owner request; presentation-ready look while every UI requirement stays met)

### Decisions

- 2026-11-11: Card headline is the percentage against the normal rating, with amps beneath; MW
  only in Technical details (Data Science owner).
- 2026-11-11: Grid-study (PSS/E) results are a deferred requirement, DEF-01 (Data Science owner).
- 2026-11-16: DEF-01 unblocked. The Data Science owner exposed the view `latest_grid_study` to the dashboard's key (the result tables stay private) and 19 real PSS/E runs exist. Still deferred from the first release; values are preliminary.
- 2026-11-28: DEF-01 blockers cleared for both solvers. The Data Science owner replaced the view `latest_grid_study` (migration `20261126200000_latest_grid_study_per_solver.sql`); it returns the newest complete result per city per solver (`psse` and `pandapower`, at most 8 rows), so a reader filters on `solver`. pandapower rows refresh hourly; PSS/E rows are stale while that job is paused. Still deferred from the first release; values are preliminary.
- 2026-11-11: Primary screen is a desk monitor; phone layout not required (Data Science owner).
- 2026-11-25: Framework is Django (server-rendered), as built in `frontend/`; settles Q6 framework
  and PRD OD-11 (owner).
- 2026-11-25: Data access is hybrid: Django renders on the server, and a small browser script keeps
  each card's age counting, turns it to Data late at 90 minutes when the database is unreachable,
  and refreshes values in place. Replaces OD-2's browser polling; ch. 7 to be restated in Phase 1
  (owner; grounding/findings.md D1).
- 2026-11-25: Work split in two workstreams: this one (foundation, overview, integration and
  usability review) and `dashboard-detail` (Allie: the per-city detail view). The detail view is
  its own Django app; the shared data layer and browser script stay here (owner).
- 2026-11-25: ISO 9241 is made explicit: Phase 1 writes a traceability list from the standard's
  principles to requirement IDs (PRD SW-F11); Phase 3 runs the usability review (PRD SW-F12).
- [Phase 01]: timed_out is true only for the read that itself performed a timed-out request; reads inside the back-off report never_had_data with timed_out false — First render shows Loading, the script's follow-up fetch shows Data unavailable (RESEARCH Open Question 1)
- [Phase 01]: Any exception from the upstream fetch is a failed read: back-off recorded, lock released, pages never raise — SW-NF1 fail-safe outranks surfacing a programming error as a 500
- [Phase 01]: SUPABASE_KEY removed; only SUPABASE_PUBLISHABLE_KEY is read and a missing key stops start-up — Findings D4, SW-NF6; owner should check the host environment before deploying
- [Phase 01]: Data layer freshness and back-off use the monotonic clock with cache entries stored without expiry — LocMemCache expiry uses the wall clock, so a server clock step must not change caching or ages
- [Phase 01]: Plan 01-02: playwright 1.65.2 and greenlet 3.5.6 pinned and installed only after owner reply approved (2026-11-26); Playwright is the single browser-test tool, Selenium removed (D-10) — Both packages were flagged on registry-metadata gaps; a blocking-human checkpoint gated the only install task
- [Phase 01]: Plan 01-02: old SECRET_KEY literal and db.sqlite3 stay in git history after untracking; accepted because the dashboard uses no sessions or signed data — Rewriting history would change every commit hash; no key rotation needed
- [Phase 01]: 01-04: age_text is fixed text only (no row, Data unavailable); the page composes the age from age_prefix and age_s — 01-07's script contract reads 'age_text when set'; 01-01's thin version had put a phrase there
- [Phase 01]: 01-04: a row the ch. 5.2 table cannot place shows Data late with the normal rating, or Data unavailable with no amps when the normal rating is unknown; the code EXHAUSTED counts like exhausted true — RESEARCH Open Question 2 as recommended; COLUMN-GUIDE ch. 3 documents EXHAUSTED with a plain reason
- [Phase 01]: Gap decision (D-14): owner approved G-A (UI-17, SD-3), G-B (UI-18, moved from SD-3 to SD-1) and G-C (UI-19, SD-3); plan 01-08 applies them — Owner replied go with recommended on 2026-11-26; Phase 1 already builds the G-B behaviour (5 s page, 10 s refresh starting thresholds)
- [Phase 01]: Edition choice: 2025 editions of ISO 9241-112 and ISO 9241-171 are cited, older editions in a footnote — Owner accepted the default; principle names are the same either way
- [Phase 01]: Sleep decision: option-conservative. When the page becomes visible again and its immediate refresh fails, show every card as Data late until a refresh succeeds — A late rating never looks current after sleep (project first safety rule); cost is extra Data late marking during a server outage. Plan 01-07 implements it
- [Phase 01]: 01-05: the headline placeholder bar sits beside p.headline in div.headline-row (not inside it) so the script can set the headline slot's text without deleting it — Keeps the DOM contract hook names unchanged for plan 01-07
- [Phase 01]: 01-05: Loading shows only when the first database read itself timed out with nothing cached; a fast failure is Data unavailable with the never-had-data banner — RESEARCH Open Question 1 as resolved in the plan; the script's immediate fetch handles the Loading case
- [Phase 01]: Forecast aged lead time is rounded up to whole minutes (plan 01-06) — The database rounds lead_minutes up; flooring showed one minute less than the database a millisecond after load
- [Phase 01]: Committed-secret scan matches the generated key shape in every tracked file, not the bare insecure prefix (plan 01-06) — Tracked planning documents and test_settings.py name the prefix in prose; a bare scan fails on a clean repository
- [Phase 01]: Forecast page shows the database banner when a snapshot exists and the last read failed, the never-had-data banner when nothing was read (plan 01-06) — Matches UI-SPEC E6 error row; loaded-at line appears with the table only
- [Phase 01]: 01-07: owner's sleep decision option-conservative implemented in live.js: a failed refresh started on return (visibilitychange visible or pageshow persisted) marks every card Data late until a refresh succeeds; covered by SleepChoiceTests
- [Phase 01]: 01-07: only an answer with late_in_s above 0 restores a fresh card state; an answer that is still late changes no state and announces nothing
- [Phase 01]: 01-08: owner's approved gaps applied: UI-17 and UI-19 in ch. 6.2 on the Phase 3 Requirements line, UI-18 in ch. 6.8 on the Phase 1 line with 5 s page and 10 s refresh thresholds; all three marked gap (approved) in the traceability list — D-14 and 01-03-SUMMARY; Phase 1 verification must cover UI-18 with a stated-time test
- [Phase 01]: 01-08: ch. 7 restated for server reads through one shared cache plus a browser script (OD-2); UI-14 banner sentences are tested against the rendered banner partial; Residual risks records the conservative sleep decision as implemented — ROADMAP success criterion 7 and D-09; test_docs.py keeps the text tied to datalayer.LATEST_SELECT and _banner.html
- [Phase 01]: FOUNDATION-INTERFACE.md field tables are tested both ways against build_payload: the document cannot omit a payload key or name one the code does not produce — The schema 1 JSON shape is the costly-to-reverse contract dashboard-detail builds against (D-01)
- [Phase 01]: base.html has no head block; the interface document records the stop-gap (a link element at the top of the content block) and that an additive head block is requested through software-dashboard, instead of editing base.html in a documentation plan — dashboard-detail needs a second stylesheet and the shell does not offer a place for one
- [Phase 01]: 01-10: MAGNITUDE_LIMIT is 10**9 (either sign); a number at or beyond it counts as missing in the state rules and formatters, so an extreme rating gives Data late with the normal rating and an extreme normal rating gives Data unavailable (ok) or Normal rating in use (fallback) — Gap truth 8 (WR-03): below the limit Decimal quantize at 28 digits and float arithmetic cannot overflow; 999,999,999 A still formats
- [Phase 01]: 01-10: failures are contained where they happen: payload._city_entry falls back to decide_state(key, None, ...) for one city and _outlook_rows drops one forecast row; each logs one warning with the exception type and city key only, never a row value — SW-NF1: one bad row must not change another city's status, state or display strings; T-01-27 forbids row values in logs
- [Phase 01]: Total 3.5 s deadline (SUPABASE_DEADLINE_S) via a daemon worker joined with a timeout in supabase.fetch, not a tighter timeout tuple; SUPABASE_TIMEOUT is (3.05, 3.0) — requests applies its read timeout per receive and its connect timeout skips the name lookup, so only a deadline on the whole call bounds a page to UI-18's 5 s; abandoned workers touch no state and the 60 s back-off limits them to one new request per endpoint per minute
- [Phase 01]: UI-13 wording now names the page's 3.5-second database wait; UI-18's 5 s page and 10 s refresh thresholds are unchanged — Orchestrator gap decision 2: enforce the threshold in code, do not restate it
- [Phase 01]: 01-12: a Loading card whose first fetch fails shows the server's Data unavailable entry (dlr-unavailable-payload, embedded on every live page) under the existing never-had-data banner, never the last-successful-update banner — WR-04: the page never showed a rating, so no earlier update can be claimed; no new banner copy keeps UI-14 text unchanged
- [Phase 01]: 01-12: live.js reschedules its ticker in finally, skips one failing card per pass, and runs the initial payload and every answer through one validPayload check that also requires an entry for every card on the page; a rejected initial payload means an immediate fetch — WR-02, FRESH-02: one exception or malformed payload must never leave a stale card looking current
- [Phase 02]: 02-02: axe-core 4.14.1 vendored from the npm registry tarball, hash-checked against sri-history.json at GitHub tag v4.14.1 (release has no asset); owner approved (D-19)
- [Phase 02]: 02-03: summary block holds orders and words as data in payload.SUMMARY (fresh lists per payload); summary_lines counts with Counter and returns two empty lines for a malformed summary
- [Phase 02]: 02-03: CITY_SLUGS, slug_for_key and key_for_slug in dlrcore.states are the one slug map (D-01); the badge lives in _state_badge.html shared by panel and overview card
- [Phase 2]: 02-04: city_redirect is a function view answering 302 for every slug (unknown goes to /), so a bad slug never yields 404 or 410
- [Phase 02]: 02-05: a late card keeps its Provisional badge (showLate passes entry.is_provisional) and shows no until time
- [Phase 02]: 02-05: the summary recount reads each card's data-state, and takes label words from the newest valid payload summary, else the unavailable payload's, else blanks both lines
- [Phase 02]: 02-07: the Data unavailable card is the tallest overview content (755 px of 768 at 1366x768); layout fixed with existing space tokens only (card padding-block, summary margin, three gaps)
- [Phase 02]: 02-07: incomplete axe rule ids are reported through logging, not print (test_hygiene forbids print in non-tests.py modules)
- [Phase 03]: 03-02: the display of a row the ch. 5.2 table cannot place (unknown or missing status) is documented in one paragraph under the ch. 5.2 table, pinned by test_docs.py; no behaviour change
- [Phase 03]: Usability fixtures are served only by the DEBUG-only management command usability_session; no route, view, template or setting exists for them (03-03)
- [Phase 03]: Fixture valid_time is launch minus the row age, so every tester sees identical states and ages count up; answer keys derive from build_payload (03-03)
- [Phase 03]: 03-04: a failed or empty read of either table is no observation (returncode 2), never a Forecast pass
- [Phase 03]: 03-04: observation lags are rounded up in seconds; a lag equal to the bar is within it, one second more is over
- [Phase 03]: Exactly five valid T rows decide UI-03 and UI-17; a sixth valid row is invalid until extras are marked discarded.
- [Phase 03]: check_results exits 1 while any human, results or invalid item is open, 3 for a recorded missed bar, 0 only when every bar is met; verdicts not run or invalid never close the gate.
- [Phase 03]: Pre-registered bars stay at status proposed with BAR-LAG-S 120 per D-12; owner confirms both and decides 300 s at plan 03-07.
- [Phase 03]: 03-06: Whole user experience is set to partial in ISO-9241-TRACEABILITY.md (D-02 assumed it already was; it was process evidence). partial is in the fixed vocabulary and matches D-02, and the row names the missing detail-view share
- [Phase 03]: 03-06: the five-second view measures the summary line plus the cards, and headed Chrome --kiosk is covered by the facilitator dry run rather than automation; both stated in USABILITY-PROTOCOL.md and TEST-RESULTS.md Known limits
- [Phase 03]: D-13 human sessions waived by owner 2026-11-29; UI-03, UI-17, UI-19 deferred, not met
- [Phase 03]: Lag bar set to 300 s end to end (option-300), confirmed by the owner 2026-11-29 in commit 2c44a9e
- [Phase 03]: 03-08: owner went without the T&E skeleton (2026-11-30); OWNER-NO-SKELETON record accepted by check_results, exit 4 at best, generic Paste map instead
- [Phase 04]: 04-01: selected nav segment keeps its 1px --color-border edge (3.10 to 1 on --neutral-bg); system blue confined to focus ring and current-nav underline
- [Phase 04]: A3: 12px card corner kept; no height fallback needed (largest bottom 737.59 of 752)
- [Phase 04]: 04-03: overflow hidden kept on .table-wrap from 768px; the widest content (999,999,999 A in all amp columns, 12:00 PM CST label) never overflowed at 768, 1024, 1280, 1366 or 1920, so the overflow-x auto fallback was not needed
- [Phase 04]: 04-03: each .city-panel role rule declares only border-top-color with its own edge token, so the History band follows data-role from live.js with no script edit and no error token reaches a panel

### Blockers/Concerns

- Open questions Q1 to Q9 in docs/DASHBOARD-REQUIREMENTS.md ch. 11; Q1 (short estimate label)
  and Q9 (store the percentage as a column) need the Data Science owner. Phase 2 shipped the
  fixed estimate label (D-10) and the browser-side percentage regardless; a "no" on Q1 swaps
  `ESTIMATE_LABEL` for an expandable full text.
- [Phase 2] Accepted limits a Phase 3 tester could notice: cards grow taller when a state changes
  at 1100 to 1366 px (WR-01/02), and a Data unavailable city is counted but not named (WR-03).
- [Phase 2] `live.js` is 25.3 kB against its 26 kB cap; any new script feature must trim or raise
  the cap.
- [Phase 2] Code review WR-04 (untested Phase 1 guard for `late_in_s` 0) is still open.

## Session

**Last session:** 2026-11-30T22:04:27.608Z
**Stopped at:** Phase 04 complete, ready to verify Phase 3
**Resume file:** None

## Performance Metrics

| Plan | Duration | Tasks | Files |
|------|----------|-------|-------|
| Phase 01 P01 | 8 min | 3 tasks | 16 files |
| Phase 01 P02 | 8 min active | 3 tasks | 16 files |
| Phase 01 P04 | 8 min | 3 tasks | 9 files |
| Phase 01 P03 | 1 session (checkpoint) | 3 tasks | 2 files |
| Phase 01 P05 | 12 min | 3 tasks | 8 files |
| Phase 01 P06 | 8 min | 3 tasks | 9 files |
| Phase 01 P07 | 16min | 3 tasks | 4 files |
| Phase 01 P08 | 5min | 3 tasks | 6 files |
| Phase 01 P09 | 11 min | 3 tasks | 4 files |
| Phase 01 P10 | 25 min | 3 tasks | 5 files |
| Phase 01 P11 | 30 min | 3 tasks | 9 files |
| Phase 01 P12 | 11 min | 3 tasks | 9 files |
| Phase 02 P01 | 15 min | 2 tasks | 5 files |
| Phase 02 P02 | 8min | 3 tasks | 6 files |
| Phase 02 P03 | 25 min | 3 tasks | 11 files |
| Phase 2 P02-04 | 40min | 3 tasks | 8 files |
| Phase 02 P05 | 55 min | 2 tasks | 5 files |
| Phase 02 P06 | 6min | 3 tasks | 5 files |
| Phase 02 P07 | unmeasured (usage-limit interruption) | 3 tasks | 2 files |
| Phase 03 P02 | 12 min | 3 tasks | 8 files |
| Phase 03 P03 | 6 min | 2 tasks | 9 files |
| Phase 03 P04 | 40min | 3 tasks | 5 files |
| Phase 03 P05 | 19 min | 3 tasks | 5 files |
| Phase 03 P06 | 16 min | 3 tasks | 5 files |
| Phase 03 P07 | 120min | 3 tasks | 8 files |
| Phase 03 P08 | 35min | 2 tasks | 5 files |
| Phase 04 P01 | 11 min | 2 tasks | 5 files |
| Phase 04 P02 | 14min | 2 tasks | 3 files |
| Phase 04 P03 | 11min | 2 tasks | 3 files |
| Phase 04-ui-polish P04 | 25min | 3 tasks | 40 files |
