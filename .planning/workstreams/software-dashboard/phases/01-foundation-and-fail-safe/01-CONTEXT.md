# Phase 1: Foundation and fail-safe - Context

**Gathered:** 2026-11-25
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 1 builds the shared base that the overview (this workstream, Phase 2) and the city detail view (`dashboard-detail` workstream) both sit on, and fixes what is unsafe in the current Django app. It delivers:

- one server-side data layer that reads the database the way the contract requires, with a shared cache;
- one Python function that decides each city's state (Data late, Normal rating in use, Below normal, Weather-based rating);
- a read-only JSON endpoint and one plain-JavaScript file that refreshes values in place, keeps ages counting, and turns a card to Data late on time even when the database or the server cannot be reached;
- the crash, contract and fail-safe fixes in the existing Home, History and Forecast pages;
- the ISO 9241 and ISA-101 traceability list;
- the documentation edits that this phase's own changes require.

It does not build the four-card overview (Phase 2) or the detail view (`dashboard-detail`). Requirements: DATA-01, DATA-02, DATA-05, DATA-06, DATA-07, DATA-08, STA-02, STA-03, FRESH-02, UI-04, UI-13, UI-14, UI-15; PRD SW-F11, SW-NF1, SW-NF6 (see `.planning/workstreams/software-dashboard/ROADMAP.md`, Phase 1 success criteria 1 to 7).

</domain>

<decisions>
## Implementation Decisions

### Carried forward (decided before this discussion; do not re-open)
- Framework is Django 5.2, server-rendered, in `frontend/` (STATE.md, 2026-11-25).
- Hybrid data access: Django renders, a small browser script handles live age, Data late and refresh; replaces OD-2's browser polling (STATE.md; grounding/findings.md D1).
- The detail view is a separate Django app owned by the `dashboard-detail` workstream; it reuses this phase's data layer, state rules and script and does not edit them.
- Times in Central Time labelled CST/CDT; whole amps labelled "per wire"; no "dynamic" or "static" wording on operator screens (DASHBOARD-REQUIREMENTS.md ch. 2.3, ch. 6.5).
- The key is read from `SUPABASE_PUBLISHABLE_KEY` and sent only in the `apikey` header; no `Authorization` header (rest-api.md:15; DATA-01; grounding/findings.md D4, V1).
- A rating is late when `is_stale` is true or its age passes 90 minutes (FRESH-02; `expose_latest_rating.sql`).

### Live updates
- **D-01:** Django exposes a read-only JSON endpoint carrying what the cards need; one plain-JavaScript file (no library, no build step) fetches it every 2 minutes and updates values in place. No full-page reload (UI-04). - **Reversibility:** costly - the JSON shape is the interface the `dashboard-detail` workstream builds against; changing it later touches both workstreams.
- **D-02:** Django sends each page already filled with current values; the script only keeps them fresh. The UI-13 "Loading" state appears only when Django has no data at all to render.
- **D-03:** While the tab is hidden, the script stops fetching. When the tab becomes visible it fetches immediately and recomputes every age.
- **D-04:** City state is decided once, in Python, by one function that follows DASHBOARD-REQUIREMENTS.md ch. 5.2 in order. The JSON carries each city's state and the exact moment it becomes late. The script's only state rule is "past that moment means Data late". The script measures elapsed time with the browser's own monotonic timer from the last successful response, never the desktop clock (FRESH-02).

### Database outage
- **D-05:** Django keeps the last successful database answer in memory. When the database cannot be reached, it serves those values with the red banner and the time of the last success; cards keep ageing and turn Data late on time. Only when Django has never had data does it show the Loading or unavailable state.
- **D-06:** Django reuses a database answer for 2 minutes, shared across all viewers, so database requests stay at one per view per 2 minutes however many tabs are open (DATA-02, DATA-05).
- **D-07:** Two banner messages: "Can't reach the rating database since <time> CST. Ratings below are from the last successful update." when Django cannot reach the database, and "Can't reach the dashboard server since <time> CST. Ratings below are from the last successful update." when the browser cannot reach Django. Both keep the last values and the ageing. This amends UI-14's wording; the edit to DASHBOARD-REQUIREMENTS.md is part of this phase.

