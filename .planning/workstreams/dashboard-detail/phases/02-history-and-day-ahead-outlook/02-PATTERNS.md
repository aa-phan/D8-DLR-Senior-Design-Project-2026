# Phase 2: History and day-ahead outlook - Pattern Map

**Mapped:** 2026-12-03
**Files analyzed:** 22 new/modified
**Analogs found:** 20 / 22 (all analog paths are git-tracked source under `frontend/`)

Decision applied: D-27 means `/history/` and `/forecast/` redirect publicly. The one-card view (`homepage.views._city_page`, `history.html`) stays as a test-only route so the ~100 foundation test references keep working (RESEARCH Pitfall 1, Open Question 1). `/forecast/` is retired fully.

Paths are relative to `frontend/` unless noted.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match |
|---|---|---|---|---|
| `dlrcore/datalayer.py` (Aaron: `get_city_history`, `get_day_ahead_status`) | service | CRUD read, cached | same file `get_city_newest` (l.225-250), `get_day_ahead_upcoming` (l.214) | exact |
| `citydetail/history.py` (new, pure) | utility | transform | `citydetail/formatting.py` + `homepage/views.py::_outlook_rows` (l.134) | role-match |
| `citydetail/outlook.py` (new, pure) | utility | transform | `homepage/views.py::_outlook_rows` | role-match |
| `citydetail/views.py` (add `_read_history/_read_outlook/_read_status`, `_compose_history/_compose_outlook`, endpoint keys) | controller | request-response | same file: `_read_newest` l.414, `_compose_sections` l.392, `_detail_json` l.515 | exact |
| `citydetail/redirects.py` (new) | controller | request-response | `homepage/views.py::overview` l.86-89 | exact |
| `frontend/urls.py` (history/forecast routes) | config | request-response | same file l.24-25 | exact |
| `homepage/views.py` (remove `forecast`, `_outlook_rows`; keep `_city_page`) | controller | request-response | itself | exact |
| `citydetail/templates/citydetail/detail.html` (insert two includes) | template | request-response | same file l.14-17 | exact |
| `_history.html`, `_history_chart.html`, `_history_table.html` | template | request-response | `_forecast.html` | role-match |
| `_outlook.html` | template | request-response | `_forecast.html` | exact |
| `_technical.html` (Day-ahead group) | template | request-response | itself, Phase 1 group loop | exact |
| `static/citydetail/detail.js` (fragment swap, change gate) | component | polling / event-driven | itself: `applyData` l.276, `swapBody` l.215, `validAnswer` l.315 | exact |
| `static/citydetail/chart.js` (new) | component | event-driven | `detail.js` (IIFE, plain JS, guard style) | role-match |
| `static/citydetail/detail.css` | config | n/a | itself | exact |
| `tests/fixtures.py` | test | n/a | itself: `city_rating_row`, `_fake_newest` | exact |
| `tests/test_history.py`, `test_outlook.py` | test | transform | `tests/test_formatting.py` | role-match |
| `tests/test_redirects.py` | test | request-response | `tests/test_route_swap.py` | role-match |
| `tests/test_chart_script_static.py` | test | n/a | `tests/test_script_static.py` | exact |
| `tests/test_chart_contrast.py` | test | n/a | `dlrcore/tests/test_contrast.py` helpers (l.94-133) | role-match |
| `tests/test_history_browser.py` | test | event-driven | `tests/test_detail_browser.py` | exact |
| `tests/urls.py`, `test_endpoint.py`, `test_wording.py`, `test_view.py` (extend stubs/KEYS) | test | request-response | themselves | exact |
| Redirect target / one-card test route | config | request-response | `citydetail/tests/urls.py` (stub routes l.27-28) | role-match |

## Pattern Assignments

### `dlrcore/datalayer.py` new reads (service, cached CRUD; Aaron owns, this workstream stubs)

**Analog:** `dlrcore/datalayer.py` `get_city_newest` (l.225-250).

**Lock registration** (l.51-52): add `history:<KEY>` per city and `daystatus` to `_locks`:
```python
_locks = {"latest": threading.Lock(), "dayahead": threading.Lock()}
_locks.update({f"newest:{key}": threading.Lock() for key, _name in CITIES})
```

**Core pattern** (l.232-244): unknown key makes no request and returns an envelope with `never_had_data=True`:
```python
name = f"newest:{city_key}" if isinstance(city_key, str) else None
if name not in _locks:
    return CityNewest(row=None, **_envelope(None, False, False))
snapshot, db_ok, timed_out = _cached_read(name, "city_rating", {
    "select": CITY_NEWEST_SELECT, "city": f"eq.{city_key}",
    "order": "valid_time.desc", "limit": "1"})
```
**Envelope dataclass shape** (l.72-89): copy `CityNewest`/`DayAhead` for `CityHistory(rows: tuple, ...)` and `DayAheadStatus(rows_by_city: dict, ...)` with the same five envelope fields.
**Recommended request** (RESEARCH Pitfall 2): `order=valid_time.desc&limit=168`, 8 columns, re-sorted ascending in Python; `hours` clamped to 168.

