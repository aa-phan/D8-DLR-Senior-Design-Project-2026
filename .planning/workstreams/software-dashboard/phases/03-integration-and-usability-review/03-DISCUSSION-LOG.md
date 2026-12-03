# Phase 3: Integration and usability review - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md; this log preserves the alternatives considered.

**Date:** 2026-11-30
**Phase:** 03-integration-and-usability-review
**Areas discussed:** Detail-view dependency, Usability test setup, Value-match and fault tests, T&E report and end-to-end scope

The owner selected all four areas, then replied "go with all recommended answers" before any per-area question was asked. Each decision below is the orchestrator's recommendation; the alternatives it weighed are listed.

---

## Detail-view dependency

| Option | Selected |
|--------|----------|
| Run Phase 3 now on the overview, History and Forecast; record the detail view's share as pending | ✓ |
| Wait for dashboard-detail to finish both phases | |
| Split into 3A (overview) and 3B (with detail) as separate roadmap phases | |

## Usability test setup

| Question | Options | Selected |
|----------|---------|----------|
| Testers | Five non-technical non-team people, numbered only; team members; classmates in EE | non-team, numbered only (owner recruits) |
| Domain reviewer | Real operator, else a Power Systems team member; any team member | real operator, else Power Systems member (owner names) |
| Setting | In person on a desk monitor; remote | in person, 1920 by 1080 plus one at 1366 by 768 |
| What testers see | Fixed four-state fixture; live data | fixed fixture A, second fixture B for timed tasks |
| Bars | Median 10 s or less, satisfaction mean 4.0 or higher (1 to 5); SUS 68 or higher | median 10 s, mean 4.0 (proposed, editable before first session) |

## Value-match and fault tests

| Question | Options | Selected |
|----------|---------|----------|
| Value-match source | Live database plus a fixture-based automated twin; fixtures only | live database plus fixture twin |
| Fault injection | Mock at the data-layer boundary; tamper the real database; network block only | mock at the data-layer boundary |

## T&E report and end-to-end scope

| Question | Options | Selected |
|----------|---------|----------|
| Report | Markdown results doc in the workstream to paste into the T&E report; edit the T&E report directly | results doc in the workstream |
| SW-F12 end to end | Dashboard-side check that a new hourly row appears within one refresh; full pipeline test here; skip | dashboard-side check; full-system test deferred |

## Claude's Discretion

Value-match command and fixture mode mechanics, results document layout, timing method.

## Deferred Ideas

Full-system integration test (cross-team); detail-view share of the review (after dashboard-detail Phase 2); fixes to the owner-accepted Phase 2 limits.
