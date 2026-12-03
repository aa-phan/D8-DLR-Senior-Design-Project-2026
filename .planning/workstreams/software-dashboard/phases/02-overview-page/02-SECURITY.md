---
phase: "02"
slug: "overview-page"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-11-29"
---

# Phase 02 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| Browser → Django | `/`, `/?category=` and `/city/<slug>/` | Untrusted city name or slug in; fixed-map redirect targets and server-built pages out |
| Django → browser script | Schema 1 payload, now with `headline_figure`, `headline_words` and `summary` | Server-built strings written by `textContent` only |
| Database rows → display | Row values become card text and summary counts | Untrusted numbers and timestamps; counted per state, never combined across cities |
| Third-party test code | Vendored axe-core 4.14.1, test-only | Owner-approved file, hash-pinned, never served to operators |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-02-01 | Tampering | One-card test evidence | medium | mitigate | `ONE_CARD_URL` and `one_card_path()` go straight to History (tests/browser.py:36-41); retarget commits precede the D-05 redirect | closed |
| T-02-02 | Tampering | Vendored axe.min.js (supply chain) | high | mitigate | sha256 equals `AXE_SRI` (tests/axe.py:16), pinned by test_axe_vendor.py; registry integrity and tag `sri-history.json` match; owner approval at the 02-02 checkpoint | closed |
| T-02-03 | Elevation of privilege | Test script served in production | medium | mitigate | File under tests/vendor/, no STATICFILES_DIRS; `test_it_is_never_served` | closed |
| T-02-04 | Tampering | Schema 1 payload contract | medium | mitigate | Additive keys only, `SCHEMA_VERSION = 1`; exact key-set tests in test_api.py and test_interface_doc.py | closed |
| T-02-05 | Information disclosure | Summary block (no cross-city rating) | low | mitigate | `SUMMARY` holds state codes and words; `Counter` counting (payload.py:212); no-digit test; cross-city AST scan | closed |
| T-02-06 | Tampering | Overview and city redirects (open redirect) | medium | mitigate | Exact lookups in fixed maps (views.py:87-90, 134-138; states.py:44-62); RedirectTests assert exact Location values | closed |
| T-02-07 | Information disclosure | overview.html (reflected text, XSS) | medium | mitigate | No request text in context; no `safe`/`mark_safe`/`autoescape`; `json_script`; tamper test | closed |
| T-02-08 | Denial of service | Bad slug or category | low | mitigate | `city_redirect` cannot raise and reads no data (views.py:126-138); `/` stays 200 across failure kinds. `/city/` with no slug is a standard 404 (review IN-03) | closed |
| T-02-09 | Spoofing | Stale freshness in an aria-label | medium | mitigate | Card link has no aria attributes (D-16); name from visible content; axe `label-content-name-mismatch` in every state | closed |
| T-02-10 | Spoofing | Summary counting Data late as current | high | mitigate | `renderSummary` recounts from each card's `data-state` after every tick, flip and payload (live.js:363-411); offline-flip and sleep-rule browser tests | closed |
| T-02-11 | Tampering | DOM writes of labels and names | low | mitigate | `textContent` only; no innerHTML, eval or document.write (test_script_static.py) | closed |
| T-02-12 | Denial of service | Recount exception stopping the ticker | medium | mitigate | Whole recount in try/catch; `scheduleTick` reschedules in `finally`; throwing-recount browser test | closed |
| T-02-13 | Information disclosure | Redirect headers | medium | mitigate | Secret scan covers body, headers and cookies of all three redirects | closed |
| T-02-14 | Denial of service | Extreme values in one city's row | medium | mitigate | `OverviewExtremeTests` runs the whole matrix on `/`; per-city containment (payload.py:78-91) | closed |
| T-02-15 | Denial of service | Slow database beyond 5 s | medium | mitigate | UI-18 overview tests (Loading under 5 s, cached cards under the banner); redirects under 1 s with no database read | closed |
| T-02-16 | Spoofing | Freshness announced by assistive technology | medium | mitigate | Card names checked before and after the late flip; announcer test; axe in six states | closed |
| T-02-17 | Elevation of privilege | axe-core executing outside tests | low | accept | Only `tests/axe.py` injects it; never served (see T-02-03) | closed |
| T-02-SC | Tampering | npm, pip and cargo installs | high | mitigate (02-02), accept (other plans) | No dependency manifest changed in the phase; the one addition is axe.min.js under T-02-02 | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-05 | T-02-SC | Plans 02-01 and 02-03 to 02-07 install nothing; acceptance recorded in each PLAN threat model | planner | 2026-11-28 |
| AR-06 | T-02-17 | axe-core only ever runs inside browser tests; acceptance recorded in the 02-07 threat model | planner (plan 02-07) | 2026-11-28 |

*Accepted risks do not resurface in future audit runs.*

Not security risks, recorded for completeness: the owner accepted code review WR-01 to WR-03 (layout shift on a state change; an unnamed Data unavailable city) at UAT on 2026-11-29. The auditor confirmed none of them counts a late card as current. WR-04 (an untested Phase 1 guard the server never triggers) stays open in 02-REVIEW-DISPOSITION.md.

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-11-29 | 18 | 18 | 0 | gsd-security-auditor (verify mode, ASVS L1) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-11-29
