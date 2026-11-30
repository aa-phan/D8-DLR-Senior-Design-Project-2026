---
phase: "01"
slug: detail-view-and-current-conditions
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-11-30"
---

# Phase 01 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | Django test runner (`unittest`-based) + Playwright for `@tag("browser")` classes |
| **Config file** | none — Django discovers `citydetail/tests/` modules; run from `frontend/` |
| **Quick run command** | `python manage.py test citydetail --exclude-tag browser` |
| **Full suite command** | `python manage.py test` |
| **Estimated runtime** | ~30 seconds quick, longer with Chromium |

---

## Sampling Rate

- **After every task commit:** Run `python manage.py test citydetail --exclude-tag browser`
- **After every plan wave:** Run `python manage.py test citydetail`
- **Before `/gsd-verify-work`:** `python manage.py test` must be green
- **Max feedback latency:** 60 seconds (non-browser)

---

## Per-Task Verification Map

Filled in by the planner from the plans' `<automated>` commands.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 01-01-01 | 01 | 1 | DET-01 | — | °F/mph/W/m² vectors, round half up | unit | `python manage.py test citydetail.tests.test_formatting` | ❌ W0 | ⬜ pending |
| 01-01-02 | 01 | 1 | DET-01, DET-02, DET-05, DET-06 | T-01 / — | rating_basis and alerts HTML-escaped | unit | `python manage.py test citydetail.tests.test_view` | ❌ W0 | ⬜ pending |
| 01-02-01 | 02 | 2 | DATA-03 | — | finished strings, opaque `valid_time`, poll stops when hidden | integration + browser | `python manage.py test citydetail.tests.test_endpoint` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `citydetail/tests/fixtures.py` — `city_rating`-shaped rows with all D-02 columns, plus missing-field, cold_start, failed, NULL-forecast and late variants
- [ ] `citydetail/tests/test_view.py` — states, slugs, forecast statuses, missing values
- [ ] `citydetail/tests/test_endpoint.py` — JSON shape, finished strings, whole seconds, opaque `valid_time`
- [ ] `citydetail/tests/test_formatting.py` — °F / mph / UTC conversion vectors
- [ ] `citydetail/tests/test_detail_browser.py` — Playwright: poll in place, collapse persists, stop when hidden
- [ ] `citydetail/tests/test_wording.py`, `test_no_cross_city.py`, `test_no_secret_in_output.py` — the three foundation guards run against this app
- [ ] Stub for `dlrcore.datalayer.get_city_newest` until it ships
- [ ] Hygiene and static-script checks for `citydetail` and `detail.js` (the foundation `SCANNED` lists do not cover the new app)
- [ ] View test: exactly one `[data-city]` element on a known-city page, none on the unknown-slug page
- [ ] Route takeover: four foundation tests assert the old `/city/<slug>/` 302; coordinate with Aaron (see RESEARCH Pitfall 7)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| `get_city_newest` shape matches real `city_rating` rows | DATA-03 | Depends on the foundation owner's function, not yet shipped | Run the page against the live read-only key and compare one city with its overview card |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 60s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
