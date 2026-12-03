# Phase 1: Detail view and current conditions - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-11-30
**Phase:** 1-Detail view and current conditions
**Areas discussed:** Where city_rating comes from, Keeping the page fresh, Data late and mismatched rows, Page address and entry point

---

## Where city_rating comes from

### Who writes the city_rating read?

| Option | Description | Selected |
|--------|-------------|----------|
| Ask Aaron (recommended) | Allie writes the exact spec; Aaron adds it to dlrcore and its tests; plans build against the signature and stub it until it lands; first plan waits | ✓ |
| Thin reader in the detail app | citydetail/reads.py on dlrcore.supabase.fetch with its own cache, lock and back-off; a second copy of the rules | |
| Add it to dlrcore yourself | Own commit, tell Aaron afterwards; breaks the "dashboard-detail asks, it does not edit" rule | |

**User's choice:** Ask Aaron
**Notes:** `_cached_read` and `_locks` in `dlrcore.datalayer` are private and keyed by fixed endpoint names; a per-city read needs four fixed keys added inside dlrcore.

### What should the city_rating read return?

| Option | Description | Selected |
|--------|-------------|----------|
| Two reads, split by phase (recommended) | `get_city_newest(city_key)` now; `get_city_history(city_key, hours)` in Phase 2 | ✓ |
| One read with the whole window | `get_city_ratings(city_key, hours)` with every column both phases need | |
| One read with named column sets | `get_city_ratings(city_key, hours, columns="detail" or "history")` | |

**User's choice:** Two reads, split by phase
**Notes:** Phase 1 only needs the newest row; Phase 2's chart needs a narrower column list.

### What does the page show when only the city_rating read fails?

| Option | Description | Selected |
|--------|-------------|----------|
| Last good values with an as-of time (recommended) | Sections keep numbers with "Details as of <time>"; ordinary database banner explains | ✓ |
| Hide numbers and show a notice | "Details unavailable right now" | |
| Mixed | Keep About this rating and Technical details, hide weather and forecast | |

**User's choice:** Last good values with an as-of time
**Notes:** If the read has never succeeded in this process, all options show the unavailable notice.

### How should Phase 1 handle the three day-ahead Technical details fields?

| Option | Description | Selected |
|--------|-------------|----------|
| Defer to Phase 2 and amend the criterion (recommended) | Phase 1 lists 19 city_rating fields; Day-ahead group arrives with DATA-04 | ✓ |
| Build all 22 in Phase 1 | Aaron extends DAY_AHEAD_SELECT and adds a day_ahead_status read; DATA-04 moves into Phase 1 | |
| Show 19 plus a pointer line | Same as deferring, with a "see Tomorrow's outlook" line | |

**User's choice:** Defer to Phase 2 and amend the criterion
**Notes:** Found while checking COLUMN-GUIDE: `band_source` and `issued_at` are day_ahead_upcoming columns, `missing_targets` is a day_ahead_status column. Only 19 of DET-06's 22 fields come from city_rating.

---

## Keeping the page fresh

### How does the page notice a newer hour?

| Option | Description | Selected |
|--------|-------------|----------|
| Poll own endpoint in step with the overview (recommended) | Detail script polls its own endpoint every refresh_after_s (2 min); rewrites sections when valid_time changes | ✓ |
| Keep 10 minutes and watch the card | Poll every 10 min plus refresh when current_until_display on the card changes | |
| Ask Aaron for a hook | live.js event or a valid_time payload key; keeps the literal 10-minute poll | |

**User's choice:** Poll own endpoint in step with the overview
**Notes:** live.js has no event or payload accessor and the /api/ratings/ payload has no valid_time. DATA-03's "10 minutes and as soon as the overview sees a newer hour" is reworded.

### What happens when a new hour arrives while the operator is reading?

| Option | Description | Selected |
|--------|-------------|----------|
| Update silently, in place (recommended) | Numbers and as-of time change; Technical details keeps its open state; no extra announcement | ✓ |
| Update in place and announce politely | Adds an announcer line such as "Austin details updated for 3:00 PM CST" | |
| Keep old values visible for one refresh | Previous hour shown beside the new | |

**User's choice:** Update silently, in place
**Notes:** None.

---

## Data late and mismatched rows

