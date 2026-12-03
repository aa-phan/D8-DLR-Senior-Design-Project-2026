---
phase: "01"
slug: "detail-view-and-current-conditions"
status: draft
shadcn_initialized: false
preset: none
created: "2026-11-30"
---

# Phase 1 - UI Design Contract

> Visual and interaction contract for Phase 1 (Detail view and current conditions), workstream dashboard-detail. Drafted inline by the orchestrator because the gsd-ui-researcher subagent failed three times at launch (API 400, no work done). It has NOT been verified by gsd-ui-checker; see Checker Sign-Off.

**What this contract covers.** The page for one city at `/city/<slug>/` (CONTEXT D-11), below the shared city card: the late and refresh note slot, "Why the rating is what it is" (DET-01), "Next hour" (DET-02), "About this rating" (DET-05) and the collapsed "Technical details" (DET-06, 19 fields, D-07). It does not specify the shared card, the banners, the badge or the shell: those are the software-dashboard Phase 1 contract (`../../software-dashboard/phases/01-foundation-and-fail-safe/01-UI-SPEC.md`) and this page includes them unchanged. It has no history chart, no day-ahead outlook and no placeholder for them (D-13).

**Sources.** `01-CONTEXT.md` (D-01 to D-13, locked), the software-dashboard Phase 1 UI-SPEC (tokens and shared components), `DASHBOARD-REQUIREMENTS.md` ch. 2.3, 5.6, 6 and 7 (cited by requirement ID), `FOUNDATION-INTERFACE.md`, `COLUMN-GUIDE.md`, and the real `style.css` and `_city_panel.html`. Where a value is a default rather than an upstream decision, the row says "default".

**Document style.** No em dashes or en dashes in this document. Where the screen must show a dash for a missing value (UI-08), this contract names it by code point (U+2014), so the character never appears here.

---

## Design System

| Property | Value |
|----------|-------|
| Tool | none (hand-written Django templates, one stylesheet of its own, one plain-JavaScript file; no component library, no CSS framework, no build step) |
| Preset | not applicable |
| Component library | none |
| Icon library | none. Reuses the shared inline SVG icons (24 by 24, 2px stroke, `currentColor`, `aria-hidden="true"`). This page needs one: Clock, for the late and refresh notes, copied from `_city_panel.html`. |
| Font | The shared system UI stack. Amps, percentages, times and ages use `font-variant-numeric: tabular-nums` (UI-04). |
| Theme | One light theme (UI-05). |
| Stylesheet ownership | The page links `frontend/homepage/static/css/style.css` for tokens and shared rules and adds ONE file of its own for detail-only rules (for example `frontend/citydetail/static/citydetail/detail.css`). The new file uses only the existing custom properties. It declares no hex value, no font size and no spacing value outside the token scale; the token block stays in `style.css` (FOUNDATION-INTERFACE "Stylesheet ownership"). Because `base.html` has no head block, the second stylesheet is linked at the top of the page's `content` block, which browsers accept (FOUNDATION-INTERFACE, Templates). |

shadcn gate: not run. The stack is Django, not React, Next.js or Vite. Registry vetting: not applicable.

---

## Spacing Scale

Reuses `--space-xs` to `--space-3xl` unchanged (4, 8, 16, 24, 32, 48, 64 px). No new values.

| Token | Value | Usage on the detail page |
|-------|-------|--------------------------|
| xs | 4px | Gap between a section heading and its "Details for" line; gap between a driver's value and its explanation lines; gap between a technical field's label and value when stacked |
| sm | 8px | Icon-to-text gap in the note; padding inside the Technical details summary (vertical); gap between a driver's name and its value on one line |
| md | 16px | Gap between the content blocks inside a section; padding inside the summary (horizontal); gap between the driver rows |
| lg | 24px | Section padding; gap between the card, the note slot and each section |
| xl | 32px | Page side padding (shared container) |
| 2xl | 48px | Note slot minimum height |
| 3xl | 64px | Space below the last section |

Layout locks:

