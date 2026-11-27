---
phase: 01-foundation-and-fail-safe
reviewed: 2026-11-27T00:00:00Z
depth: standard
files_reviewed: 42
files_reviewed_list:
  - .gitignore
  - docs/integration/software-team-handoff.md
  - frontend/README.md
  - frontend/dlrcore/__init__.py
  - frontend/dlrcore/datalayer.py
  - frontend/dlrcore/formatting.py
  - frontend/dlrcore/payload.py
  - frontend/dlrcore/states.py
  - frontend/dlrcore/static/dlrcore/live.js
  - frontend/dlrcore/supabase.py
  - frontend/dlrcore/templates/dlrcore/_banner.html
  - frontend/dlrcore/templates/dlrcore/_city_panel.html
  - frontend/dlrcore/templates/dlrcore/base.html
  - frontend/dlrcore/views.py
  - frontend/frontend/settings.py
  - frontend/frontend/urls.py
  - frontend/homepage/static/css/style.css
  - frontend/homepage/templates/forecast.html
  - frontend/homepage/templates/history.html
  - frontend/homepage/templates/home.html
  - frontend/homepage/views.py
  - frontend/requirements.txt
  - frontend/dlrcore/tests/__init__.py
  - frontend/dlrcore/tests/age_phrase_vectors.json
  - frontend/dlrcore/tests/browser.py
  - frontend/dlrcore/tests/fixtures.py
  - frontend/dlrcore/tests/test_api.py
  - frontend/dlrcore/tests/test_datalayer.py
  - frontend/dlrcore/tests/test_docs.py
  - frontend/dlrcore/tests/test_formatting.py
  - frontend/dlrcore/tests/test_hygiene.py
  - frontend/dlrcore/tests/test_interface_doc.py
  - frontend/dlrcore/tests/test_live_browser.py
  - frontend/dlrcore/tests/test_no_cross_city.py
  - frontend/dlrcore/tests/test_no_secret_in_output.py
  - frontend/dlrcore/tests/test_script_static.py
  - frontend/dlrcore/tests/test_settings.py
  - frontend/dlrcore/tests/test_states.py
  - frontend/dlrcore/tests/test_supabase.py
  - frontend/dlrcore/tests/test_traceability.py
  - frontend/dlrcore/tests/test_wording.py
  - frontend/homepage/tests.py
findings:
  critical: 0
  warning: 4
  info: 5
  total: 9
status: issues_found
---

# Phase 1: Code Review Report

**Reviewed:** 2026-11-27
**Depth:** standard
**Files Reviewed:** 42
**Status:** issues_found

## Summary

I read all the application source (data layer, Supabase client, state rules, payload, views, templates, settings, `live.js`) and the hygiene, settings, secret-leak, no-cross-city, script-static and page tests. The other test files (API, datalayer, formatting, supabase, traceability, wording, docs, interface-doc, browser) and the CSS got a skim only, not a line-by-line read. I ran three small read-only Python probes against `frontend/dlrcore`. I did not run the test suite.

No security defect was found. The key travels only in the `apikey` header, `json_script` is used for the embedded payload, `live.js` writes only `textContent` and attributes, the `category` query value is whitelisted, and cache keys are fixed strings.

The first safety rule has two weak spots:

- **WR-01, sleep with a visible tab.** A rating can look current after a sleep that fires no `visibilitychange`. I could not confirm this in a browser.
- **WR-02, ticker robustness.** Any exception in `tick()` permanently stops the "turn late" ticker.

The documented guarantee that the state rules "never raise for any input" is false for extreme numbers and timestamps. I reproduced this, and it is WR-03. WR-04 is the Loading state, which has no fail-safe exit when the first browser refresh fails.

## Warnings

### WR-01: A failed refresh after sleep is only treated as late when `visibilitychange` or `pageshow` fires

**File:** `frontend/dlrcore/static/dlrcore/live.js:482-495, 509-527, 538-542`
**Issue:** The owner's sleep rule (`lateOnFail`) is set only inside `resume()`, which runs on `visibilitychange` to visible or on a persisted `pageshow`.

On Linux and on macOS, a monotonic browser timer does not count suspended time. A computer can suspend with the tab still visible and wake without any `visibilitychange`. This is plausible for a control-room screen left on a foreground tab.

After such a wake:

1. `performance.now()` has barely advanced, so a card showing "Updated 5 min ago" and "Weather-based rating" stays that way even though hours have passed.
2. The next scheduled refresh often fails because the network is still coming back.
3. `lateOnFail` is false on that path, so only the server banner appears and every card still looks current.

`test_a_failed_scheduled_refresh_alone_does_not_mark_a_young_card_late` pins this behaviour, and the README's "Waking from sleep" limitation describes only the hidden-then-visible case. The visible-tab case is not documented. It violates the rule "a late or missing rating must never look current".

**Fix:** Pick one of these and document it:

- (a) Set `lateOnFail = true` for every failed refresh. This is the most conservative option and costs false "Data late" during real outages.
- (b) Mark all cards late on the first failed refresh after any 15 s tick that arrives noticeably late. The page timer's own drift is the only sleep signal available without the wall clock.
- (c) At minimum, add the visible-tab sleep case to the README's Known limitations and to the owner decision record, so the residual risk is explicit.

