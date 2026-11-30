---
phase: 02-overview-page
reviewed: 2026-11-29T00:00:00Z
depth: standard
files_reviewed: 29
files_reviewed_list:
  - frontend/dlrcore/formatting.py
  - frontend/dlrcore/payload.py
  - frontend/dlrcore/states.py
  - frontend/dlrcore/static/dlrcore/live.js
  - frontend/dlrcore/templates/dlrcore/_city_panel.html
  - frontend/dlrcore/templates/dlrcore/_state_badge.html
  - frontend/dlrcore/templates/dlrcore/base.html
  - frontend/frontend/urls.py
  - frontend/homepage/views.py
  - frontend/homepage/templates/overview.html
  - frontend/homepage/static/css/style.css
  - frontend/dlrcore/tests/axe.py
  - frontend/dlrcore/tests/browser.py
  - frontend/dlrcore/tests/fixtures.py
  - frontend/dlrcore/tests/summary_vectors.json
  - frontend/dlrcore/tests/test_api.py
  - frontend/dlrcore/tests/test_axe_vendor.py
  - frontend/dlrcore/tests/test_contrast.py
  - frontend/dlrcore/tests/test_extreme_values.py
  - frontend/dlrcore/tests/test_interface_doc.py
  - frontend/dlrcore/tests/test_live_browser.py
  - frontend/dlrcore/tests/test_no_secret_in_output.py
  - frontend/dlrcore/tests/test_page_time_bound.py
  - frontend/dlrcore/tests/test_script_static.py
  - frontend/dlrcore/tests/test_summary.py
  - frontend/dlrcore/tests/test_wording.py
  - frontend/homepage/test_overview.py
  - frontend/homepage/test_overview_browser.py
  - frontend/homepage/tests.py
findings:
  critical: 0
  warning: 4
  info: 7
  total: 11
status: issues_found
---

# Phase 2: Code Review Report

**Reviewed:** 2026-11-29
**Depth:** standard
**Files Reviewed:** 29
**Status:** issues_found

## Summary

The phase diff was read in full, the 559-test suite was run (all pass), and the browser behaviour was probed with Playwright at several viewport widths. I also mutation-tested the safety path: twelve deliberate breaks of the shipped code were applied to a throw-away copy (nothing in the worktree was edited) and the relevant test modules were re-run. Ten were caught. The two that survived are WR-04 and IN-02 below.

No defect was found that leaves a stale card, a stale "Current until" or a wrong summary line on screen. Specifically verified:

- The late flip hides "Current until", keeps the late variant's words, and recounts the summary in the same tick (mutants that removed the recount from `tick` and from `showAllLate`, that left the until text in place, and that delayed the flip by 60 s were all caught).
- The summary is counted from each card's `data-state`, so an offline flip cannot leave "weather-based" for a card that shows Data late.
- Every route in this phase is `never_cache`, redirect targets come from the slug map and never from request text, and `json_script` is used for both payloads.
- Decisions D-01 to D-19 are implemented as written. D-19's source differs from its wording, and that is recorded as IN-07.

The findings are one layout defect that the tests cannot see (WR-01 and WR-02), one summary gap (WR-03), one untested fail-safe (WR-04), and smaller items.

## Warnings

### WR-01: Card height reservations fail at four-column widths below about 1300 px, so a state change resizes the cards (UI-04)

**File:** `frontend/homepage/static/css/style.css:491` (headline reserve), `:312-316` (amps and age rows), `:387` (four columns down to 1100 px)
**Issue:** The headline reserves two lines and the amps row one line, which holds only when the card is wide enough. The grid stays four columns from 1100 px, where a card is about 190 px of content. Measured in Chromium with real fixtures:

- At 1100 px the word-only headline "Use normal rating" (44 px) wraps to three lines. The headline box is 158 px against the 106 px reserved. When one city flips from weather-based to Data late, every card grows from 489 px to 517 px.
- At 1280 px the weather-based amps line "2,150 A per wire · normal 1,825 A" wraps to two lines against a 24 px reserve. A card row of weather-based cards is 489 px; the same row with every city late is 441 px.
- At 1366 px and above nothing moves (checked 1366 and 1920), which is why the 1366 by 768 tests pass.

