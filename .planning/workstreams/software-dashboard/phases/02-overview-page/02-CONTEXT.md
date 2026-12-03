# Phase 2: Overview page - Context

**Gathered:** 2026-11-28
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 2 builds the four-card overview on top of the Phase 1 foundation: an operator who does not know the system can tell from it, in five seconds, which cities are above or below normal, which are on their normal rating, and which have late data. It delivers:

- the overview page at `/`, replacing today's single-city Home page;
- four city cards in the fixed order Austin, Corpus Christi, Midland, El Paso, each a link to that city's detail URL;
- the summary line that counts cities per state and names the late and below-normal cities;
- the card contents of ch. 5.2 to 5.5: state in words and an icon, percentage headline with amps beneath, "Updated N min ago", "Current until", the Provisional badge, the Normal-rating reasons, and the fixed estimate label;
- the ISO 9241 items the traceability list assigns to SD-2.

It does not build the detail view (`dashboard-detail` workstream), the history chart, the day-ahead outlook, or the Phase 3 usability review. Requirements: OVR-01, OVR-02, OVR-03, STA-01, STA-04, STA-05, HEAD-01, FRESH-01, LBL-01, UI-01, UI-02, UI-05, UI-06, UI-07, UI-08, UI-11, UI-12, UI-16 (ROADMAP.md, Phase 2 success criteria 1 to 5).

</domain>

<decisions>
## Implementation Decisions

### Carried forward (decided before this discussion; do not re-open)
- Django 5.2, server-rendered, plain JavaScript with no build step; the shared data layer, `decide_state`, the schema 1 JSON at `/api/ratings/` and `live.js` come from Phase 1 (01-CONTEXT.md D-01 to D-07; FOUNDATION-INTERFACE.md).
- Design tokens, the four type sizes, spacing, the four status roles with their colours, the five icons, the state badge, the banner and the age phrases are locked in 01-UI-SPEC.md. Phase 2 adds layout and component rules only, with no new colour, type size or spacing value (UI-SPEC "Reuse Notes").
- State wording, headline strings, amps lines, reasons and Data late versions come from the server; the script holds no state wording (01-UI-SPEC Interaction Contract 4).
- Card width at 1366px is about 307px (four cards, three 24px gaps); the headline reserves two lines (2 x 44 x 1.2) so a state change does not resize a card (01-UI-SPEC Typography).
- Normal rating in use shows its plain reasons on the card (STA-03) and is never styled as caution or error.

### Card click target (OVR-03)
- **D-01:** Each card links to a fixed URL `/city/<slug>/` (slugs `austin`, `corpus-christi`, `midland`, `el-paso`). Until the `dashboard-detail` app exists, Phase 2 adds that route as a redirect to `/history/?category=<display name>`. The detail workstream takes the route over later and the overview's links do not change. An unknown slug is treated as no city, never an error page (FOUNDATION-INTERFACE.md). - **Reversibility:** costly - the URL shape is a contract with the `dashboard-detail` workstream; changing it later touches both workstreams' links and routes.
- **D-02 (amended 2026-11-28 after research, see D-16):** The whole card is one link (a single `<a>` wrapping the card). Click anywhere, or Tab and Enter. Its accessible name comes from the card's visible content, with no `aria-label`.
- **D-03:** The back control is an "Overview" link in the shared header nav, pointing to `/`, so every page (the detail view included) has the way back. Browser Back also works. The detail view does not need its own back link.
- **D-04:** A card is always a link, in every state, Loading and Data unavailable included. The detail view shows its own state.

### Overview and the old Home page
- **D-05:** The overview replaces Home at `/`. The city dropdown and single-panel Home page are removed. An old `/?category=<display name>` link redirects to that city's `/city/<slug>/`; an unknown or empty `category` shows the overview.
- **D-06:** The header nav becomes "Overview · History · Forecast" ("Ratings" is renamed "Overview"). History and Forecast stay until `dashboard-detail` Phase 2 replaces or redirects them.
- **D-07:** The page title and h1 stay "Line ratings".

