---
phase: "01"
slug: detail-view-and-current-conditions
status: validated
nyquist_compliant: true
wave_0_complete: true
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
| 01-01-01 | 01 | 1 | (routing) | T-01-02 | slug maps via fixed key_for_slug; unknown slug -> 200 no card; no input reaches a DB key | unit | `python manage.py test citydetail.tests.test_view --exclude-tag browser` | ✅ | ✅ green |
| 01-01-02 | 01 | 1 | DET-01 | — | °F/mph/W/m² vectors, round half up; None -> dash never 0; no strftime | unit | `python manage.py test citydetail.tests.test_formatting --exclude-tag browser` | ✅ | ✅ green |
| 01-01-03 | 01 | 1 | DET-01, DET-02, DET-05, DET-06 | T-01-01 / T-01-05 | rating_basis/alerts HTML-escaped; no number for cold_start/failed/NULL; one [data-city] only | unit | `python manage.py test citydetail.tests.test_view --exclude-tag browser` | ✅ | ✅ green |
| 01-01-04 | 01 | 1 | (cross-cut) | T-01-03 / T-01-04 | wording guard scoped by selector; cross-city scan; key/host leak | unit | `python manage.py test citydetail.tests.test_wording citydetail.tests.test_no_cross_city citydetail.tests.test_no_secret_in_output --exclude-tag browser` | ✅ | ✅ green |
| 01-02-01 | 02 | 2 | DATA-03 | T-01-07 | finished strings + whole seconds + opaque `valid_time`; GET-only; no secret leak | integration | `python manage.py test citydetail.tests.test_endpoint --exclude-tag browser` | ✅ | ✅ green |
| 01-02-02 | 02 | 2 | DATA-03 | T-01-06 | detail.js textContent-only; no innerHTML/Date/setInterval; no pop-up/sound | unit (static) | `python manage.py test citydetail.tests.test_script_static --exclude-tag browser` | ✅ | ✅ green |
| 01-02-03 | 02 | 2 | DATA-03 | — | poll rewrites in place on valid_time change; collapse survives; stop-when-hidden | browser | `python manage.py test citydetail.tests.test_detail_browser` | ✅ | ⚠️ green under Edge only; skipped here (no Chromium) |
| 01-03-02 | 03 | 3 | DATA-03 | T-01-10 | citydetail installed; app tests resolve through project URLconf | integration | `python manage.py test citydetail --exclude-tag browser` | ✅ | ✅ green |
| 01-03-03 | 03 | 3 | DATA-03 | T-01-10 | route swap: name 'city' -> detail page (200, not 302); reverse('city') resolves | integration | `python manage.py test citydetail --exclude-tag browser` | ✅ | ✅ green |

> Checkpoint tasks (01-03-01 human-verify get_city_newest shape; 01-03-04 human-action Aaron hand-off) are human-gated and carry no `<automated>` command.

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `citydetail/tests/fixtures.py` — `city_rating`-shaped rows with all D-02 columns, plus missing-field, cold_start, failed, NULL-forecast and late variants
- [x] `citydetail/tests/test_view.py` — states, slugs, forecast statuses, missing values
- [x] `citydetail/tests/test_endpoint.py` — JSON shape, finished strings, whole seconds, opaque `valid_time`
- [x] `citydetail/tests/test_formatting.py` — °F / mph / UTC conversion vectors
- [x] `citydetail/tests/test_detail_browser.py` — Playwright: poll in place, collapse persists, stop when hidden
- [x] `citydetail/tests/test_wording.py`, `test_no_cross_city.py`, `test_no_secret_in_output.py` — the three foundation guards run against this app
- [x] Stub for `dlrcore.datalayer.get_city_newest` until it ships
- [x] Hygiene and static-script checks for `citydetail` and `detail.js` (the foundation `SCANNED` lists do not cover the new app)
- [x] View test: exactly one `[data-city]` element on a known-city page, none on the unknown-slug page
- [x] Route takeover: four foundation tests assert the old `/city/<slug>/` 302; coordinate with Aaron (see RESEARCH Pitfall 7)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Detail page values match the overview card against live data | DATA-03 | `get_city_newest` shipped (23141e9, 32 columns match fixtures); only a live-key comparison remains | Run the page against the live read-only key and compare one city with its overview card |
| Browser poll tests (`test_detail_browser`) in a Chromium-equipped environment | DATA-03 | Playwright Chromium is not installed on this machine; 5 classes skip. Ran 20/20 via a local Edge launcher during plan 01-02 | Install Chromium (`playwright install chromium`) and run `python manage.py test citydetail.tests.test_detail_browser` |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 60s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** validated 2026-12-02 (Nyquist audit, State A, no gaps requiring new tests)

## Validation Audit 2026-12-03

| Metric | Count |
|---|---|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |
