---
phase: 04-ui-polish
plan: 05
gap_closure: true
subsystem: ui
tags: [css, macos-hig, contrast, playwright, screenshots, owner-approved]

requires:
  - phase: 04-ui-polish
    provides: "plans 04-01 to 04-04: polished shell, cards, History and Forecast, the 04-screenshots evidence set"
provides:
  - "The owner-approved macOS look (prototype b7d793c) plus the three owner decisions of 2026-12-01, on feature/dashboard"
  - "04-UI-SPEC.md revised: visual direction, token table, Supersedes table, owner-approval note"
  - "Every design-pin test re-pinned to the revised contract at exact values; new guards for tokens, blur, url(), shadows and the type floor"
  - "Regenerated 04-screenshots set (40 captures plus nav-current-1366x768.png)"
affects: [phase-4-verification]

plan_head_before: 3a4010638af1097c7a83bfed40186aea94118459
plan_head_after: 9c4b20804d213a4791da364b4444c7612a590e46

key-files:
  modified:
    - frontend/homepage/static/css/style.css
    - frontend/dlrcore/tests/test_contrast.py
    - frontend/homepage/tests.py
    - frontend/homepage/test_polish.py
    - frontend/homepage/test_overview.py
    - frontend/homepage/test_overview_browser.py
    - frontend/homepage/test_polish_browser.py
    - frontend/homepage/test_fault_injection_browser.py
    - .planning/workstreams/software-dashboard/phases/04-ui-polish/04-UI-SPEC.md
    - .planning/workstreams/software-dashboard/phases/04-ui-polish/04-screenshots/
  created:
    - .planning/workstreams/software-dashboard/phases/04-ui-polish/04-screenshots/nav-current-1366x768.png

key-decisions:
  - "Card and control edge #86868B: the lightest neutral grey tried that is 3:1 on the #F2F2F5 page (3.24); Apple's systemGray #8E8E93 is 2.92 and fails"
  - "Primary text read strictly: the summary named line, the notes, the Provisional capsule and the nav labels are 16px, although the prototype had them at 13 to 15px"
  - "Every Phase 1 token name kept (values revised), so no contrast pair had to be retired and dashboard-detail keeps resolving them"
  - "The translucent toolbar is measured by compositing its rgba over the page, the only thing ever behind a static bar"
  - "The popup chevron well uses #0066CC (the prototype used #0A62CC), so blue means one colour; a test pins the data-URI fill to the token"
---

# Plan 04-05 summary: macOS revision (gap closure)

The owner approved the macOS look from prototype `b7d793c` with three binding decisions. This plan landed it on `feature/dashboard`, revised the contract, re-pinned the tests that held the old design, and regenerated the screenshot set. The change is CSS only: no template, `data-*` hook, `id`, ARIA attribute, element order, copy or `live.js` changed (`git diff 3a40106 -- frontend/homepage/templates frontend/dlrcore/templates frontend/dlrcore/static` is empty).

## What landed

- **Stylesheet** (`style.css`): grouped grey page, white cards with 14px corners, soft layered shadow tokens and a 1px `#86868B` edge (decision 2); a translucent static toolbar (52px, blurred, not positioned) with the segmented control centred; the current segment raised, white, bold and underlined 2px in `#0066CC` (decision 3); tinted capsule status pills with the role icon and word; bold 44px headlines, 22px summary title, 19px city names; 13px footnotes and 14px reasons and captions only (decision 1); 32px popup select with an inline chevron and a 32px blue push button; a striped Forecast table. The 4px role band is retired. 63 tokens, and no colour, shadow or font size outside them.
- **Contract** (`04-UI-SPEC.md`): rewritten visual direction with the owner decisions, the token table, the new contrast pairs, the surface rules and guards, a Supersedes table for every 01, 02 and 04 rule now overridden, and the owner-approval note dated 2026-12-01. Frontmatter `status: approved` kept.
- **Tests**: design pins re-pinned to the exact new values; requirement assertions all kept.
- **Screenshots**: `04-screenshots/` regenerated.

## Evidence

| Check | Result |
|-------|--------|
| Full suite `manage.py test` (Chromium, browser tests included) | 974 tests, OK, skipped 0 (baseline before the plan: 956, OK, skipped 0) |
| Screenshot run (fault injection, usability fixtures, polish browser, overview browser, LayoutBackstop, value-match twin) with `DLR_SCREENSHOT_DIR` | 144 tests, OK |
| Card bottoms at 1366 by 768 (budget 752) | all states 644.8, worst case 644.8, never had data 701.3 |
| axe | clean on Overview (six states), History (with city, with banner, empty), Forecast (rows, banner, empty) |
| Contrast | every pair at or above its threshold, see 04-UI-SPEC Color |

## New contrast pairs (ratios measured)

