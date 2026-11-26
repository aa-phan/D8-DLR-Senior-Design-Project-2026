# Phase 1: Foundation and fail-safe - Pattern Map

**Mapped:** 2026-11-26
**Files analyzed:** 27 (new and modified)
**Analogs found:** 15 / 27 (the rest have no in-repo analog; use 01-RESEARCH.md Patterns 1 to 5)

Scope note: the Django app is young (one app, 3 views, 1 trivial test). Most new files in `dlrcore/` are greenfield. Analogs below are for what does exist. All analog paths are git-tracked (checked with `git ls-files`). Paths are relative to the repo root.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `frontend/dlrcore/supabase.py` | service (client) | request-response | `frontend/homepage/supabase_utils.py` (replace), `docs/integration/examples/read_ratings.py` `get()` | exact (rewrite) |
| `frontend/dlrcore/datalayer.py` | service | CRUD read, cached | `frontend/homepage/views.py` `get_rating_row` / `get_upcoming_day` (lines 14-41) | role-match |
| `frontend/dlrcore/states.py` | utility (pure fn) | transform | `frontend/homepage/views.py` `home_page` lines 60-72 (the logic being replaced) | partial |
| `frontend/dlrcore/formatting.py` | utility | transform | `frontend/homepage/views.py` Decimal use (lines 7, 68-70) | partial |
| `frontend/dlrcore/payload.py` | utility | transform | none | none |
| `frontend/dlrcore/views.py` | controller | request-response | `frontend/homepage/views.py` | role-match |
| `frontend/dlrcore/urls.py`, `frontend/frontend/urls.py` (mod) | route | request-response | `frontend/frontend/urls.py` lines 17-24 | exact |
| `frontend/dlrcore/apps.py`, `__init__.py` | config | n/a | `frontend/homepage/apps.py` | exact |
| `frontend/dlrcore/templates/dlrcore/*.html` | component | request-response | `frontend/homepage/templates/home.html` | partial |
| `frontend/dlrcore/static/dlrcore/live.js` | component (script) | event-driven, polling | none | none |
| `frontend/dlrcore/tests/test_*.py` (Django unit) | test | request-response | `frontend/homepage/tests.py`; style from `backend/tests/asos_provider_test.py` (stub pattern) | role-match |
| `frontend/dlrcore/tests/fixtures.py`, `age_phrase_vectors.json` | test fixture | batch | `backend/tests/asos_provider_test.py` module-level constants lines 28-40 | partial |
| `frontend/dlrcore/tests/test_live_browser.py` | test (browser) | event-driven | none (replaces `frontend/functional_tests.py`) | none |
| `frontend/frontend/settings.py` (mod) | config | n/a | itself, lines 13-36, 41-49 | exact |
| `frontend/homepage/views.py` (mod) | controller | request-response | itself | exact |
| `frontend/homepage/templates/{home,history,forecast}.html` (mod) | component | request-response | themselves | exact |
| `frontend/homepage/static/css/style.css` (mod) | config (tokens) | n/a | itself | exact |
| `frontend/homepage/tests.py` (mod) | test | request-response | itself | exact |
| `frontend/requirements.txt` (mod) | config | n/a | itself (UTF-16 today; rewrite UTF-8) | exact |
| `frontend/functional_tests.py` (delete), `frontend/db.sqlite3` and tracked `__pycache__/*.pyc` (git rm) | cleanup | n/a | n/a | n/a |
| `.gitignore` (mod) | config | n/a | itself | exact |
| DASHBOARD-REQUIREMENTS.md ch. 7, FRESH-02, UI-13, UI-14, handoff notes, `frontend/README.md`, traceability list | docs | n/a | existing docs | n/a |

## Pattern Assignments

### `frontend/dlrcore/supabase.py` (service, request-response)

**Analog:** `frontend/homepage/supabase_utils.py` (the defect to remove) and `docs/integration/examples/read_ratings.py` (the correct header and error discipline).

**Defect to remove** (`supabase_utils.py` lines 4-11, 15-20): module-level key and headers built at import, `Authorization: Bearer <key>` sent, `SUPABASE_KEY` fallback, timeout 15:
```python
SUPABASE_KEY = settings.SUPABASE_KEY
headers = {
    "apikey": SUPABASE_KEY,
    "Content-Type": "application/json",
    "Authorization": f"Bearer {SUPABASE_KEY}"
}
```

