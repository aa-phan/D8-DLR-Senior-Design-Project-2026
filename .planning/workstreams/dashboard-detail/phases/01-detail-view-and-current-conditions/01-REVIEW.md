---
phase: 01-detail-view-and-current-conditions
reviewed: 2026-12-02T00:00:00Z
depth: standard
files_reviewed: 15
files_reviewed_list:
  - frontend/citydetail/__init__.py
  - frontend/citydetail/apps.py
  - frontend/citydetail/formatting.py
  - frontend/citydetail/static/citydetail/detail.css
  - frontend/citydetail/static/citydetail/detail.js
  - frontend/citydetail/templates/citydetail/_about.html
  - frontend/citydetail/templates/citydetail/_drivers.html
  - frontend/citydetail/templates/citydetail/_forecast.html
  - frontend/citydetail/templates/citydetail/_note_slot.html
  - frontend/citydetail/templates/citydetail/_technical.html
  - frontend/citydetail/templates/citydetail/detail.html
  - frontend/citydetail/urls.py
  - frontend/citydetail/views.py
  - frontend/frontend/settings.py
  - frontend/frontend/urls.py
findings:
  critical: 0
  warning: 4
  info: 3
  total: 7
  necessity: 1
status: issues_found
---

# Phase 1: Code Review Report

**Reviewed:** 2026-12-02
**Depth:** standard
**Files Reviewed:** 15
**Status:** issues_found

## Summary

The detail app is structurally sound. Templates rely on Django auto-escaping with no `|safe`. The script writes text with `textContent` only and builds DOM nodes, so there is no XSS path. The URL include order is correct, and slugs go through `key_for_slug`, an exact dictionary lookup. There are no secrets and no injection surface.

The defects are about robustness and correctness of displayed values. A single odd value in the `city_rating` row can raise an unhandled exception and 500 both the page and the refresh endpoint. The "Raw alerts" field shows an empty alert list as "No data". The "details read not shipped" guard is now dead, because the function it waits for exists in the repo.

No structural findings (fallow) were provided.

## Warnings

### WR-01: Unparseable `valid_time` raises AttributeError and 500s the page and the endpoint

**File:** `frontend/citydetail/views.py:324-325` (also `views.py:139-146`)
**Issue:** `details_time = central_time_display(parse_timestamp(time_source)) if time_source else None`. `parse_timestamp` returns `None` for any non-ISO string or non-string. `dlrcore.formatting.central_time_display(None)` does not guard `None`. It catches only `OverflowError`, and I confirmed it raises `AttributeError: 'NoneType' object has no attribute 'tzinfo'`. Any truthy but unparseable `valid_time` therefore crashes `_sections`. That breaks both `city_detail` and `city_detail_data`, and the script swallows the endpoint 500 silently. `_datetime_both` has the same hole for a non-str, non-datetime value, such as an int, which is passed straight to `central_datetime_display`. Neighbouring code (`_forecast`) checks for `None` correctly, so this is inconsistent within the file. The `ValueError`/`OverflowError` handling in `_forecast` shows the intent is "never raise".
**Fix:**
```python
parsed = parse_timestamp(time_source) if isinstance(time_source, str) else None
details_time = central_time_display(parsed) if parsed is not None else None
```
and in `_datetime_both`: `parsed = parse_timestamp(value) if isinstance(value, str) else (value if isinstance(value, datetime) else None)`.

### WR-02: An empty "Raw alerts" list is shown as "No data"

**File:** `frontend/citydetail/views.py:126-134` (used at `views.py:91`, `_technical_value` fallthrough at 196)
**Issue:** `alerts` is a list (the backend produces `"alerts": []` when nothing fired). `_as_text([])` produces `""`, then `None`, and the template renders the missing-value dash with the hidden words "No data". For the most common healthy case, an engineer reading Technical details is told the alerts are missing rather than that there are none. That is the wrong claim for a safety-check field. `None` (column NULL) and `[]` (no alerts) are different states.
**Fix:** Special-case empty sequences for the alerts column, for example in `_technical_value`: `if column == "alerts" and isinstance(value, (list, tuple)) and not value: return "None"`. Alternatively give `_TECHNICAL_GROUPS` an `"alerts"` kind that renders `"None"` for `[]` and `None` only for NULL. Also decide how a list of non-strings (dicts) should render, because `str(dict)` currently leaks Python repr text.

### WR-03: Technical-details numeric helpers lack the magnitude and finite guard and can raise

