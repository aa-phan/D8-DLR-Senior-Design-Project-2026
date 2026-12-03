# Phase 01: Detail view and current conditions - Pattern Map

**Mapped:** 2026-11-30
**Files analyzed:** 18 new/modified files
**Analogs found:** 17 / 18 (1 new display primitive has no analog)

All analog paths below were verified git-TRACKED (`git ls-files`); none are install/runtime mirrors. Line numbers were read from the merged working tree this session (RESEARCH warned of citation drift from the merge; these supersede any stale cite).

---

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `frontend/citydetail/views.py` (page view) | view (controller) | request-response | `frontend/homepage/views.py` `_city_page` (35-75) | exact (same worked pattern) |
| `frontend/citydetail/views.py` (JSON endpoint) | view (controller) | request-response (JSON) | `frontend/dlrcore/views.py` `ratings_json` (1-13) | exact |
| `frontend/citydetail/urls.py` | route | request-response | `frontend/frontend/urls.py` (17-27) | role-match (project-level, not app-level) |
| `frontend/citydetail/apps.py` | config | — | `frontend/homepage/apps.py` (1-6) | exact |
| `frontend/citydetail/formatting.py` (°F, mph, UTC composers) | utility | transform | `frontend/dlrcore/formatting.py` (amps/percent/time 58-156) | role-match (no °F/mph/UTC analog exists) |
| `frontend/citydetail/templates/citydetail/detail.html` | component (template) | request-response | `frontend/homepage/templates/home.html` (1-20) | exact (extends base, includes `_city_panel.html`) |
| detail section partials `_*.html` | component (template) | request-response | `frontend/dlrcore/templates/dlrcore/_city_panel.html` (1-22) | role-match (data-slot hook + missing-dash pattern) |
| `frontend/citydetail/static/citydetail/detail.js` | component (browser script) | event-driven (poll) | `frontend/dlrcore/static/dlrcore/live.js` (699-826) | role-match (poll lifecycle; detail sections not cards) |
| `frontend/citydetail/static/citydetail/detail.css` | config (stylesheet) | — | (tokens from `homepage/static/css/style.css`; no new tokens) | n/a — see UI-SPEC "Stylesheet ownership" |
| `frontend/citydetail/tests/fixtures.py` | test | — | `frontend/dlrcore/tests/fixtures.py` (1-107) | role-match (`latest_rating`-shaped; new `city_rating`-shaped) |
| `frontend/citydetail/tests/test_view.py` | test | request-response | `frontend/homepage/test_overview.py` (55-80) + `test_wording.py` `_get` (151-176) | role-match |
| `frontend/citydetail/tests/test_endpoint.py` | test | request-response | `frontend/dlrcore/tests/test_no_secret_in_output.py` `test_the_json_endpoint_*` (78-93) | role-match |
| `frontend/citydetail/tests/test_wording.py` | test | transform | `frontend/dlrcore/tests/test_wording.py` (1-277) | exact (re-run guard, scope by selector) |
| `frontend/citydetail/tests/test_no_cross_city.py` | test | — | `frontend/dlrcore/tests/test_no_cross_city.py` (1-105) | exact (add `citydetail` to SCANNED) |
| `frontend/citydetail/tests/test_no_secret_in_output.py` | test | — | `frontend/dlrcore/tests/test_no_secret_in_output.py` (1-123) | exact |
| `frontend/citydetail/tests/test_script_static.py` | test | — | `frontend/dlrcore/tests/test_script_static.py` (1-104) | exact (same FORBIDDEN list for detail.js) |
| `frontend/citydetail/tests/test_detail_browser.py` | test | event-driven | `frontend/dlrcore/tests/browser.py` `PlaywrightTestCase` (44-108) | role-match (subclass; own URL) |
| `frontend/frontend/urls.py` (MODIFY) | route | request-response | self (line 23 `city_redirect` -> detail include) | self-edit |
| `frontend/frontend/settings.py` (MODIFY) | config | — | self (INSTALLED_APPS 94-103) | self-edit |

**Upstream dependency (not written here):** `dlrcore.datalayer.get_city_newest(city_key)` is Aaron's (D-01/D-02). It does not yet exist in `frontend/dlrcore/datalayer.py` (verified: only `get_latest_ratings` at 188 and `get_day_ahead_upcoming` at 197). Plan against its shape and stub with `mock.patch("dlrcore.datalayer.get_city_newest")`; its envelope must mirror `LatestRatings` (datalayer.py:56-64).