```js
.catch(function () {
  showBanner('server', lastGenerated);
  showAllLate();   // option (a): any failed refresh stops trusting the ageing
  return false;
})
```

### WR-02: One exception in `tick()` kills the ticker, and the initial and refreshed payloads are not fully validated

**File:** `frontend/dlrcore/static/dlrcore/live.js:284-307, 336-339, 399-415, 546`
**Issue:** There are three linked problems.

1. `scheduleTick` calls `tick(); scheduleTick();` inside the timeout callback. If `tick()` throws, the next tick is never scheduled and no card ever turns late through the timer again.
   - A throw is possible for any entry whose `late` is missing or malformed, because `entry.late.state` is dereferenced at line 300.
   - It is also possible for any other TypeError.
   - After that, ages freeze and a fresh-looking card stays current forever if refreshes fail.
2. The initial payload (`readInitialPayload`) bypasses `validPayload` entirely. It only needs to parse as JSON.
3. `validPayload` accepts `cities: []`. `applyPayload` then replaces `payload` and resets `baseline`, while `panelFor` finds no entry for the page's card. The visible card keeps its old state and is never aged or flipped, because `tick` iterates `payload.cities` only.

The server currently always sends four well-formed entries, so this is a robustness gap, not a live defect. Even so, the fail-safe depends on this script surviving unexpected input.

**Fix:**

```js
tickTimer = setTimeout(function () {
  try { tick(); } finally { scheduleTick(); }
}, TICK_MS);
```

- Run `validPayload` on the initial payload as well.
- Make `validPayload` require that every `[data-city]` panel on the page has an entry in `p.cities`, so a reply that omits a city fails and is handled as a failed refresh.
- Consider wrapping each city's work inside `tick` in its own try/catch so one bad entry cannot stop the others.

### WR-03: "Never raises" is false: absurd numbers or timestamps in one row give a 500 for the page, the JSON endpoint and the forecast

**File:** `frontend/dlrcore/formatting.py:40-51`, `frontend/dlrcore/states.py:220-223, 251-252`, `frontend/dlrcore/payload.py:50-73`, `frontend/homepage/views.py:90-98`
**Issue:** I reproduced each of these with `.venv/bin/python -I`:

| Input | Where it fails | Exception |
|---|---|---|
| `rating_amps: 1e29` or `1e300` | `amps_display` and `whole_percent` call `Decimal.quantize` | `InvalidOperation` |
| `age_minutes: 1e308` | `age_minutes * 60` overflows to `inf`, then `math.floor(inf)` | `OverflowError` |
| `valid_time` near year 9999 | `valid_time + timedelta(seconds=LATE_AFTER_S)` (not reproduced, by inspection) | `OverflowError` |
| `valid_time` at an extreme year | `central_time_display` conversion (not reproduced, by inspection) | `OverflowError` |
| `forecast_amps: 1e30` | `_outlook_rows` calls `amps_display` | `InvalidOperation` |

The first row's probe also confirmed that `decide_state` itself raises.

The module docstring in `states.py` says `decide_state` "never raises for any input", and `datalayer` says "a read must never take a page down". Neither guarantee holds past this point.

One poisoned row for one city takes down `/api/ratings/` and every city page, not only the bad city. `live.js` survives a failed refresh by showing the server banner, but a full-page load is a hard 500 with no banner and no normal-rating guidance.

The bad value would have to come from the project's own database. Even so, the stated contract is violated and the blast radius is all cities.

**Fix:** Contain failures per city, and make the numeric helpers total:

```python
# payload.py
def _city_entry(key, name, result):
    try:
        state = decide_state(key, result.rows_by_city.get(key), result.elapsed_s,
                             never_had_data=result.never_had_data)
    except (ArithmeticError, ValueError, OverflowError):
        state = decide_state(key, None, result.elapsed_s,
                             never_had_data=result.never_had_data)   # falls to Data late
    ...
```

- In `_number`, also reject magnitudes above a sane bound, for example `abs(value) < 1e9`. This removes the `quantize` overflow and the `inf` age.
- Guard the `valid_time + timedelta` addition and `central_time_display(until)` with `try/except OverflowError`.
- Apply the same containment in `_outlook_rows`, dropping or dashing a row whose values do not format.
- Add tests with `1e300`, `1e308` and `9999-12-31T23:59:59Z`.

### WR-04: A Loading card whose first browser refresh fails stays "Loading" indefinitely, under a banner that talks about "ratings below"

**File:** `frontend/dlrcore/static/dlrcore/live.js:484-489, 546-554`, `frontend/dlrcore/templates/dlrcore/_banner.html:8`
**Issue:** The server renders the Loading shell with no initial payload when the first database read times out. `payload` is `null`.

If the first `fetchOnce()` then fails, only `showBanner('server', lastGenerated)` runs. These functions do nothing without a payload: `tick`, `showAllLate`, and the age writers.

