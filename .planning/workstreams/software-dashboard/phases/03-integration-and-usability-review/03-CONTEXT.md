# Phase 3: Integration and usability review - Context

**Gathered:** 2026-11-30
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 3 runs the course test plan for the dashboard and records the results. It delivers:

- a script that compares every displayed value with its source row (success criterion 1);
- injected-fault checks that each fault produces the documented fail-safe display (criterion 2);
- the five-second test (UI-03), the ISO 9241 usability review with recorded satisfaction and response time (UI-17), and the domain-user design review before it (UI-19) (criterion 3);
- a results document ready to replace the placeholders in the Test and Evaluation Report's Software section (criterion 4).

Requirements: UI-03, UI-17, UI-19; PRD SW-F12, SW-NF3 (ROADMAP.md, Phase 3 success criteria 1 to 4). It builds no new dashboard features; a defect the testing finds is filed against its requirement ID, not fixed in this phase unless it blocks a test.

</domain>

<decisions>
## Implementation Decisions

All decisions below are the orchestrator's recommendations, accepted by the owner in full on 2026-11-30 ("go with all recommended answers"). Values marked **proposed** are starting values the team may change, but only before the first tester session.

### Carried forward (decided before this discussion; do not re-open)
- Django 5.2 server-rendered dashboard with the Phase 1 data layer, schema 1 JSON and `live.js`; Playwright (pinned) is the only browser-test tool; vendored axe-core 4.14.1 for accessibility scans (Phase 1 D-10, Phase 2 D-19).
- The overview at `/`, cards linking to `/city/<slug>/`, which redirects to History until the dashboard-detail workstream takes the route over (Phase 2 D-01, D-05).
- UI-03's pass bar is fixed by the requirement: at least four of five non-technical testers answer correctly for a fixture with all four states present.
- UI-17: the response-time and satisfaction bars are written down before the first tester session. UI-19: the domain review is dated before the Phase 3 test and every finding carries a requirement ID.
- Owner-accepted Phase 2 limits stay as they are: cards may grow taller when a state changes (WR-01/02), and a Data unavailable city is counted but not named (WR-03). Testers may notice them; any finding is filed against UI-04 or OVR-02, not fixed here.
- The database is owned by Data Science; the dashboard's key is read-only.

### Detail-view dependency
- **D-01:** Phase 3 runs now on what exists: the overview, the History page and the Forecast page. It does not wait for dashboard-detail (0 of 2 phases complete on 2026-11-30). - **Reversibility:** reversible - the detail view's share is added later without redoing these results.
- **D-02:** The detail view's share of criterion 1 (value match) and criterion 3 (review covering "the whole user experience", traceability row 98) is recorded as an explicit pending item in the results document, with the checks it needs written down, so it can be run when dashboard-detail Phase 2 completes. The ISO "Whole user experience" row stays "partial" until then.

### Usability test setup
- **D-03:** Testers: five non-technical people who have not used the dashboard and are not on the project team, recruited by the team. Each is recorded by tester number only in the repository (no names or contact details); the team keeps the name list privately. **Owner action:** recruit them and fix the dates (open question Q4).
- **D-04:** Domain reviewer (UI-19): a real grid operator if one is available; otherwise a team member from the Power Systems sub-team acting as one. The review happens before the first tester session and is recorded with reviewer role, date and findings by requirement ID. **Owner action:** name the reviewer.
- **D-05:** Sessions run in person on a desk monitor at 1920 by 1080 (primary) in Chrome, with one session repeated at 1366 by 768. No remote sessions.
- **D-06:** Testers see a fixed fixture, not live data: all four states present (one city each), served locally so every tester sees exactly the same screen. A second fixture with a different arrangement of states is used for the response-time tasks, so a tester cannot answer from memory. The fixture mechanism is the planner's choice, but it must be impossible to enable in a deployed copy (DEBUG-only or test-only).
- **D-07:** Protocol per tester: (1) five-second view of fixture A, screen hidden, then the three UI-03 questions (which cities are on the normal rating, which are late, which are above normal); (2) timed tasks on fixture B with the screen visible ("Which city should you not trust right now?", "Which city has the most extra capacity?", "Open El Paso's details and come back"); (3) satisfaction rating. A written script is read the same way to every tester; no guidance beyond it.
- **D-08 (proposed bars):** response time median of 10 seconds or less per timed task across testers, measured from question read to answer; satisfaction mean of 4.0 or higher on a single 1 to 5 rating ("How easy was it to understand the dashboard?"). Task success is reported as correct answers out of N attempts. The bars are written into the results document, dated, before the first session.

### Value-match and fault tests
- **D-09:** Criterion 1 runs against the live database: a script reads the current `latest_rating` rows (and the History and Forecast sources) through the existing data layer, renders the pages in Playwright, and compares every displayed value, unit label ("A per wire", "%") and timezone label (CST/CDT) with what the row implies. It reports per-field matches and mismatches and must show zero mismatches. It is kept in the repository as a runnable command and also has a fixture-based automated version in the test suite so it cannot silently rot.
- **D-10:** Criterion 2 injects faults at the data-layer boundary in automated browser tests, never by changing the real database: a row older than 90 minutes, a fallback row, a row with a missing status, and an unreachable database. Each produces the documented display from DASHBOARD-REQUIREMENTS.md ch. 5.2 and 6.8, captured as a screenshot for the report. Phase 1 and 2 tests that already prove a case are cited rather than duplicated.

