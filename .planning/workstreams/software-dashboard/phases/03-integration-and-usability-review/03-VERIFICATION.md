---
phase: 03-integration-and-usability-review
verified: 2026-11-30T19:00:00Z
status: gaps_found
score: 3/4 must-haves verified
covered_files:
  - ".planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-01-PLAN.md"
  - ".planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-01-SUMMARY.md"
  - ".planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-02-PLAN.md"
  - ".planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-02-SUMMARY.md"
  - ".planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-03-PLAN.md"
  - ".planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-03-SUMMARY.md"
  - ".planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-04-PLAN.md"
  - ".planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-04-SUMMARY.md"
  - ".planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-05-PLAN.md"
  - ".planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-05-SUMMARY.md"
  - ".planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-06-PLAN.md"
  - ".planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-06-SUMMARY.md"
  - ".planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-07-PLAN.md"
  - ".planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-07-SUMMARY.md"
  - ".planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-08-PLAN.md"
  - ".planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-08-SUMMARY.md"
  - "frontend/dlrcore/management/commands/check_results.py"
  - "frontend/dlrcore/management/commands/observe_refresh.py"
  - "frontend/dlrcore/management/commands/usability_session.py"
  - "frontend/dlrcore/management/commands/value_match.py"
  - "frontend/dlrcore/tests/liveserver.py"
  - "frontend/dlrcore/tests/observation.py"
  - "frontend/dlrcore/tests/usability_fixtures.py"
  - "frontend/dlrcore/tests/usability_results.py"
  - "frontend/dlrcore/tests/valuematch.py"
  - "frontend/homepage/test_fault_injection_browser.py"
covered_digest: "v3:sha256:60e08fbc88abd40f2c5a0f221b8f01169defe72afcd9f5576520f8209c726fc6"
behavior_unverified: 0
overrides_applied: 0
gaps:
  - truth: "The five-second test (UI-03) and the ISO 9241 usability review are run with recorded results: task success out of N attempts, the operator response time against a numeric bar, each finding filed against a requirement ID (ROADMAP SC 3)"
    status: failed
    reason: "Not run. The owner waived the human usability work on 2026-11-29 (no testers, no domain reviewer). No five-second answers, timed tasks, satisfaction ratings, domain review or findings exist. A waived check is not a passed check. UI-03, UI-17 and UI-19 are deferred, not met."
    artifacts:
      - path: ".planning/workstreams/software-dashboard/docs/USABILITY-RECORDING-SHEET.csv"
        issue: "All six rows (T1 to T5, R1) are WAIVED-BY-OWNER with empty result cells"
      - path: ".planning/workstreams/software-dashboard/docs/DOMAIN-REVIEW.md"
        issue: "Reviewer, role, start time and findings all read 'not run (waived by owner)'"
      - path: ".planning/workstreams/software-dashboard/docs/TEST-RESULTS.md"
        issue: "Criterion 3 sections read 'not run, waived by owner'; findings table replaced by WAIVED-BY-OWNER line"
    missing:
      - "Five-second test with at least four of five non-technical testers answering all three questions correctly (BAR-UI03-MIN-CORRECT: 4)"
      - "Timed tasks (median at most 10 s) and satisfaction (mean at least 4.0) from five testers, plus the 1366 by 768 repeat (R1)"
      - "Domain review dated before the first session, every finding filed against a requirement ID"
      - "To withdraw the waiver: remove the OWNER-WAIVER line and the waiver markers in DOMAIN-REVIEW.md, USABILITY-RECORDING-SHEET.csv and the findings section, then run the sessions as USABILITY-PROTOCOL.md says"
deferred: []
---

# Phase 3: Integration and usability review Verification Report

**Phase Goal:** The course test plan for the dashboard is run and recorded: displayed values match their source rows, injected faults produce the documented fail-safe display, and operators interpret ratings and alerts without guidance.
**Verified:** 2026-11-30
**Status:** gaps_found
**Re-verification:** No, initial verification