---

## Pattern Assignments

### `frontend/citydetail/views.py` — page view (view, request-response)

**Analog:** `frontend/homepage/views.py` `_city_page` (lines 35-75)

**Imports pattern** (homepage/views.py:6-21):
```python
from django.shortcuts import render
from django.views.decorators.cache import never_cache

from dlrcore.datalayer import get_latest_ratings          # + get_city_newest once Aaron ships it
from dlrcore.formatting import amps_display, central_time_display, parse_timestamp, whole_percent, headline_for_percent
from dlrcore.payload import banner_for, build_payload, build_unavailable_payload
from dlrcore.states import key_for_slug                    # shared slug map; do NOT define a second dict
```

**Core pattern — slug -> key, no-card-not-404, Loading shell** (homepage/views.py:35-75; adapt `_KEY_BY_NAME.get(name)` to `key_for_slug(slug)` per RESEARCH post-merge item 1):
```python
@never_cache
def city_detail(request, slug):
    context = {"page_title": "Rating details", "nav": "", "city": None}
    key = key_for_slug(slug)                       # None = unknown slug
    if key is None:
        return render(request, "citydetail/detail.html", context)  # page, no card, HTTP 200 (D-11)

    result = get_latest_ratings()                  # never raises, never None
    payload = build_payload(result)
    loading = result.never_had_data and result.timed_out
    context.update(
        city=next(entry for entry in payload["cities"] if entry["key"] == key),
        live=True, loading=loading, panel_cities=[key],
        generated_display=payload["generated_display"],
    )
    if loading:
        context["unavailable_payload"] = payload
    else:
        context["payload"] = payload
        context["banner"] = banner_for(payload)
        context["unavailable_payload"] = build_unavailable_payload()
    # ...then get_city_newest(key), compose the four sections server-side...
    return render(request, "citydetail/detail.html", context)
```

**Key rules this analog teaches:**
- Top half is the shared payload entry — never recompute state/headline/freshness (anti-pattern in RESEARCH; `decide_state` is the one home of state, states.py:241).
- Bad input never raises and never 404s; an unknown city is the empty-state branch.
- The `loading = never_had_data and timed_out` split and the `unavailable_payload` / `payload` + `banner` branch are copied verbatim so `live.js` behaves identically.

**URL-name note (RESEARCH Open Question 6, post-merge item 1):** `homepage/views.py:90,108` call `reverse("city", ...)`. Either register the detail page as `name="city"` (zero homepage edits, recommended) or keep `city_detail` and edit those two lines. Decide before the URL task locks.

---

### `frontend/citydetail/views.py` — JSON endpoint (view, request-response JSON)

**Analog:** `frontend/dlrcore/views.py` `ratings_json` (lines 1-13)

**Full pattern** (dlrcore/views.py:1-13):
```python
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

@require_GET
@never_cache
def city_detail_data(request, slug):
    """Finished display strings + opaque valid_time + whole seconds (DATA-07). Reads no query param beyond slug."""
    # key = key_for_slug(slug); read get_city_newest(key); compose strings; return JsonResponse({...})
    return JsonResponse({...})
```