The card therefore stays "Loading" (with `aria-busy`) until some later poll succeeds. The server banner reads "Can't reach the dashboard server since <page time>. Ratings below are from the last successful update." No rating was ever shown, so that sentence is false.

The operator sees a Loading placeholder and no "Use normal rating" instruction, while the server-rendered pages have an explicit Data unavailable fail-safe for the same situation (`data_unavailable`).

**Fix:** When a fetch fails and `payload === null`, switch each Loading card to a server-rendered "Data unavailable" or "Data late" variant. Embed the unavailable variant in the Loading page, for example in a `<template>`, so the script only swaps it in. Use the `never` banner copy ("No ratings have been received yet") instead of the `server` copy in that state.

## Info

### IN-01: Late detection is up to about 25 s optimistic at the 90-minute boundary

**File:** `frontend/dlrcore/static/dlrcore/live.js:15, 339, 423`
**Issue:** Two small effects both make a rating look fresher than the server rule says:

- A card turns late only on the next 15 s tick (`TICK_MS`), so it can stay current up to 15 s past `late_in_s`.
- `baseline` is reset when the response is received, not when the request started. `age_s` was computed at server build time, so up to the request latency (bounded by `ABORT_MS`, 10 s) is lost.

Both are small against 5400 s, and the contract defines the count as starting at receipt. They do work against the safe direction, though.

**Fix:** Capture `performance.now()` before the `fetch` call and use that as the new baseline. Also schedule one extra timeout for the earliest `late_in_s - elapsed` instead of relying only on the 15 s grid.

### IN-02: Supabase client hardening gaps (redirects, proxy and CA environment, URL shape)

**File:** `frontend/dlrcore/supabase.py:35-47`, `frontend/frontend/settings.py:29-30`
**Issue:**

- `session.get` follows redirects by default. `requests` strips `Authorization` on a cross-host redirect, but a custom `apikey` header is forwarded. A redirect to another host would carry the key. The risk is low because the key is publishable and read-only, but the module docstring claims it travels "nowhere else".
- `trust_env = False` also drops `HTTPS_PROXY` and `REQUESTS_CA_BUNDLE`. Behind a corporate proxy or TLS-inspecting proxy every read fails and the dashboard sits permanently in the Data unavailable state. The README does not mention this.
- `SUPABASE_URL` is not validated. A trailing slash produces `//rest/v1/...`, and an `http://` URL would send the key in clear text.

**Fix:**

- Pass `allow_redirects=False`.
- Normalise the URL with `SUPABASE_URL.rstrip("/")` and require the `https` scheme outside tests.
- Document the proxy and CA behaviour in the README, or set `trust_env` only for proxy and CA variables while still ignoring netrc.

### IN-03: `current_until_display` and `late_in_s` use different clocks

**File:** `frontend/dlrcore/states.py:222-224, 251-252`, `frontend/dlrcore/payload.py:73`
**Issue:** `late_in_s` counts from the database age (`age_minutes`) plus the time held. `current_until_display` is `valid_time + 90 min`. Nothing guarantees the two agree. The database age may be floored to minutes, or measured from something other than `valid_time`.

A consumer, such as the dashboard-detail workstream, that shows "current until 2:30 PM" next to a card that flips late at a different moment would show two inconsistent answers to the same question.

**Fix:** Derive `current_until` from the same effective age, for example `now + late_in_s`, or document explicitly that it is the `valid_time` rule. Add one test that compares both values for a fresh row.

### IN-04: A fallback row with no normal rating flips to "Data late", not the "Data unavailable" the contract describes

**File:** `frontend/dlrcore/states.py:109-117, 233-236, 269`, `.planning/workstreams/software-dashboard/docs/FOUNDATION-INTERFACE.md:152`
**Issue:** The contract says `late.state` is `data_unavailable` "when the normal rating is unknown". `_late_variant(row)` always returns `data_late`, even when `_normal_line` is `None`. For a fresh `normal_in_use` row with `static_rating_amps: null`, which `test_fallback_without_a_normal_rating_still_shows_normal_in_use` pins, the card flips to "Data late / Use normal rating" with no number. The document says "Data unavailable".

The behaviour is safe. The document and code disagree, and the late card tells the operator to use a normal rating that is not shown.

**Fix:** Either return `_unavailable_variant()` from `_late_variant` when `_normal_rating(row)` is `None`, or correct the document and its tests.

### IN-05: `TESTING = "test" in sys.argv` is a fragile guard for "tests never see a real key"

**File:** `frontend/frontend/settings.py:22, 32-35`
**Issue:** The fake key and the unroutable URL are installed only when the literal argument `test` appears in `sys.argv`. Any other runner, such as pytest or an IDE runner that does not pass `test`, would use the developer's real `.env` credentials. A command line with an unrelated argument that happens to be `test` would silently swap in the fake key.

The README's "no test can send a real key" guarantee relies on this guard.

**Fix:** Detect the runner explicitly, for example `os.getenv("DLR_TESTING") == "1"` set by a small wrapper. Alternatively add a startup assertion in test setup that `settings.SUPABASE_URL` ends with `.invalid`, and fail loudly if not.

---

_Reviewed: 2026-11-27_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