UI-04 says a poll that changes states must not shift the layout, and the 44 px "Use normal rating" headline is exactly the late state the operator most needs to see steady.
**Fix:** Either keep four columns only where the content provably fits, or reserve for the worst case:

```css
/* four columns only from 1300 px; two columns below, as the 768 to 1099 range already does */
@media (max-width: 1299px) {
    .city-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
```

or raise the reserves (`.city-link .headline` to three lines, `.amps-line` to two lines) and re-check the 1366 by 768 height budget. Then add the tests in WR-02.

### WR-02: The stability and overflow tests cannot see WR-01

**File:** `frontend/homepage/test_overview_browser.py:418-431` (`test_a_poll_that_changes_every_state_moves_no_card`), `:586-596` (`test_no_horizontal_overflow_from_320_to_1920`)
**Issue:** Two gaps, both confirmed by the measurements in WR-01.

1. The "changes every state" test swaps `rows_all_states()` for `changed_rows()`. Both contain the same four states in a different order, and the grid stretches every card to the tallest one, so the card boxes are equal by construction. It cannot detect a per-state size difference. It also runs at 1366 only.
2. The overflow test samples 320, 768, 1024, 1280, 1366 and 1920. The 1100 to 1279 band that is still four-column is never exercised, and the test checks horizontal overflow only, not height or headline line count.

**Fix:** Add a test that opens all-fresh rows, flips one city to Data late, and compares the four card boxes and `.headline-row` heights before and after, at 1100, 1200 and 1280 px (and 320 px for the one-column case). For example:

```python
for width in (1100, 1200, 1280, 1366):
    page = self.open(weather_based_rows(), width=width, height=768)
    before = self.boxes(page)
    self.ttl_zero()
    self.fetch.return_value = [row("AUSTIN", age_minutes=91, is_stale=True)] + weather_based_rows()[1:]
    self.poll(page)
    self.assertEqual(self.boxes(page), before, width)
```

### WR-03: A single "Data unavailable" city is counted but never named in the summary

**File:** `frontend/dlrcore/payload.py:34-37` (`SUMMARY["named"]`)
**Issue:** `named` lists only `data_late` and `below_normal`. A city reaches `data_unavailable` one at a time, not only when the whole database is down: `decide_state` returns it for any row whose normal rating is missing (`status "ok"` with `static_rating_amps` null, fixture `ROW_OK_NO_STATIC`). The summary then reads "3 weather-based · 1 data unavailable" with an empty second line, and the operator is not told which city to look at. For a late city the line does name it. This is a caution-role state that shows "Use normal rating", the same advice as Data late, so leaving it unnamed works against OVR-02's five-second scan. No test covers the mixed case (the vectors only have all four unavailable).
**Fix:** Add the group to the data block (D-17 holds the order as data, so this is the one-line edit it describes) after the owner confirms, and add a vector:

```python
"named": (
    ("data_late", "Data late"),
    ("data_unavailable", "Data unavailable"),
    ("below_normal", "Below normal"),
),
```

If the owner prefers to keep it unnamed, record that in D-17 and add a vector that pins the current behaviour.

### WR-04: The "no time left means late" guard in `applyEntry` is untested

**File:** `frontend/dlrcore/static/dlrcore/live.js:649-655`
**Issue:** This is the script's backstop for the project's first safety rule: an answer that names a current state but carries `late_in_s` of 0 or less must be shown late, never current. Replacing the condition with `if (false)` leaves all 559 tests green (mutant D survived). The server never produces such an entry today, so only a crafted or future payload reaches it, which is exactly when the guard matters. The code predates this phase, but the overview's new `summary` recount runs straight after it, so a regression here would also give a wrong summary line.
**Fix:** Add a browser test that fulfils `/api/ratings/` with a copy of the payload in which one entry keeps `state: "weather_based"` but has `late_in_s: 0`, then asserts that card shows "Data late", has no "Current until", and is counted late in the summary.

## Info

### IN-01: `summary_lines` can raise or print "None", unlike the script and its documented contract

