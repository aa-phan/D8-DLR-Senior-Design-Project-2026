---
phase: 04-ui-polish
reviewed: 2026-11-30T00:00:00Z
depth: standard
files_reviewed: 5
files_reviewed_list:
  - frontend/homepage/static/css/style.css
  - frontend/homepage/test_polish.py
  - frontend/homepage/test_polish_browser.py
  - frontend/homepage/test_overview_browser.py
  - frontend/dlrcore/tests/test_contrast.py
findings:
  critical: 0
  warning: 4
  info: 3
  total: 7
status: issues_found
---

# Phase 4: Code Review Report

**Reviewed:** 2026-11-30
**Depth:** standard
**Files Reviewed:** 5
**Status:** issues_found

## Summary

Reviewed `git diff c51ac6c` for the five files against `04-UI-SPEC.md`. No structural findings block was supplied.

Executed, not just read: `homepage.test_polish`, `dlrcore.tests.test_contrast`, `homepage.tests` (129 tests, OK) and `homepage.test_polish_browser --tag browser` (25 tests, OK, Chromium present on this machine). I also ran throwaway Playwright probes from the scratchpad (nothing in the repo was modified).

Measured results that bear on the contract:
- Header is 57 px at 600 px and wider; the card bottoms at 1366x768 are 690 px (all states) and 714 px (worst case), under the 752 px budget. At 1600x900 and 1920x1080 the bottoms are 690 px, so the large-monitor tier fits.
- The contrast pairs added to `test_contrast.py` are additions only; no existing pair was removed or loosened.
- The one re-pin in `test_overview_browser.py` is clean: only the expected outline colour (`rgb(17, 24, 39)` to `rgb(0, 102, 204)`) and the docstring changed. Width, style and offset are still asserted exactly, and no other assertion in that file was touched. No other file pinned `rgb(17, 24, 39)`.
- Status colour roles, motion guard, spacing tokens and the grid rules are untouched by the CSS diff. No correctness or security defect was found in the stylesheet.

The findings are mostly about test strength and one fragile CSS choice.

## Warnings

### WR-01: Forecast table container clips instead of scrolling from 768 px up

**File:** `frontend/homepage/static/css/style.css:626-630` (and `frontend/homepage/test_polish_browser.py:470`)
**Issue:** From 768 px the table container is `overflow: hidden`. Before Phase 4 the table was never clipped at that width. If the table ever becomes wider than the container at 768 px or more, the overflowing columns are cut off with no scrollbar and no keyboard recourse, and the user cannot read the cell. I could not make this happen with the widest content the formatter can produce, even with WCAG 1.4.12 text spacing forced on at 768 and 800 px (scrollWidth equalled clientWidth, because header cells wrap). So the risk is latent, not reproduced. The mechanism is also unnecessary: a scroll container (`overflow-x: auto`) clips to the rounded padding box exactly as `hidden` does, so the corner rounding does not need `hidden`. `ForecastNoClipTests.test_nothing_is_clipped_from_768_to_1920` then asserts `overflow == "hidden"` at every width, which locks in the fragile choice and would fail if someone fixed it.
**Fix:**
```css
.table-wrap {
    overflow-x: auto;   /* all widths; remove the min-width: 768px block */
}
```
Then drop the `style["overflow"] == "hidden"` assertion (keep the `scrollWidth <= clientWidth` and `tableRight <= wrapRight` assertions, which are the real no-clip proof) and the `test_the_container_clips_from_768px...` static test.

### WR-02: Browser tests skip silently, and nothing in the repo runs them

**File:** `frontend/homepage/test_polish_browser.py` (whole module); `frontend/dlrcore/tests/browser.py` (`PlaywrightTestCase.setUpClass`)
**Issue:** Every behavioural check for this phase (57 px header, card bottoms at or under 752 px, title and card edge alignment, ring colour, button colours, axe scans) lives in tagged browser tests. `PlaywrightTestCase.setUpClass` turns a missing Playwright or Chromium into `unittest.SkipTest`, and the tag is not excluded from a plain `manage.py test`, so a machine without Chromium reports a green run with a skip count. The same applies to the re-pinned `test_tab_order_and_enter`. `.github/workflows/` has no workflow that runs `manage.py test` at all, so nothing forces the browser tests to execute before this ships. The static `test_polish.py` pins the CSS text but cannot catch a layout regression (for example a card bottom over budget).
**Fix:** Add an opt-in strict mode in `PlaywrightTestCase.setUpClass`, e.g. when `os.environ.get("DLR_REQUIRE_BROWSER")` is set, `raise` instead of `SkipTest`, and set it in whatever runs the suite. Record the browser run result (tests run, skipped = 0) in the phase verification.