Text, 4.5:1: `--color-text` on `--color-toolbar` (composited `#FCFCFC`) 16.40; on `--color-track` 13.76; on `--color-track-hover` 12.54; on `--color-row-stripe` 15.73; `--color-text-muted` on `--color-row-stripe` 5.60; `--color-surface` on `--color-system-blue-light` 4.62; `--neutral-text` on `--neutral-bg` 9.46.
Non-text, 3:1: `--color-system-blue` on `--color-track` 4.55, on `--color-toolbar` 5.43; `--color-surface` on `--color-system-blue` 5.57; `--color-border` on `--color-row-stripe` 3.39.
The decision pairs, carried by existing names: card edge `--color-border` on `--color-page` 3.24 (on white 3.62); underline `--color-system-blue` on `--color-surface` 5.57.
No existing pair was removed or loosened, and no token was retired, so none needed an exception.

## Test re-pins and removals

Every renamed method pins the new value at the same strictness. The methods removed, with the method that replaces them:

| Old test method | Now | Reason |
|-----------------|-----|--------|
| `test_polish.PolishTokenTests.test_the_pinned_tokens_keep_their_values` | `test_the_phase_1_tokens_take_the_revised_values` | Re-pin: same 33 names, new values |
| `...test_the_four_new_tokens_are_declared` | `test_the_phase_4_tokens_are_declared_with_the_contract_values` (+ `test_root_declares_exactly_the_contract_tokens`) | Re-pin: 29 Phase 4 tokens, exact values; stricter (no extra token) |
| `...test_the_accent_is_not_repointed` | `test_the_accent_is_the_label_colour_not_the_system_blue` | Re-pin `#111827` to `#1D1D1F`; still asserts the accent is not the blue |
| `...test_the_font_stack_leads_with_the_system_fonts` | `test_the_font_stack_is_the_system_stack` | Stricter: whole stack, exact |
| `PolishGuardTests.test_no_blur_sticky_bar_web_font_or_import` | `test_no_sticky_or_fixed_bar_smooth_scroll_web_font_or_import`, `test_the_only_blur_is_the_static_toolbar`, `test_the_only_url_is_the_inline_popup_chevron` | `backdrop-filter` and `url(` dropped from the forbidden list (static blur and inline chevron approved); each now pinned exactly to one place; `position: fixed` added |
| `ToolbarRuleTests.test_the_header_is_one_flex_row` | `test_the_header_is_a_three_column_toolbar_with_the_nav_centred`, `test_below_768px_the_header_wraps_as_a_flex_row` | Re-pin to the grid toolbar |
| `...test_each_nav_link_is_a_32px_segment` | `test_each_nav_link_is_a_28px_segment_in_16px_type` | Re-pin |
| `...test_the_current_page_is_a_white_segment_with_a_blue_underline` | `test_the_current_page_is_the_raised_white_bold_segment_with_a_blue_underline` | Re-pin; the `border-color` assertion removed because the segment edge no longer exists (shadow instead), the underline assertions kept (decision 3) |
| `CardRuleTests.test_the_card_has_12px_corners_and_24px_padding` | `test_the_card_has_24px_padding`, `test_the_four_surfaces_share_one_card_rule` | Re-pin; the radius moved to the shared surface rule |
| `...test_the_summary_block_keeps_16px_below_it` | `test_the_summary_block_keeps_20px_below_it` | Re-pin |
| `SummaryBannerRuleTests.test_the_count_line_is_a_20px_tabular_line` | `test_the_count_line_is_a_22px_bold_tabular_line` | Re-pin |
| `...test_the_named_line_has_tabular_numerals` | `test_the_named_line_has_tabular_numerals_at_the_body_size` | Same assertions |
| `...test_letter_spacing_is_declared_only_by_the_title_and_headline` | `test_letter_spacing_is_declared_only_by_the_contract_rules` | Re-pin to the exact set and values |
| `...test_the_badge_and_banner_take_the_control_radius` | `test_the_badge_is_a_tinted_capsule_and_the_banner_takes_the_card_radius` | Re-pin |
| `...test_the_provisional_badge_and_placeholder_bars_keep_the_small_radius` | `test_the_provisional_badge_is_a_16px_capsule_and_placeholder_bars_keep_the_small_radius` | Re-pin |
| `PanelRuleTests.test_the_panel_has_12px_corners_and_a_4px_neutral_top_band` | `test_the_panel_is_the_card_surface` | Band assertion removed: the panel band no longer exists by approved design |
| `PanelRuleTests.test_each_role_rule_sets_only_its_own_edge_colour` | `test_no_rule_recolours_the_panel_or_the_card_by_role` | **Removed:** the per-role panel band rules no longer exist; replaced by the guard that no role rule touches a card or panel |
| `FormTableRuleTests.test_the_select_is_192px_wide_with_8px_corners` | `test_the_select_is_a_32px_popup_button_208px_wide` | Re-pin |
| `...test_the_empty_state_is_a_bordered_white_box` | `test_the_empty_state_is_a_white_card` | Re-pin (adds the shadow) |
| `...test_the_table_container_is_a_rounded_white_box_up_to_960px` | `test_the_table_container_is_a_white_card_up_to_960px` | Re-pin |
| `...test_the_caption_header_and_last_row_lines` | `test_the_caption_header_line_and_row_stripes` | Re-pin; the `tbody tr:last-child td` assertion removed because per-row lines (and that rule) no longer exist; stripes pinned instead |
| `test_overview.OverviewStylesheetTests.test_each_band_rule_uses_only_its_roles_edge_token` | `test_no_rule_gives_the_card_a_role_colour` | **Removed:** the card band rules no longer exist |
| `...test_hover_changes_the_sides_and_bottom_only` | `test_hover_deepens_the_shadow_only` | Re-pin (exact declaration set) |
| `...test_the_card_has_a_four_pixel_band_and_a_surface_background` | `test_the_card_has_a_one_pixel_edge_and_a_surface_background` | Band removed by design; the 1px edge (decision 2) and white background pinned |
| `test_overview_browser.StateCuesTests.test_band_and_background_colours_follow_the_role` | `test_badge_and_background_colours_follow_the_role` | Band colour and badge-border colour assertions removed (no band, borderless capsule); replaced by capsule tint, text and icon colour per role, the same edge in every role, and the in-place flip |
| `HierarchyTests.test_the_headline_figure_is_the_largest_text_and_nothing_is_below_16px` | `test_the_headline_figure_is_the_largest_text_and_primary_text_is_16px_or_more` | Re-pin to decision 1: primary 16px or more, the three secondary kinds at exact sizes |
| `test_polish_browser` `..._57px_tall_...`, `..._32px_segment`, `..._white_underlined_segment`, `..._12px_corners_and_24px_padding`, `..._20px_semibold_and_one_24px_line`, `..._8px_corners`, `..._info_band_...`, `test_the_band_follows_the_role_of_the_state`, `..._white_boxes_with_12px_corners_...`, `..._192px_wide` | the `52px`, `28px`, `raised_white_underlined`, `14px_corners_24px_padding_an_edge_and_a_shadow`, `22px_bold_and_one_28px_line`, `borderless_16px_capsule`, `info_capsule`, `capsule_follows_the_role_and_the_edge_does_not`, `white_cards_with_14px_corners`, `208px_wide` methods | Re-pins; band colours replaced by capsule tint |

