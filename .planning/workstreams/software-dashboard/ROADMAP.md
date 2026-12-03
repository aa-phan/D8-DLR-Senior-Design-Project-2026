# Roadmap: Operator Dashboard

## Overview

The dashboard is a Django app (`frontend/`) that renders pages on the server and adds a small
browser script for the parts that must keep working between server responses: each card's age
keeps counting, a card turns to **Data late** at 90 minutes even when the database cannot be
reached, and values refresh in place. Requirements are in [`REQUIREMENTS.md`](REQUIREMENTS.md)
and [`docs/DASHBOARD-REQUIREMENTS.md`](docs/DASHBOARD-REQUIREMENTS.md); the gap between them and
the code at the start of this roadmap is in [`grounding/coverage.md`](grounding/coverage.md).

The work is split across two workstreams that run at the same time:

- **software-dashboard** (this one): the shared foundation, the four-card overview, and the
  final integration and usability review.
- **[dashboard-detail](../dashboard-detail/ROADMAP.md)** (Allie): the per-city detail view
  (DET-01 to DET-06, DATA-03, DATA-04, UI-09, UI-10). It starts once Phase 1 here delivers the
  data layer. DEF-01 (grid-study results) stays deferred and is in neither workstream.

**ISO 9241.** The course documents require the dashboard to follow ISO 9241 (`docs/Project
Definition.md`, UI Specifications; PRD SW-NF3). The requirements document's design rules (ch. 6)
are written in that spirit but do not cite the standard. Phase 1 writes the traceability list that
maps each ISO 9241 principle to the requirements that carry it (PRD SW-F11), and Phase 3 runs the
usability review against it (PRD SW-F12). Both workstreams build against that list.

### Ordering and gates

- **Phase 1 gates both workstreams.** The data layer, the city-state rules and the browser script
  are shared; building two copies would produce two answers to "is this city late?".
- **The fail-safe fixes come first.** At the start of this roadmap a fallback to the normal rating
  is shown as a dynamic rating (STA-03), which breaks the project's rule that a fallback is never
  hidden. Nothing new ships on top of that.
- **File ownership.** Phase 1 owns the shared data layer and the browser script. The overview owns
  its own templates and views. The detail view lives in its own Django app, so the two workstreams
  do not edit the same files.

## Phases

- [x] **Phase 1: Foundation and fail-safe** - One data layer, the city-state rules, the browser script for live age and Data late, the crashes and contract breaches fixed, and the ISO 9241 traceability list (completed 2026-11-28)
- [x] **Phase 2: Overview page** - Four city cards with state, headline percentage, freshness and the estimate label, readable in five seconds (completed 2026-11-29)
- [ ] **Phase 3: Integration and usability review** - The course test plan run end to end, including the ISO 9241 usability review, with results for the Test and Evaluation Report
- [x] **Phase 4: UI polish** - The overview, header and page shells made presentation-ready while every UI requirement stays met (completed 2026-11-30)

## Phase Details

### Phase 1: Foundation and fail-safe

**Goal**: Every page reads the database through one data layer that obeys the contract, decides each city's state by one set of rules, never crashes on a database error, and keeps ages and Data late correct in the browser between server responses.
**Depends on**: Nothing.
**Requirements**: DATA-01, DATA-02, DATA-05, DATA-06, DATA-07, DATA-08, STA-02, STA-03, FRESH-02, UI-04, UI-13, UI-14, UI-15, UI-18; PRD SW-F11, SW-NF1, SW-NF6
**Success Criteria** (what must be TRUE):
  1. Requests carry the key in the `apikey` header only, read from `SUPABASE_PUBLISHABLE_KEY`; no `Authorization` header is sent, and a missing key stops the app at start-up with a clear message.
  2. One function decides a city's state (Data late, Normal rating in use, Below normal, Weather-based rating) in the order of DASHBOARD-REQUIREMENTS.md ch. 5.2, and fixture tests cover each state, including a fallback row that is not stale.
  3. A database error or an absent city shows an explicit state ("Data unavailable" or "No rating received yet"), never a crash and never a fallback label.
  4. With the network disconnected, a card whose rating passes 90 minutes old turns to Data late within one minute, and a wrong desktop clock does not change any card's state or age.
  5. One shared server cache keeps database requests to at most one per endpoint per 60 seconds, however many tabs are open.
  6. The History and Forecast crashes are fixed, the debug output is gone, and the settings hold no committed secret.
  7. The ISO 9241 traceability list exists and maps each principle the team applies to the requirement IDs that carry it, and the requirements document's ch. 7 states the server-plus-script design (OD-2) in place of browser polling.

