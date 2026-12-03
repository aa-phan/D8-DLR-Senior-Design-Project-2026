---
phase: "01"
slug: "foundation-and-fail-safe"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-11-28"
---

# Phase 01 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| Django → Supabase REST | Server-side read of `latest_rating` and `day_ahead_upcoming` | Publishable read-only key (secret to the repo), rating rows |
| Browser → Django | Pages and `GET /api/ratings/` | City name query parameter in; server-built payload out (no key, no host) |
| Database rows → display | Row values become text on cards | Untrusted numbers, timestamps and codes; mapped to fixed wording |
| Package installs | PyPI packages and the Chromium download for browser tests | Third-party code (owner-approved, exact pins) |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-01-01 | Information disclosure | supabase.fetch | high | mitigate | Key only in per-call `apikey` header; kind-only errors raised `from None` (supabase.py:49-55, 73-101); WireHeaderTests, WireErrorTests | closed |
| T-01-02 | Spoofing | requests env credentials | medium | mitigate | `session.trust_env = False` (supabase.py:47); netrc tests | closed |
| T-01-03 | Denial of service | datalayer | high | mitigate | 120 s TTL, 60 s back-off, single-flight lock, one all-cities request; TtlTests, BackoffTests, SingleFlightTests | closed |
| T-01-04 | Tampering | cache keys, JSON view input | medium | mitigate | Fixed literal cache keys; `ratings_json` reads no request input; RequestShapeTests | closed |
| T-01-05 | Information disclosure | DEBUG and SECRET_KEY | high | mitigate | DEBUG off by default; SECRET_KEY from env with ImproperlyConfigured (settings.py:25, 75-82); test_settings | closed |
| T-01-06 | Tampering | GET /api/ratings/ caching | low | mitigate | `@require_GET @never_cache`; test_api | closed |
| T-01-07 | Tampering | playwright and greenlet from PyPI | high | mitigate | Owner approval before install (01-02-SUMMARY); exact pins in requirements.txt | closed |
| T-01-08 | Tampering | Chromium download | medium | mitigate | Same owner checkpoint; build tied to the Playwright pin | closed |
| T-01-09 | Information disclosure | tracked db.sqlite3 and .pyc | medium | mitigate | Untracked in 639964a; `.gitignore` entries; history residual recorded in 01-02-SUMMARY | closed |
| T-01-10 | Repudiation | ISO-9241-TRACEABILITY.md claims | medium | mitigate | No conformance claim; clause and edition on quotes; TraceabilityListTests | closed |
| T-01-11 | Tampering | decide_state | high | mitigate | Late checks precede any weather-based branch; late and unavailable variants carry no rating (states.py:115-134, 228-272); test_states | closed |
| T-01-12 | Tampering | payload strings | low | mitigate | Codes map to fixed REASON_TEXT; names from CITIES; test_api | closed |
| T-01-13 | Tampering | templates rendering payload | medium | mitigate | No `safe`/`mark_safe`/`autoescape off`; payloads via `json_script` | closed |
| T-01-14 | Tampering | category query parameter | medium | mitigate | Exact-match whitelist before any read; EmptyStateTests | closed |
| T-01-15 | Spoofing | clickjacking | low | mitigate | XFrameOptionsMiddleware, Django default | closed |
| T-01-16 | Information disclosure | responses and static files | high | mitigate | test_no_secret_in_output scans every page state, API, 404/405 and static files, with a positive control | closed |
| T-01-17 | Information disclosure | print of rows | low | mitigate | No `print(` in app code; NoPrintTests AST scan | closed |
| T-01-18 | Information disclosure | committed secret literal | medium | mitigate | TrackedSecretTests over every tracked file, positive control | closed |
| T-01-19 | Tampering | DOM writes from payload | medium | mitigate | `textContent`/`setAttribute` only; banners cloned from server templates; HTML sinks forbidden by test_script_static | closed |
| T-01-20 | Tampering | desktop clock | high | mitigate | `performance.now` only; `Date` forbidden; WrongClockTests | closed |
| T-01-21 | Denial of service | refresh loop | medium | mitigate | 60 s minimum, in-flight guard, no polling while hidden; PollingTests, VisibilityTests | closed |
| T-01-22 | Tampering | ages after sleep | medium | mitigate | Owner's conservative sleep rule; SleepChoiceTests; WR-01 residual accepted (see log) | closed |
| T-01-23 | Repudiation | unapproved requirement additions | medium | mitigate | test_drafted_ids_enter_requirements_only_once_approved; approval in 01-03-SUMMARY | closed |
| T-01-24 | Information disclosure | README and handoff config | medium | mitigate | Placeholders only; ReadmeAndHandoffTests rejects key-shaped values | closed |
| T-01-25 | Denial of service | extreme number or timestamp in a row | medium | mitigate | MAGNITUDE_LIMIT, overflow-safe time helpers, per-city and per-row containment; *ExtremeTests | closed |
| T-01-26 | Tampering | displayed rating from an absurd number | high | mitigate | Values at or beyond 10**9 count as missing; DecideStateExtremeTests | closed |
| T-01-27 | Information disclosure | containment warnings | low | mitigate | Logs carry exception type and city key or table only | closed |
| T-01-28 | Denial of service | slow database | high | mitigate | 3.5 s total deadline in supabase.fetch, then back-off; DeadlineTests, UI18 page-time tests | closed |
| T-01-29 | Denial of service | abandoned worker threads | low | accept | Daemon threads, start rate bounded by back-off (see log) | closed |
| T-01-30 | Information disclosure | worker error carrying URL or key | medium | mitigate | Fresh kind-only UpstreamError `from None`; DeadlineTests | closed |
| T-01-31 | Tampering | Loading card when first fetch fails | medium | mitigate | `showUnavailable` with server `unavailable_payload` and `never` banner; LoadingFailureTests | closed |
| T-01-32 | Denial of service | late-flip ticker stops on exception | high | mitigate | try/finally reschedule, per-card containment, one payload check; TickerRobustnessTests, ApplyRobustnessTests | closed |
| T-01-33 | Tampering | DOM writes from embedded unavailable payload | low | mitigate | `json_script` + `JSON.parse`; HTML sinks forbidden | closed |
| T-01-SC | Tampering | package installs | high | mitigate (01-02), accept (others) | Owner checkpoint before the only install; exact pins; no other dependency change in the phase | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

