# Phase 3: Integration and usability review - Pattern Map

**Mapped:** 2026-11-29
**Files analyzed:** 16 new files (no existing file is modified except optional doc edits)
**Analogs found:** 14 / 16 (all analogs verified git-tracked with `git ls-files`)

All paths are relative to the worktree root. Python paths are under `frontend/`.

## File Classification

| New File | Role | Data Flow | Closest Analog | Match |
|----------|------|-----------|----------------|-------|
| `frontend/dlrcore/tests/valuematch.py` | utility (oracle, collector, comparer) | transform | `frontend/dlrcore/tests/fixtures.py` (pure test-support module) | role-match |
| `frontend/dlrcore/tests/test_valuematch.py` | test (browser twin + negative controls) | request-response | `frontend/homepage/test_overview_browser.py` (`OverviewLiveTestCase`) | exact |
| `frontend/dlrcore/tests/usability_fixtures.py` | utility (fixtures, answer keys) | transform | `frontend/dlrcore/tests/fixtures.py` (`rows_all_states`), `test_overview_browser.py` `changed_rows` | exact |
| `frontend/dlrcore/tests/test_usability_fixtures.py` | test (unit) | transform | `frontend/dlrcore/tests/test_hygiene.py` (SimpleTestCase style) | role-match |
| `frontend/dlrcore/tests/usability_results.py` | utility (CSV, bars, dates, IDs) | batch | `frontend/dlrcore/tests/test_traceability.py` (doc parse, ID validation) | role-match |
| `frontend/dlrcore/tests/test_usability_results.py` | test (doc structure) | batch | `frontend/dlrcore/tests/test_traceability.py` | exact |
| `frontend/homepage/test_fault_injection_browser.py` | test (browser, fault injection) | request-response | `frontend/dlrcore/tests/test_live_browser.py` `DatabaseBannerTests` + `homepage/test_overview_browser.py` | exact |
| `frontend/dlrcore/management/commands/value_match.py` | command | request-response | none in repo; spike in RESEARCH Code Examples | no analog |
| `frontend/dlrcore/management/commands/usability_session.py` | command (DEBUG-only) | event-driven | none in repo; RESEARCH guard snippet | no analog |
| `frontend/dlrcore/management/commands/observe_refresh.py`, `check_results.py` | command | batch | none in repo | no analog |
| `docs/TEST-RESULTS.md`, `USABILITY-PROTOCOL.md`, `USABILITY-RECORDING-SHEET.csv`, `DOMAIN-REVIEW.md` (under `.planning/workstreams/software-dashboard/`) | doc | n/a | `.planning/workstreams/software-dashboard/docs/ISO-9241-TRACEABILITY.md` | role-match |

No `dlrcore/management/` package exists (verified via `git ls-files`), so the three commands have no in-repo command analog. The commands must still pass `test_hygiene.py` scans (they are not under `tests/`).

## Pattern Assignments

### `frontend/homepage/test_fault_injection_browser.py` and `frontend/dlrcore/tests/test_valuematch.py` (browser tests)

**Analog:** `frontend/homepage/test_overview_browser.py`, `frontend/dlrcore/tests/browser.py`, `frontend/dlrcore/tests/test_live_browser.py`

**Imports pattern** (`test_overview_browser.py` lines 10-38):
```python
from django.core.cache import cache
from django.test import tag
from playwright.sync_api import expect

from dlrcore.supabase import UpstreamError
from dlrcore.tests.fixtures import CITY_KEYS, ROW_FALLBACK_G4, row, rows_all_states
from dlrcore.tests.test_live_browser import API, HIDE, SHOW, START, LiveTestCase
```

**Screenshot hook** (`test_overview_browser.py` lines 47-53), copy verbatim, point `DLR_SCREENSHOT_DIR` at `.planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-screenshots/`:
```python
def shot(page, name):
    folder = os.environ.get("DLR_SCREENSHOT_DIR")
    if folder:
        Path(folder).mkdir(parents=True, exist_ok=True)
        page.bring_to_front()
        page.screenshot(path=str(Path(folder) / f"{name}.png"), full_page=True, timeout=60000)
```

**Overview loader under fake clock** (`test_overview_browser.py` lines 87-126): subclass `OverviewLiveTestCase`; `self.open(rows, **viewport)` stubs fetch on a clean cache and calls `load_overview` (`page.clock.install(time=START)` before `goto`). Use `card_text(page, key, slot)` / `card_hidden` for slot reads.

**Fault injection seam** (`browser.py` lines 89-102): `self.stub_fetch(rows)` or `self.stub_fetch(error=UpstreamError("connection"))`; mutate later via `self.fetch.side_effect` / `.return_value`.

**DB-down tests to mirror** (`test_live_browser.py` lines 277-299):
```python
self.stub_fetch([row()]); page = self.load()
self.ttl_zero()
self.fetch.side_effect = UpstreamError("connection")
self.poll(page)
expect(self.banners(page)).to_have_count(1)
self.assertEqual(self.banners(page).first.get_attribute("data-banner"), "database")
```
Never-had-data: `cache.clear()` then `side_effect = UpstreamError(...)` and `data-banner == "never"`.

**Tagging:** `@tag("browser")` on the class. Base class `PlaywrightTestCase` sets `DJANGO_ALLOW_ASYNC_UNSAFE` at import (`browser.py` line 14); import through it, do not duplicate.

**Fault rows** (all in `fixtures.py`): `ROW_LATE_91` (line 67), `ROW_FALLBACK_G4` (line 56), `ROW_STATUS_MISSING` (line 74). For the missing-status case cite FOUNDATION-INTERFACE.md lines 210-211, not ch. 5.2 (RESEARCH finding c).