## Why gaps_found and not human_needed or passed

Criterion 3 and the "operators interpret ratings and alerts without guidance" half of the goal are not achieved. The owner waived the human work on 2026-11-29, so there is no pending human step to wait on; a `human_needed` status would imply someone is about to run the sessions. A `passed` status would be false. No `overrides:` entry is recorded, and none is added here, because an override would count the criterion as passed and the owner's own record says it is "not met". The honest status is `gaps_found`, with the gap carried as an owner-waived deferral. The orchestrator should treat it as an accepted, documented deferral (not as a closure-plan gap) unless the owner withdraws the waiver. Phase 3 is the last phase in the milestone, so there is no later phase to defer it to (Step 9b found no match).

## Goal Achievement

### Observable Truths (ROADMAP success criteria)

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | A script compares every displayed value with its source row and reports zero mismatches in value, unit label and timezone label | VERIFIED | `value_match` command and `valuematch.py` oracle exist. `03-VALUE-MATCH-LIVE.md`: Source live, Mismatches 0, Unclaimed 0, Indeterminate 0, Fields checked 175 over overview, History and Forecast for four cities; unit labels ("A per wire", "%") and CST labels appear in the compared rows. Fixture twin `dlrcore.tests.test_valuematch` ran in this verification: OK (part of 270 tests, 0 failures, no skips reported). Limit: one live run on 2026-11-30 04:38 UTC; I did not re-run it live (needs the real key). Detail view not covered (waived dependency, D-01/D-02). |
| 2 | Injected faults (stale row, fallback, missing status, unreachable database) each produce the documented display | VERIFIED | `homepage/test_fault_injection_browser.py` `FaultDisplayTests` (five tests) pass in this run. Five screenshots exist in `03-screenshots/`; I viewed `fault-missing-status.png` (El Paso: Data late, "Use normal rating", 1,825 A per wire, "Last updated 12 min ago") and `fault-database-never.png` (red banner "Can't reach the rating database. No ratings have been received yet.", four Data unavailable cards). Faults are injected by patching `dlrcore.supabase.fetch`; the database is never written. |
| 3 | The five-second test (UI-03) and the ISO 9241 usability review are run with recorded results | FAILED (owner-waived) | Not run. All recording-sheet rows WAIVED-BY-OWNER; DOMAIN-REVIEW.md "not run". `manage.py check_results` offline: verdicts UI-03 waived, response time waived, satisfaction waived; exit 4. The infrastructure to run them exists (fixtures A and B, DEBUG-only `usability_session`, protocol, recording sheet, gate, pre-registered bars), but no result does. |
| 4 | The dashboard results are ready to replace the placeholders in the T&E report's Software section | VERIFIED (qualified) | `.planning/workstreams/software-dashboard/docs/TEST-RESULTS.md` (212 lines) holds a Paste map with one generic paste-ready table or section per criterion, each stating the command and date. No result marker remains except the intended PENDING-DETAIL lines. Qualifier: the owner chose "go without" the T&E skeleton on 2026-11-30 (OWNER-NO-SKELETON), so the tables are not laid out against the T&E placeholders; the owner maps them. The document truthfully reports criterion 3 as not run, so "ready" means ready to paste with that gap stated, not ready to claim usability met. |

**Score:** 3/4 truths verified (0 present, behavior-unverified)

### Owner decisions honored and reported

| Decision | How the evidence reflects it |
| --- | --- |
| 2026-11-29 waiver of UI-03, UI-17, UI-19 | Recorded as OWNER-WAIVER in TEST-RESULTS.md; sheet and review marked WAIVED-BY-OWNER; no result invented; gate exits 4, never 0. Reported here as not met. |
| 2026-11-30 "go without" the T&E skeleton | OWNER-NO-SKELETON record present; no 03-TE-SKELETON.md exists in the phase directory (confirmed); generic paste tables instead. |
| Lag bar 300 s (D-12 said 120 s) | `BAR-LAG-S: 300` and `BAR-STATUS: confirmed`. `git log -G BAR-` shows the bars commit `2c44a9e` at 2026-11-29T23:54:38-06:00 (05:54:38Z); the observation window starts 05:55:29Z, so the bar was frozen before the observation (by 51 s, strictly earlier). Observed lags 97, 27, 79, 11 s, all under 300 s; they would also have passed 120 s. |