### Unregistered flags (not threats_open; from 01-REVIEW.md, confirmed in code)

- U-1 (T-01-01, IN-02): no `allow_redirects=False`, so a cross-host redirect would forward the `apikey` header; `http://` SUPABASE_URL accepted. Low impact (publishable read-only key, project-controlled host).
- U-2 (T-01-05, T-01-16, IN-05): `TESTING = "test" in sys.argv` is a fragile guard; a pytest or IDE runner would use the real `.env`.
- U-3 (T-01-29, IN-06): README says an abandoned worker ends "when its own wait runs out"; a trickling server never makes that true, so lingering threads are bounded only by start rate.
- U-4 (T-01-26, IN-07): a negative or near-zero `rating_amps` is shown as a normal number.
- U-5 (T-01-12, T-01-19, IN-08): `validPayload` does not require the wording fields to be strings; `textContent` writes mean no injection path.

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-01 | T-01-29 | A request still waiting at the 3.5 s deadline is left to finish in a daemon thread; back-off bounds how often new ones start (01-11-PLAN, README Known limitations) | owner (plan 01-11) | 2026-11-28 |
| AR-02 | T-01-22 (WR-01) | A computer that sleeps with the tab visible may fire no wake signal, so a failed refresh then does not mark cards late until the network returns | owner | 2026-11-28 |
| AR-03 | T-01-09 | Old copies of db.sqlite3 and .pyc remain in git history | owner (01-02-SUMMARY) | 2026-11-26 |
| AR-04 | T-01-SC | Plans other than 01-02 install nothing; acceptance recorded in each PLAN threat model | planner | 2026-11-26 |

*Accepted risks do not resurface in future audit runs.*

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-11-28 | 34 | 34 | 0 | gsd-security-auditor (sonnet), ASVS L1, block_on high |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-11-28
