---
phase: 01-foundation-and-fail-safe
reviewed: 2026-11-28T00:00:00Z
depth: standard
files_reviewed: 18
files_reviewed_list:
  - frontend/dlrcore/formatting.py
  - frontend/dlrcore/payload.py
  - frontend/dlrcore/states.py
  - frontend/dlrcore/static/dlrcore/live.js
  - frontend/dlrcore/supabase.py
  - frontend/dlrcore/templates/dlrcore/base.html
  - frontend/dlrcore/tests/slow_db.py
  - frontend/dlrcore/tests/test_docs.py
  - frontend/dlrcore/tests/test_extreme_values.py
  - frontend/dlrcore/tests/test_live_browser.py
  - frontend/dlrcore/tests/test_page_time_bound.py
  - frontend/dlrcore/tests/test_script_static.py
  - frontend/dlrcore/tests/test_supabase.py
  - frontend/dlrcore/tests/test_traceability.py
  - frontend/frontend/settings.py
  - frontend/homepage/tests.py
  - frontend/homepage/views.py
  - frontend/README.md
findings:
  critical: 0
  warning: 2
  info: 8
  total: 10
status: issues_found
---

# Phase 1: Code Review Report (re-review after gap closure 01-10, 01-11, 01-12)

**Reviewed:** 2026-11-28
**Depth:** standard
**Files Reviewed:** 18
**Status:** issues_found

## Summary

This is a re-review of the changes since `d8e3ec3` (plans 01-10 extreme-row containment, 01-11 total database deadline, 01-12 script fail-safe). I read every listed source file in full, read the diffs of the test files, ran the whole suite (`manage.py test`: 421 tests, OK, including the Chromium tests), and ran a probe against `decide_state`, `_entry` and the formatters with extreme numbers and timestamps.

**Status of the prior findings you asked about**

| Finding | Status | Evidence |
|---|---|---|
| WR-02 (ticker dies on one exception, payloads not validated) | RESOLVED | `scheduleTick` reschedules in `finally` (live.js 347-353), `tick` and `showAllLate` isolate each card, `validPayload` now also runs on the initial payload (616-619), requires a numeric `late_in_s`, a `late.state`, and an entry for every `[data-city]` card on the page (444-449), so `cities: []` is rejected. A residual of the same class remains in `applyPayload` and `fetchOnce`; see WR-05. |
| WR-03 ("never raises" is false) | RESOLVED | `MAGNITUDE_LIMIT` (10**9) is applied in `_usable`, `_to_decimal`, `states._number` and `_outlook_rows`. `central_*_display` return None on `OverflowError`, `_current_until` guards the 90-minute addition, `whole_percent` catches `ArithmeticError`, `payload._city_entry` contains one city's failure. My probe (1e29, 1e300, 1e308, 10**400, `9999-12-31T23:59:59Z`, `0001-01-01T00:00:00+14:00`, `9999-12-31T23:59:59-14:00`, `1e-300`, `5e-324`, odd `fallback_gates`) raised nothing and every result was a safe state. The one remaining raise I found needs a non-finite `elapsed_s`, which comes from the server's monotonic clock and is not a row input. |
| WR-04 (Loading card stays Loading when the first fetch fails) | RESOLVED | `showUnavailable()` (live.js 455-476) swaps in the server's own `data_unavailable` entries and the `never` banner when `payload === null` (546-549). Covered by `LoadingFailureTests` and `UI18RefreshTimeTests`. |
| IN-04 (document says `data_unavailable`, code says `data_late`) | RESOLVED | `FOUNDATION-INTERFACE.md` line 152 now states the rule the code follows. |

Still open from the previous review: WR-01, IN-01, IN-02, IN-03, IN-05 (each carried forward below, unchanged in the code). New in this pass: WR-05 and IN-06 to IN-08.

No security defect was found. The key still travels only in the `apikey` header, `json_script` encodes both embedded payloads, and the script writes `textContent` and attributes only.

## Warnings

### WR-01: A failed refresh after sleep is only treated as late when `visibilitychange` or `pageshow` fires (CARRIED FORWARD, still open, owner decision pending)