| Property | Value |
|----------|-------|
| Page container | The shared one: `max-width: 1440px`, centred, `padding-inline: 32px` |
| Detail column | One column, `max-width: 640px`, left-aligned, the same width as the shared city panel so the card and every section share one edge (default; chart and outlook in Phase 2 may widen their own sections) |
| Section | White surface, 1px Border, 4px radius, padding 24px; sections separated by 24px |
| Below 768px viewport width | The same single column; nothing overlaps or is cut off; vertical scrolling only (UI-01) |
| Order, top to bottom | Shared banner slot, back link, shared city card, note slot, Why the rating is what it is, Next hour, About this rating, Technical details |

Exceptions: the Technical details summary is 40px high (a control height, as the shared select and button; a multiple of 4, not a gap). The note slot and "Details for" line use minimum heights so a state change moves nothing (UI-04).

---

## Typography

Reuses the four shared sizes and two weights. No new size.

| Role | Size | Weight | Line Height | Used on the detail page |
|------|------|--------|-------------|--------------------------|
| Body | 16px | 400 | 1.5 | Forecast sentences, explanations, the "About this rating" text, notes, technical field values, the "Details for" line (in muted colour) |
| Label | 16px | 600 | 1.5 | Driver names, technical field labels and group names, the back link, the summary text |
| Heading | 20px | 600 | 1.2 | Section headings (h2) and the driver values ("86 °F") |
| Display | 28px | 600 | 1.2 | Page title (h1), "Rating details" |
| Headline | 44px | 600 | 1.2 | Used only by the shared card. Nothing in the detail sections uses it. |

Nothing is below 16px (UI-02). The `rating_basis` text and the alerts text wrap; they are never truncated, clipped or ellipsised.

---

## Color

Reuses the Phase 1 foundation tokens exactly (surface, text, muted text, border, hairline, accent and the four status roles). No new hue and no new hex value.

| Role | Value | Usage on the detail page |
|------|-------|--------------------------|
| Dominant (60%) | `#F3F4F6` | Page background |
| Secondary (30%) | `#FFFFFF` | Sections, the Technical details summary |
| Accent (10%) | `#111827` | Reserved for the keyboard focus ring (3px, 2px offset) and links (the back link); nothing else |
| Text / Text muted | `#1F2933` / `#4B5563` | Body text / the "Details for" line, the sunlight note, technical field names in parentheses |
| Border | `#7C8696` | Section and summary borders |
| Hairline | `#D5D9E0` | Row separators between technical fields (decorative only) |

Status roles used: Caution (text `#5C3D00` on tint `#FFF3D1`, edge and icon `#9A6700`) for the note slot, matching Data late. The details page uses no Informational, Neutral or Error colour of its own; those come only from the shared card and banners. The note is never red: red is reserved for the shared outage banners (UI-05). The note carries the Clock icon and words, never colour alone (STA-01).

---

## Copywriting Contract

All strings follow the plain-language rule (ch. 2.3) everywhere except inside Technical details and the verbatim "About this rating" text. All wording is produced by the server and arrives in the page or the detail endpoint; the page script holds none of it (CONTEXT D-04, FOUNDATION-INTERFACE). One time format: "2:00 PM CST" or "2:00 PM CDT", the abbreviation matching the date (UI-07). Amps are whole numbers with a thousands separator and "A" (UI-06).

### Page and sections