Assertions removed outright, each because the thing it pinned no longer exists by approved design: the card band rules (3 roles), the History panel band rules (3 roles), the panel `border-top` band, the card `border-top: 4px`, the current segment's `border-color`, the table's per-row hairline and `last-child` rule, the band colour reads in StateCues, fault injection and HistoryShell, and the capsule `border-color` reads. No requirement-level assertion was removed. Also re-pinned in place without renaming: `_TOKENS` values, `test_reserved_rows` (name row 28, headline `* 1.1 * 2`), `test_no_colour_size_or_shadow_outside_the_tokens` (now also no `rgb()`/`hsl()` outside `:root` and every `box-shadow` a token, in place of "no box-shadow"), the fault-injection fallback colours, header and segment heights, the padding tier, and the control sizes.

New tests: `TypeFloorRuleTests` (3), `test_compositing`, `test_the_toolbar_is_measured_over_the_page`, `test_unselected_segments_have_a_divider_and_an_instant_hover_fill`, `test_no_surface_rule_overrides_the_edge_or_the_corners`, `test_the_estimate_label_is_a_13px_footnote_under_a_hairline`, `test_each_badge_role_takes_its_tint_text_and_icon_colour`, `test_the_banner_edge_is_the_error_line`, `test_the_label_select_and_button_sit_on_one_line`, `test_the_underline_sits_inside_the_current_segment`, `test_only_the_caption_and_column_headers_are_below_16px`.

## Before and after

Before: `04-screenshots/` at `3a40106` (also `macos-proto/before/`). After: `04-screenshots/overview-1366x768.png`, `overview-1920x1080.png`, `history-1366x768.png`, `forecast-1366x768.png`. The difference is obvious: grey-bordered flat cards with coloured top bands and a right-aligned nav become white lifted cards with soft shadows and a faint edge, tinted capsule pills, bold SF headlines and a centred segmented control on a light toolbar. It reads as a macOS app window. The greyscale capture still tells the four states apart by icon and word.

## Deviations

- Commit `92d0cbf` (stylesheet) on its own leaves the old design pins red; they are re-pinned in the next three commits. Each commit is one concern; the tree is green from `38ad737`.
- To read the exact card bottoms I added a temporary `print` beside the fit test's `LOG.info` (the test settings don't configure logging, so the INFO line never shows). Removing it joined two lines into a syntax error that reached the browser re-pin commit. The final full-suite run caught it (an import error in `test_polish_browser` plus 4 hygiene and cross-city scans that parse every file). I fixed it and folded the fix into that commit with an autosquash before anything was pushed, so no commit in the history carries the error. The suite was then rerun green.
- No template class hook was needed.
