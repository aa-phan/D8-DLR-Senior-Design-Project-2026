# Phase 2: Overview page - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md; this log preserves the alternatives considered.

**Date:** 2026-11-28
**Phase:** 02-overview-page
**Areas discussed:** Card click target, Overview vs. old Home page, Card contents and fit, Summary line behaviour

The owner picked the recommended option on every question.

---

## Card click target

| Question | Options | Selected |
|----------|---------|----------|
| Link target while the detail view is unbuilt | Fixed /city/<slug>/ URL redirecting to History until citydetail ships; link straight to History; Phase 2 builds a stub page | Fixed /city/<slug>/ URL |
| Clickable element | Whole card is one link; "View details" link inside the card | Whole card is one link |
| Back control | Header nav "Overview" link; ask Allie for "All cities" link; both | Header nav "Overview" link |
| Link in Loading / Data unavailable | Always a link; not a link while Loading | Always a link |

---

## Overview vs. old Home page

| Question | Options | Selected |
|----------|---------|----------|
| Where the overview lives | Replaces Home at /; at /overview/ with Home kept | Replaces Home at / |
| Header nav | Overview · History · Forecast; Overview only | Overview · History · Forecast |
| Page title | "Line ratings"; "Line ratings by city"; you decide | "Line ratings" |

---

## Card contents and fit

| Question | Options | Selected |
|----------|---------|----------|
| Headline in a 307px card | Big figure with words beneath; whole phrase at 44px; you decide | Big figure, words beneath |
| Reach of state colour | Badge plus 4px top band; badge only; whole card tinted | Badge plus top band |
| Q1 still unanswered | Build fixed label and record risk; block until DS answers | Build fixed label, record risk |
| Hover cue | Border darkens plus pointer; plus a "Details" hint | Border darkens plus pointer |

---

## Summary line behaviour

| Question | Options | Selected |
|----------|---------|----------|
| Zero-count states | Omit zeros, fixed order; always all four | Omit zeros, fixed order |
| Named cities | Second line with reserved height; same line after counts | Second line, height reserved |
| Live update | Server strings plus script recount; server only on refresh | Server strings plus script recount |
| Screen-reader announcement | No (per-card announcer covers it); summary replaces per-card announcer | No |

---

## Claude's Discretion

Module and template layout, the summary's Loading wording, narrow-width stacking, freshness row placement, Provisional badge placement, redirect mechanics, and guard extension (see CONTEXT.md).

## Deferred Ideas

Q1 and Q9 remain with the Data Science owner. Nothing else was deferred.