| Element | Copy |
|---------|------|
| Page title (h1) | "Rating details" |
| `<title>` | "<City> details - Line ratings"; for an unknown city, "City details - Line ratings" |
| Back link | "Back to ratings" (links to Home) |
| Unknown city (no card) | h2 "Choose a city", body "That city was not found. Go back to the ratings and pick one." |
| Section heading, DET-01 | "Why the rating is what it is" |
| Section heading, DET-02 | "Next hour" |
| Section heading, DET-05 | "About this rating" |
| Technical details control | "Technical details" (summary text) |
| Details time line, normal | "Details for 2:00 PM CST" (D-09; the time is the details row's own hour) |
| Details time line, late card or failed refresh | "Details as of 2:00 PM CST" (D-03, D-08) |

### Note slot (one note at a time; priority top to bottom)

| Situation | Copy |
|-----------|------|
| Card is Data late (D-08) | "This rating is late. The details below are from the last update and may be out of date." |
| Only the details read failed, last good values kept (D-03) | "Can't refresh these details right now. Showing the last update. This page updates automatically when they're back." |
| Neither | The slot is empty and keeps its height |

### DET-01 Why the rating is what it is

| Driver | Name | Value format | Explanation (fixed, DET-01) |
|--------|------|--------------|-----------------------------|
| `air_temp_c` | "Air temperature" | "86 °F" | "Hotter air lowers the rating." |
| `wind_perp_ms` | "Wind across the line" | "11 mph" | "Wind across the wires cools them and raises the rating." |
| `solar_radiation_wm2` | "Sunlight strength" | "612 W/m²" | "Strong sun heats the wires and lowers the rating." Plus the note under the value: "0 at night, highest around midday" |

Rules:
- Conversions (UI-06): 30 °C is "86 °F"; 5 m/s is "11 mph". Whole numbers; round half up.
- A missing reading: the value shows "No weather reading" and no number, never 0 (UI-08, DET-01). The explanation stays. If all three are missing, the section shows one line "No weather reading" instead of the three rows.
- The explanations describe the physics in general and never claim how much a driver moved this hour's rating (DET-01).
- Normal rating in use: the section first shows the label "Reason" and the same plain reason lines the card shows (from the same payload entry, in check order), then the three drivers under the label "Weather at that time". The other states show the drivers directly with no reason block.

### DET-02 Next hour

| `forecast_status` | Copy |
|-------------------|------|
| `ok`, card not late | "Next hour: likely between 1,950 A and 2,250 A (most likely 2,100 A)" |
| `ok`, card is Data late (D-10) | "For 1:00 PM CST: likely between 1,950 A and 2,250 A (most likely 2,100 A)" |
| `cold_start` | "Next-hour forecast not available yet: the system is still collecting history." |
| `failed` or empty | "Next-hour forecast not available this hour." |

- Under an `ok` line, a second line gives the range against the normal rating in words: "That is 4% below normal to 7% above normal (most likely 2% above normal)." Each figure is whole and uses the card's phrasing: "N% above normal", "N% below normal", "same as normal" at 0% (ch. 5.2, UI-06). The normal rating is the details row's `static_rating_amps`.
- For `cold_start`, `failed` and empty, no number and no percentage appears anywhere in the section (DET-02 "done when").
- An `ok` row with any of the three forecast numbers missing shows the `failed` line, never a partial range (decision of this contract, see Open Items).
- The hour in the Data late line is the row's `valid_time` plus `forecast_horizon_min`, in Central Time. The 60 to 90 minute "current but old" case keeps "Next hour" (D-10 accepted risk).
- A fixed note follows in every case, in muted text: "If the next hour's rating fails a safety check, the normal rating applies instead." (DET-02)

### DET-05 About this rating

| Element | Copy |
|---------|------|
| Body | The newest details row's `rating_basis`, character for character, HTML-escaped, with its own line breaks kept (`white-space: pre-wrap`), `overflow-wrap: anywhere`, never truncated (DET-05, LBL-01) |
| Missing | The dash (U+2014) with "No data" |

The text is exempt from the plain-language wording guard because it is the contract's own label (DET-05 requires it verbatim). The guard must skip it by selector, not by loosening its word list.

### DET-06 Technical details (19 fields, D-07)

Collapsed by default on first open and on every full page load. Engineering vocabulary is allowed in this section only (ch. 2.3). Each field shows a label, the column name in parentheses in muted text, and the value. A missing value shows the dash (U+2014) with "No data".

| Group | Label (column) | Value format |
|-------|----------------|--------------|
| Weather source | "Weather station (`station_id`)" | as stored |
| | "Weather reading time (`observation_time`)" | "Nov 27, 3:00 PM CST (Nov 27, 9:00 PM UTC)" |
| | "Temperature source (`temp_source`)" | as stored |
| | "Wind source (`wind_source`)" | as stored |
| | "Sunlight source (`solar_source`)" | as stored |
| | "Wind speed (`wind_speed_ms`)" | "5 m/s (11 mph)" |
| | "Wind direction (`wind_direction_deg`)" | "270 degrees" |
| Safety checks | "Raw alerts (`alerts`)" | the raw text, escaped, wrapped |
| | "Anomaly detector method (`detector_signal`)" | as stored |
| Megawatts | Group note: "per wire, at power factor 0.95; not the line's total capacity" | |
| | "Rating (`rating_mw`)" | "2.15 MW", two decimals |
| | "Normal rating (`static_rating_mw`)" | "1.83 MW", two decimals |
| | "Line voltage (`line_voltage_kv`)" | "138 kV" |
| | "Power factor (`power_factor`)" | as stored |
| Forecast | "Forecast method (`forecast_method`)" | as stored |
| | "Forecast horizon (`forecast_horizon_min`)" | "60 min" |
| Provenance | "Settings version (`config_version`)" | as stored |
| | "Run ID (`run_id`)" | as stored |
| | "Software version (`pipeline_version`)" | as stored |
| | "Computed at (`computed_at`)" | "Nov 27, 3:01 PM CST (Nov 27, 9:01 PM UTC)" |

Times here include the date and show UTC beside Central Time, which DET-06 allows. The Day-ahead group (`band_source`, `issued_at`, `missing_targets`) is not on the page in Phase 1; it arrives in Phase 2 (D-07).

### Missing, unavailable and empty states

| Situation | Copy |
|-----------|------|
| Missing single value | The dash (U+2014), `title="No data"`, visually hidden "No data" (UI-08) |
| Details read never succeeded, or card is Data unavailable (D-03, D-08) | In place of each section body: "Details unavailable right now. This page updates automatically when they're back." The headings stay. |
| City has no row at all (UI-15, D-08) | In place of each section body: "There are no details to show yet because no rating has been received for <City>." |
| Loading shell (UI-13) | Section headings stay; bodies show grey placeholder bars, no digits, `aria-busy="true"` on each section |
| Screen-reader update | None for details updates (D-06). The shared card announcer still announces a state label change. The note slot is a polite live region. |

---

## Component Contract

Project-defined parts from plain HTML and the tokens above. No installed package, so no provenance line.

| Component | Rules |
|-----------|-------|
| Back link | A text link in Label style, Accent colour, underlined on hover and focus, placed above the card, 24px below the banner slot. |
| Note slot | A block always present between the card and the first section, `min-height: 48px`, `role="status"` and `aria-live="polite"`. A note inside it: Caution tint background, 1px Caution edge, 4px radius, padding 8px 16px, 24px Clock icon in the edge colour, text in Caution text colour at Body size, icon-to-text gap 8px. Empty: no box, the height stays reserved. Width 640px, wraps to two lines at that width. |
| Detail section | White surface, 1px Border, 4px radius, padding 24px, 640px max. Rows in order: h2 (Heading), "Details for" line (Body, muted colour, `min-height: 24px`, 4px below the heading), then the body, 16px below. |
| Driver row | One row per driver: the name (Label) and the value (Heading) on one line, 8px apart, wrapping when narrow; below them the fixed explanation (Body); the sunlight note (Body, muted) under its value. 16px between rows. |
| Forecast block | The sentence (Body), the percentage line (Body), then the fixed safety note (Body, muted) 8px below. Amps and percentages in tabular numerals. |
| About text | Body text, `white-space: pre-wrap`, `overflow-wrap: anywhere`, no max-height. |
| Technical details | A native `<details>` with a `<summary>`. Summary: 40px high, Label style, padding 8px 16px, white surface, 1px Border, 4px radius, hover border Text colour, the browser's marker kept. When open: field groups as headings (Label) with a `<dl>` each; label and value side by side from 768px wide, stacked below; row separators in Hairline; row minimum height 40px. The script never replaces this element. |
| Missing-value dash | The shared pattern: U+2014 in a `<span>` with `title="No data"` and a `.sr-only` "No data". |
| Placeholder bar | The shared static `#E9ECEF` bar, 4px radius, the height of the line it stands for. No shimmer. |

---

## Interaction Contract

### Layout stability and refresh (UI-04, UI-11, D-05, D-06, D-13)

1. The server renders the page complete (D-02 of the foundation). The detail script then polls the detail endpoint every `refresh_after_s` (2 minutes, never below 60), stops while the tab is hidden and fetches at once when it becomes visible (D-05).
2. When the answer's `valid_time` changes, the script rewrites text and attributes only: the weather numbers, the forecast sentences, the "About this rating" text, the technical values and each "Details for" line. It never re-creates a section, never replaces the `<details>` element, never calls `location.reload` or `scrollTo`, never moves focus, and announces nothing (D-06).
3. Technical details keeps its open or closed state through every in-place update. A full page load returns it to collapsed (DET-06 "collapsed on first open"); the page stores nothing in the browser.
4. State changes change text, the note and the "Details for" or "Details as of" wording, and nothing else. The note slot (48px), the "Details for" lines (24px) and every row height are reserved, so nothing moves (D-13).
5. No CSS animation or transition runs on any update, hover or load. A highlight flash on a changed value is not allowed. No sound, no dialog (UI-11, UI-12).
6. A failed detail refresh keeps every value, switches the lines to "Details as of" and shows the refresh note (D-03). A later successful refresh clears both.

### Keyboard and focus (UI-16)

Tab order, top to bottom: the shared nav links, the back link, the Technical details summary. The card, the note and the sections hold no other controls. Enter or Space toggles the summary. Every control shows the shared 3px Accent focus ring with a 2px offset, which has at least 15 to 1 contrast against every surface here.

### Controls and states

| Control | Default | Hover | Focus |
|---------|---------|-------|-------|
| Back link | Accent text | Underline | 3px Accent ring, 2px offset |
| Technical details summary | White, 1px Border | Border `#1F2933` | 3px Accent ring, 2px offset |

---

## UI Considerations

Drafted by hand because the automated UI-consideration probe step was not run (no subagent, and the probe expects a prepared element list). Elements: E1 driver rows, E2 forecast block, E3 About text, E4 Technical details, E5 note slot, E6 "Details for" line, E7 back link. Copy for these states lives in the Copywriting Contract; this table points to it.

Applicable state considerations resolved: 21 covered, 3 backstop, 0 unresolved (11 dismissed with a reason).

| Element | Category | Status | Resolution / Reason |
|---------|----------|--------|---------------------|
| E1 Driver rows | populated | ✅ covered | A fixture row shows all three drivers in °F, mph and W/m² with their fixed explanations (DET-01) |
| E1 Driver rows | partial | ✅ covered | A missing reading shows "No weather reading" for that driver and no zero; all three missing shows the single line |
| E1 Driver rows | empty | ✅ covered | No row, no read ever, or Data unavailable: the section body is the plain notice (Copywriting Contract) |
| E1 Driver rows | error | ✅ covered | A failed details read keeps the last good values with "Details as of" and the refresh note |
| E1 Driver rows | loading | ✅ covered | Placeholder bars, no digits, `aria-busy` |
| E1 Driver rows | long-text | ➖ dismissed | Fixed strings; the longest explanation wraps inside 640px |
| E2 Forecast block | populated | ✅ covered | `ok` shows the range, the percentage line and the fixed note; the Data late card shows the hour-named variant |
| E2 Forecast block | partial | ✅ covered | An `ok` row with any missing number shows the `failed` line and no number |
| E2 Forecast block | empty | ✅ covered | `failed` or empty status shows its fixed line; `cold_start` shows its own line; neither carries a number or percentage |
| E2 Forecast block | error | ✅ covered | Same as E1 error |
| E2 Forecast block | overflow | ✅ covered | The sentence wraps; amps and percentages never clip |
| E3 About text | populated | ✅ covered | Equals the newest row's `rating_basis` character for character |
| E3 About text | long-text | 🧪 backstop | A long `rating_basis` wraps inside 640px with no horizontal scroll at 200% zoom; verified by a 1366px screenshot at 200% zoom (WCAG 1.4.4) |
| E3 About text | empty | ✅ covered | Missing text shows the dash with "No data" |
| E3 About text | error | ✅ covered | Same as E1 error |
| E4 Technical details | populated | ✅ covered | Collapsed on first open; opened it lists all 19 fields in the five groups |
| E4 Technical details | partial | ✅ covered | A missing field shows the dash with "No data"; the row is kept |
| E4 Technical details | long-text | ✅ covered | Raw alerts, run IDs and versions wrap with `overflow-wrap: anywhere`; no truncation |
| E4 Technical details | overflow | 🧪 backstop | At 390 by 844 the label and value stack and the page scrolls vertically only; verified by a screenshot |
| E4 Technical details | zero-one-many | ✅ covered | The field list is fixed at 19; no plural or empty-list case |
| E4 Technical details | loading | ✅ covered | While loading, the summary shows and opening it shows placeholder bars |
| E5 Note slot | populated | ✅ covered | Late note or refresh note, one at a time, late note first; height reserved when empty |
| E5 Note slot | long-text | 🧪 backstop | Both notes fit two lines at 640px; verified at 1366px and at 390px, where the slot may grow once because the primary screen is a desk monitor |
| E5 Note slot | error | ✅ covered | The refresh note is the error state for details; the shared banner covers a failed card read |
| E6 Details line | populated | ✅ covered | "Details for <time>" or "Details as of <time>", always 24px high |
| E6 Details line | empty | ✅ covered | When there are no details, the line is empty and its height stays |
| E7 Back link | all other categories | ➖ dismissed | A static link rendered with the page; nothing loads, nothing fails |
| E1 to E4 | zero-one-many | ➖ dismissed | One city and one newest row per page |
| E5, E6 | loading | ➖ dismissed | Rendered by the server from the same read; the Loading shell covers it |

<!-- Status vocabulary (locked by probe-core projectTruths):
     covered   -> a plain truth string lifted into must_haves.truths
     backstop  -> a flat scalar { statement, verification: backstop }
     dismissed -> not applicable, with the reason recorded
     unresolved -> an explicit planner assumption -->

---

## Open Items for the Owner

1. **D-03 needs a correction.** CONTEXT D-03 says the ordinary database banner explains a failed details read. The shared banner reads only the card's read status (`banner_for(payload)`), so it will not appear when only `get_city_newest` fails. This contract puts that case in the note slot instead ("Can't refresh these details right now..."). Confirm, then amend D-03.
2. **Reason is shown twice.** DET-01 says the section shows the plain reason first in Normal rating in use, and the shared card already shows it. This contract repeats the lines (the card is shared and cannot drop them). If that looks cluttered on screen, the alternative is a one-line pointer in the section instead of the full list.
3. **Partial forecast numbers.** An `ok` row with any missing number shows the "not available this hour" line (no partial range). DET-02 does not say; confirm.
4. **UTC and date formatting.** Technical details needs a UTC string and a date with the time. `dlrcore.formatting` has `central_datetime_display` but no UTC helper. The detail app builds its own, and Aaron may add one to `dlrcore` later.
5. **Percentage wording** ("4% below normal to 7% above normal") is this contract's choice to follow the plain-language rule; DET-02 only says "the same range as percentages".

---

## Reuse Notes for Phase 2

- Phase 2 inserts its history chart and day-ahead outlook between "Next hour" and "About this rating" (D-13); it may widen its own sections beyond 640px and adds no colour, type size or spacing value (record any new token here first).
- The "Details for" line, the note slot and the section shell are the components Phase 2 reuses. The Day-ahead group joins Technical details in Phase 2.

---

## Registry Safety

| Registry | Blocks Used | Safety Gate |
|----------|-------------|-------------|
| none | none | not applicable (Tool: none; no component registry, no third-party blocks) |

---

## Checker Sign-Off

Not run. The gsd-ui-checker subagent could not be launched (same API 400 as the researcher). The author self-reviewed against the seven dimensions on 2026-11-30: copy follows the plain-language rule outside Technical details and the verbatim basis text; no new colour, type size or spacing value is declared; spacing values are multiples of 4; the registry and inventory dimensions do not apply. The requirement-ID citations were not cross-checked against `DASHBOARD-REQUIREMENTS.md` by an independent reader.

- [ ] Dimension 1 Copywriting: pending independent check
- [ ] Dimension 2 Visuals: pending independent check
- [ ] Dimension 3 Color: pending independent check
- [ ] Dimension 4 Typography: pending independent check
- [ ] Dimension 5 Spacing: pending independent check
- [ ] Dimension 6 Registry Safety: pending independent check
- [ ] Dimension 7 Inventory Provenance: pending independent check

**Approval:** draft, 2026-11-30. Not approved by gsd-ui-checker. Re-run `/gsd-ui-phase 1 --ws dashboard-detail` and choose "Skip" at the existing-UI-SPEC prompt to send this file to the checker once subagents work again.