### T&E report and end-to-end scope
- **D-11:** Phase 3 writes its results into one Markdown document in this workstream (`docs/TEST-RESULTS.md`), laid out to paste into the Test and Evaluation Report's Software section. It does not edit the Test and Evaluation Report itself, which is untracked in the main checkout and owned by the whole team.
- **D-12:** SW-F12's end-to-end half is covered from the dashboard side only: observe that a new hourly row written by the Data Science pipeline appears on the overview within one 2-minute refresh, with timestamps recorded. Nothing in the pipeline is triggered or changed. Full-system integration (weather input to rating through the Data Science pipeline and PSS/E) is a cross-team test and is out of this phase's scope.

### Deferred by the owner (2026-11-30)
- **D-13:** Recruiting the five testers (D-03) and naming the domain reviewer (D-04) are deferred by the owner. Planning and building proceed without them: the fixtures, the session script, the timing method, the dated bars, the results template, the value-match command and the fault checks are all built now. The tester sessions (UI-03, UI-17) and the domain review (UI-19) are left as one blocking human checkpoint at the end of the phase. Until they run, success criterion 3 stays open and the phase cannot be verified complete.

### Claude's Discretion
- How the value-match command and the fixture mode are built (management command, test-only view, settings flag), within D-06 and D-09.
- The results document's internal layout, as long as it carries the bars dated before the first session, per-tester results by number, task success out of N, the domain review record, the fault screenshots and the pending detail-view item.
- Whether timing uses a stopwatch or a small helper page, as long as the method is written down.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements and decisions
- `.planning/workstreams/software-dashboard/docs/DASHBOARD-REQUIREMENTS.md` - ch. 5.2 state table, ch. 6.2 UI-03, UI-17, UI-19, ch. 6.8 fail-safe states, ch. 11 open questions (Q4 testers)
- `.planning/workstreams/software-dashboard/REQUIREMENTS.md` - checklist
- `.planning/workstreams/software-dashboard/ROADMAP.md` - Phase 3 goal and success criteria 1 to 4
- `.planning/workstreams/software-dashboard/STATE.md` - accumulated decisions and Phase 2 accepted limits
- `.planning/workstreams/software-dashboard/phases/02-overview-page/02-CONTEXT.md` and `02-VERIFICATION.md` - what the overview does and the owner-accepted limits

### Course test plan and standards
- `docs/System Design Report.md` §3.3 - UI Dashboard test and Full System Integration test
- `docs/frontend/PRD.md` - SW-F12 (end-to-end check and ISO 9241 review), SW-NF3 (human-centred design acceptance)
- `.planning/workstreams/software-dashboard/docs/ISO-9241-TRACEABILITY.md` - rows proved in SD-3 (Effectiveness, Efficiency, Satisfaction, Users involved, Design driven by evaluation, Whole user experience) and the gap requirements UI-17, UI-19

### Code and tests to reuse
- `.planning/workstreams/software-dashboard/docs/FOUNDATION-INTERFACE.md` - data layer, payload and page contracts
- `frontend/dlrcore/tests/fixtures.py` (`rows_all_states`), `frontend/homepage/test_overview_browser.py`, `frontend/dlrcore/tests/test_live_browser.py` - fixture and fault patterns already proven

### Parallel workstream
- `.planning/workstreams/dashboard-detail/ROADMAP.md` and `STATE.md` - detail view status (not started on 2026-11-30)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `dlrcore.datalayer` reads and `dlrcore.payload.build_payload`: the source of truth the value-match script compares against.
- `dlrcore/tests/fixtures.py` `rows_all_states()` and the Playwright `LiveTestCase` with a fake clock and mocked `supabase.fetch`: the basis for the tester fixtures and the fault injections.
- `DLR_SCREENSHOT_DIR` screenshot hook in the browser tests: evidence capture for the report.

### Established Patterns
- Faults are injected by patching `dlrcore.supabase.fetch`; the real database is never written.
- Verify commands run as `cd frontend && .venv/bin/python manage.py test ...`; browser tests carry the `browser` tag.

### Integration Points
- A fixture or demo mode must be unreachable when `DJANGO_DEBUG` is off (settings hygiene from Phase 1).
- Results document under `.planning/workstreams/software-dashboard/docs/`.

</code_context>

<specifics>
## Specific Ideas

- Timed task wording in D-07.
- Proposed bars in D-08: median 10 s or less per task; satisfaction mean 4.0 or higher on a 1 to 5 scale.

</specifics>

<deferred>
## Deferred Ideas

- Recruiting the five testers and naming the domain reviewer (D-13). The sessions and the review run once they exist.
- Full-system integration test (weather input through the Data Science pipeline and PSS/E to the dashboard): cross-team, outside this workstream (D-12).
- The detail view's share of the value match and the review: runs after dashboard-detail Phase 2 (D-02).
- Fixing the owner-accepted Phase 2 limits (WR-01 to WR-03) if testers flag them: a later phase.

</deferred>

---

*Phase: 03-integration-and-usability-review*
*Context gathered: 2026-11-30*
