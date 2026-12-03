# Phase 2: History and day-ahead outlook - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-02
**Phase:** 2-History and day-ahead outlook
**Areas discussed:** Chart drawing method, Chart reading and 24h/7d switch, Outlook form and states, Data reads/refresh/old pages

---

## Chart drawing method

| Option | Description | Selected |
|--------|-------------|----------|
| Server-drawn inline SVG | No library or build step; no browser arithmetic | ✓ |
| Vendored chart library | Free hover/zoom; script handles amps and %; needs Q6 | |
| SVG drawn by detail.js | Smooth switching; drawing in browser | |

**User's choice:** Server-drawn inline SVG.

| Option ("Settings changed" / Archive) | Selected |
|--------|----------|
| Marker line plus short label | ✓ |
| Marker only in hover and table | |
| You decide | |

| Option (tokens) | Selected |
|--------|----------|
| Reuse shared tokens; ask Aaron for new ones | ✓ |
| Chart tokens in detail.css | |
| You decide | |

## Chart reading and 24h/7d switch

| Option (switch) | Selected |
|--------|----------|
| Both charts in page, switch shows one | ✓ |
| Link reload with ?window=7d | |
| Script fetches other window | |

| Option (reading values) | Selected |
|--------|----------|
| Hover/focus tooltip plus collapsed data table | ✓ |
| Hover tooltip only | |
| Always-visible table | |

| Option (forecast band at right edge) | Selected |
|--------|----------|
| Yes, only when forecast_status is ok | |
| No, history only | ✓ |

**Notes:** User chose the non-recommended option for the band; kept forecast in its own section.

## Outlook form and states

| Option | Selected |
|--------|----------|
| Table only | ✓ |
| Small chart plus table | |
| Chart only | |

Placement: after history, own bordered section (selected). Edge states: a notice for each case (selected). Percentages: newest row's `static_rating_amps` (selected).

## Data reads, refresh, old pages

- Reads: Aaron adds `get_city_history` and `get_day_ahead_status` to dlrcore (selected) vs detail app calling the fetch helper itself.
- Refresh: same 2-minute poll, redraw on change (selected) vs separate 10-minute poll.
- Old pages: redirect to the detail page (selected) vs remove routes.

## Claude's Discretion

SVG geometry and axis labelling, tooltip placement, outlook row wording and notice texts, Data-late chart behaviour, El Paso note placement, Day-ahead details layout.

## Deferred Ideas

Forecast band on the chart; small day-ahead chart; overview charting library (Q6); screen-reader announcements of updates.