### Existing pages
- **D-08:** Keep Home, History and Forecast working and patch them: fix the History crash and the Forecast crash, the fallback shown as dynamic (STA-03), the stale and outage labelling, the forbidden wording, the debug output, and wire all three to the new data layer. Minimal styling effort; the overview (Phase 2) and the detail view replace them later.
- **D-09:** Fix only the documents this phase's changes affect: DASHBOARD-REQUIREMENTS.md ch. 7 (OD-2 and DATA-02 to DATA-05 restated for server rendering plus script), FRESH-02, UI-13 and UI-14 as needed, the handoff's key-name and header notes, and `frontend/README.md`. The other drift items go to a separate task (see Deferred).
- **D-10:** Playwright is the browser-test tool for both workstreams. It replaces the unused Selenium file (`frontend/functional_tests.py`) and its packages. Phase 1's browser tests cover: a card turns Data late with the network blocked, a wrong desktop clock changes no card's state or age, and the two banners appear within one refresh interval.

### ISO 9241 checklist
- **D-11:** The traceability list is principle-level: each named principle maps to the requirement IDs that carry it and to how it is checked. It works from the published principle names and definitions; no clause-by-clause conformance review.
- **D-12:** It covers ISO 9241 Part 110 (interaction principles), Part 112 (presentation of information), Part 11 (usability: effectiveness, efficiency, satisfaction, which the Phase 3 review measures), Part 210 (the human-centred design process the course documents quote) and Part 171 (software accessibility, overlapping UI-16's WCAG basis). The researcher confirms the part numbers and principle names against a published source before the list is written.
- **D-13:** It also maps the key principles of ANSI/ISA-101.01 (HMI for process automation), principle-level, as the named "HMI safety standard" the Project Definition asks for. The researcher confirms what ISA-101 covers before it is used.
- **D-14:** A principle no requirement covers is marked as a gap with a drafted new requirement (next free ID in its chapter, with a "Done when" test). It enters DASHBOARD-REQUIREMENTS.md and REQUIREMENTS.md only after the owner approves it, before Phase 2 starts. - **Reversibility:** costly - an approved requirement binds both workstreams and the Phase 3 review.

### Claude's Discretion
- Module layout of the shared data layer and state function inside `frontend/` (a shared module both Django apps import), and the URL of the JSON endpoint.
- The exact JSON field names, as long as they carry what D-01 and D-04 need and are documented for the `dashboard-detail` workstream.
- Cache backend for D-05 and D-06 (Django's local-memory cache is acceptable for a single server process).
- Django settings hygiene for SW-NF6: `SECRET_KEY` and `DEBUG` from the environment, `ALLOWED_HOSTS` set, a missing `SUPABASE_PUBLISHABLE_KEY` failing at start-up with a clear message; remove the committed `db.sqlite3`; convert `requirements.txt` to UTF-8.
- Test fixtures and how `fetch_from_supabase` is stubbed in Django tests.
- Whether the `SUPABASE_KEY` fallback read is removed outright (findings D4 recommends it).

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements and decisions
- `.planning/workstreams/software-dashboard/docs/DASHBOARD-REQUIREMENTS.md` - the requirements: ch. 2.3 plain-language rule, ch. 5.2 state order, ch. 5.4 freshness, ch. 6 UI rules (UI-04, UI-13 to UI-15), ch. 7 data access (DATA-01 to DATA-08, to be restated per D-09)
- `.planning/workstreams/software-dashboard/REQUIREMENTS.md` - the checklist of the same IDs
- `.planning/workstreams/software-dashboard/ROADMAP.md` - Phase 1 goal and success criteria 1 to 7
- `.planning/workstreams/software-dashboard/STATE.md` - decisions of 2026-11-11 and 2026-11-25
- `.planning/workstreams/dashboard-detail/ROADMAP.md` and `HANDOFF.md` - what the parallel workstream expects from this phase

### Contract and data
- `docs/integration/rest-api.md` - the database contract (normative): `apikey` header only, `rating_basis` with every value, stale and fallback rules, error states
- `docs/integration/software-team-handoff.md` - key names and access rules (to be updated per D-09)
- `.planning/workstreams/software-dashboard/docs/COLUMN-GUIDE.md` - every column in plain language; gate codes and fallback reasons (ch. 3)
- `supabase/migrations/20261026195124_expose_latest_rating.sql` - `latest_rating` view: 90-minute stale rule, `age_minutes`, `is_provisional`
- `supabase/migrations/20261108120100_expose_day_ahead_forecast.sql` - `day_ahead_upcoming` and `day_ahead_status`

### Known defects and gaps
- `.planning/workstreams/software-dashboard/grounding/findings.md` - decisions D1 to D4, violations V1 to V13, drift items, defects X1 to X10 with file and line
- `.planning/workstreams/software-dashboard/grounding/coverage.md` - status of all 43 requirements in the current code

### Standards
- `docs/Project Definition.md` - UI Specifications (ISO 9241, "established safety standards for HMIs"), Appendix A entry 11
- `docs/System Design Report.md` §3.3 - UI Dashboard test, ISO 9241 usability review
- `docs/frontend/PRD.md` - SW-NF1 (fail-safe), SW-NF3 (ISO 9241), SW-NF6 (no secrets), SW-F11, SW-F12
- `docs/frontend/specs/F2-dashboard-shell.md` - the ISO 9241 display-requirements deliverable this list fulfils

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `frontend/homepage/supabase_utils.py` `fetch_from_supabase(table, params)`: one `requests` call per read with a 15 s timeout; becomes the core of the data layer once the `Authorization` header is removed and the headers are built per call.
- `frontend/homepage/views.py` `get_rating_row`, `get_upcoming_day`: the two existing reads (`latest_rating`, `day_ahead_upcoming`); their select lists must grow to the columns DATA-02 names (`status`, `fallback_gates`, `exhausted`, `valid_time`, ...).
- `frontend/homepage/templates/*.html` and `static/css/style.css`: the three pages to patch per D-08.

### Established Patterns
- Server-rendered Django templates, no JavaScript beyond a reload timer; no cache configured; `python-dotenv` loads the repo-root `.env` from `settings.py`.
- Tests: one Django `TestCase` (`homepage/tests.py`); `functional_tests.py` (Selenium, Firefox) never run; Playwright replaces it per D-10.

### Integration Points
- `frontend/frontend/urls.py`: add the JSON endpoint; the `dashboard-detail` app adds its own include later.
- `frontend/frontend/settings.py`: cache configuration (D-06), settings hygiene, key name.
- The JSON endpoint and the state function are the interface the `dashboard-detail` workstream consumes (D-01).

</code_context>

<specifics>
## Specific Ideas

- Banner texts are fixed in D-07.
- The traceability list is the deliverable PRD SW-F11 and frontend spec F2 promised ("display-requirements list traceable to ISO 9241") and feeds the Phase 3 usability review (SW-F12).

</specifics>

<deferred>
## Deferred Ideas

- The remaining documentation drift from the grounding, as a separate quick task for the Data Science owner: `rest-api.md` items R1 to R5 (readable-objects list, filters on computed columns, "up to four rows", AUSTIN status, delivery-history wording), handoff H2 and H3, PRD P1 to P3, COLUMN-GUIDE C1, and the read examples that omit `rating_basis` (V13). See `grounding/findings.md`.
- The Test and Evaluation Report's "React application with a Flask back end" wording (untracked in the main checkout).

</deferred>

---

*Phase: 01-foundation-and-fail-safe*
*Context gathered: 2026-11-25*