**File:** `frontend/dlrcore/static/dlrcore/live.js:588-612`
**Issue:** Unchanged since the last review. `lateOnFail` is set only inside `resume()`. A computer that suspends with the tab still visible fires no `visibilitychange`. The monotonic timer does not count the sleep, so a card can keep showing "Updated 5 min ago" and "Weather-based rating" for hours, and a failed refresh right after the wake shows only the server banner. `01-12-SUMMARY.md` records that this is deliberately left for the owner (01-VERIFICATION.md Human Verification item 4). The README's "Waking from sleep" limitation still describes only the hidden-then-visible case.
**Fix:** One of: set `lateOnFail` for every failed refresh (`showAllLate()` in the catch branch); treat a 15 s tick that arrives much later than 15 s as a wake signal; or at minimum add the visible-tab case to the README's Known limitations and the owner decision record.

### WR-05: One exception inside `applyPayload` or `showUnavailable` leaves a mixed screen, and an exception in the `.catch` handler of `fetchOnce` ends refreshing for good

**File:** `frontend/dlrcore/static/dlrcore/live.js:455-512, 540-562`
**Issue:** WR-02 was closed for `tick`, `showAllLate` and the ticker, but the same fail-safe principle was not applied to the other DOM-writing paths. Two linked problems:

1. `applyPayload` assigns `baseline = performance.now()` and `payload = p` (484-485) before it updates any card, and has no per-card containment. If `showVariant`, `showLate` or `writeAge` throws on city N, the cities after N keep their old text, but the baseline is already reset and `payload` already holds the new entries. From then on `tick` writes the new, young `age_s + elapsed` into those untouched cards, so an old rating's card reads "Updated 2 min ago" while still showing the old number. That is a late rating looking current, which is the first safety rule. `showUnavailable` has the same shape (no try/catch around its loop).
2. In `fetchOnce` the cleanup (`clearTimeout(abortTimer); inFlight = null; lateOnFail = false`) is the last `.then` after the `.catch`. If the `.catch` callback itself throws (`showUnavailable`, `showBanner` or `showAllLate` raising), the cleanup is skipped. `inFlight` then stays as a rejected promise, every later `fetchOnce()` returns it, `fetchOnce().then(schedule)` never schedules again, and the page stops refreshing permanently while the ticker keeps running. The abort timer is also never cleared.

I did not reproduce a throw with the current server's output, so this is a robustness gap, not a live defect. The two reachable triggers are a future schema addition that omits a field the writers dereference, and a browser extension or DOM change.

**Fix:**
```js
// applyPayload: set payload/baseline only after the cards are written, and isolate each card
for (i = 0; i < p.cities.length; i += 1) {
  try { /* existing per-card body */ } catch (error) { showLateSafe(p.cities[i]); }
}
baseline = performance.now(); payload = p;   // after the loop, so a throw cannot pair new ages with old cards

// fetchOnce: make cleanup unconditional
inFlight = fetch(...).then(...).catch(...).finally(function () {
  clearTimeout(abortTimer);
  inFlight = null;
  lateOnFail = false;
}).then(function () { return ok; });   // or keep ok in a closure variable
```
Also wrap the body of `showUnavailable`'s loop in the same per-card try/catch used in `tick`.

## Info

### IN-01: Late detection is up to about 25 s optimistic at the 90-minute boundary (CARRIED FORWARD, still open)

**File:** `frontend/dlrcore/static/dlrcore/live.js:15, 484`
**Issue:** Unchanged. A card flips only on the next 15 s tick, and `baseline` is reset when the response arrives rather than when the request started (up to the 10 s abort time lost).
**Fix:** Take `performance.now()` before calling `fetch` and use it as the new baseline; optionally schedule one timeout for the earliest `late_in_s`.

### IN-02: Supabase client hardening gaps (CARRIED FORWARD, still open)

