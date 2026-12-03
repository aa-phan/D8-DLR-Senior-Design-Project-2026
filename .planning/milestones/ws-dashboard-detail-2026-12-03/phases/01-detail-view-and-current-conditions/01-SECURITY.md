---
phase: "01"
slug: "detail-view-and-current-conditions"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-12-02"
---

# Phase 01 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| browser -> Django view / JSON endpoint | The only request input is the URL slug; it must never reach a DB key or parameter. | URL slug (untrusted) |
| Django view -> dlrcore data layer | The detail read goes only through the shared cached `get_city_newest`; the browser never calls the DB; the publishable read-only key stays server-side. | City key (fixed set of 4); publishable key and host (secret-adjacent) |
| DB row -> rendered HTML | `rating_basis` and `alerts` are untrusted free text and must be HTML-escaped. | Free-text strings |
| JSON endpoint -> browser script | The endpoint sends finished strings only; the script composes nothing and writes `textContent` only. | Display strings, whole seconds, opaque `valid_time` |
| project URLconf -> detail app | The `city/` prefix delegates to `citydetail.urls`; the only input is the slug. | URL slug |
| this workstream -> foundation files | This workstream must not mutate `dlrcore`/`homepage` files; the route swap is the single shared edit. | Source/test files |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-01-01 | Tampering | `_about.html` rating_basis / `_technical.html` alerts | medium | mitigate | Django auto-escaping; no `\|safe`/`mark_safe`/`format_html`/`autoescape` under `frontend/`; `white-space: pre-wrap` (`detail.css:159`); `test_view.py:240-245` asserts injected markup renders escaped. | closed |
| T-01-02 | Tampering | `city_detail(request, slug)` URL input | high | mitigate | Slug maps through fixed 4-slug `key_for_slug` (`views.py:437`, `dlrcore/states.py:60-62`); `None` -> 200 no-card page; no request input reaches a DB key. Tests: `test_view.py`, `test_wording.py` odd slug. | closed |
| T-01-03 | Information disclosure | detail page + static files | high | mitigate | Non-test `citydetail/` code never references the key, host, `environ` or `requests`; `test_no_secret_in_output.py` covers every page state, the endpoint, static files and sources. | closed |
| T-01-04 | Tampering | cross-city data bleed | medium | mitigate | `get_city_newest` queries `city=eq.<KEY>` limit 1 and accepts the row only if `city == key` (`datalayer.py:225-251`); unknown key makes no request; `test_no_cross_city.py` AST scan. | closed |
| T-01-05 | Repudiation / Info | stale weather read as current | medium | mitigate | "Details for" / "Details as of" labels (`views.py:326`) and the late note (`views.py:59-61, 329-332`) in all four sections and the endpoint; `test_endpoint.py:225-228`. | closed |
| T-01-06 | Tampering | `detail.js` DOM writes | medium | mitigate | `textContent` / `setAttribute` / `createTextNode` only; no `innerHTML` etc.; `test_script_static.py` and a browser test injecting `<b>` into rating_basis. | closed |
| T-01-07 | Information disclosure | `/city/<slug>/data/` response | high | mitigate | `_detail_json` emits finished strings only (`views.py:515-540`); `@never_cache` `@require_GET`; `leaks_in` over the endpoint in `test_endpoint.py` and `test_no_secret_in_output.py`. | closed |
| T-01-08 | Denial of service | the poll loop | low | accept | In-flight guard, 10 s abort, 60 s floor (client and server), stop-when-hidden; shared data layer cache and lock absorb load. See Accepted Risks Log. | closed |
| T-01-09 | Tampering | slug on the data endpoint | medium | mitigate | `key_for_slug` first; unknown slug returns an empty body before any read (`views.py:552-554`); `test_endpoint.py:236-249` asserts no read happens. | closed |
| T-01-10 | Tampering | route swap in `frontend/urls.py` | medium | mitigate | Route replaced, not duplicated (`a92c78b`, `urls.py:23`); URL name `city` kept; `test_route_swap.py` asserts reverse, resolution and 200 not 302. | closed |
| T-01-11 | Repudiation | foundation tests silently edited | medium | mitigate | No commit by this workstream touches `frontend/dlrcore` or `frontend/homepage`; merge commits `b3dae0c`, `de4991c` have empty combined diffs; all foundation edits are Aaron Phan's (`23141e9`). | closed |
| T-01-SC | Tampering | package installs (appears in plans 01, 02, 03) | high | mitigate | No manifest or lockfile changed by any phase commit; `citydetail/` non-test code imports only Django, stdlib and `dlrcore`. | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-01-01 | T-01-08 | The only client of the poll loop is the user's own open tab. Client volume is bounded by one request in flight, a 10 s abort, a 60 s minimum interval (also enforced server-side) and no polling while hidden; server load is bounded by the shared layer's 120 s cache, per-city lock and 60 s back-off. The risk is self-inflicted only. Caveat: becoming visible or a `pageshow` restore fetches immediately (1 s coalesce window, one request at a time), so rapid tab switching can exceed one request per minute, absorbed by the cache. | Plan-time disposition `accept` (01-02-PLAN); rationale verified by gsd-security-auditor | 2026-12-02 |

*Accepted risks do not resurface in future audit runs.*

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-12-02 | 12 | 12 | 0 | gsd-security-auditor |

### Non-blocking notes from the audit

- T-01-01: the injection test covers `rating_basis` and a browser test; no test injects markup into `alerts`. The mitigation is structurally present (same auto-escaped path). A one-line `alerts` injection test would close the coverage gap.
- `detail_valid_time` (a DB string) is written into `data-detail-valid-time="..."` at `detail.html:10`; it is auto-escaped and `detail.js` only compares it.
- The `_read_newest` guard (`views.py:414-426`) is now only a fallback, since `get_city_newest` shipped in `23141e9`.
- `python -m playwright install chromium` downloads a browser binary and changes no manifest; it is outside T-01-SC.

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-12-02