**Copy this header discipline** (`read_ratings.py` lines 101-106): `apikey` only plus `Accept`, built per call, and short error messages that never carry the key or URL (lines 107-119, raise outside the except block):
```python
request = urllib.request.Request(
    base + "/rest/v1/" + path + query,
    headers={"apikey": os.environ[ENV_KEY].strip(), "Accept": "application/json",
             "User-Agent": "dlr-psse-client/1.0"})
...
if failure is not None:
    raise RuntimeError(failure)  # raised outside the except block: no chained message
```
Adapt to `requests` (stay on the project client): `requests.get(url, headers={"apikey": settings.SUPABASE_PUBLISHABLE_KEY, "Accept": "application/json"}, params=..., timeout=(3.05, 5))`, `raise_for_status()`, `.json()` (kept from `supabase_utils.py` lines 14-22).

**Select constants:** copy the module-level constant style from `read_ratings.py` lines 58-67 (`LATEST_SELECT`, `DAY_AHEAD_UPCOMING_SELECT`), but use the ten DATA-02 columns from RESEARCH Pattern 1 and drop `rating_mw`.

---

### `frontend/dlrcore/datalayer.py` (service, cached read)

**Analog:** `frontend/homepage/views.py` lines 14-41 (current data access, per-city, returns `None` on failure, which is the behaviour being replaced).
```python
def get_rating_row(city):
        try:
            rows = fetch_from_supabase("latest_rating", {"city": f"eq.{city}", "select": "...", "limit": 1})
        except requests.RequestException:
            return None
        return rows[0] if rows else None
```
Keep: the `except requests.RequestException` shape. Change: one all-cities request, result object instead of `None`, add `ValueError`, `TypeError`, `KeyError`, two-tier cache, lock, back-off.

**Monotonic clock analog:** `backend/dlr_live_run.py` lines 344/355 (`t0 = time.monotonic()` ... `duration = time.monotonic() - t0`) and line 468-477 (a `deadline` held as a `time.monotonic()` value). Use the same `time.monotonic()` stamp for `Snapshot.fetched_mono`.

No in-repo analog for the LocMemCache / `threading.Lock` single-flight; follow RESEARCH Pattern 1.

---

### `frontend/dlrcore/states.py` and `formatting.py` (utility, transform)

**Analog:** `frontend/homepage/views.py` lines 60-72, the buggy logic being replaced. Do not copy; note what to avoid:
```python
if row["is_stale"] or row["rating_amps"] is None:      # KeyError on missing key; no 90 min age test
    context["isDynamic"] = STATIC_LABEL                # "Static Line Ratings" wording is forbidden
    context["thermal_limit"] = Decimal(row["static_rating_amps"]).quantize(Decimal('0.001'), ROUND_DOWN)
```
Reusable fragment: `from decimal import Decimal, ROUND_DOWN` import style (line 7); switch to `ROUND_HALF_UP` and whole amps. Use `row.get(...)` as in `read_ratings.py` `_print_latest` (lines 163-168) so unknown or missing keys never raise (DATA-08).

**Timestamp parsing analog:** `read_ratings.py` `parse_ts` (lines 73-92), hand-parsed PostgREST timestamps, treats no-offset as UTC. Copy for `valid_time` handling instead of `django.utils.dateparse` if Python 3.11 behaviour matters; then convert with `zoneinfo.ZoneInfo("America/Chicago")` (no repo analog for `zoneinfo`; `backend/` has none in use for this). Hand-build the 12-hour string; do not use `%-I`.

---

### `frontend/dlrcore/views.py`, `urls.py`, and `frontend/frontend/urls.py` (controller and route)

**Analog:** `frontend/frontend/urls.py` lines 17-24:
```python
from django.urls import path
from homepage import views

urlpatterns = [
    path("", views.home_page, name="home"),
    path("history/", views.history, name="history"),
    path("forecast/", views.forecast, name="forecast")
]
```
Add `include` to the import and `path("api/", include("dlrcore.urls"))`. In `dlrcore/urls.py` use the same `path(..., name=...)` style. The JSON view uses `require_GET` + `never_cache` and `JsonResponse`; no repo analog, follow RESEARCH Pattern 3.

**App config analog:** `frontend/homepage/apps.py` (copy the `AppConfig` shape for `dlrcore/apps.py`), then add `'dlrcore'` to `INSTALLED_APPS` before `'homepage'`.

---

### `frontend/homepage/views.py` (controller, mod)

