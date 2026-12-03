# Phase 1: Foundation and fail-safe - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md; this log preserves the alternatives considered.

**Date:** 2026-11-25
**Phase:** 01-foundation-and-fail-safe
**Areas discussed:** Live updates, Database outage, Existing pages, ISO 9241 checklist

---

## Live updates

**How the page gets fresh numbers without a full reload**

| Option | Description | Selected |
|--------|-------------|----------|
| JSON + plain script | Django read-only JSON endpoint; one plain-JS file polls every 2 min and updates in place | ✓ |
| htmx HTML swaps | Library swaps server-rendered HTML snippets; still needs a separate age script | |
| Keep full reload | 60 s reload plus an age script; breaks UI-04 and shows the browser error page offline | |

**First load**

| Option | Description | Selected |
|--------|-------------|----------|
| Filled by Django | Page arrives with real numbers; script keeps them fresh | ✓ |
| Empty frame, script fills | Layout only, script fetches immediately with a Loading state | |

**Hidden tab**

| Option | Description | Selected |
|--------|-------------|----------|
| Pause, refresh on return | No fetches while hidden; fetch and recompute ages on return | ✓ |
| Keep polling | Fetch every 2 min even when hidden | |

**Who decides city state**

| Option | Description | Selected |
|--------|-------------|----------|
| Django decides, script only flips late | Four rules once in Python; JSON carries state and late deadline | ✓ |
| Rules in both Python and JS | Script re-derives states from raw numbers | |

---

## Database outage

**Django cannot reach the database on page load**

| Option | Description | Selected |
|--------|-------------|----------|
| Last good values + banner | Serve the last good answer from memory with the banner; cards age normally | ✓ |
| No numbers, unavailable state | Every card shows Data unavailable until the database answers | |

**Cache time**

| Option | Description | Selected |
|--------|-------------|----------|
| 2 minutes | Matches the overview's 2-minute refresh | ✓ |
| 60 seconds | Fastest the contract allows | |
| 5 minutes | Lightest on the database | |

**Banner text**

| Option | Description | Selected |
|--------|-------------|----------|
| Two messages | Database unreachable vs dashboard server unreachable | ✓ |
| One message | Always "Can't reach the rating database" | |

**Notes:** the two-message choice amends UI-14's wording; the requirements edit is in Phase 1.

---

## Existing pages

**Today's Home, History and Forecast pages**

| Option | Description | Selected |
|--------|-------------|----------|
| Patch, keep working | Fix crashes, fallback bug, wording; wire to the new data layer | ✓ |
| Retire History/Forecast now | Redirect to Home; patch Home only | |
| Rebuild Home as interim | Rough four-city view now | |

**The 16 out-of-date docs**

| Option | Description | Selected |
|--------|-------------|----------|
| Only what Phase 1 touches | Requirements ch. 7 and UI-14, handoff key/header, frontend README | ✓ |
| All 16 in Phase 1 | Including the database contract wording | |
| None in Phase 1 | Separate quick task for all | |

**Browser-test tool**

| Option | Description | Selected |
|--------|-------------|----------|
| Playwright | Offline mode and clock control built in; replaces the unused Selenium file | ✓ |
| Selenium (existing) | Already in requirements; offline and clock need workarounds | |
| Manual checklist | No automation | |

---

## ISO 9241 checklist

**Depth**

| Option | Description | Selected |
|--------|-------------|----------|
| Principle-level map | Principle to requirement IDs to how checked; no paid text needed | ✓ |
| Clause-by-clause review | Conformance per clause; needs the full standard text | |

**Parts covered (multi-select)**

| Option | Description | Selected |
|--------|-------------|----------|
| Part 110 interaction | Interaction principles | ✓ |
| Part 112 presentation | Presentation of information | ✓ |
| Part 11 usability measures | Effectiveness, efficiency, satisfaction | ✓ |
| Part 210 + Part 171 | Design process; software accessibility | ✓ |

**Gaps**

| Option | Description | Selected |
|--------|-------------|----------|
| Propose new IDs, you approve | Draft a requirement; added after owner approval, before Phase 2 | ✓ |
| Log as gap only | Leave to the Phase 3 review | |

**HMI safety standard**

| Option | Description | Selected |
|--------|-------------|----------|
| Name ISA-101 | Map ANSI/ISA-101.01 principles alongside ISO 9241 | ✓ |
| Leave it open | Keep as open question Q5 / OD-10 | |

**Notes:** part numbers, principle names and the ISA-101 description were given from general knowledge during the discussion; the researcher confirms them against a published source.

---

## Claude's Discretion

- Module layout of the shared data layer, JSON endpoint URL and field names (documented for `dashboard-detail`).
- Cache backend; Django settings hygiene (secret key, debug, allowed hosts, start-up key check); removing `db.sqlite3`; UTF-8 `requirements.txt`.
- Test fixtures and stubbing; whether the `SUPABASE_KEY` fallback read is removed.

## Deferred Ideas

- Remaining doc drift (rest-api.md R1 to R5, handoff H2 and H3, PRD P1 to P3, COLUMN-GUIDE C1, examples V13) as a separate quick task for the Data Science owner.
- Test and Evaluation Report "React with Flask" wording.