### What do the sections show while the card says Data late or Data unavailable?

| Option | Description | Selected |
|--------|-------------|----------|
| Hide right-now sections, keep reference ones (recommended) | Drivers and forecast replaced by a line; About this rating and Technical details stay | |
| Show everything with an as-of label and a late note | All sections stay, each marked "as of <time>" with a late line | ✓ |
| Hide all detail sections | Page is the card and a notice | |

**User's choice:** Show everything with an as-of label and a late note
**Notes:** Recommendation was the first option; the user chose to keep everything visible. Risk of old weather beside a Data late headline is mitigated by the label and note, and by the forecast-hour wording below. Data unavailable and a city with no row still show the plain notice.

### What if the newest city_rating row is a different hour from the card's row?

| Option | Description | Selected |
|--------|-------------|----------|
| Own-hour label, no special case (recommended) | Sections carry "Details for <time>" from the details row's valid_time | ✓ |
| Hold details until hours match | "Details updating…" until the next refresh | |
| Show a mismatch notice | Explicit line naming both hours | |

**User's choice:** Own-hour label, no special case
**Notes:** The hour difference lasts up to about two minutes at the hour boundary.

### How should the forecast line say which hour it covers?

| Option | Description | Selected |
|--------|-------------|----------|
| Name the hour in every state (recommended) | "Next hour (1:00 PM CST): ..." in all states | |
| Name the hour only when Data late | "For 1:00 PM CST: ..." when late; "Next hour: ..." otherwise | ✓ |
| Keep "Next hour" everywhere | Rely on the as-of label | |

**User's choice:** Name the hour only when Data late
**Notes:** Recommendation was the first option. Accepted residual risk: a current-but-old row (60 to 90 minutes) still says "Next hour".

---

## Page address and entry point

### What does the page address look like?

| Option | Description | Selected |
|--------|-------------|----------|
| /city/<slug>/ (recommended) | /city/austin/, /city/corpus-christi/; URL name city_detail; unknown slug gives page without a card, 200 | ✓ |
| /detail/?category=Austin | Matches the existing pages and foundation example | |
| /city/AUSTIN/ | Uses internal city keys | |

**User's choice:** /city/<slug>/
**Notes:** City keys such as CORPUS_CHRISTI are what the plain-language rule says never to show.

### How does an operator get to the page before the overview exists?

| Option | Description | Selected |
|--------|-------------|----------|
| Add a "Details" link to the Home panel (recommended) | One line in homepage/templates/home.html; tell Aaron; overview cards replace it later | ✓ |
| No link until the overview lands | Reach the page by URL only | |
| Own city switcher on the page | Row of four city links on the detail page | |

**User's choice:** Add a "Details" link to the Home panel
**Notes:** One-line edits to INSTALLED_APPS and urls.py are also told to Aaron.

### Layout when sections change, and room for Phase 2

| Option | Description | Selected |
|--------|-------------|----------|
| Reserve space for notes, no Phase 2 placeholder (recommended) | As-of lines and the late-note slot always take their height; Phase 2 inserts sections in ch. 5.6 order | ✓ |
| Reserve Phase 2's space too | Two empty boxes now | |
| Put Phase 2 sections after Technical details | Breaks ch. 5.6 order | |

**User's choice:** Reserve space for notes, no Phase 2 placeholder
**Notes:** UI-04: values update in place and the layout does not shift.

---

## Claude's Discretion

- Module layout inside the detail app, JSON field names of the detail endpoint, and the data- hooks the script uses.
- Grouping, order and labels of the 19 Technical details fields, and whether UTC is shown beside Central Time.
- Which normal rating the forecast percentages use; exact wording of the late note and the "Details unavailable" text (from the UI-SPEC).
- Own wording, cross-city and secret-leak checks for the detail pages, since Aaron's foundation tests are not edited by this workstream.

## Deferred Ideas

- Day-ahead group of Technical details (`band_source`, `issued_at`, `missing_targets`): Phase 2.
- `get_city_history(city_key, hours)`: Phase 2.
- A live.js hook or valid_time payload key, if the 2-minute poll proves too heavy.
- Announcing detail updates to screen readers: revisit after the Phase 3 usability review.
- Naming the forecast hour in the 60-to-90-minute "current but old" case: revisit in Phase 3.