**Stubbing in citydetail** (copy `views.py` l.414-426 guard verbatim for each new read):
```python
reader = getattr(datalayer, "get_city_newest", None)
if reader is None:
    return None
return reader(key)
```

---

### `citydetail/views.py` (controller, request-response)

**Analog:** itself.

**Composer shared by page and endpoint** (l.392-411): create `_compose_history(entry, history, newest_row, *, loading)` and `_compose_outlook(entry, upcoming, status, newest_row, *, loading)` with the same failure logic:
```python
row = getattr(newest, "row", None)
details_failed = (not getattr(newest, "db_ok", True)) and not getattr(newest, "never_had_data", False)
never_succeeded = getattr(newest, "never_had_data", False) or row is None
late = _card_is_late(entry) or loading
```
Add the zero-rows-on-success case as a third state (Pitfall 9); it is not in Phase 1.

**Page view** (l.429-463): add reads after `newest = _read_newest(key)` and a `context["history"]`, `context["outlook"]`, plus change values next to `detail_valid_time` (l.462). Keep `@never_cache`. `?window=` is compared to `{"24h","7d"}` and never echoed.

**JSON** (l.515-540, `_detail_json`): additive keys `history` and `outlook` (schema stays 1); update `KEYS` in `tests/test_endpoint.py` l.32-45 by exact set equality, do not loosen.

**Technical group** (Pitfall 8): `_TECHNICAL_GROUPS` (views.py l.73-123) reads one row. Build the Day-ahead group in its own function (sources: `band_source` from upcoming rows, `issued_at`/`missing_targets` from status row) and splice between "Forecast" and "Provenance". Update the 19-field assertions to 22.

---

### `citydetail/redirects.py` and `frontend/urls.py` (D-27)

**Analog:** `homepage/views.py::overview` l.86-89:
```python
name = request.GET.get("category")
key = _KEY_BY_NAME.get(name) if isinstance(name, str) else None
if key is not None:
    return redirect("city", slug=slug_for_key(key))
```
Wrap with `@never_cache`, default `"AUSTIN"`, `permanent=True`, optional `#history` / `#outlook` fragment (RESEARCH Code Examples "Redirect view"). Keep route names `history` and `forecast` because `dlrcore/templates/dlrcore/base.html:15-16` reverses them. `frontend/urls.py` l.24-25 change from `views.history`/`views.forecast` to the redirect views; one-card view is mounted only in the test URLconf (`citydetail/tests/urls.py` pattern, `dlrcore/tests/browser.py:36` `ONE_CARD_URL` is the single line to repoint).

---

### `citydetail/history.py`, `citydetail/outlook.py` (utility, transform)

**Analog:** `homepage/views.py::_outlook_rows` (l.134-175) for aged-lead row filtering; `dlrcore.formatting` for text. Imports to copy from `citydetail/views.py` header:
```python
from dlrcore.formatting import amps_display, central_time_display, central_datetime_display, whole_percent, parse_timestamp
from dlrcore.states import decide_state
```
Per-hour state (RESEARCH Pitfall 3, run-verified):
```python
synthetic = {**row, "age_minutes": 0, "is_stale": False}
code = decide_state(city_key, synthetic, 0).code
return code if code in {"normal_in_use","below_normal","weather_based"} else None
```
Also from RESEARCH Code Examples: `nice_axis`, `markers` (NULL-hash rule), `ticks_24h`. Rules: no `strftime`; coordinates emitted as strings; no SVG `<title>`; no element ids inside SVG (or window-suffixed); outlook keeps rows with missing `lead_minutes`, drops only aged-out leads.

---

### Templates `_history*.html`, `_outlook.html`, `detail.html`

**Analog:** `_forecast.html` (l.1-11) and `detail.html` l.14-17.

Section shell to copy:
```html
<section class="detail-section" data-detail-section="forecast" aria-labelledby="forecast-heading">
<h2 id="forecast-heading">Next hour</h2>
<p class="details-time" data-detail-slot="forecast-time"{% if not sections.details_time %} hidden{% endif %}>...</p>
{% if sections.unavailable %}<p class="section-unavailable">{{ sections.unavailable_text }}</p>
{% else %} ... {% endif %}
</section>
```
Use `data-detail-section="history"` / `"outlook"`; keep the time-line slot class `.details-time` because `swapBody` (detail.js l.215-221) replaces everything after it. Insert in `detail.html` between `_forecast.html` (l.15) and `_about.html` (l.16): `_history.html`, then `_outlook.html`. Outlook uses a different surface class from history (UI-SPEC). Autoescape only; never concatenate markup in Python.

---

### `static/citydetail/detail.js` (component, polling)