**File:** `frontend/dlrcore/supabase.py:45-57`, `frontend/frontend/settings.py:30-31`
**Issue:** Unchanged by plan 01-11. `session.get` still follows redirects (the `apikey` header is forwarded cross-host). `trust_env = False` still drops proxy and CA-bundle variables with no README note. `SUPABASE_URL` is still not normalised (trailing slash gives `//rest/v1/...`) and an `http://` URL is accepted.
**Fix:** `allow_redirects=False`; `SUPABASE_URL.rstrip("/")` and require `https` outside tests; document the proxy and CA behaviour.

### IN-03: `current_until_display` and `late_in_s` use different clocks (CARRIED FORWARD, still open)

**File:** `frontend/dlrcore/states.py:182-194, 270`, `frontend/dlrcore/payload.py:96`
**Issue:** Unchanged. `current_until_display` is `valid_time + 90 min`; `late_in_s` counts from `age_minutes` plus held time. The two can disagree and a detail view would then show two answers to one question.
**Fix:** Derive both from one effective age, or document the `valid_time` rule and add a test that compares them for a fresh row.

### IN-05: `TESTING = "test" in sys.argv` is a fragile guard (CARRIED FORWARD, still open)

**File:** `frontend/frontend/settings.py:22, 32-35`
**Issue:** Unchanged. Any runner that does not put the literal `test` in `sys.argv` (pytest, an IDE runner) uses the developer's real `.env` key and URL. The new `slow_db`/`test_page_time_bound` tests make this slightly worse: they override only `SUPABASE_URL` to a local server and so rely on the guard for the key as well.
**Fix:** Select the runner explicitly (an environment variable) or assert at test start that `settings.SUPABASE_URL` ends in `.invalid` or is the local test server.

### IN-06: README says an abandoned database worker "ends ... when its own wait runs out"; a trickling server never makes that true

**File:** `frontend/dlrcore/supabase.py:79-104`, `frontend/README.md:140`
**Issue:** The deadline fixes the page's wait, not the worker's. `fetch` abandons the daemon thread at 3.5 s, but the thread keeps going while bytes keep arriving, because `requests` applies its read timeout per receive. The test helper's own `trickle_body` mode is exactly that case, so a slow-but-alive database leaves one such thread and socket per endpoint per 60 s back-off with no upper bound until the server closes. The README states the opposite, and also says the back-off keeps this at "one per minute", which bounds the rate but not the total.
**Fix:** Either state the real behaviour in the README, or bound the worker: `stream=True`, read with `iter_content` and stop when a shared `threading.Event` (set by `fetch` at the deadline) is set, then close the response.

### IN-07: A rating at or below zero, or one that rounds to 0 A, is shown as a normal weather-based number

**File:** `frontend/dlrcore/states.py:249-258`, `frontend/dlrcore/formatting.py:58-63`
**Issue:** I probed `rating_amps: -5` with a normal of 1800: the result is `below_normal`, headline "100% below normal", amps line "-5 A per wire". `rating_amps: 1e-300` and `static_rating_amps: 1e-300` give "0 A per wire" (plan 01-10's summary records the second case as known). `_normal_rating` already requires a positive normal, but the rating itself is not checked. The magnitude bound removed the crashes but these values still reach the screen as a current rating. They are unlikely given the upstream G4 range check.
**Fix:** Treat `rating <= 0` like an unplaceable rating (return `_late_state`), and in `amps_display` return None when the rounded value is 0 (or add a minimum believable magnitude) so a "0 A" line is never drawn.

### IN-08: `validPayload` checks structure but not the fields that carry the wording

**File:** `frontend/dlrcore/static/dlrcore/live.js:425-451`
**Issue:** The check requires `key`, `state`, `label`, `late_in_s` and `late.state`, but not `headline`, `role`, `announce`, `late.label`, `late.headline` or `late.announce`. An answer missing `late.label` passes, and `showLate` then writes `undefined` into the label (an empty label under `data-state="data_late"`) and builds the announcement as `"undefined, ..."`. The server always sends them, so this only matters for a future schema change or a proxy that rewrites the body.
**Fix:** Require `typeof === 'string'` for `label`, `headline`, `announce` and for `late.label`, `late.headline`, `late.announce` in `validPayload`, so a bad answer is a failed refresh.

---

_Reviewed: 2026-11-28_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
