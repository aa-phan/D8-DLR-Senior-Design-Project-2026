# Phase 2: Overview page - Pattern Map

**Mapped:** 2026-11-28
**Files analyzed:** 24 (new and modified)
**Analogs found:** 22 / 24

Scope note: Phase 2 is almost all extension of Phase 1 code. Every analog below is git-tracked (checked with `git ls-files`). Paths are relative to the worktree root; the Django project root is `frontend/`. Line numbers are from files read this session. Honour D-16 to D-19 (no `aria-label` on the card link, count-line order weather-based, below normal, normal in use, data late, Provisional badge in the name row, vendored axe-core 4.14.1 with hash check).

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|
| `frontend/dlrcore/formatting.py` (+ `split_headline`) | utility | transform | `headline_for_percent` in same file (lines 85-91) | exact |
| `frontend/dlrcore/states.py` (+ `CITY_SLUGS`, slug helpers) | utility | transform | `CITIES` / `_NAMES` in same file (lines 31-42) | exact |
| `frontend/dlrcore/payload.py` (+ headline split keys, `summary` block, `summary_lines`) | utility | transform | `_entry` / `build_payload` (lines 76-125) | exact |
| `frontend/dlrcore/static/dlrcore/live.js` (+ `renderSummary`, `summaryLines`, until/provisional/headline writes) | component (script) | event-driven | itself: `setText`, `setPair`, `showVariant`, `showLate`, `tick` (lines 150-300) | exact |
| `frontend/dlrcore/templates/dlrcore/_state_badge.html` (new, extracted) | component | request-response | badge block in `_city_panel.html` lines 3-9 | exact |
| `frontend/dlrcore/templates/dlrcore/_city_panel.html` (include badge only; output must not change) | component | request-response | itself | exact |
| `frontend/homepage/templates/homepage/_city_card.html` (new) | component | request-response | `dlrcore/templates/dlrcore/_city_panel.html` | exact |
| `frontend/homepage/templates/overview.html` (new) | component | request-response | `homepage/templates/home.html` | role-match |
| `frontend/dlrcore/templates/dlrcore/base.html` (nav rename, D-06) | component | request-response | itself, lines 14-18 | exact |
| `frontend/homepage/views.py` (`overview`, `city_redirect`, `ESTIMATE_LABEL`) | controller | request-response | `_city_page` / `home_page` (lines 24-80) | role-match |
| `frontend/frontend/urls.py` (mod) | route | request-response | itself, lines 19-24 | exact |
| `frontend/homepage/static/css/style.css` (+ `.city-card` grid, band, hover, focus) | config (styles) | n/a | `.city-panel` rules (lines 218-241), `.headline` (304-315) | exact |
| `frontend/homepage/templates/home.html` (kept for History) | component | request-response | itself | exact |
| `frontend/dlrcore/tests/test_summary.py` + `summary_vectors.json` (new) | test | transform | `dlrcore/tests/age_phrase_vectors.json` + `test_formatting.py` | exact |
| `frontend/dlrcore/tests/test_contrast.py` (new) | test | transform | `homepage/tests.py` `StylesheetTests` (token parsing) | role-match |
| `frontend/homepage/test_overview.py` (new) | test | request-response | `homepage/tests.py`, `dlrcore/tests/test_api.py` | role-match |
| `frontend/homepage/test_overview_browser.py` (new, `@tag("browser")`) | test (browser) | event-driven | `dlrcore/tests/test_live_browser.py` (`LiveTestCase.load`, `poll`, `jump`, lines 60-100) | exact |
| `frontend/dlrcore/tests/vendor/axe.min.js` + license (new, test-only) | test asset | n/a | none | none |
| `frontend/dlrcore/tests/browser.py` (+ one-card URL constant) | test util | n/a | itself | exact |
| `frontend/dlrcore/tests/fixtures.py` (+ `rows_all_states()`) | test fixture | batch | `rows_three_cities`, `ROW_*` constants | exact |
| Retargeted existing tests (`homepage/tests.py`, `test_page_time_bound.py`, `test_live_browser.py`, `test_wording.py`, `test_extreme_values.py`) | test | request-response | themselves | exact |
| `dlrcore/tests/test_wording.py` (`violations(text, allow=())`) | test | transform | itself, lines 55-100 | exact |
| `test_script_static.py`, `test_api.py`, `test_interface_doc.py` (cap, key sets, docs) | test | n/a | themselves | exact |
| `.planning/workstreams/software-dashboard/docs/FOUNDATION-INTERFACE.md`, `frontend/README.md`, two handoff docs | docs | n/a | existing docs | n/a |