### Card contents and fit
- **D-08:** Headline layout: for percentage states the figure ("+18%", "12%" with "below normal") is set at Headline 44px with the words ("above normal", "below normal") at Heading 20px beneath it. Word-only headlines ("Same as normal", "At normal rating", "Use normal rating") are set at 44px inside the same reserved two-line height. The split must come from server-supplied strings, not from the script cutting a phrase. The planner decides whether that needs an additive payload field.
- **D-09:** State colour reaches the badge (as in Phase 1) plus a 4px band along the top edge of the card in the role's edge colour. No tinted card background, and no new hue.
- **D-10:** LBL-01 is built as written: the fixed label "Model estimate · not a verified line limit" on every card, held in one constant. Open question Q1 (Data Science owner) is recorded as an open dependency, not a blocker. If the answer is no, the fallback is the expandable full text of ch. 5.5, with no layout redesign.
- **D-11:** Hover: the card's 1px border changes from Border `#7C8696` to `#1F2933` and the cursor becomes a pointer. Keyboard focus gets the 3px Accent ring with a 2px offset. No shadow, no transition, no extra "Details" text.

### Summary line (OVR-02)
- **D-12 (order amended by D-17):** The count line lists only the states that have at least one city, using the state labels: "2 weather-based · 1 normal rating in use · 1 data late". When all four are the same it reads "4 weather-based". It never shows a rating or capacity value.
- **D-13:** The named cities go on a second line, for example "Data late: Midland · Below normal: El Paso". The second line's height is always reserved, even when empty, so the card row never moves when it appears (UI-04).
- **D-14:** Django renders the summary on page load. The JSON carries the label words the summary needs, and `live.js` recounts from the cards' current states whenever a card's state changes, including the offline turn to Data late, so the summary can never say "weather-based" for a card that shows Data late. This is an additive change to `live.js` and, if needed, the payload. The schema stays 1, and FOUNDATION-INTERFACE.md is updated with it. - **Reversibility:** costly - the payload and the `live.js` hooks are the shared interface the `dashboard-detail` workstream builds against.
- **D-15:** The summary line is not an `aria-live` region. Phase 1's per-card announcer already speaks each state change, and a live summary would say every change twice. The summary is read as normal text on page load.

### Amendments after research (owner decisions, 2026-11-28)
- **D-16:** The card link carries no `aria-label`. Research showed the announcer sentence as `aria-label` fails axe-core's `label-content-name-mismatch` (WCAG 2.5.3, level A), goes stale offline and omits "Provisional". The name comes from visible content, and the Phase 1 per-card announcer stays unchanged. Supersedes the naming part of D-02.
- **D-17:** Count-line order follows the spec's example: weather-based, below normal, normal rating in use, data late. The named line lists late cities first: "Data late: … · Below normal: …". Both orders are held as data in the payload's `summary` block, so changing either is a one-line edit. **Owner decision at Phase 2 UAT (2026-11-29):** a Data unavailable city is counted but not named on the second line (code review WR-03, accepted as is).
- **D-18:** The Provisional badge sits right-aligned in the city-name row, above the state badge, so the worst-case card bottom stays about 749px inside the 768px viewport. STA-05 text and tooltip are unchanged. This replaces "beside the state label" and the Discretion item about Provisional placement.
- **D-19:** axe-core 4.14.1 (`axe.min.js`, MPL-2.0) is vendored as one test-only file, loaded by Playwright with `add_script_tag` and never served to operators. Approved by the owner on the condition that the executor downloads it from the official dequelabs GitHub release and checks it against the release hash before committing. No npm, no PyPI wrapper. **Source changed with the owner's approval at the 02-02 checkpoint (2026-11-29):** the v4.14.1 GitHub release has no file attached, so the file comes from dequelabs' npm registry tarball (fetched with curl, no npm tool) and its hash matches `sri-history.json` at the GitHub tag.

### Claude's Discretion
- Names, view and template layout of the overview inside `homepage` (or a new app), and where the slug-to-city map lives (one place, shared with the redirect).
- The wording and look of the summary line in the Loading and never-had-data states, within the plain-language rule (no digits while Loading, UI-13).
- Card stacking below 768px (one column in the fixed order, UI-01) and the order of rows inside a card, following UI-02's hierarchy: state and headline, amps, freshness, label.
- Where "Updated N min ago" and "Current until 3:30 PM CST" sit inside the freshness group, and where the Provisional badge sits beside the state label (STA-05 text and tooltip are fixed).
- Whether the redirect in D-01 is a Django `RedirectView` or a small view, and the HTTP status (temporary redirect expected, since the target changes later).
- How the page-wide guards (`every_page_response`, cross-city scan) are extended to cover the overview's states.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements and decisions
- `.planning/workstreams/software-dashboard/docs/DASHBOARD-REQUIREMENTS.md` - ch. 5.1 (OVR-01 to OVR-03), ch. 5.2 state table and STA-01 to STA-05, ch. 5.3 HEAD-01, ch. 5.4 FRESH-01, ch. 5.5 LBL-01, ch. 6 UI rules (UI-01, UI-02, UI-05 to UI-08, UI-11, UI-12, UI-16), ch. 11 open questions Q1 and Q9
- `.planning/workstreams/software-dashboard/REQUIREMENTS.md` - checklist of the same IDs
- `.planning/workstreams/software-dashboard/ROADMAP.md` - Phase 2 goal and success criteria 1 to 5
- `.planning/workstreams/software-dashboard/STATE.md` - accumulated decisions, including Phase 1's
- `.planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-CONTEXT.md` - Phase 1 decisions D-01 to D-14