**File:** `frontend/dlrcore/payload.py:183-216`
**Issue:** The docstring and `FOUNDATION-INTERFACE.md` say a malformed summary gives two empty lines and the function never raises. `_labelled_states` checks only that each item is a dict. A non-string `label` is formatted straight into the line (`"1 None"` for an item with no `label`), and an unhashable `state` makes `counts.get(state, 0)` raise `TypeError`. The script's `summaryItems` returns blank lines for both. The shared vectors and the Python malformed test (`test_summary.py:48-55`) contain no item-level malformation, so the two halves are not held together there. The input is server-built today, so this is a contract slip, not a live failure. Found by reading; not executed.
**Fix:** Make `_labelled_states` return None unless `state` and `label` are both `str`, and add `{"count": [{"state": "weather_based"}], "named": []}` and `{"count": [{"state": [], "label": "x"}], "named": []}` to both malformed tests.

### IN-02: The Loading guard in `renderSummary` is untested

**File:** `frontend/dlrcore/static/dlrcore/live.js:379-384`
**Issue:** Removing the "any card still Loading leaves the server text" check survives the whole suite (mutant E). The guard only matters when an answer is applied but one card stays Loading (a card whose update and fallback both throw), and no test reaches that case.
**Fix:** Either add a test that forces one card to stay `loading` after an answer and asserts the summary text is unchanged, or drop the guard and its documentation if the case cannot occur.

### IN-03: `/city/` without a slug is a 404

**File:** `frontend/frontend/urls.py:23`
**Issue:** D-01 says an unknown slug is no city and never an error page. `path("city/<str:slug>/")` handles any single segment, but `/city/` and `/city/a/b/` fall through to Django's 404. A hand-typed or truncated link ends on an error page.
**Fix:** Add `path("city/", views.city_redirect_home)` returning `redirect("home")` (or reuse `city_redirect` with a default slug), and extend `test_an_unknown_slug_redirects_to_the_overview` with `/city/`.

### IN-04: The contrast test checks hand-listed token pairs, not the pairs the stylesheet uses

**File:** `frontend/dlrcore/tests/test_contrast.py:26-60`
**Issue:** `TEXT_PAIRS` and `NON_TEXT_PAIRS` are written by hand. A later rule such as `.estimate-label { color: var(--color-border); }` would pass because the pair list is unchanged. The colour tokens are fine today (every listed pair meets its threshold); the weakness is that the test does not follow the CSS.
**Fix:** Parse `color`, `background`, `border-color` and `outline-color` declarations of the overview selectors and assert the ratio for each, or at least add a test that fails when a new `var(--color-*)` or `var(--*-edge)` use appears in a rule that is not in the pair list.

### IN-05: `test_incomplete_rules_are_reported` reports nothing and duplicates six scans

**File:** `frontend/homepage/test_overview_browser.py:1070-1077`
**Issue:** The test exists to surface axe's "incomplete" rule ids, but writes them with `LOG.info`, which the Django test runner does not show by default, so no one will see them. Its only assertion is that axe ran, which the six `test_axe_*` tests already prove. It costs six extra page loads.
**Fix:** Assert something (for example that `incomplete` contains no `color-contrast` for the card text) or delete it and record the incomplete ids in the plan summary once.

### IN-06: `page_title` is passed to templates that never read it

**File:** `frontend/homepage/views.py:43` and `:98`
**Issue:** No template references `page_title`. The overview title is the fixed string in `overview.html`, and `history.html` sets its own title block. The key is dead in both views.
**Fix:** Remove it from `overview()`, and from `_city_page` with its `page_title` parameter, or use it in the templates.

### IN-07: The vendored axe-core came from the npm registry, not the GitHub release D-19 names

**File:** `frontend/dlrcore/tests/vendor/SOURCE.md`
**Issue:** D-19 says to download axe-core from the official dequelabs GitHub release and check the release hash. `SOURCE.md` records that the GitHub release has no file asset, that the file came from the registry tarball, that its SHA-256 was checked against `sri-history.json` at the v4.14.1 tag and its tarball hash against the registry's `dist.integrity`, and that the owner approved the source change. The checks described are the right ones and `test_axe_vendor.py` pins the hash. This is reported only because it departs from the wording of a locked decision. Please confirm the recorded approval is the owner's own.
**Fix:** If the approval stands, amend D-19 in `02-CONTEXT.md` to name the registry tarball so the record and the code agree.

---

_Reviewed: 2026-11-29_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