## Pattern Assignments

### `frontend/dlrcore/formatting.py` `split_headline` (utility, transform)

**Analog:** `headline_for_percent`, lines 85-91. Keep it the one place that writes the wording; `split_headline` only splits its output. Do not touch `CityState` or `LateVariant` (`test_states.py:209` compares a `LateVariant` literally).
```python
def headline_for_percent(percent):
    if percent > 0:
        return f"+{percent}% above normal"
    if percent < 0:
        return f"{abs(percent)}% below normal"
    return "Same as normal"
```
Add: `split_headline(headline) -> (figure, words)`. "+18% above normal" gives ("+18%", "above normal"); "12% below normal" gives ("12%", "below normal"); "Same as normal", "At normal rating", "Use normal rating" give (whole string, None). Split only when the first token ends in "%".

### `frontend/dlrcore/states.py` slug map (utility, transform)

**Analog:** same file, lines 31-42:
```python
CITIES = (("AUSTIN", "Austin"), ("CORPUS_CHRISTI", "Corpus Christi"), ("MIDLAND", "Midland"), ("EL_PASO", "El Paso"))
_NAMES = dict(CITIES)
```
Add `CITY_SLUGS = {"AUSTIN": "austin", "CORPUS_CHRISTI": "corpus-christi", "MIDLAND": "midland", "EL_PASO": "el-paso"}` plus `slug_for_key(key)` and `key_for_slug(slug)` (dict lookup, `None` when unknown). Public names must be named in backticks in FOUNDATION-INTERFACE.md (`test_every_public_function_and_class_is_named`).

### `frontend/dlrcore/payload.py` (utility, transform)

**Analog:** `_entry`, lines 76-106, and `build_payload`, lines 109-125. Additive keys only, schema stays 1.

**Entry pattern** (add `headline_figure` / `headline_words` after `headline`, and the same two inside `late`):
```python
"headline": state.headline,
...
"late": {"state": late.code, "role": late.role, "label": late.label,
         "headline": late.headline, "amps_line": late.amps_line,
         "age_prefix": late.age_prefix, "announce": _late_announce(state)},
```
**Top-level** (add `"summary": SUMMARY` beside `"cities"` at line 124). Per D-17 the `count` order is weather_based, below_normal, normal_in_use, data_late, data_unavailable; the `named` order is data_late, below_normal. Arrays of `{state, label}`.

**Composer:** use `collections.Counter` or a loop, never `sum/min/max` over anything mentioning `cities`/`amps` (`test_no_cross_city.py:18-46` flags it). Sketch is in 02-RESEARCH.md "Summary view context".

Update in the same plan: `test_api.test_payload_has_every_schema_1_key` (lines 67-90), `homepage/tests.py` `UnavailablePayloadTests` exact key set (about line 635, change the comment to "D-14: additive, schema stays 1"), and FOUNDATION-INTERFACE.md tables (`test_interface_doc.py:84-105`). The unavailable payload builder must carry `summary` too.

### `frontend/dlrcore/static/dlrcore/live.js` (script, event-driven)

**Analog:** itself. Style: ES5, `var` declarations, helpers that only write when different.

**Idempotent write helpers to reuse** (lines 150-180):
```js
function setText(el, text) { if (el && el.textContent !== text) { el.textContent = text; } }
function setHidden(el, hide) { if (!el) { return; } ... }
function setPair(valueEl, missingEl, text) {
  var has = typeof text === 'string' && text !== '';
  setText(valueEl, has ? text : ''); setHidden(valueEl, !has); setHidden(missingEl, has);
}
```
**Change in `showVariant`** (line ~207 writes `setText(slot(panel, 'headline'), v.headline)`): branch on `slot(panel,'headline-figure')` as in 02-RESEARCH.md Pattern 7, keeping the panel path unchanged. Add the `provisional` and `until`/`until-time` writes there.