### Design contract (reuse, do not redefine)
- `.planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-UI-SPEC.md` - tokens, type sizes, colour roles, icons, state badge, banner, age phrases, in-place update rules, announcer, and "Reuse Notes for Phase 2"

### Foundation interface
- `.planning/workstreams/software-dashboard/docs/FOUNDATION-INTERFACE.md` - schema 1 JSON fields, the page shell and its `live` flag, `live.js` DOM hooks (`data-city`, `data-state`, announcer), the change rules ("A rename... bumps schema to 2"), page-wide guards to extend
- `.planning/workstreams/software-dashboard/docs/ISO-9241-TRACEABILITY.md` - the rows marked SD-2 that Phase 2 must pass (success criterion 5); the Learnability row notes card clickability is only partly covered

### Parallel workstream
- `.planning/workstreams/dashboard-detail/ROADMAP.md` and `.planning/workstreams/dashboard-detail/HANDOFF.md` - the detail view is its own app (`frontend/citydetail/`); it takes over `/city/<slug>/` (D-01) and relies on the header "Overview" link (D-03)

### Contract and data
- `docs/integration/rest-api.md` - the database contract; `rating_basis` with every value (bears on Q1 and LBL-01)
- `.planning/workstreams/software-dashboard/docs/COLUMN-GUIDE.md` - columns and the plain reasons of ch. 3

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `frontend/dlrcore/payload.py` `build_payload`, `frontend/dlrcore/states.py` `decide_state`: already produce per-city state, label, headline, amps line, reasons, age and late moment for all four cities.
- `frontend/dlrcore/templates/dlrcore/_city_panel.html`: the Phase 1 panel; the card is its four-up counterpart and keeps the same `data-city` / `data-state` hooks.
- `frontend/dlrcore/static/dlrcore/live.js`: already finds panels with `querySelectorAll('[data-city]')`, so it drives four cards without change. The summary recount (D-14) is the new hook.
- `window.DLRLive.agePhrase` and `dlrcore/tests/age_phrase_vectors.json`: the shared age algorithm.
- `frontend/homepage/static/css/style.css`: the `:root` token block and shared component rules.

### Established Patterns
- Pages extend `dlrcore/base.html` with the `live` flag; the header nav is a block in `base.html` (currently "Ratings · History · Forecast", to become D-06).
- Tests: Django `TestCase` for server output, Playwright (`--tag browser`) for live behaviour; verify commands from Phase 1 run `cd frontend && .venv/bin/python manage.py test ...`.
- Page-wide guards (`dlrcore/tests/test_wording.py` `every_page_response`, `test_no_secret_in_output.py`, `test_no_cross_city.py`) must include the overview's states.

### Integration Points
- `frontend/frontend/urls.py`: `/` points at the overview; add `/city/<slug>/` (redirect for now, D-01).
- `frontend/homepage/views.py` `home_page` and `templates/home.html`: replaced by the overview (D-05).
- `frontend/dlrcore/templates/dlrcore/base.html`: nav rename (D-06).

</code_context>

<specifics>
## Specific Ideas

- Summary examples: "2 weather-based · 1 normal rating in use · 1 data late" and "Data late: Midland · Below normal: El Paso".
- Card hierarchy top to bottom: 4px role band, city name and state badge (with Provisional beside it), headline (figure plus words), amps line, freshness group, estimate label.
- Height budget checked during discussion: header about 100px, banner slot 48px, summary about 48px, card about 360px, so roughly 560px against the 768px viewport.

</specifics>

<deferred>
## Deferred Ideas

- Open question Q1 (fixed short label vs full `rating_basis`) awaits the Data Science owner; tracked in DASHBOARD-REQUIREMENTS.md ch. 11, not a Phase 2 task (D-10).
- Open question Q9 (store the percentage as a column) awaits the Data Science owner; Phase 2 keeps the named SW-NF4 exception of ch. 5.3.

None of the discussion went outside the phase scope.

</deferred>

---

*Phase: 02-overview-page*
*Context gathered: 2026-11-28*
