# Requirements: Dynamic Line Rating (DLR) System - Operator Dashboard

**Defined:** 2026-11-11
**Core Value:** A grid operator who does not know the system can tell, in five seconds, which
city lines are rated above or below normal, which are on their normal rating, and which have
late data, and a late or untrusted dynamic rating never looks current.

**Scope note:** This workstream belongs to the Software sub-team. It lays out what the dashboard
must do; it does not implement it and does not plan phases. The Software team plans phases with
GSD (`/gsd-discuss-phase`, then `/gsd-plan-phase`) against these requirements. Data Science owns
the database and its contract and does not build the dashboard.

**Who builds it:** the Software sub-team. Framework, charting library, hosting and phase order are
theirs to choose (open questions Q5 and Q6 in the requirements document).

**Read first:**

- [`docs/DASHBOARD-REQUIREMENTS.md`](docs/DASHBOARD-REQUIREMENTS.md) - the requirements in full,
  with the reasoning, a "Done when" test for each, the design rules, the design tools to use
  (ch. 8) and the open questions (ch. 11). Where this checklist and that document disagree, that
  document wins.
- [`docs/COLUMN-GUIDE.md`](docs/COLUMN-GUIDE.md) - every database column in plain language and
  where the dashboard uses it.
- [`docs/integration/rest-api.md`](../../../docs/integration/rest-api.md) - the database contract.

## v1 Requirements

### Overview page (ch. 5.1)

- [x] **OVR-01**: Four city cards, side by side, fixed order, no selector and no combined card.
- [x] **OVR-02**: A summary line counts cities per state and names late and below-normal cities;
  it never combines cities' ratings.
- [x] **OVR-03**: A card opens its city's detail view by mouse and keyboard.

### City states (ch. 5.2)

- [x] **STA-01**: Each state is shown in words and an icon, not colour alone.
- [x] **STA-02**: Data late (no row, or older than 90 minutes) shows the normal rating, never the
  old dynamic value.
- [x] **STA-03**: Normal rating in use shows the plain reason (rules for several, unknown or
  missing codes) and is not styled as an error.
- [x] **STA-04**: Below normal (rounded percentage -1% or lower) is visibly distinct from
  Weather-based rating and uses the caution style.
- [x] **STA-05**: A "Provisional" badge appears when `is_provisional` is true.

### Headline, freshness and label (ch. 5.3 to 5.5)