### Required Artifacts

| Artifact | Expected | Status | Details |
| --- | --- | --- | --- |
| `frontend/dlrcore/tests/valuematch.py` | Independent oracle, slot collector, comparer | VERIFIED | Present; AST independence test passes |
| `frontend/dlrcore/management/commands/value_match.py` | Runnable live value-match command | VERIFIED | Present; produced 03-VALUE-MATCH-LIVE.md |
| `frontend/dlrcore/management/commands/observe_refresh.py` | SW-F12 dashboard-side observation | VERIFIED | Present; produced 03-OBSERVATION.md |
| `frontend/dlrcore/management/commands/usability_session.py` | DEBUG-only fixture runner | VERIFIED | Refuses unless `settings.DEBUG` (line 71) |
| `frontend/dlrcore/management/commands/check_results.py` and `tests/usability_results.py` | Criterion 3 gate with waiver and bar-date logic | VERIFIED | Runs; exit 4 on real documents |
| `frontend/homepage/test_fault_injection_browser.py` | Five fault tests | VERIFIED | Pass |
| `03-screenshots/` | Five fault shots, four fixture shots | VERIFIED | Nine PNGs present; two viewed |
| `docs/TEST-RESULTS.md`, `DOMAIN-REVIEW.md`, `USABILITY-PROTOCOL.md`, `USABILITY-RECORDING-SHEET.csv` | Results, review record, protocol, sheet | VERIFIED as documents; results for UI-03/17/19 absent by waiver | See criterion 3 |

Note: the task brief names `docs/TEST-RESULTS.md`; the file is at `.planning/workstreams/software-dashboard/docs/TEST-RESULTS.md` (D-11), not a top-level `docs/` path.

### Key Link Verification

| From | To | Via | Status | Details |
| --- | --- | --- | --- | --- |
| `check_results` | TEST-RESULTS.md bars, sheet, review, live and observation reports | `usability_results.evaluate` | WIRED | Command output reads all of them and reports their verdicts |
| `value_match` | `dlrcore.datalayer` / live database | read-only fetch | WIRED | Report shows 4 `latest_rating` and 12 `day_ahead_upcoming` rows read |
| Fault tests | `dlrcore.supabase.fetch` | patch at the boundary | WIRED | Tests pass and screenshots match |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| --- | --- | --- | --- | --- |
| 03-VALUE-MATCH-LIVE.md | displayed vs expected | rendered pages vs live rows via independent oracle | Yes (live run) | FLOWING |
| 03-OBSERVATION.md | computed_at vs page-seen time | live hourly row | Yes (4 of 4 cities, per-city timestamps) | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| --- | --- | --- | --- |
| Gate reports waived state, never 0 | `manage.py check_results` (offline prefix) | exit 4, "complete with waivers, not met: UI-03, UI-17, UI-19, T&E skeleton" | PASS |
| Fault display, value-match twin, gate and doc tests | `manage.py test homepage.test_fault_injection_browser dlrcore.tests.test_valuematch dlrcore.tests.test_usability_results dlrcore.tests.test_phase3_docs` | 270 tests OK | PASS |
| Full suite | run once by the orchestrator | 891 tests OK (not re-run) | PASS (reported, not re-run) |

### Probe Execution