**Change in `showLate`** (lines ~263-282): its hand-built variant object must now pass `is_provisional: entry.is_provisional`, `headline_figure`/`headline_words` from `late`, and no `current_until_display` (row hides when late).

**`renderSummary()`:** new; reads `data-state` from every `[data-city]`, skips while any is `loading`, call at end of `tick()`, `applyPayload()`, `showAllLate()`, `showUnavailable()`. Wrap in try/catch like the per-card loop in `tick()` (lines ~290+). Expose `summaryLines` on the frozen `window.DLRLive`. Not an `aria-live` region (D-15).

**Constraints:** `test_script_static.py` `MAX_BYTES = 20 * 1000` (live.js is 19,730 bytes), so raise the cap and fix the "about 17 kB" sentence in FOUNDATION-INTERFACE.md. Avoid scanned tokens even in comments (`Date`, `innerHTML`, `scrollTo`, `setInterval`, `localStorage`, state phrases); add `alert(` and `new Audio` to its forbidden list.

### `frontend/dlrcore/templates/dlrcore/_state_badge.html` (component, request-response)

**Analog:** `_city_panel.html` lines 3-9, extract verbatim (the `<p class="state-badge" data-slot="badge" ...>` with four `svg[data-icon]` and `<span data-slot="label">`):
```html
<p class="state-badge" data-slot="badge" data-role="{% if loading %}neutral{% else %}{{ city.role }}{% endif %}">
<svg data-icon="info" aria-hidden="true" focusable="false" width="24" height="24" ... {% if loading or city.state != "weather_based" %} hidden{% endif %}>...</svg>
...
<span data-slot="label">{% if loading %}Loading{% else %}{{ city.label }}{% endif %}</span>
</p>
```
Panel and card both `{% include "dlrcore/_state_badge.html" %}`. The rendered panel output must stay byte-identical; add a test that panel and card badge markup is identical for the same state.

### `frontend/homepage/templates/homepage/_city_card.html` (component, request-response)

**Analog:** `dlrcore/templates/dlrcore/_city_panel.html`. Same `data-city` / `data-state` / `data-role` / `aria-busy` header and the same `data-slot` names so `showVariant` and `writeAge` work unchanged.

**Root pattern** (panel lines 1-2):
```html
<section class="city-panel" data-city="{{ city.key }}" data-state="{% if loading %}loading{% else %}{{ city.state }}{% endif %}" data-role="{% if loading %}neutral{% else %}{{ city.role }}{% endif %}" aria-labelledby="city-{{ city.key }}-name"{% if loading %} aria-busy="true"{% endif %}>
<h2 class="city-name" id="city-{{ city.key }}-name">{{ city.name }}</h2>
```
Differences: class `city-card`; one `<a class="city-link" href="{{ href }}">` wrapping the content, with no `aria-label` and no `aria-labelledby` on the link (D-16; `label-content-name-mismatch`). Provisional badge (`data-slot="provisional"`, hidden unless `city.is_provisional`, fixed tooltip "Calculated before the latest re-check of the rating method.") in the name row, right-aligned (D-18). Row order: name row, badge, headline (`headline-figure` + `headline-words` spans inside `<p class="headline" data-slot="headline">`), amps line, age line, `until` row with `until-time`, reasons block, estimate label from the `ESTIMATE_LABEL` constant passed in context. Copy the amps/age/reasons markup verbatim from panel lines 16-30 (the `missing` dash with `sr-only` "No data", placeholder bars, six hidden `reason` items).

### `frontend/homepage/templates/overview.html` (component, request-response)