**Analog:** itself. Patch list with locations:
- Lines 11-12 `DYNAMIC_LABEL` / `STATIC_LABEL` and every use: delete (forbidden wording, D-08).
- Lines 14-41: delete, replaced by `dlrcore.datalayer` calls.
- Line 54-55 / 85-86 / 99-103 city validation pattern is fine to keep:
```python
CITIES = ["Austin", "Corpus Christi", "Midland", "El Paso"]
city = request.GET.get('category')
if city not in CITIES: ...
city = city.replace(" ", "_").upper()
```
  (Whitelist before use is a good input-validation pattern; keep it.)
- Line 91 `history`: `row = get_rating_row(city)` result is unused and the template gets no data (History crash; fix).
- Lines 107-112 `forecast`: `rows = get_upcoming_day(city)` may be `None`, then `for r in rows` raises (Forecast crash); line 109 `print(...)` is the debug output to remove.

---

### `frontend/homepage/templates/*.html` (component, mod) and `frontend/dlrcore/templates/dlrcore/*.html` (new)

**Analog:** `frontend/homepage/templates/home.html`. Existing conventions: `{% load static %}` first, `{% static 'css/style.css' %}`, city `<select>` with `onchange="this.form.submit()"` and `{% if selected_city == "AUSTIN" %}selected{% endif %}` (lines 22-38). Defects to fix while moving to the shared base (lines 1-9): `<link>` before `<!DOCTYPE>`, `<script>` outside `<html>`, the `window.location.reload()` `setInterval` (lines 5-9, replaced by `live.js`, UI-04), inline `style=` colours, wording "Dynamic Line Rating", "Currently {{ isDynamic }}" (line 15), "minutes" age with no label. `forecast.html` line 8 and the `Valid Time (UTC)` header (line 38) need Central Time. Build `base.html` with `{% block %}` and have the three pages `{% extends "dlrcore/base.html" %}`. UI-SPEC governs the markup.

---

### `frontend/dlrcore/tests/test_*.py` and `frontend/homepage/tests.py` (test)

**Analog (Django side):** `frontend/homepage/tests.py` lines 1-9:
```python
from django.test import TestCase
from homepage.views import home_page

class HomePageTest(TestCase):
    def test_uses_home_template(self):
        response = self.client.get("/")
        self.assertTemplateUsed(response, "home.html")
```
Use the Django runner, `TestCase` classes, `self.client.get`, `assertTemplateUsed`. (Repo-root `pytest.ini` targets `backend/tests` only, so `python manage.py test` from `frontend/` is the runner.)

**Stub analog (backend):** `backend/tests/asos_provider_test.py` lines 43-56 stubs the HTTP layer with a fake response class rather than hitting the network:
```python
class _FakeResponse:
    def __init__(self, text): self._text = text
    def raise_for_status(self): pass
    @property
    def text(self): return self._text

def _mock_get(monkeypatch, text):
    monkeypatch.setattr(asos_provider.requests, "get", lambda *a, **k: _FakeResponse(text))
```
Translate to Django tests: `mock.patch("dlrcore.supabase.requests.get", ...)` with a fake having `raise_for_status()` and `json()`. For failure tests raise `requests.ConnectionError`. For the wire-level DATA-01 test, assert the captured `headers` keys equal `{"apikey", "Accept"}` and no `Authorization`. Clear the cache in `setUp` (`cache.clear()`). Fixtures: module-level constants as in `asos_provider_test.py` lines 28-40 (`_TWO_ROW_CSV`), here a `fixtures.py` of row dicts with an extra unknown key.

Note the backend convention is plain-assert functions, no classes; the frontend already uses Django `TestCase` classes, so follow the frontend.

---

### `frontend/dlrcore/tests/test_live_browser.py` (test, browser)

No analog. `frontend/functional_tests.py` (Selenium `unittest.TestCase` with `setUp`/`tearDown` and `self.browser.get("http://localhost:8000")`) is the thing being replaced; keep only the setUp/tearDown shape. Use `StaticLiveServerTestCase`, `DJANGO_ALLOW_ASYNC_UNSAFE=true`, `page.clock.install` before `goto`; see RESEARCH finding 5 and Pattern 4.

---

### `frontend/frontend/settings.py` (config, mod)