- [x] **HEAD-01**: The headline is the whole-percent difference from the normal rating, with amps
  beneath (a named exception to the earlier PRD's SW-NF4, ch. 5.3).
- [x] **FRESH-01**: "Updated X min ago" and, unless late, "Current until" (90 minutes after the
  rating's hour).
- [x] **FRESH-02**: Age keeps counting from the last poll without trusting the desktop clock, and
  the state turns to Data late on time, even offline.
- [x] **LBL-01**: Fixed short estimate label on every card; full `rating_basis` in the detail view.

### Detail view (ch. 5.6)

- [ ] **DET-01**: Weather drivers in °F, mph and W/m², with a fixed one-line explanation each.
- [ ] **DET-02**: Next-hour forecast with its range, or a plain "not available" message.
- [ ] **DET-03**: History chart, 24 hours by default, 7 days on request.
- [ ] **DET-04**: Day-ahead outlook, separate, labelled "Planning estimate, not validated".
- [ ] **DET-05**: "About this rating" shows the full `rating_basis`.
- [ ] **DET-06**: Collapsed "Technical details" with the listed diagnostic fields.

### UI design (ch. 6)

- [x] **UI-01**: Desk monitor first; fits 1366 by 768 without scrolling; stacks cleanly when narrow.
- [x] **UI-02**: Card hierarchy: state and headline, then amps, then freshness, then label.
- [ ] **UI-03**: Passes the five-second test with non-technical testers.
- [x] **UI-04**: Updates in place; no layout shift, reordering or counting animation.
- [x] **UI-05**: Four status roles (blue for weather-based, grey, amber, red for unreachable only);
  WCAG AA contrast.
- [x] **UI-06**: Number and unit formatting.
- [x] **UI-07**: Central Time, labelled CST or CDT; relative ages.
- [x] **UI-08**: Missing values show a dash, never 0.
- [ ] **UI-09**: History chart rules: normal-rating line, shading, gaps, settings-change markers.
- [ ] **UI-10**: Day-ahead outlook kept separate from the history chart.
- [x] **UI-11**: Nothing blinks or flashes; respects reduced motion.
- [x] **UI-12**: No sound, pop-ups or acknowledgement in v1.
- [x] **UI-13**: Loading state with no numbers.
- [x] **UI-14**: Database-unreachable banner; cards keep ageing.
- [x] **UI-15**: A city with no row shows Data late with "No rating received yet".
- [x] **UI-16**: WCAG 2.1 AA, keyboard use and screen-reader state announcements.
- [ ] **UI-17**: The usability review records each tester's satisfaction rating and an operator
  response time against a bar set before the test.
- [x] **UI-18**: A page shows values or an explicit state within 5 seconds, and a refresh within
  10 seconds (starting thresholds).
- [ ] **UI-19**: A domain user reviews the overview design before the Phase 3 test; each finding is
  filed against a requirement ID.

### Data access (ch. 7)

- [x] **DATA-01**: Publishable key only, in the `apikey` header.
- [x] **DATA-02**: Overview reads selected `latest_rating` columns every 2 minutes.
- [ ] **DATA-03**: Detail view reads the city's `city_rating` window every 10 minutes and when a
  newer hour arrives.
- [ ] **DATA-04**: Detail view reads `day_ahead_upcoming` and `day_ahead_status`. While the view is open, the page's 2-minute refresh asks Django again; the answer comes from the shared cache, so no extra database requests are made.
- [x] **DATA-05**: Never faster than 60 seconds; no `rpc/assert_fresh`.
- [x] **DATA-06**: Never combines cities' rating or capacity values; counting cities per state is
  allowed.
- [x] **DATA-07**: No rating calculation beyond the named display arithmetic.
- [x] **DATA-08**: Ignores unknown columns.

## Deferred

- **DEF-01**: Grid-study results (usable share of the rating and its limiting factor) per city.
  Blockers cleared on 2026-11-28: the dashboard's key can read the view `latest_grid_study`
  (migration `20261126200000_latest_grid_study_per_solver.sql`) and nothing else of the result
  tables, which stay private; since then the study also runs hourly on pandapower, next to PSS/E.
  The view returns one row per city per solver (at most 8 rows), so a reader must filter on
  `solver` (`psse` or `pandapower`) rather than assume one row per city. Its 20 columns, in order:
  `solver`, `city`, `slot_time`, `study_finished_at`, `run_outcome`, `rating_source`,
  `fallback_reason`, `city_rating_valid_time`, `applied_amps_per_conductor`,
  `dispatched_amps_per_conductor`, `subconductors_per_phase`, `line_voltage_kv`, `applied_mva`,
  `voltage_limit_mva`, `dispatched_mva`, `dispatched_mw`, `usable_pct`, `limiting_factor`,
  `age_minutes`, `is_stale`. Values are preliminary: the public IEEE 39-bus case scaled per city,
  not a utility network, not reviewed by Power Systems. A result is stale when its hour is more than
  90 minutes old; a PSS/E row is stale while that job is paused. Still deferred from the first
  release (ch. 10).

## Out of Scope

| Feature | Reason |
|---------|--------|
| Controls, acknowledgement, triggering runs | The dashboard is read-only |
| Line sag | Nothing in the system calculates it |
| Megawatts as a headline | `rating_mw` is per wire and would mislead (ch. 5.3) |
| Per-station view | The rating unit is the city |
| Shadow-forecast files, CSV exports | The database is the only source |
| Email, text or sound notifications | Not required for v1 |