**Response shape to document in the plan** (field names at Claude's discretion per CONTEXT; proposal from RESEARCH Code Examples): `schema`, `refresh_after_s` (from `settings.DLR_REFRESH_S`, settings.py:65), `valid_time` (OPAQUE — script rewrites only when it changes), `available`, `note`, `drivers`, `forecast`, `about`, `technical`, `details_time`. Carry finished strings and whole seconds only; the script composes nothing (DATA-07).

---

### `frontend/citydetail/urls.py` (route, request-response)

**Analog:** `frontend/frontend/urls.py` (lines 17-27)

```python
from django.urls import path
from . import views

app_name = "citydetail"   # or no namespace if registering name="city" (see URL-name note)
urlpatterns = [
    path("<str:slug>/", views.city_detail, name="city"),           # <str:>, NOT <slug:> — odd slugs must reach the no-card page (D-11)
    path("<str:slug>/data/", views.city_detail_data, name="city_data"),
]
```
Included at `"city/"` in `frontend/frontend/urls.py` (replacing line 23 — see Shared Patterns).

---

### `frontend/citydetail/apps.py` (config)

**Analog:** `frontend/homepage/apps.py` (lines 1-6)
```python
from django.apps import AppConfig

class CitydetailConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'citydetail'
```

---

### `frontend/citydetail/formatting.py` (utility, transform) — PARTIAL analog

**Analog:** `frontend/dlrcore/formatting.py` (the house style; lines 1-156). **No existing helper does °C->°F, m/s->mph, or a UTC datetime string** (verified; RESEARCH Open Question 3). Copy the *style*, add the two new primitives in the detail app.

**House rounding + number-guard pattern to copy** (formatting.py:11-63):
```python
from decimal import ROUND_HALF_UP, Decimal
_ONE = Decimal("1")
# amps_display shows the pattern: guard the input, quantize ROUND_HALF_UP, format.
#   number.quantize(_ONE, rounding=ROUND_HALF_UP)       # ties away from zero, NOT format(",.0f")
```

**Reuse directly (do not re-implement):**
- `central_time_display(dt)` -> "2:00 PM CST" (formatting.py:136-144) for the "Details for"/"as of" line.
- `central_datetime_display(dt)` -> "Nov 27, 3:00 PM CST" (formatting.py:147-156) for Technical-details Central side.
- `parse_timestamp(value)` (formatting.py:110-122) for `valid_time`/`observation_time`/`computed_at`.
- `amps_display` (58-63), `whole_percent` (66-82), `headline_for_percent` (85-91) for the forecast line and percentages.

**New primitives to add (hand-built, no `strftime` — Windows/locale rule, formatting.py:5-10):**
- °C->°F and m/s->mph using `Decimal`/ROUND_HALF_UP (UI-SPEC vectors: 30 °C -> "86 °F", 5 m/s -> "11 mph").
- A UTC datetime string ("Nov 27, 9:00 PM UTC"), built the same hand way as `central_datetime_display` (`_clock` at 131-133, `_MONTHS` at 25). Note: "UTC" is a wording-guard word — it is allowed only inside Technical details (scope the guard by selector; see Shared Patterns).

---

### `frontend/citydetail/templates/citydetail/detail.html` (component/template, request-response)

**Analog:** `frontend/homepage/templates/home.html` (lines 1-20)

**Shell + card-include pattern** (home.html:1-18):
```django
{% extends "dlrcore/base.html" %}
{% block title %}{% if city %}{{ city.name }} details{% else %}City{% endif %} - Line ratings{% endblock %}
{% block heading %}Rating details{% endblock %}
{% block content %}
{% if city %}{% include "dlrcore/_city_panel.html" %}{% else %}<section class="empty-state">
<h2>Choose a city</h2><p>That city was not found. Go back to the ratings and pick one.</p>
</section>{% endif %}
{# ... note slot, four sections ... #}
{% endblock %}
```

**Stylesheet/script placement (RESEARCH Pitfall 8; UI-SPEC "Stylesheet ownership"):** `dlrcore/base.html` (verified: title/heading/nav/content blocks only, no head or scripts block — base.html:1-31) has no extension point for a second stylesheet or script. Do **not** edit `base.html`. Link `<link rel="stylesheet">` and `<script src defer>` from the top of `{% block content %}` (valid HTML; load order vs. live.js does not matter), or coordinate a `{% block head %}`/`{% block scripts %}` add with Aaron. `base.html` already injects `live.js` (line 29) and sets `data-live-root data-api-url` on `main` (line 19), so the shared card stays live for free.

**Live-root reuse:** The page gets `live=True`, so base.html wires `data-live-root`, the banner slot, the announcer, and `json_script` payloads automatically (base.html:19-27). Nothing to re-create.

---

### detail section partials `frontend/citydetail/templates/citydetail/_*.html` (component/template)

**Analog:** `frontend/dlrcore/templates/dlrcore/_city_panel.html` (lines 1-22)

**data-slot hook + hidden-placeholder pattern** (_city_panel.html:8): a value span and a missing-dash span, one hidden at a time, so the script toggles without composing markup:
```django
<span data-detail-slot="temp" {% if not value %}hidden{% endif %}>{{ value }}</span><span class="missing" data-detail-slot="temp-missing" title="No data" {% if value %}hidden{% endif %}>&mdash; <span class="sr-only">No data</span></span>
```

**Missing-value dash (shared, exact):** `&mdash;` + `<span class="sr-only">No data</span>` with `title="No data"` (_city_panel.html:8-9; UI-SPEC Component Contract). Never a zero, never the word None.

**Critical hook rule (RESEARCH Pitfall 9):** `data-city` is owned by `live.js` (`validPayload`/`renderSummary` query `[data-city]` and reject the whole payload if a key is not a city). Use it ONLY on the one included `_city_panel.html` (value = city KEY, e.g. `AUSTIN`). Detail sections must use a different hook (e.g. `data-detail-slot`, `data-detail-section`). Add a view test: exactly one `[data-city]` on a known-city page, none on the unknown-slug page.

---

### `frontend/citydetail/static/citydetail/detail.js` (component/browser script, event-driven poll)

**Analog:** `frontend/dlrcore/static/dlrcore/live.js` (poll lifecycle 699-800; constants 15-18; DLRLive export 822-826)

**Lifecycle rules to copy verbatim** (live.js):
- Constants: `MIN_REFRESH_S = 60` (17), `ABORT_MS = 10000` (16), default refresh 120 (18).
- One-in-flight guard (699-704): `if (inFlight) return inFlight;`
- Fetch options (712-716): `fetch(url, { cache: 'no-store', credentials: 'same-origin', headers: {Accept:'application/json'}, signal: controller.signal })`.
- Abort via `AbortController` + `setTimeout(..., ABORT_MS)` (708-711), cleared in the terminal `.then` (746).
- Chained poll `schedule()` with `setTimeout` (never `setInterval`), floored at `MIN_REFRESH_S` (756-768); never schedule while `document.visibilityState === 'hidden'` (763).
- `visibilitychange` clears timers when hidden, `resume()`s (fetch at once) when visible (787-794); `pageshow` persisted -> `resume()` (796-800).
- Monotonic time only: `performance.now()` (110, 133, 688); never `Date`.
- On a `catch`, keep every value and never throw (728-744).

**Detail-specific behavior (D-05/D-06):** rewrite sections only when the opaque `valid_time` changes; set `textContent`/attributes only (never `innerHTML`); rewrite the `<details>` element's CONTENTS, never replace the element, so its open/closed state survives.

**Reuse frozen helpers:** `window.DLRLive.agePhrase` / `ageWords` (live.js:822-826) for any age text — do not write a second age algorithm.

---

### `frontend/citydetail/tests/fixtures.py` (test)

**Analog:** `frontend/dlrcore/tests/fixtures.py` (lines 1-107) — note its `row()` is `latest_rating`-shaped (10 columns). The detail app needs a new `city_rating`-shaped factory (32 columns of D-02).

**Factory + `without()` + named-constant pattern to copy** (fixtures.py:4-39, 50-77):
```python
def city_rating_row(city="AUSTIN", **overrides):
    """A fresh city_rating row carrying every D-02 select column (32)."""
    base = { "city": city, "valid_time": "2026-11-26T19:00:00+00:00",
             "status": "ok", "rating_amps": 2150, "static_rating_amps": 1825,
             "air_temp_c": 30, "wind_perp_ms": 5, "solar_radiation_wm2": 612,
             "forecast_status": "ok", "forecast_amps": 2100,
             "forecast_ci_lower_amps": 1950, "forecast_ci_upper_amps": 2250,
             "rating_basis": "...", "station_id": "...", "observation_time": "...",
             # ... remaining 19-field technical columns ...
    }
    base.update(overrides); return base

def without(source, *keys):   # copy of fixtures.py:37-39 — a column the DB did not send
    return {k: v for k, v in source.items() if k not in keys}
```
Also provide a `_fake_newest(row=...)` helper returning the D-02 envelope (`.row`, `.elapsed_s`, `.db_ok`, `.last_success_utc`, `.never_had_data`, `.timed_out`) to feed `mock.patch("dlrcore.datalayer.get_city_newest")`.

Columns confirmed present in `docs/data-science/schema/city_rating_v1.md` per RESEARCH (A2 counts 32 distinct; confirm 32-vs-35 with Aaron).

---

### `frontend/citydetail/tests/test_view.py` (test, request-response)

**Analog:** `frontend/homepage/test_overview.py` `get_overview` (55-62) + `frontend/dlrcore/tests/test_wording.py` `_get` (151-176)

**Stubbed-GET pattern** (test_overview.py:55-62):
```python
def get_detail(case, slug, rows=None, newest=None, error=None):
    cache.clear()
    patch = {"side_effect": UpstreamError(error)} if error else {"return_value": rows or []}
    with mock.patch("dlrcore.supabase.fetch", **patch), \
         mock.patch("dlrcore.datalayer.get_city_newest", return_value=newest):
        response = case.client.get(f"/city/{slug}/")
    case.assertEqual(response.status_code, 200)
    return response
```
Cover: unknown slug -> 200 no card; each state (reuse `LATEST_ROWS` idea from test_wording.py:131-142); each `forecast_status` (ok / cold_start / failed / NULL — RESEARCH Pitfall 5); exactly one `[data-city]` on a known page, none on unknown (Pitfall 9).

---

### `frontend/citydetail/tests/test_endpoint.py` (test, request-response)

**Analog:** `frontend/dlrcore/tests/test_no_secret_in_output.py` `test_the_json_endpoint_healthy_and_failing` / `test_a_wrong_method_on_the_json_endpoint` (78-93)

Assert: JSON shape, finished strings only, whole-second integers, opaque `valid_time`, `available=False` path (D-03), 405 on non-GET, 200 on both healthy and failing reads.

---

### `frontend/citydetail/tests/test_wording.py` (test, transform) — re-run the guard

**Analog:** `frontend/dlrcore/tests/test_wording.py` (1-277). The guard is a foundation file this workstream does not edit; re-run its logic over this app's pages.

**Reuse directly:** `from dlrcore.tests.test_wording import visible_text, violations`. `violations(text, allow=())` (112-124) and the `_VisibleText` parser (67-109) are importable.

**Critical scope rule (RESEARCH Pitfall 2; UI-SPEC DET-05):** the detail page legitimately shows `UTC`, column names like `static_rating_mw`, and the verbatim `rating_basis` (which contains "provisional"). FORBIDDEN_WORDS (35-49) includes `static`, `provisional`, `UTC`. Do NOT loosen the word list and do NOT rely on `allow=` (that is for the capitalised "Provisional" badge only, 236-241). Scope the guard BY SELECTOR: run it over everything EXCEPT the `<details>` block and the `rating_basis` body. Keep the full word list for the plain-language regions.

---

### `frontend/citydetail/tests/test_no_cross_city.py` (test)

**Analog:** `frontend/dlrcore/tests/test_no_cross_city.py` (1-105). `SCANNED = ("dlrcore", "homepage")` (line 15) does NOT cover `citydetail`. Copy the scanner (or import `find_combinations`) and scan `citydetail`.

```python
from dlrcore.tests.test_no_cross_city import find_combinations   # reuse the AST scanner (35-46)
# then rglob citydetail/*.py (skip tests/migrations) and assert no combining call mentions a city value
```
Flag to Aaron to add `citydetail` to the foundation `SCANNED` tuple later (RESEARCH post-merge item 9).

---

### `frontend/citydetail/tests/test_no_secret_in_output.py` (test)

**Analog:** `frontend/dlrcore/tests/test_no_secret_in_output.py` (1-123). Reuse `leaks_in(response)` (26-39) and the `KEY`/`HOST` constants (22-23). Run over the detail page in every state and the JSON endpoint; the detail app never touches the key or host, so there must be zero leaks.

---

### `frontend/citydetail/tests/test_script_static.py` (test)

**Analog:** `frontend/dlrcore/tests/test_script_static.py` (1-104). Point `SCRIPT` at `citydetail/static/citydetail/detail.js`. Carry the SAME `FORBIDDEN` dict (16-37) — including `innerHTML`, `Date`, `location.reload`, `scrollTo`, `.focus(`, `setInterval`, `localStorage`, `rating_amps`/`static_rating_amps`, `alert(`/`confirm(`/`prompt(`/`new Audio` — and the SAME REQUIRED tokens where applicable (`performance.now`, `textContent`, `AbortController`, `visibilitychange`, `pageshow`). RESEARCH confirms the merge added the pop-up/sound tokens.

---

### `frontend/citydetail/tests/test_detail_browser.py` (test, event-driven)

**Analog:** `frontend/dlrcore/tests/browser.py` `PlaywrightTestCase` (44-108). Subclass it; load the detail app's own URL (do NOT change `ONE_CARD_URL = "/history/"` at browser.py:36 — that is Phase 2 territory). Reuse `new_page` (81-87), `stub_fetch` (89-102), and the `panel_text` selector idea (104-107).

Cover (D-05/D-06): poll fires, section rewrites in place on `valid_time` change, `<details>` open state survives an update, nothing blinks/reloads/scrolls, poll stops while hidden.

---

## Shared Patterns

### Reading through the shared cached data layer (never a second cache)
**Source:** `frontend/dlrcore/datalayer.py` (`_cached_read` 95-131, `LatestRatings` 56-64, `_envelope` 169-185)
**Apply to:** the page view and the JSON endpoint — via Aaron's `get_city_newest`, never a new cache or `requests` call.
The envelope the detail code must handle (datalayer.py:56-64, with one `row` in place of `rows_by_city`):
```python
@dataclass(frozen=True)
class LatestRatings:
    rows_by_city: dict
    elapsed_s: float
    db_ok: bool
    last_success_utc: datetime | None
    never_had_data: bool
    timed_out: bool
```

### `never_cache` on every page/endpoint view
**Source:** `frontend/homepage/views.py:78,126,141,191`; `frontend/dlrcore/views.py:10`
**Apply to:** both detail views. The JSON endpoint also uses `@require_GET` (dlrcore/views.py:9).

### Banner / freshness from the server, not the script
**Source:** `frontend/dlrcore/payload.py` `banner_for` (224-240), `build_payload` (141-158)
**Apply to:** the top half of the page. Note (RESEARCH Open Question 5): `banner_for` reads ONLY the card's read status — it will NOT fire when only `get_city_newest` fails. Put that case in the note slot (UI-SPEC), not the banner.

### Shared slug <-> key map
**Source:** `frontend/dlrcore/states.py` `CITY_SLUGS`/`slug_for_key`/`key_for_slug` (44-62)
**Apply to:** the page view, the endpoint view, and the URL conf. Do NOT define a second dict. Slugs: `austin`, `corpus-christi`, `midland`, `el-paso`.

### Missing value = dash + hidden "No data", never zero/None
**Source:** `frontend/dlrcore/templates/dlrcore/_city_panel.html:8-9`
**Apply to:** every value slot in every detail section and in Technical details.

### MODIFY `frontend/frontend/urls.py` (shared file — tell Aaron)
**Source/self:** line 23 is currently `path("city/<str:slug>/", views.city_redirect, name="city")`. REPLACE it (do not add a second `city/<slug>/` route — first match wins) with an include of `citydetail.urls` at `"city/"`. RESEARCH post-merge item 1: `city_redirect` (homepage/views.py:126-138) becomes dead code, and four foundation tests assert the old 302 behavior (homepage/test_overview.py, dlrcore/tests/test_no_secret_in_output.py:68-76, test_page_time_bound.py:193) — retiring/updating those is Aaron's; make the swap a checkpoint-with-note, not a silent foundation-test edit.

### MODIFY `frontend/frontend/settings.py` (shared file — tell Aaron)
**Source/self:** `INSTALLED_APPS` is `[... 'dlrcore', 'homepage']` (94-103). Add `'citydetail'` (one line).

---

## No Analog Found

| File / primitive | Role | Data Flow | Reason |
|------------------|------|-----------|--------|
| °C->°F and m/s->mph conversion; UTC datetime string (inside `citydetail/formatting.py`) | utility | transform | `dlrcore.formatting` has amps/percent/Central-time helpers but NONE for temperature, wind-speed, or UTC display (verified formatting.py:1-216). Build them in the detail app using the house `Decimal`/ROUND_HALF_UP + hand-built-clock style (no `strftime`). Unit-test against the UI-SPEC vectors. Aaron may add a `dlrcore` UTC helper later (UI-SPEC Open Item 4). |

---

## Metadata

**Analog search scope:** `frontend/homepage/`, `frontend/dlrcore/` (views, datalayer, formatting, states, payload, templates, static/live.js, tests), `frontend/frontend/` (urls, settings).
**Files read this session:** homepage/views.py, dlrcore/datalayer.py, dlrcore/formatting.py, dlrcore/states.py, dlrcore/payload.py, dlrcore/views.py, dlrcore/static/dlrcore/live.js (1-30, 688-828 + grep), dlrcore/templates/dlrcore/_city_panel.html, dlrcore/templates/dlrcore/base.html, homepage/templates/home.html, homepage/templates/history.html, frontend/urls.py, frontend/settings.py (55-110), dlrcore/tests/fixtures.py, dlrcore/tests/browser.py, dlrcore/tests/test_wording.py, dlrcore/tests/test_no_cross_city.py, dlrcore/tests/test_no_secret_in_output.py, dlrcore/tests/test_script_static.py, homepage/apps.py, homepage/test_overview.py (1-80).
**Tracked-source check:** all 21 named analog paths verified via `git ls-files` (non-empty).
**Pattern extraction date:** 2026-11-30
