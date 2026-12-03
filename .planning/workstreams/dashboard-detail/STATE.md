---
gsd_state_version: "1.0"
current_phase: 02
current_plan: 8
status: verifying
stopped_at: Completed 02-08-PLAN.md
last_updated: "2026-12-03T18:13:03.916Z"
last_activity: 2026-12-03
last_activity_desc: Phase 02 execution started
state_head: d43e25cac675d221c49a4bfdc2081f8ff67d74a1
progress:
  total_phases: 2
  completed_phases: 1
  total_plans: 11
  completed_plans: 11
  percent: 50
workstream: dashboard-detail
created: 2026-11-25
current_phase_name: History and day-ahead outlook
---

# Project State

## Project Reference

Builds the per-city detail view of the operator dashboard, alongside the `software-dashboard`
workstream. Requirements: [`REQUIREMENTS.md`](REQUIREMENTS.md); roadmap: [`ROADMAP.md`](ROADMAP.md).
Owner: Allie (Software sub-team). Start with [`HANDOFF.md`](HANDOFF.md): setup, tools, reading
order, ground rules and the starter prompt.

## Current Position

Current Plan: 8
Total Plans in Phase: 8
Status: Executing Phase 02
Progress: [█████░░░░░] 50%

**Status:** Phase complete — ready for verification
**Current Phase:** 02
**Waiting on:** Phase 1 verification (orchestrator). Open, optional: hand-off item 6 to Aaron (see phases/01-detail-view-and-current-conditions/01-03-HANDOFF.md)
**Last Activity:** 2026-12-03 — Phase 02 execution started
**Last Activity Description:** Phase 02 execution started

## Decisions

- 2026-11-25: Django, server-rendered, with a small browser script for live age and Data late; shared with software-dashboard (owner).
- 2026-11-25: The detail view is its own Django app inside `frontend/`; it reuses the shared data layer and does not edit it directly (owner).
- [Phase 01]: URL name stays plain 'city' with <str:slug> so homepage reverse('city') resolves unedited and odd slugs render the no-card page (D-11)
- [Phase 01]: Wording guard scoped by selector (strip <details> and the rating-basis body) rather than loosening FORBIDDEN_WORDS or using allow=
- [Phase 01]: detail.css linked at top of content block because base.html has no head block (Pitfall 8)
- [Phase 01]: Detail refresh gate is opaque valid_time OR the server's finished time line, so a same-hour Details-for to Details-as-of flip is not left stale; the note slot follows the server each answer
- [Phase 01]: Server sends every label detail.js would otherwise type (Reason, Weather at that time, No weather reading, missing mark), so the script holds no wording
- [Phase 01]: get_city_newest verified matching D-02 (32 columns, same envelope); _read_newest guard kept as safety net (user-authorized 4898c6e)
- [Phase 01]: Route swap approved by user; Aaron completed five of six foundation hand-off items in 23141e9, item 6 (optional) open
- [Phase 02]: OI-1 approved: chart is one Tab stop with arrow-key movement in chart.js, one .focus( inside moveTo called only from the ArrowLeft/ArrowRight/Home/End handler; Escape takes focus off (owner, D-18 relaxation)
- [Phase 02]: OI-2 approved: JSON endpoint carries server-finished markup; detail.js parses with DOMParser and replaces fragment children, refusing script/iframe/object/embed, on* attributes and javascript: URLs (owner, D-04 clarification)
- [Phase 02]: E6: Day-ahead Technical group follows Phase 1 (keep last good values, dash with No data when never succeeded, no extra note)
- [Phase 02]: History chart model is pure Python (history.py) returning strings only; per-hour state via decide_state with synthetic freshness; a point gets one dot (isolated, end, below in that order)
- [Phase 02]: Retired History/Forecast pages redirect 301 (never_cache) to /city/<slug>/ by exact display-name lookup, Austin otherwise; no request text reaches Location (T-02-04)
- [Phase 02]: One-card page kept only as a test-only route at /one-card/ via frontend/testing.py and TEST_RUNNER=OneCardTestRunner (recorded deviation from D-27, user decision 2026-12-03); style.css untouched
- [Phase 02]: valuematch.py names ONE_CARD_PATH itself (its independence test forbids dlrcore imports); run_value_match keeps ignored day_ahead params for the value_match command
- [Phase 02]: 02-04: 480px history region height carried by .history-state (loading block and notices); chart state is 424px plus the disclosure, so every state totals 480px
- [Phase 02]: 02-04: aria-busy sits on the .history-state wrapper inside the body fragment, not on [data-history-body], so a refresh swap cannot leave a stale busy flag
- [Phase 02]: 02-04: hover-priority rule is :has([data-point]:hover) [data-point]:focus:not(:hover) [data-tip]; the hovered point keeps its own tooltip
- [Phase 02]: 02-04: each chart point group carries role=img with its aria-label so the label is announced
- [Phase 02]: 02-04: Archive label has a second class chart-label-archive so it takes --color-text while other in-chart labels stay muted
- [Phase 02]: 02-03: History and Forecast nav items removed by Aaron (nav is Overview only); redirect routes and names kept
- [Phase 02]: Outlook rows are sorted by their own valid_time and dropped only when the aged lead time (lead_minutes * 60 - elapsed_s) is used up; a missing or unreadable lead_minutes keeps the row, and nothing reads the wall clock (D-20, Pitfall 7)
- [Phase 02]: Outlook section keeps label, time line and notice slot present in every state (hidden or empty, never removed) and only the upcoming read gates the never-succeeded sentence; the status read alone only empties the notice and time line
- [Phase 02]: Day-ahead Technical group is built by views._day_ahead_group from the city's own upcoming rows and status row and spliced between Forecast and Provenance; Technical details lists 22 fields on the page and the endpoint (the 19 row fields stay in _TECHNICAL_GROUPS)
- [Phase 02]: 02-06: change values always start with the section state; unavailable is a state-only string, only an unknown slug is empty
- [Phase 02]: 02-06: endpoint history fragments render the 24h window; the script re-applies the visitor's window after a swap
- [Phase 02]: 02-07: history and outlook fragments are parsed with DOMParser, refused on script/iframe/object/embed/on*/javascript:, and only the body regions' children are replaced; chart.js owns window switch and roving focus

## Progress

**Phases Complete:** 0 of 2
**Current Plan:** 8

## Session Continuity

**Last session:** 2026-12-03T18:13:03.901Z
**Stopped At:** Completed 02-08-PLAN.md
**Resume File:** None

To start: once software-dashboard Phase 1 is complete, run `/gsd-discuss-phase 1 --ws dashboard-detail`.
Before then, the design work (layout of the detail page, chart sketches) can begin from
DASHBOARD-REQUIREMENTS.md ch. 5.6 and ch. 6.

## Performance Metrics

| Plan | Duration | Tasks | Files |
|------|----------|-------|-------|
| Phase 01 P01 | 25 min | 4 tasks | 20 files |
| Phase 01 P02 | 12 min | 3 tasks | 8 files |
| Phase 01 P03 | closed out 2026-12-02 | 4 tasks | 5 files |
| Phase 02 P01 | 14 min | 3 tasks | 8 files |
| Phase 02 P02 | 7 min | 3 tasks | 14 files |
| Phase 02 P04 | 13min | 3 tasks | 8 files |
| Phase 02 P03 | 5min | 3 tasks | 8 files |
| Phase 02 P05 | 15 min | 3 tasks | 11 files |
| Phase 02 P06 | 57min | 3 tasks | 8 files |
| Phase 02 P07 | 55min | 3 tasks | 8 files |
| Phase 02 P08 | 15min | 2 tasks | 2 files |
