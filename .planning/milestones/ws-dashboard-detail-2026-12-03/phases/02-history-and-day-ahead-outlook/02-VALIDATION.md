---
phase: "02"
slug: history-and-day-ahead-outlook
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-03"
---

# Phase 02 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution. Source: 02-RESEARCH.md § Validation Architecture.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | Django test runner (unittest-based), `SimpleTestCase`; Playwright for `@tag("browser")` classes |
| **Config file** | none; run from `frontend/` |
| **Quick run command** | `python manage.py test citydetail --exclude-tag browser` |
| **Full suite command** | `python manage.py test` |
| **Browser command** | `python manage.py test citydetail.tests.test_detail_browser` |
| **Estimated runtime** | ~1 s quick; ~20 s with browser; full suite longer |

---

## Sampling Rate

- **After every task commit:** `python manage.py test citydetail --exclude-tag browser`
- **After every plan wave:** `python manage.py test citydetail`, plus `python manage.py test homepage dlrcore --exclude-tag browser` after any redirect or shared-test change
- **Before `/gsd-verify-work`:** `python manage.py test` green except the two documented Windows-only failures (see Phase 1 deferred-items.md)
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Req | Behavior | Test Type | Automated Command | File Exists |
|-----|----------|-----------|-------------------|-------------|
| DET-03 | Window slicing (24 / 168 points ending at newest row); no-rating rows are table rows, not points | unit | `python manage.py test citydetail.tests.test_history --exclude-tag browser` | ❌ W0 |
| DET-03 | Points equal rows; `?window=7d` selects 7-day; junk value renders 24h and is never echoed | integration | `python manage.py test citydetail.tests.test_view --exclude-tag browser` | extend |
| UI-09 | Gap, fallback, below-normal, settings-changed marks; NULL hash rule; axis and ticks incl. 2026-11-01 25-hour day; "CST and CDT" caption | unit + integration | `python manage.py test citydetail.tests.test_history --exclude-tag browser` | ❌ W0 |
| UI-09 | Hover, keyboard roving, tooltip hover-over-focus | browser | `python manage.py test citydetail.tests.test_history_browser` | ❌ W0 |
| DET-04 | Outlook rows, band range, percent vs newest normal rating, label, "Outlook delayed", empty/unavailable sentences, dash for missing cell | unit + integration | `python manage.py test citydetail.tests.test_outlook citydetail.tests.test_view --exclude-tag browser` | ❌ W0 |
| UI-10 | No outlook amps or label inside history section; sections visually distinct | integration | `python manage.py test citydetail.tests.test_view --exclude-tag browser` | extend |
| DATA-04 | Endpoint carries `history` and `outlook` change values; schema stays 1 | integration | `python manage.py test citydetail.tests.test_endpoint --exclude-tag browser` | extend |
| DATA-04 | Poll swaps only on change, defers while focus/hover in chart, keeps `<details>` state and window | browser | `python manage.py test citydetail.tests.test_history_browser` | ❌ W0 |
| D-27 | `/history/` and `/forecast/` 301 to `/city/<slug>/`; `?category=` exact-name rule; junk goes to Austin; test-only one-card route keeps shared tests green | integration | `python manage.py test citydetail.tests.test_redirects` plus `python manage.py test homepage dlrcore --exclude-tag browser` | ❌ W0 |
| guards | Wording, no-secret, no-cross-city, `chart.js` static guard, `detail.js` size/forbidden tokens | unit | `python manage.py test citydetail.tests.test_wording citydetail.tests.test_no_secret_in_output citydetail.tests.test_no_cross_city citydetail.tests.test_chart_script_static citydetail.tests.test_script_static --exclude-tag browser` | extend / ❌ W0 |
| UI-05 | Chart contrast pairs | unit | `python manage.py test citydetail.tests.test_chart_contrast` | ❌ W0 |
| UI-18 | `/city/austin/` answers within 5 s with a slow DB (concurrent reads) | integration | new test using `dlrcore.tests.slow_db` | ❌ W0 |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `citydetail/tests/fixtures.py` — `city_history_rows(...)`, `upcoming_rows`, `status_row`, `_fake_history`, `_fake_day_ahead`, `_fake_status`
- [ ] Extend shared stub helpers (`test_view._both_reads`, `test_wording.detail_get`, `test_endpoint.data_get`) to patch all new reads
- [ ] New modules: `test_history.py`, `test_outlook.py`, `test_redirects.py`, `test_chart_script_static.py`, `test_chart_contrast.py`, `test_history_browser.py`
- [ ] Update Phase 1 tests pinning 19 Technical fields and the exact endpoint key set (to 22 fields and new keys; do not loosen)
- [ ] One-card vehicle for shared tests decided (user chose: redirect publicly, keep test-only route)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Screenshots at 1366, 1024, 390 px plus a Data late fixture | UI-09, UI-10 | Visual review (UI-SPEC Open Item 9) | Run dev server with fixtures; capture and review |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