**Analog:** itself. Edit in place:
- Lines 15-17 keep `load_dotenv()` (python-dotenv, never shell-source).
- Lines 19-21: replace the `SUPABASE_KEY` fallback with a single read and a start-up check:
```python
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY") or os.getenv("SUPABASE_PUBLISHABLE_KEY")   # remove fallback
```
- Line 31 hard-coded `SECRET_KEY`, line 34 `DEBUG = True`, line 36 `ALLOWED_HOSTS = []`: move to environment (`os.getenv`), `ALLOWED_HOSTS` explicit.
- Lines 41-49 `INSTALLED_APPS`: add `'dlrcore'`.
- Lines 84-89 `DATABASES` sqlite: `db.sqlite3` is tracked; untrack and ignore (`*.sqlite3`), keep setting.
- Line 116 `TIME_ZONE = 'UTC'`: leave; Central Time is formatted explicitly with `zoneinfo`.
- Add `CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "dlr"}}` (no analog).

---

### `frontend/requirements.txt` (config, mod)

Currently UTF-16 CRLF (PowerShell `pip freeze`). Overwrite via Write tool with the UTF-8 target list in RESEARCH "Installation". Add a `checkpoint:human-verify` before installing playwright and greenlet (RESEARCH Package Legitimacy Audit).

## Shared Patterns

### Key handling and request headers
**Source:** `docs/integration/examples/read_ratings.py` lines 101-106 and the module docstring lines 36-38 ("The key travels in the `apikey` header only").
**Apply to:** `dlrcore/supabase.py` and the wire-level test. No `Authorization`, no key in URL, params, HTML, JSON or JS.

### Never raise to the view; short errors
**Source:** `read_ratings.py` lines 107-123 (failures turned into short messages, key and URL never echoed) and `homepage/views.py` lines 14-26 (`except requests.RequestException`).
**Apply to:** `datalayer.py`, `supabase.py`. Return a result object, never `None`.

### Defensive row access
**Source:** `read_ratings.py` `_print_latest` lines 163-168 (`row.get("fallback_gates") or []`, `_number()` guard at 159-160).
**Apply to:** `states.py`, `payload.py`. Read only named keys with `.get`; ignore unknown columns.

### Monotonic time for elapsed
**Source:** `backend/dlr_live_run.py` lines 344-355, 468-477 (`time.monotonic()`).
**Apply to:** `datalayer.py` snapshot ageing (server) and, by analogy, `performance.now()` in `live.js`. Never use wall-clock for elapsed.

### City whitelist
**Source:** `homepage/views.py` lines 9, 54, 57-58 (`CITIES` list, `city not in CITIES`, `replace(" ", "_").upper()`); `read_ratings.py` line 58 canonical keys `("AUSTIN", "CORPUS_CHRISTI", "MIDLAND", "EL_PASO")`.
**Apply to:** all three page views and the payload ordering.

### Django test and stub style
**Source:** `frontend/homepage/tests.py`; `backend/tests/asos_provider_test.py` lines 43-56.
**Apply to:** every `dlrcore/tests/` and `homepage/tests.py` file.

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `frontend/dlrcore/payload.py` | utility | transform | No JSON-building code exists; use RESEARCH Pattern 3 |
| `frontend/dlrcore/static/dlrcore/live.js` | script | event-driven | No JavaScript in the repo besides a one-line reload; `docs/integration/examples/supabase_js.mjs` is a Node reader, not browser code. Use RESEARCH Pattern 4 |
| `frontend/dlrcore/tests/test_live_browser.py` | test | event-driven | No Playwright yet; Selenium file is being deleted |
| Cache, lock, back-off in `datalayer.py` | service | cached read | No caching anywhere in repo; RESEARCH Pattern 1 |
| `zoneinfo` Central Time formatting | utility | transform | Not used in `frontend/` or `backend/` for display; RESEARCH finding 8 |
| ISO 9241 / ISA-101 traceability list | docs | n/a | New document; RESEARCH Standards Research |

## Metadata

**Analog search scope:** `frontend/` (tracked files), `backend/` (monotonic use, test stubs), `docs/integration/examples/`.
**Files read:** `supabase_utils.py`, `views.py`, `tests.py`, `settings.py`, `urls.py`, `home.html` (first 60 lines), `forecast.html` (first 40 lines), `read_ratings.py`, `functional_tests.py` (head), `asos_provider_test.py` (head), `pytest.ini`, RESEARCH.md (lines 1-359 only).
**Not read:** RESEARCH.md lines 360-1132 (Patterns 5 and 6, pitfalls, standards research), CONTEXT.md and UI-SPEC (the first is reproduced in RESEARCH's user_constraints). The planner should read RESEARCH Pattern 5 and 6 directly.
**Pattern extraction date:** 2026-11-26
