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
  warning: 0
  info: 8
  total: 8
status: issues_found
---

# Phase 1: Code Review Report (incremental re-review of the WR-05 fix, f6ea8ce..HEAD)

**Reviewed:** 2026-11-28
**Depth:** standard
**Files Reviewed:** 18
**Status:** issues_found

## Summary

This file holds two passes. The first was a re-review of the changes since `d8e3ec3` (plans 01-10 extreme-row containment, 01-11 total database deadline, 01-12 script fail-safe): I read every listed source file in full, ran the whole suite (`manage.py test`: 421 tests, OK, including the Chromium tests), and ran a probe against `decide_state`, `_entry` and the formatters with extreme numbers and timestamps. The second pass (this update) is incremental: `git diff f6ea8ce..HEAD` of `live.js`, `test_live_browser.py` and `README.md`, read in the context of the whole script. I ran `ApplyRobustnessTests`, `LayoutBackstopTests` and `TickerRobustnessTests` (6 tests, OK).

The totals in the frontmatter count open findings only. WR-01 (accepted by the owner) and WR-05 (resolved) are kept in the body for the record and are not counted.

**Status of the findings you asked about**

| Finding | Status | Evidence |
|---|---|---|
| WR-05 | RESOLVED | Both halves are closed. `applyPayload` (live.js 503-534) isolates each card, falls back to the card's late variant, and sets `baseline` and `payload` only after the loop, so a throw can no longer pair new ages with untouched old cards. `showUnavailable` (455-480) has the same per-card containment. The `.catch` of `fetchOnce` (567-583) wraps its body in try/catch and always returns `false`; the cleanup `.then` (584-589) has nothing that can throw, so `inFlight` and the abort timer are always released and `fetchOnce().then(schedule)` always reschedules. `test_a_failure_handler_that_throws_does_not_end_refreshing` exercises that path. Two narrower residuals of the same class are WR-06 and IN-09. |
| WR-01 | ACCEPTED BY OWNER 2026-11-28 | The README's Known limitations now states the visible-tab sleep case and its bound (the next refresh, at most `DLR_REFRESH_S` = 120 s after waking). I checked the sentence against the code: `lateOnFail` is still set only in `resume()`, and the 2-minute bound matches `settings.DLR_REFRESH_S`. No code change. |
| WR-02 | RESOLVED (earlier pass) | `scheduleTick` reschedules in `finally`, `tick` and `showAllLate` isolate each card, and `validPayload` runs on the initial payload and every answer. |
| WR-03 | RESOLVED (earlier pass) | `MAGNITUDE_LIMIT` is applied in `_usable`, `_to_decimal`, `states._number` and `_outlook_rows`; the extreme-value probe raised nothing. |
| WR-04 | RESOLVED (earlier pass) | `showUnavailable()` swaps in the server's own `data_unavailable` entries when `payload === null`. |
| IN-04 | RESOLVED (earlier pass) | `FOUNDATION-INTERFACE.md` states the rule the code follows. |

**Does `p.cities = applied` break a later reader?** I traced every reader of `payload.cities`. `tick` (line 296) and `showAllLate` (line 327) iterate it and now see only the cards that applied, which is the intent. `validPayload` and `hasCity` run on the incoming answer before `applyPayload` mutates it, never on the stored `payload`. The next `applyPayload` receives a fresh, full answer, so a card dropped once is retried on every refresh. `refresh_after_s` is read from the same object and is untouched, and nothing else in the file reads `payload.cities`. The mutation is safe, with one exception: the exclusion effect described in WR-06.

Still open from earlier reviews: IN-01, IN-02, IN-03, IN-05, IN-06, IN-07, IN-08 (each unchanged in the code). New in this pass: WR-06, IN-09, IN-10.

The new layout tests (E1, E6, E7) pass and measure what they claim. `os.environ["DLR_SCREENSHOT_DIR"]` is read only inside the test helper and is not an input to the product. No security defect was found. The key still travels only in the `apikey` header, `json_script` encodes both embedded payloads, and the script writes `textContent` and attributes only.

## Warnings

### WR-01: A failed refresh after sleep is only treated as late when `visibilitychange` or `pageshow` fires (ACCEPTED BY OWNER 2026-11-28)

**File:** `frontend/dlrcore/static/dlrcore/live.js:615-639`
**Status:** Accepted by the owner on 2026-11-28 and recorded in `frontend/README.md` (Known limitations, "Waking from sleep") and `ISO-9241-TRACEABILITY.md` Residual risks. The code is unchanged. Kept here for the record; not counted in the totals.
**Issue:** `lateOnFail` is set only inside `resume()`. A computer that suspends with the tab still visible fires no `visibilitychange`. The monotonic timer does not count the sleep, so a card can keep showing "Updated 5 min ago" and "Weather-based rating" until the next successful refresh, and a failed refresh right after the wake shows only the server banner.
**Fix:** None required (owner decision). If it is ever reopened: set `lateOnFail` for every failed refresh, or treat a 15 s tick that arrives much later than 15 s as a wake signal.

### WR-05: One exception inside `applyPayload` or `showUnavailable` leaves a mixed screen, and an exception in the `.catch` handler of `fetchOnce` ends refreshing for good (RESOLVED)

**File:** `frontend/dlrcore/static/dlrcore/live.js:455-591`
**Status:** RESOLVED by 1488481 and 8c4cbcb (failing tests first in 2f1d77e). Verified in this pass; see the status table above. The original finding follows for the record; not counted in the totals.
**Issue:** WR-02 was closed for `tick`, `showAllLate` and the ticker, but the same fail-safe principle was not applied to the other DOM-writing paths. Two linked problems:

1. `applyPayload` assigned `baseline = performance.now()` and `payload = p` before it updated any card, and had no per-card containment. If `showVariant`, `showLate` or `writeAge` threw on city N, the cities after N kept their old text while `tick` wrote the new, young `age_s + elapsed` into them, so an old rating's card read "Updated 2 min ago" while still showing the old number. `showUnavailable` had the same shape.
2. In `fetchOnce` the cleanup (`clearTimeout(abortTimer); inFlight = null; lateOnFail = false`) was the last `.then` after the `.catch`. If the `.catch` callback itself threw, the cleanup was skipped, `inFlight` stayed a rejected promise, and the page stopped refreshing permanently.

**Fix:** Applied as suggested: per-card try/catch with a late fallback in both loops, `payload`/`baseline` set after the loop, and a `.catch` body that cannot throw.

### WR-06: A card that fails both the normal write and the late fallback is dropped from `payload.cities`, so it is never aged and never turned late (RESOLVED in 2135e21; ApplyRobustnessTests.test_a_card_that_fails_twice_while_applying_still_turns_late)

**File:** `frontend/dlrcore/static/dlrcore/live.js:517-526, 296-312, 327-338`
**Issue:** New in the WR-05 fix. When `applyEntry` and then the `showLate`/`writeAge` fallback both throw for a card, `applyPayload` does `continue` without pushing the entry, and `p.cities = applied` removes it. `tick` and `showAllLate` walk only `payload.cities`, so that card is skipped by every later pass: its age line is frozen at whatever it showed before, and it never flips to "Data late" when its `late_in_s` passes or when `showAllLate` runs after a failed resume. The code comment says "no old text gets a fresh age", which is true, but old text also gets no late flip, so a rating can keep looking current for as long as the card keeps failing. Only the next successful `applyPayload` retries it (a new answer carries the card again), so the exposure is one refresh interval per failure, and unbounded if the failure is persistent.

A second effect: if every card fails, `payload` becomes an answer with `cities: []` and is non-null. The `payload === null` branch of `fetchOnce` is then bypassed for good, so first-load cards stay Loading, `bannerForPayload` clears the banner, and a later failed refresh shows the "server" banner claiming an update at `lastGenerated` over Loading cards (the WR-04 shape).

Reaching this needs two throws in a row on one card (a broken DOM or a hostile browser extension), the same trigger class WR-05 covered. The new test covers only the single-throw case, which succeeds through the fallback.
**Fix:** Keep the entry but mark it unapplied, and let the passes write only the safe thing for it:
```js
} catch (again) {
  entry.unapplied = true;   // stays in the list; later passes only try to show it late
  applied.push(entry);
}
// tick(): for an unapplied entry, try showLate(panel, entry, elapsed) and skip writeAge.
// showAllLate(): the same (it already tries showLate first).
// The flag needs no clearing: the next applyPayload replaces the whole answer object.
```
Add a test where both the label lookup and the `data-state` write throw for one card, and assert that the card never shows a fresh age.

## Info

### IN-01: Late detection is up to about 25 s optimistic at the 90-minute boundary (CARRIED FORWARD, still open)

**File:** `frontend/dlrcore/static/dlrcore/live.js:15, 528`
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
**Issue:** Unchanged. Any runner that does not put the literal `test` in `sys.argv` (pytest, an IDE runner) uses the developer's real `.env` key and URL. The `slow_db`/`test_page_time_bound` tests make this slightly worse: they override only `SUPABASE_URL` to a local server and so rely on the guard for the key as well.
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

### IN-09: `panel` is function-scoped in `applyPayload`, so the fallback can write one card's late text into the previous card's panel (RESOLVED in 2135e21: panel reset per iteration)

**File:** `frontend/dlrcore/static/dlrcore/live.js:503-526`
**Issue:** New in the WR-05 fix. `var panel` is declared once for the whole loop and assigned inside the `try`. If `panelFor(entry.key)` itself throws for entry N, the `catch` runs `showLate(panel, entry, 0)` with `panel` still holding card N-1's element, so card N-1 is overwritten with card N's late label and announcement. `panelFor` is a plain `querySelectorAll` loop, so this needs a patched DOM API and I could not trigger it without one. On iteration 0 `panel` is `undefined`, the fallback throws, and the card is skipped, which is harmless. `tick` and `showAllLate` share the unreset variable but have no fallback write, so they are not affected.
**Fix:** Reset it at the top of each iteration (`panel = null;` before the `try`) and guard the fallback with `if (panel) { ... }`.

### IN-10: `bannerForPayload` and the `lastGenerated` update run outside the per-card containment, so a banner failure reports a successful apply as a failed refresh

**File:** `frontend/dlrcore/static/dlrcore/live.js:527-533, 567-583`
**Issue:** New in the WR-05 fix. After the cards are applied and `payload`/`baseline` are set, `bannerForPayload(p)` can still throw (`showBanner` clones a template and touches the DOM). The exception leaves `applyPayload`, `fetchOnce` treats the answer as failed, shows the server banner and, when the fetch came from `resume()`, runs `showAllLate()`, which flips every just-refreshed card to "Data late" although fresh values were applied. `lastGenerated` is not updated either, so the banner time is stale. This fails in the safe direction and clears at the next good answer, so it is robustness only. The new failure-handler test throws in the failure path, not in this success path.
**Fix:** Wrap the banner call and the `lastGenerated` assignment in their own `try/catch` inside `applyPayload` so the apply is reported as a success, or assign `lastGenerated` before calling `bannerForPayload`.

---

_Reviewed: 2026-11-28_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