**Analog:** itself. Keep the IIFE, text-and-attributes discipline, 20,000 B cap (`test_script_static.py` MAX_BYTES; raise deliberately if exceeded).

- **Change gate** (l.288-290): copy the `(data.valid_time || '') === lastValid && line === lastTimeLine` pattern, one per section for `history.change` and `outlook.change`.
- **Build before touching DOM** (l.291-300): build all fragments first, then swap, so a throw leaves the page unchanged.
- **Swap** (`swapBody` l.215; `swapTechnical` l.225-248 keeps `<details>`): swap children of the fragment targets only; never the `<details class="chart-table">`, window switch, or Technical details.
- **Validation** (`validAnswer` l.315-338): extend with `history`/`outlook` shape checks; refuse fragments with `script/iframe/object/embed` or `on*` attributes (Pitfall 11). The `DOMParser` swap and `.focus()` in chart.js need the UI-SPEC OI-1/OI-2 decision recorded first.

### `static/citydetail/chart.js` (component, event-driven)
**Analog:** `detail.js` structure; guarded by a new static test copying `tests/test_script_static.py` (imports `FORBIDDEN` from `dlrcore.tests.test_script_static`, `code_of`, `REQUIRED`, `MAX_BYTES`). OI-1 relaxation: exactly one `.focus(` inside one `moveTo` called only from keydown.

---

### Tests

- **`tests/fixtures.py`**: add `history_row(...)`, `day_ahead_row(...)`, `status_row(...)`, and `_fake_history`, `_fake_day_ahead`, `_fake_status` envelopes beside `_fake_newest` (l.~66-80, `SimpleNamespace(row=..., elapsed_s, db_ok, never_had_data, timed_out, last_success_utc)`).
- **Helpers** `test_wording.detail_get`, `test_endpoint.data_get` (l.37-60, uses `ExitStack` + `mock.patch("dlrcore.supabase.fetch", ...)`), `test_view._both_reads`: extend once in Wave 0 to patch all new reads (Pitfall 13).
- **`test_redirects.py`**: follow `test_route_swap.py`, using `override_settings(ROOT_URLCONF=...)`; assert 301, target `/city/<slug>/`, unknown category goes to Austin.
- **`test_history_browser.py`**: follow `test_detail_browser.py` (Playwright, 20 tests passing at baseline).
- **Foundation guards to re-run on new sections**: `test_no_cross_city.py`, `test_no_secret_in_output.py` (`leaks_in`), `test_wording.py`.
- **Tests that must change for D-27**: `homepage/tests.py` forecast cases (~l.640-950), `test_overview.py:629-634` and `homepage/tests.py:682-683` (nav assertions), forecast cases in `dlrcore/tests/test_wording.py`, `test_extreme_values.py:319`, `test_live_browser.py:1008`, `test_page_time_bound.py:120`, `valuematch.py`.

## Shared Patterns

### Never-raise reads and last-good-with-"as of"
**Source:** `dlrcore/datalayer.py` `_cached_read` (l.111-148) and `_envelope` (l.186-202). **Apply to:** all three new reads and both composers. Never build a second cache.

### Page and endpoint share one composer
**Source:** `citydetail/views.py` l.392-411, l.543-559. **Apply to:** history and outlook, so page and `/data/` emit identical strings.

### Display text only from Django
**Source:** `dlrcore.formatting` (`amps_display`, `whole_percent`, `central_time_display`, `parse_timestamp`). **Apply to:** SVG tooltips, tables, outlook rows (percent base is the newest row's `static_rating_amps`, D-22).

### Input handling
**Source:** `homepage/views.py` l.86-89 (`isinstance` check + dictionary lookup). **Apply to:** redirect and `?window=`; request text never printed.

### Static-script guard
**Source:** `dlrcore/tests/test_script_static.py` `FORBIDDEN`, reused in `citydetail/tests/test_script_static.py`. **Apply to:** `detail.js` and `chart.js`.

## No Analog Found

| File / Piece | Role | Data Flow | Reason |
|---|---|---|---|
| SVG geometry (axis, ticks, paths) in `history.py` | utility | transform | No chart exists in the repo; use RESEARCH Code Examples (`nice_axis`, `markers`, `ticks_24h`) |
| `chart.js` roving focus / window toggle | component | event-driven | No keyboard-roving widget exists; use UI-SPEC |
| History "zero rows on success" sentence | template | request-response | RESEARCH Pitfall 9: Phase 1 never implemented it; new work |

## Metadata

**Analog search scope:** `frontend/citydetail/`, `frontend/dlrcore/datalayer.py`, `frontend/homepage/views.py`, `frontend/frontend/urls.py`, `frontend/citydetail/tests/`
**Files scanned:** about 12 read in part (`git ls-files citydetail` confirms tracked); only the first 491 of 588 lines of RESEARCH.md were read.
**Pattern extraction date:** 2026-12-03