**Analog:** `homepage/templates/home.html` (extends `dlrcore/base.html`, blocks `title`, `heading`, `content`):
```html
{% extends "dlrcore/base.html" %}
{% block title %}Line ratings{% endblock %}
{% block heading %}Line ratings{% endblock %}
{% block content %}
```
Replace the form and panel with: summary block (count line and named line, both always rendered so height is reserved, no `aria-live`), then a grid of four `_city_card.html` includes in `CITIES` order. No `<select>`. Keep `home.html` itself (History's `history.html` extends it).

### `frontend/dlrcore/templates/dlrcore/base.html` (nav, D-06)

Lines 14-18: change the link text "Ratings" to "Overview"; keep `aria-current` on `nav == "home"`:
```html
<a href="{% url 'home' %}"{% if nav == "home" %} aria-current="page"{% endif %}>Ratings</a>
```
The banner slot, announcer (`panel_cities`) and `json_script` blocks already serve four cards if the view passes all four keys in `panel_cities`.

### `frontend/homepage/views.py` (controller, request-response)

**Analog:** `_city_page`, lines 24-80, and `home_page` with `@never_cache`.

**Imports/constants to reuse** (lines 1-22, 24-27):
```python
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from dlrcore.datalayer import get_day_ahead_upcoming, get_latest_ratings
from dlrcore.payload import banner_for, build_payload, build_unavailable_payload
from dlrcore.states import CITIES as CITY_PAIRS
_KEY_BY_NAME = {name: key for key, name in CITY_PAIRS}
```
**Core pattern to copy for the overview** (lines 52-80): `result = get_latest_ratings()`, `payload = build_payload(result)`, `loading = result.never_had_data and result.timed_out`, then `context.update(live=True, loading=loading, panel_cities=[...all four keys...], generated_display=...)`; Loading sets only `unavailable_payload = payload`; otherwise `payload`, `banner = banner_for(payload)`, and `unavailable_payload = build_unavailable_payload()`.

**Input check:** `key = _KEY_BY_NAME.get(name) if isinstance(name, str) else None` (line 38). In `overview`, a valid `category` returns `redirect("city", slug=slug_for_key(key))` (D-05); anything else renders the overview. `city_redirect(request, slug)` is a function view (not `RedirectView`, which answers 410 on `None`): unknown slug redirects to `home`, known slug to `reverse('history') + '?' + urlencode({'category': name})`, temporary 302, `@never_cache`. Targets come only from the fixed map. `home_page` stays only if History still needs `_city_page`; `history` (line 83-84) keeps using it.

### `frontend/frontend/urls.py` (route)

**Analog:** itself, lines 19-24:
```python
urlpatterns = [
    path("", views.home_page, name="home"),
    path("history/", views.history, name="history"),
    ...
]
```
Point `""` at the overview view (name `home` unchanged), add `path("city/<str:slug>/", views.city_redirect, name="city")`.

### `frontend/homepage/static/css/style.css` (styles)

**Analog:** `.city-panel` rules lines 218-241 and `.headline` lines 304-315:
```css
.city-panel { box-sizing: border-box; max-width: 640px; padding: var(--space-lg); border: 1px solid var(--color-border); border-radius: var(--radius); background: var(--color-surface); }
.city-panel > * + * { margin-top: var(--space-md); }
.headline { min-height: calc(var(--text-headline) * 1.2); font-size: var(--text-headline); font-weight: var(--weight-semibold); line-height: 1.2; }
```
Write `.city-card` rules (never edit `.city-panel`; `test_layout_locks` pins its 640px max-width). Band: `border-top: 4px solid` in the role's edge token over `section[data-role]`. Hover: change only `border-left-color`, `border-right-color`, `border-bottom-color` to `#1F2933` (keeps the band). Focus ring 3px Accent, 2px offset. No `transition`/`animation` (`test_nothing_animates`), no `--error-*` tokens (two tests forbid it), no new hex or font size: use `var(--text-*)` only. `min-width: 0` on cards. Grid: four across from the wide breakpoint, one column below 768px (two-by-two between is discretionary).

### Tests

**`test_summary.py` + `summary_vectors.json`:** mirror `age_phrase_vectors.json` (shared by Python and the script via `window.DLRLive.agePhrase`). Python half imports the vectors; browser/script half runs `DLRLive.summaryLines`. Vectors listed in 02-RESEARCH.md Pattern 2 (adjust the order to D-17).

**`test_overview_browser.py`:** subclass the Phase 1 `LiveTestCase` pattern (`test_live_browser.py` lines 60-100):
```python
page = self.new_page(**viewport)
page.clock.install(time=START)
page.goto(f"{self.live_server_url}/...")
with page.expect_response(API): page.clock.fast_forward("02:00")
```
Use `expect_request("**/city/midland/")` for click/Enter (survives `dashboard-detail` taking the route), bounding-box checks (`y + height <= 768`, not `scrollHeight`), CDP `Emulation.setEmulatedVisionDeficiency` for greyscale, and vendored axe via `page.add_script_tag(path=...)` with tags `wcag2a, wcag2aa, wcag21a, wcag21aa`.

**Retarget step (do first, before new code):** about 87 uses of `/?category=<name>` become `/history/?category=<name>`; add one constant for the one-card URL in `dlrcore/tests/browser.py`. `LiveTestCase.load` (line 76) builds `f"{self.live_server_url}/?category={city}"`; point it at the constant. About 15 tests need real edits (HomePageTest, HomeTracerTests, EmptyStateTests, `test_history_renders_the_same_panel_as_home`, nav text "Ratings" to "Overview", `FailureMatrixTests.URLS`).

**`test_wording.py`:** add `violations(text, allow=())` that removes exact case-sensitive allowed phrases before matching; pass `allow=("Provisional",)` only for overview labels. Keep the tests that prove other pages still flag "provisional". Extend `every_page_response` with overview states and update the `15 + 15 + 5` and `> 30` counts.

**`test_contrast.py`:** parse the `:root` block of `style.css` (see `StylesheetTests` in `homepage/tests.py`, around lines 1049-1146) and assert the documented pairs (text on tint 4.5; edge, border and band 3).

## Shared Patterns

### Never-raise, never-error-page request handling
**Source:** `homepage/views.py` `_city_page` lines 24-80. **Apply to:** `overview`, `city_redirect`. Validate query/slug against fixed maps; never echo input; `@never_cache`.

### Payload is the only source of wording
**Source:** `dlrcore/payload.py` module docstring lines 1-7 and `_entry`. **Apply to:** new payload keys, `live.js`, templates. The script holds no state wording; separators only.

### Idempotent in-place writes
**Source:** `live.js` `setText`/`setHidden`/`setPair` lines 150-180. **Apply to:** every new slot write and `renderSummary` (the UI-04 "second identical payload mutates nothing" test).

### Shared component, one definition
**Source:** `_city_panel.html` badge block. **Apply to:** panel and card via `_state_badge.html`; ISO traceability row "Consistency".

### Guards to extend
**Source:** `dlrcore/tests/test_wording.py`, `test_no_secret_in_output.py`, `test_no_cross_city.py` (`SCANNED = ("dlrcore", "homepage")`), `test_hygiene.py`. **Apply to:** overview states. Keep the overview in `homepage` so no `SCANNED` list changes.

### Interface document and exact-key tests move together
**Source:** `docs/FOUNDATION-INTERFACE.md` and `dlrcore/tests/test_interface_doc.py`. **Apply to:** any new payload key, slot, public function. Keep the `##` heading list, no em or en dashes, new text under `###`.

## No Analog Found

| File | Role | Data Flow | Reason |
|---|---|---|---|
| `frontend/dlrcore/tests/vendor/axe.min.js` (+ license) | test asset | n/a | No vendored third-party file exists. D-19: download axe-core 4.14.1 from the official dequelabs GitHub release, check against the release hash, commit as test-only (never under `static/`), keep MPL-2.0 license beside it, add a `checkpoint:human-verify`. |
| Axe scan and CDP greyscale helpers | test util | n/a | No Phase 1 accessibility or screenshot helper; use the 02-RESEARCH.md examples. A screenshot helper pattern is `DLR_SCREENSHOT_DIR` in `dlrcore/tests/browser.py`. |

## Metadata

**Analog search scope:** `frontend/dlrcore`, `frontend/homepage`, `frontend/frontend`, Phase 1 PATTERNS.md.
**Files scanned:** about 20 read or excerpted; all analog paths are git-tracked (`git ls-files` listing checked).
**Pattern extraction date:** 2026-11-28