### WR-03: The History panel band is claimed to follow live state changes, but no test changes state live

**File:** `frontend/homepage/test_polish.py:347-348` and `frontend/homepage/test_polish_browser.py:302-310`
**Issue:** The `PanelRuleTests` docstring says the band takes its colour from `data-role` "so it follows a live state change". `test_the_band_follows_the_role_of_the_state` only loads two different static pages (`ROW_LATE_91`, `ROW_FALLBACK_G4`) and reads the computed colour. A panel whose `data-role` is rewritten by `live.js` after a poll (UI-05, UI-13) is never exercised: `live.js:204` does call `setAttr(panel, 'data-role', ...)`, but a regression there, or a CSS rule that stopped matching the live attribute, would pass every new test.
**Fix:** In `HistoryShellTests`, load with `row()` (info), then `ttl_zero()`, set the stub to return `[ROW_LATE_91]`, `self.poll(page)`, and assert `band(page)[0] == CAUTION_EDGE` and `data-role == "caution"` without a reload.

### WR-04: The "no shadow, no sticky" guards are easy to bypass

**File:** `frontend/homepage/test_polish.py:141-151`
**Issue:** UI-SPEC row 7 explicitly rejects a `filter: drop-shadow` workaround "because it dodges the same test", but no test forbids `filter` or `drop-shadow`; the existing guard only forbids `box-shadow`. I grepped `homepage/tests.py`, `test_overview.py` and `test_polish.py`: nothing matches `drop-shadow` or `filter` except `backdrop-filter`. The sticky guard is the literal string `position: sticky`, so `position:sticky` (no space) passes. Substring checks on raw source are formatting-sensitive.
**Fix:**
```python
FORBIDDEN = (r"backdrop-filter", r"(?<![-\w])filter\s*:", r"drop-shadow",
             r"position\s*:\s*sticky", r"scroll-behavior", r"@font-face", r"@import", r"url\(")
for pattern in FORBIDDEN:
    with self.subTest(forbidden=pattern):
        self.assertIsNone(re.search(pattern, self.source), pattern)
```

## Info

### IN-01: No-op declaration left in the nav rule

**File:** `frontend/homepage/static/css/style.css:122`
**Issue:** `.site-nav { margin-top: 0; }` overrides a `margin-top` that no longer exists (the diff removed the old `margin-top: var(--space-sm)` from the same rule). It does nothing, and `test_the_nav_is_a_segmented_track` pins it, which keeps it alive.
**Fix:** Delete the declaration and the `"margin-top": "0"` entry in `ToolbarRuleTests.test_the_nav_is_a_segmented_track`.

### IN-02: Coverage gaps around widths the spec names

**File:** `frontend/homepage/test_polish_browser.py:44,71-87,147-160,165-197`
**Issue:** (a) The 57 px header is asserted only at 1366 and 1920, but the spec states it for "768 and wider"; I measured 57 px from 600 px up, 98.6 px from 360 to 480 px, so the nav drops under the title at about 590 px rather than the "about 480 px" the spec says (harmless, but unpinned). (b) `test_nav_wraps_under_the_title_at_320` only checks that each link lies inside the window. At 320 px the third link ("Forecast") wraps to a second row inside the track (track 76 px tall, header 134.6 px), which the test cannot see. (c) The 752 px budget is asserted at 1366x768 only; the new `min-width: 1600px and min-height: 900px` tier adds 16 px to every card and 8 px to the page and has no fit test (I measured 690 px, so it passes today).
**Fix:** Add 768 and 1024 to the header-height loop; at 320 assert `nav.height == 40` or document the two-row wrap as accepted; add a 1600x900 pass to `OverviewFitTests` with a bottom limit of 900 minus the 16 px floor.

### IN-03: Stale docstring and duplicated helpers

**File:** `frontend/homepage/test_polish.py:7`, `frontend/homepage/test_polish_browser.py:312-322,512-522`
**Issue:** The `test_polish.py` docstring still says "Plans 04-02 and 04-03 extend it" although they already have. The axe `scan` helper is copied verbatim into `HistoryShellTests` and `ShellControlTests`. `test_the_pinned_tokens_keep_their_values` re-asserts the 33 token values already pinned by `StylesheetTests` in `homepage/tests.py`.
**Fix:** Update the docstring, move `scan` into a shared mixin, and drop or reduce the duplicate token test.

---

_Reviewed: 2026-11-30_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