**Plans:** 12/12 plans complete

Plans:
**Wave 1**
- [x] 01-01-PLAN.md - Core data path: Supabase client (apikey only), cached data layer, settings hygiene, GET /api/ratings/ schema 1 (wave 1)
- [x] 01-02-PLAN.md - Repo hygiene and Playwright tooling, with the package check before install (wave 1, checkpoint)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 01-03-PLAN.md - ISO 9241 and ISA-101 traceability list, owner decisions on gaps, editions and sleep (wave 2, checkpoints)
- [x] 01-04-PLAN.md - State rules, display text and the complete payload (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 01-05-PLAN.md - Shared page shell, Home and History pages, banners and Loading, stylesheet tokens (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 01-06-PLAN.md - Forecast page and page-wide guards for wording, secrets and debug output (wave 4)
- [x] 01-07-PLAN.md - Browser script: monotonic ageing, Data late on time, refresh in place, banners, Playwright tests (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 01-08-PLAN.md - Requirements document ch. 7, FRESH-02, UI-13, UI-14 restated; approved gaps applied (wave 5)
- [x] 01-09-PLAN.md - Shared interface contract for dashboard-detail, frontend README, handoff key notes (wave 5)

**Gap closure** *(01-VERIFICATION.md gaps; gap wave 1)*
- [x] 01-10-PLAN.md - Extreme numbers and timestamps never crash a page: bounded helpers, per-city and per-row containment (gap truth 8, WR-03)
- [x] 01-11-PLAN.md - UI-18 page half: a 3.5 s total database deadline, slow-server tests naming UI-18, timeout documents

**Gap closure** *(gap wave 2, blocked on 01-10 and 01-11)*
- [x] 01-12-PLAN.md - Script fail-safes: Loading resolves on a failed first fetch (WR-04), ticker and payload checks (WR-02), UI-18 refresh tests and tick

### Phase 2: Overview page

**Goal**: An operator who does not know the system can tell from the overview, in five seconds, which cities are above or below normal, which are on their normal rating, and which have late data.
**Depends on**: Phase 1.
**Requirements**: OVR-01, OVR-02, OVR-03, STA-01, STA-04, STA-05, HEAD-01, FRESH-01, LBL-01, UI-01, UI-02, UI-05, UI-06, UI-07, UI-08, UI-11, UI-12, UI-16
**Success Criteria** (what must be TRUE):
  1. Four cards in the fixed order are visible without scrolling at 1366 by 768, with a summary line that counts states and never combines ratings.
  2. Each card shows its state in words and an icon, the headline as a percentage against normal with amps per wire beneath, "Updated N min ago" and "Current until" in Central Time, and the fixed estimate label.
  3. Each state is identifiable on a greyscale screenshot, and a below-normal rating uses the caution style.
  4. Each card opens its city's detail view by mouse and by keyboard.
  5. The overview passes the ISO 9241 items assigned to it in the Phase 1 traceability list.

**Plans:** 7/7 plans complete

Plans:
**Wave 1**
- [x] 02-01-PLAN.md - Retarget the ~87 one-card tests to /history/ behind ONE_CARD_URL, so D-05 breaks nothing (wave 1)
- [x] 02-02-PLAN.md - UI-05 contrast check and the vendored axe-core 4.14.1, hash-checked, behind the owner's checkpoint (wave 1, checkpoint)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 02-03-PLAN.md - Foundation contract: headline split, summary block and composer with shared vectors, city slugs, shared badge partial (wave 2, after 02-01's payload key-set change)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 02-04-PLAN.md - The overview at /: four card links, /city/slug/ redirect, summary line, card contents, layout, band, hover, Overview nav (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 02-05-PLAN.md - Browser script: split headline, Current until and Provisional writes, summary recount offline, stability and no-alarm tests (wave 4)
- [x] 02-06-PLAN.md - Guards on the overview: UI-18 page bound, secret scan on redirects, extreme values; README and handoff URLs (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 02-07-PLAN.md - Browser evidence: 1366x768 fit, greyscale cues, hierarchy, mouse and keyboard navigation, axe scan in every state, reduced motion (wave 5)

### Phase 3: Integration and usability review

**Goal**: The course test plan for the dashboard is run and recorded: displayed values match their source rows, injected faults produce the documented fail-safe display, and operators interpret ratings and alerts without guidance.
**Depends on**: Phase 2 and the dashboard-detail workstream's last phase.
**Requirements**: UI-03, UI-17, UI-19; PRD SW-F12, SW-NF3
**Success Criteria** (what must be TRUE):
  1. A script compares every displayed value with its source row and reports zero mismatches in value, unit label and timezone label.
  2. Injected faults (stale row, fallback, missing status, unreachable database) each produce the documented display.
  3. The five-second test (UI-03) and the ISO 9241 usability review are run with recorded results: task success out of N attempts, the operator response time against a numeric bar the team sets before the test, and each finding filed against a requirement ID.
  4. The dashboard results are ready to replace the placeholders in the Test and Evaluation Report's Software section.

Dependency waiver: the dashboard-detail dependency is unmet and waived by 03-CONTEXT D-01; the detail view's share is listed as pending in TEST-RESULTS.md (D-02).

**Plans:** 8/8 plans executed

Plans:
**Wave 1**
- [x] 03-01-PLAN.md - Value-match checker: independent oracle, slot collector, comparer, fixture twin and negative controls (wave 1)
- [x] 03-02-PLAN.md - Five injected faults on the overview with screenshots; ch. 5.2 sentence for the missing-status display (wave 1)
- [x] 03-03-PLAN.md - Tester fixtures A and B with payload-derived keys and the DEBUG-only five-second runner (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 03-04-PLAN.md - value_match and observe_refresh commands; live value match attempted once (wave 2)
- [x] 03-05-PLAN.md - TEST-RESULTS.md with pre-registered bars committed alone, recording sheet, scoring and the check_results gate (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 03-06-PLAN.md - Domain review template, facilitator protocol, automated evidence and pending detail-view checks in TEST-RESULTS.md, Whole user experience row set to partial (wave 3)

**Wave 4** *(blocked on Wave 3 completion; human checkpoints)*
- [x] 03-07-PLAN.md - Pre-flight, owner freezes the bars and the lag bar, then the team runs the review, sessions, live value match, hourly observation and T&E skeleton (wave 4, checkpoints)

**Wave 5** *(blocked on 03-07)*
- [x] 03-08-PLAN.md - Result tables from check_results, paste map to the T&E skeleton, final gate (wave 5)

## Progress

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Foundation and fail-safe | 12/12 | Complete    | 2026-11-28 |
| 2. Overview page | 7/7 | Complete    | 2026-11-29 |
| 3. Integration and usability review | 8/8 | In Progress | - |

### Phase 4: UI polish

**Goal:** The existing pages (overview, plus the shared header, navigation and the History and Forecast shells) look finished and presentation-ready, with every UI requirement still met.
**Requirements**: no new requirement. Must keep met: UI-01, UI-02, UI-04, UI-05, UI-06, UI-07, UI-08, UI-11, UI-13, UI-14, UI-15, UI-16, OVR-01, OVR-02, OVR-03, DATA-06, DATA-07
**Depends on:** Phase 3
**Success Criteria** (what must be TRUE):
  1. A UI design contract (UI-SPEC.md) records the visual direction (type scale, spacing, colour tokens, card and banner styling) and maps each change to the UI requirement it must keep.
  2. The polished overview, header and History and Forecast shells match that contract at 1920 by 1080 and 1366 by 768, checked by screenshots in a real browser, with all four cards visible without scrolling at 1366 by 768.
  3. The contrast check, the axe accessibility check, the keyboard walk and the full test suite pass with no test weakened or removed.
  4. The value-match fixture twin and the fault-injection tests pass on the polished pages, and their screenshots are regenerated.
  5. No new motion, sound or layout shift is introduced (UI-04, UI-11, UI-12), and the status colour roles stay as UI-05 defines them.

**Plans:** 5/4 plans complete

Plans:
**Wave 1**
- [x] 04-01-PLAN.md - System-blue tokens and focus ring (the one re-pin), contrast pairs, toolbar header and segmented navigation (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 04-02-PLAN.md - Overview cards (12px, 24px padding) inside 752px at 1366x768, 20px summary line, badge and banner corners, large-monitor tier (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 04-03-PLAN.md - History panel band and corners, select and primary button, boxed empty states, rounded Forecast table; shell screenshots and axe (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 04-04-PLAN.md - Fault injection, value-match twin and every browser test re-run, 40 screenshots regenerated, full suite and guards, by-eye review (wave 4)