**File:** `frontend/citydetail/views.py:149-170`
**Issue:** `_mw`, `_kv`, `_degrees` and `_minutes` accept any `int`/`float`. `_mw(float("inf"))` renders "inf MW" and `_mw(float("nan"))` renders "nan MW". `_mw(10**400)` raises `OverflowError: int too large to convert to float`, and `_kv`, `_degrees` and `_minutes` raise the same through `float(value)`. The sibling helpers in `formatting.py` (`_to_decimal`) and `dlrcore.formatting` deliberately treat non-finite and out-of-range numbers as missing. Python's `json` (used by the datalayer) accepts the `NaN` and `Infinity` literals. These helpers also repeat the same four-line guard and integer-or-raw formatting.
**Fix:** Reuse the existing guard and collapse the duplication:
```python
from .formatting import _to_decimal   # or expose a public finite_number()

def _number_text(value, unit, fmt=None):
    n = _to_decimal(value)
    if n is None:
        return None
    return f"{int(n)} {unit}" if n == n.to_integral_value() else f"{value} {unit}"
```
`_mw` can then use `f"{n:.2f} MW"`.

### WR-04: The "detail reader not shipped" guard is dead code (necessity: phantom requirement)

**File:** `frontend/citydetail/views.py:414-426` (and `frontend/citydetail/tests/test_missing_reader.py`)
**Category:** necessity
**Issue:** `_read_newest` guards `getattr(datalayer, "get_city_newest", None)` for the case that Aaron's function "is not on any branch yet". Evidence the state can no longer occur: `frontend/dlrcore/datalayer.py:225` defines `get_city_newest`. It is documented as never raising and never returning None, and it has its own tests (`dlrcore/tests/test_city_newest.py`). Commit `23141e9` ("foundation side of the detail-view route swap") is in the history. The module docstring (`views.py:3-6`) and the guard's docstring still describe the function as absent and "stubbed in every test". The guard now only hides a future rename or removal of the function behind a quiet "Details unavailable" page, where a loud failure would be better. The user approved the guard in plan 01-03, but the premise has lapsed.
**Fix:** Call `datalayer.get_city_newest(key)` directly and delete `_read_newest`. Drop or repurpose `test_missing_reader.py`, and update the module docstring. Because the user explicitly approved the guard, treat removal as a scope decision for a human.

## Info

### IN-01: Comments and docstring misstate the unavailable-card behaviour

**File:** `frontend/citydetail/views.py:66, 320-323`
**Issue:** The comment on `_SECTION_UNAVAILABLE` and the `_sections` docstring say the plain notice shows when "the card is Data unavailable / no row at all". `_compose_sections` actually sets `never_succeeded` only from `newest.never_had_data` or `row is None`. A `data_unavailable` card with a cached row therefore still shows the stale details, with the late note. The behaviour is reasonable, but the documentation contradicts it.
**Fix:** Correct the comment and docstring to match the code, or implement the documented behaviour if that was the intent.

### IN-02: Page view and endpoint are inconsistent on method and refresh interval

**File:** `frontend/citydetail/views.py:429-430, 448`
**Issue:** `city_detail_data` is `@require_GET`, but `city_detail` is not, so a HEAD or POST renders the full page. POST is blocked only incidentally by CSRF. `refresh_after_s=settings.DLR_REFRESH_S` is passed raw to the template. The endpoint clamps through `_refresh_after_s()` to a minimum of 60 and coerces to an int. A non-numeric or sub-60 setting would give the shared card script and this script different cadences.
**Fix:** Add `@require_GET` to `city_detail` (HEAD is allowed) and use `_refresh_after_s()` for the context value.

### IN-03: `.details-time` "always takes its height" claim does not hold when hidden

**File:** `frontend/citydetail/static/citydetail/detail.css:68-75` (with `homepage/static/css/style.css:95-97`)
**Issue:** The comment says the line reserves its height (D-13). The template and script hide it with the `hidden` attribute, and the global `[hidden] { display: none !important; }` removes the box, so `min-height` is ignored. When the line appears or disappears on a refresh, for example unavailable to available, the section height jumps. The note slot reserves its height correctly by reserving it on the wrapper. This slot does not.
**Fix:** Reserve the space on a wrapper, or toggle `visibility: hidden` through a class instead of `hidden`. Alternatively, correct the comment if the shift is acceptable.

---

_Reviewed: 2026-12-02_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