SKIPPED: no probe scripts declared by the phase.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| --- | --- | --- | --- | --- |
| UI-03 | 03-03, 03-05, 03-06, 03-07, 03-08 | Passes the five-second test with non-technical testers | NOT MET (owner-waived, deferred) | Fixtures and runner built; no tester ran. REQUIREMENTS.md box correctly left unchecked. |
| UI-17 | 03-03, 03-05, 03-06, 03-07, 03-08 | Satisfaction and response time recorded against a bar set before the test | NOT MET (owner-waived, deferred) | Bars pre-registered and committed before any session; no sessions, so no records. Box correctly unchecked. |
| UI-19 | 03-05, 03-06, 03-07, 03-08 | Domain user reviews the overview before the Phase 3 test; findings filed against requirement IDs | NOT MET (owner-waived, deferred) | DOMAIN-REVIEW.md "not run". Box correctly unchecked. |
| SW-F12 (PRD) | 03-01, 03-02, 03-04, 03-06, 03-07, 03-08 | End-to-end propagation check and ISO 9241 usability review | PARTIAL | Dashboard-side propagation observed (4 of 4 cities under 300 s) and value match and faults done. The "weather input to rating" cross-team half is out of scope by D-12, and the usability-review half is waived. |
| SW-NF3 (PRD) | 03-05, 03-06, 03-07, 03-08 | Operators interpret ratings and alerts without guidance; acceptance is the SW-F12 review | NOT MET | Acceptance depends on the waived review; TEST-RESULTS.md ISO rows say "not run" and claim nothing. |

SW-F12 and SW-NF3 are PRD IDs (`docs/frontend/PRD.md` lines 88 and 94) and are not in REQUIREMENTS.md, as the brief said. Orphaned requirements: none found; every ID in the phase header appears in at least one plan's `requirements:` field (UI-03 and UI-17 in 03-03, 03-05 to 03-08; UI-19 in 03-05 to 03-08; SW-F12 in 03-01, 03-02, 03-04, 03-06 to 03-08; SW-NF3 in 03-05 to 03-08).

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| --- | --- | --- | --- | --- |
| Phase-modified code and docs | n/a | TBD, FIXME, XXX markers | none | grep found none |
| `docs/USABILITY-PROTOCOL.md` | 54, 128 | Stale wording: says rows are "marked PENDING-HUMAN" but rows now read WAIVED-BY-OWNER | Info | Protocol text does not match the waived sheet; harmless but confusing |
| `docs/frontend/PRD.md` | 88 | SW-F12 status still "Not started" | Info | Stale status in the PRD; not changed by this phase |
| `03-REVIEW.md` IN-01 to IN-04 | n/a | Four Info findings left unfixed (dead timing code, redundant aliases, silent extra CSV cells, "Source: live" label asserted by operator) | Info | Out of scope of the fix run; none affects a verdict. IN-04 means the "live" label on the value-match report is the operator's assertion. |

Code review: 2 critical and 5 warning findings were all fixed (03-REVIEW-FIX.md, commits 94dba3f to 798486f) and the gate tests covering them pass in this run. The fixer flagged the sane-range choices in `validate_bars` (WR-03) and the "at least 4 of 5 successes per timed task" rule (WR-02, derived from the UI-03 bar rather than a new pre-registered bar) for owner confirmation. These only matter if sessions are run later.

### Human Verification Required

None queued. The human work was waived, not deferred to a person. If the owner withdraws the waiver, the items are those listed under `gaps.missing` above.

### Gaps Summary

One gap: success criterion 3. UI-03, UI-17 and UI-19 were not run because the owner waived the testers and the domain reviewer on 2026-11-29. The evidence is honest about this (the results document, the review record, the recording sheet and the gate all say "not run, waived by owner" and exit 4, never 0), so nothing is falsely claimed. But the phase goal's last clause, that operators interpret ratings and alerts without guidance, has no evidence behind it, and SW-NF3 cannot be accepted. Criteria 1, 2 and 4 are achieved: zero mismatches over 175 live fields, five injected faults showing the documented display, and a results document ready to paste with generic tables. Two further limits to carry into the T&E report: the live value match is a single run on one day's rows, and the detail view's share of criterion 1 and 3 is pending (14 PENDING-DETAIL items) under the dependency waiver D-01.

---

_Verified: 2026-11-30_
_Verifier: Claude (gsd-verifier)_