**Value-match twin:** Cite the existing proofs rather than duplicate (RESEARCH fault table). Use `inner_text()` on named slots, not `text_content()` (which concatenates and returns hidden slots).

---

### `frontend/dlrcore/tests/usability_fixtures.py` (fixtures A and B plus keys)

**Analog:** `frontend/dlrcore/tests/fixtures.py` lines 89-101 (`rows_all_states`) and `test_overview_browser.py` lines 72-84 (`changed_rows`, a second all-different arrangement).

**Core pattern** (build B the way `changed_rows` does):
```python
def changed_rows():
    return [
        row("AUSTIN", rating_amps=1500),
        dict(ROW_FALLBACK_G4, city="CORPUS_CHRISTI"),
        row("MIDLAND", age_minutes=91, is_stale=True),
        row("EL_PASO", is_provisional=True),
    ]
```
Fixture A = `rows_all_states()` verbatim. Fixture B per RESEARCH: Austin late, Corpus Christi weather-based (largest amps and highest %), Midland below normal, El Paso fallback. Derive answer keys from `dlrcore.payload.build_payload` states (fixtures module MAY import the dashboard; only the value-match oracle may not).

---

### `frontend/dlrcore/tests/test_usability_fixtures.py`, `test_usability_results.py`, `usability_results.py` (unit / doc tests)

**Analog:** `frontend/dlrcore/tests/test_traceability.py`

**Imports and path pattern** (lines 9-18):
```python
import re
from pathlib import Path
from django.conf import settings
from django.test import SimpleTestCase

WORKSTREAM = Path(settings.BASE_DIR).parent / ".planning" / "workstreams" / "software-dashboard"
LIST_PATH = WORKSTREAM / "docs" / "ISO-9241-TRACEABILITY.md"
REQUIREMENTS_PATH = WORKSTREAM / "REQUIREMENTS.md"
```
Use the same `SimpleTestCase` + `WORKSTREAM` path scheme for the results doc, finding-ID validation against `REQUIREMENTS.md`, and a `test_no_em_or_en_dash_anywhere` style check (that test is at line 165 of the analog). Keep structural tests green with `PENDING-HUMAN` markers present; the strict gate lives in `check_results`.

**DEBUG-guard test:** `override_settings(DEBUG=False)` + `call_command("usability_session")` asserts `CommandError` (RESEARCH snippet).

---

### Management commands (`value_match`, `usability_session`, `observe_refresh`, `check_results`)

**Analog:** none in repo. Use RESEARCH Code Examples (in-process `LiveServerThread` + Playwright; DEBUG guard). Constraints from `frontend/dlrcore/tests/test_hygiene.py` (scans cover everything outside `tests/`, `SKIPPED_DIRS` line 23):
- no `print` (use `self.stdout.write`), no `requests` import (only `dlrcore/supabase.py`)
- `test_no_cross_city.py`: no `sum`/`min`/`max` call mentioning `rating_amps`, `static_rating_amps`, `amps`, `rows_by_city`, `cities`, `CITIES`. Keep arithmetic in `dlrcore/tests/`.
- Set `os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")` as `browser.py` line 14 does.
- Never run through `manage.py test` (settings swap in fakes when `"test"` in `sys.argv`); never print `settings.SUPABASE_*`.

---

### Docs under `.planning/workstreams/software-dashboard/docs/`

**Analog:** `ISO-9241-TRACEABILITY.md` (tracked; validated by `test_traceability.py`). No em or en dashes; status vocabulary there is fixed, so edit traceability rows only in a separate task that runs `test_traceability` in the same commit.

## Shared Patterns

### Database stubbing (never touch the real DB)
**Source:** `frontend/dlrcore/tests/browser.py` lines 89-102 (`stub_fetch`)
**Apply to:** value-match twin, fault tests, usability fixture server (as `mock.patch("dlrcore.supabase.fetch", ...)`).

### Fake clock
**Source:** `homepage/test_overview_browser.py` lines 90-102; `START` from `test_live_browser`
**Apply to:** every browser test and the value-match run.

### Row builders
**Source:** `frontend/dlrcore/tests/fixtures.py` (`row`, `without`, `rows_all_states`, `CITY_KEYS`)
**Apply to:** all fixtures, fault rows, negative controls.

### Oracle independence
Value-match oracle (`valuematch.py`) must not import `dlrcore.states`, `.formatting` or `.payload`; use `Decimal` ROUND_HALF_UP and `zoneinfo` (RESEARCH skeleton). Include negative controls and DST-straddle rows.

## No Analog Found

| File | Role | Reason |
|------|------|--------|
| `dlrcore/management/commands/*.py` | command | No `management/` package exists; use RESEARCH spike and guard snippets |
| `dlrcore/tests/valuematch.py` oracle | utility | No independent-oracle module exists; `ScannerTests` in `test_no_cross_city.py` is the precedent for negative controls |
| `TEST-RESULTS.md` layout | doc | T&E report Software section not readable (RESEARCH Open Question 1) |

## Metadata

**Analog search scope:** `frontend/dlrcore`, `frontend/homepage`, `.planning/workstreams/software-dashboard/docs`
**Files read:** browser.py, fixtures.py, test_overview_browser.py (1-130), test_traceability.py (1-70), test_live_browser.py (277-299), test_hygiene.py (grep)
**Tracked-source check:** `git ls-files` listed every analog above; none are mirrors.
**Pattern extraction date:** 2026-11-29
