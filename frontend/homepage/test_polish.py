"""Phase 4 (UI polish): the static contract of the shared stylesheet, from 04-UI-SPEC.md.

These tests read frontend/homepage/static/css/style.css and need no browser. They pin what the
UI-SPEC adds (four tokens, the system font stack, the toolbar header and the segmented
navigation) and what it forbids (blur, sticky bars, web fonts, motion). The Phase 1 and Phase 2
stylesheet tests stay as they are; this module only adds to them. Plans 04-02 and 04-03 extend it.

Run with ``manage.py test homepage.test_polish`` from ``frontend/``.
"""

import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from homepage.tests import _TOKENS

RULE = re.compile(r"([^{}]+)\{([^{}]*)\}")

# The only selectors that may use the system blue (UI-SPEC "Accent reserved for").
SYSTEM_BLUE_SELECTORS = {
    "a:focus-visible",
    "select:focus-visible",
    "button:focus-visible",
    ".button-primary",
    ".button-primary:hover",
    ".button-primary:active",
    '.site-nav a[aria-current="page"]',
}

PADDING_INLINE_FORMULA = (
    "max(var(--space-xl), calc((100% - (1440px + 2 * var(--space-xl))) / 2 + var(--space-xl)))"
)


def declarations(body):
    """One declaration dict from a rule body, with white space collapsed in each value."""
    found = {}
    for chunk in body.split(";"):
        if ":" in chunk:
            name, value = chunk.split(":", 1)
            found[name.strip()] = " ".join(value.split())
    return found


def media_spans(source):
    """``(start, end, header)`` of every ``@media`` block, found by brace matching."""
    spans = []
    for match in re.finditer(r"@media([^{]*)\{", source):
        depth, index = 1, match.end()
        while depth and index < len(source):
            depth += {"{": 1, "}": -1}.get(source[index], 0)
            index += 1
        spans.append((match.start(), index, " ".join(match.group(1).split())))
    return spans


class StylesheetTestCase(SimpleTestCase):
    """The comment-stripped stylesheet, split into base rules and the rules inside ``@media``."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        path = Path(settings.BASE_DIR) / "homepage" / "static" / "css" / "style.css"
        cls.source = re.sub(r"/\*.*?\*/", "", path.read_text(), flags=re.S)
        cls.spans = media_spans(cls.source)
        base = cls.source
        for start, end, _ in reversed(cls.spans):
            base = base[:start] + base[end:]
        cls.base_rules = [(text.strip(), body) for text, body in RULE.findall(base)]
        cls.all_rules = [(text.strip(), body) for text, body in RULE.findall(cls.source)]

    def rule_for(self, selector):
        """The merged declarations of every base rule whose selector list names ``selector``."""
        merged = {}
        for text, body in self.base_rules:
            if selector in [part.strip() for part in text.split(",")]:
                merged.update(declarations(body))
        return merged

    def media_rule_for(self, header_fragment, selector):
        """The merged declarations of ``selector`` inside the ``@media`` blocks naming the fragment."""
        merged = {}
        for start, end, header in self.spans:
            if header_fragment not in header:
                continue
            inner = self.source[self.source.index("{", start) + 1:end - 1]
            for text, body in RULE.findall(inner):
                if selector in [part.strip() for part in text.split(",")]:
                    merged.update(declarations(body))
        return merged


class PolishTokenTests(StylesheetTestCase):
    """UI-SPEC "Color" and "Design System": existing tokens keep their values, four are added."""

    def root(self):
        return self.rule_for(":root")

    def test_the_pinned_tokens_keep_their_values(self):
        root = self.root()
        pinned = dict(_TOKENS)
        pinned.update({"--weight-regular": "400", "--weight-semibold": "600"})
        self.assertEqual(len(pinned), 33)
        for name, value in pinned.items():
            with self.subTest(token=name):
                self.assertIn(name, root)
                self.assertEqual(root[name].upper(), value.upper())

    def test_the_four_new_tokens_are_declared(self):
        root = self.root()
        expected = {
            "--color-system-blue": "#0066CC",
            "--color-system-blue-strong": "#0058B0",
            "--radius-control": "8px",
            "--radius-card": "12px",
        }
        for name, value in expected.items():
            with self.subTest(token=name):
                self.assertEqual(root.get(name, "").upper(), value.upper())

    def test_the_accent_is_not_repointed(self):
        self.assertEqual(self.root()["--color-accent"].upper(), "#111827")

    def test_the_font_stack_leads_with_the_system_fonts(self):
        stack = self.root()["--font-body"]
        self.assertTrue(
            stack.startswith("-apple-system, BlinkMacSystemFont, system-ui"), stack
        )
        self.assertTrue(stack.endswith("sans-serif"), stack)

    def test_body_and_title_take_the_mac_text_settings(self):
        self.assertEqual(self.rule_for("body").get("-webkit-font-smoothing"), "antialiased")
        self.assertEqual(self.rule_for("h1").get("letter-spacing"), "-0.01em")


class PolishGuardTests(StylesheetTestCase):
    """UI-04, UI-11, UI-18, UI-16: what the stylesheet must never contain."""

    def test_no_blur_sticky_bar_web_font_or_import(self):
        for forbidden in (
            "backdrop-filter",
            "scroll-behavior",
            "position: sticky",
            "@font-face",
            "@import",
            "url(",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, self.source)

    def test_the_last_media_block_is_the_reduced_motion_guard(self):
        self.assertTrue(self.spans)
        last = max(self.spans, key=lambda span: span[0])
        self.assertIn("prefers-reduced-motion", last[2])

    def test_the_system_blue_is_used_only_where_the_spec_allows(self):
        users = [(text, body) for text, body in self.all_rules if "var(--color-system-blue" in body]
        self.assertTrue(users, "the focus ring uses the system blue")
        for text, _ in users:
            for part in text.split(","):
                with self.subTest(selector=part.strip()):
                    self.assertIn(part.strip(), SYSTEM_BLUE_SELECTORS)

    def test_the_focus_ring_is_a_3px_system_blue_ring_at_a_2px_offset(self):
        for selector in ("a:focus-visible", "select:focus-visible", "button:focus-visible"):
            with self.subTest(selector=selector):
                rule = self.rule_for(selector)
                self.assertEqual(rule.get("outline"), "3px solid var(--color-system-blue)")
                self.assertEqual(rule.get("outline-offset"), "2px")


class ToolbarRuleTests(StylesheetTestCase):
    """UI-SPEC "Surface and component contract": the toolbar header and the segmented navigation."""

    def test_the_header_is_one_flex_row(self):
        header = self.rule_for(".site-header")
        expected = {
            "display": "flex",
            "flex-wrap": "wrap",
            "align-items": "center",
            "justify-content": "space-between",
            "column-gap": "var(--space-md)",
            "row-gap": "var(--space-sm)",
            "padding-block": "var(--space-sm)",
            "background": "var(--color-surface)",
        }
        for name, value in expected.items():
            with self.subTest(declaration=name):
                self.assertEqual(header.get(name), value)
        self.assertEqual(header.get("border-bottom"), "1px solid var(--color-hairline)")

    def test_the_header_title_lines_up_with_the_page_content_edge(self):
        self.assertEqual(
            self.rule_for(".site-header").get("padding-inline"), PADDING_INLINE_FORMULA
        )

    def test_the_nav_is_a_segmented_track(self):
        nav = self.rule_for(".site-nav")
        expected = {
            "display": "inline-flex",
            "flex-wrap": "wrap",
            "gap": "var(--space-xs)",
            "padding": "var(--space-xs)",
            "margin-top": "0",
            "border-radius": "var(--radius-control)",
            "background": "var(--neutral-bg)",
        }
        for name, value in expected.items():
            with self.subTest(declaration=name):
                self.assertEqual(nav.get(name), value)

    def test_each_nav_link_is_a_32px_segment(self):
        link = self.rule_for(".site-nav a")
        expected = {
            "display": "inline-flex",
            "align-items": "center",
            "box-sizing": "border-box",
            "height": "32px",
            "padding-inline": "var(--space-md)",
            "border": "1px solid transparent",
            "border-radius": "var(--radius)",
            "font-weight": "var(--weight-semibold)",
            "text-decoration": "none",
        }
        for name, value in expected.items():
            with self.subTest(declaration=name):
                self.assertEqual(link.get(name), value)

    def test_the_segments_tighten_below_768px(self):
        narrow = self.media_rule_for("max-width: 767px", ".site-nav a")
        self.assertEqual(narrow, {"padding-inline": "var(--space-sm)"})

    def test_the_current_page_is_a_white_segment_with_a_blue_underline(self):
        current = self.rule_for('.site-nav a[aria-current="page"]')
        expected = {
            "background": "var(--color-surface)",
            "border-color": "var(--color-border)",
            "text-decoration-color": "var(--color-system-blue)",
            "text-decoration-thickness": "2px",
            "text-underline-offset": "4px",
        }
        for name, value in expected.items():
            with self.subTest(declaration=name):
                self.assertEqual(current.get(name), value)

    def test_no_grid_rule_is_added_for_the_toolbar(self):
        grids = [text for text, _ in self.all_rules if ".city-grid" in text]
        self.assertEqual(len(grids), 3)


class CardRuleTests(StylesheetTestCase):
    """UI-SPEC "City card" row and the "Spacing" height budget: the rounded, roomier card."""

    def test_the_card_has_12px_corners_and_24px_padding(self):
        card = self.rule_for(".city-link")
        self.assertEqual(card.get("border-radius"), "var(--radius-card)")
        self.assertEqual(card.get("padding-block"), "var(--space-lg)")
        self.assertEqual(card.get("padding-inline"), "var(--space-lg)")

    def test_the_summary_block_keeps_16px_below_it(self):
        self.assertEqual(self.rule_for(".overview-summary").get("margin-bottom"), "var(--space-md)")


TIER = "(min-width: 1600px) and (min-height: 900px)"


class SummaryBannerRuleTests(StylesheetTestCase):
    """UI-SPEC "Typography" rules and the Overview summary, State badge, Banner, Estimate label
    rows, plus the large-monitor tier of "Spacing"."""

    def test_the_count_line_is_a_20px_tabular_line(self):
        count = self.rule_for(".summary-count")
        self.assertEqual(count.get("font-size"), "var(--text-heading)")
        self.assertEqual(count.get("line-height"), "1.2")
        self.assertEqual(count.get("font-variant-numeric"), "tabular-nums")
        self.assertEqual(count.get("font-weight"), "var(--weight-semibold)")

    def test_the_named_line_has_tabular_numerals(self):
        named = self.rule_for(".summary-named")
        self.assertEqual(named.get("font-variant-numeric"), "tabular-nums")
        self.assertNotIn("font-size", named)

    def test_the_summary_lines_carry_no_status_colour(self):
        for selector in (".overview-summary", ".overview-summary p", ".summary-count", ".summary-named"):
            with self.subTest(selector=selector):
                self.assertNotIn("color", self.rule_for(selector))

    def test_the_headline_is_tightened_and_balanced(self):
        headline = self.rule_for(".headline")
        self.assertEqual(headline.get("letter-spacing"), "-0.01em")
        self.assertEqual(headline.get("text-wrap"), "balance")
        self.assertEqual(headline.get("font-size"), "var(--text-headline)")

    def test_the_estimate_label_is_balanced(self):
        self.assertEqual(self.rule_for(".city-link > .estimate-label").get("text-wrap"), "balance")

    def test_letter_spacing_is_declared_only_by_the_title_and_headline(self):
        users = [text for text, body in self.all_rules if "letter-spacing" in body]
        self.assertEqual(sorted(users), [".headline", "h1"])

    def test_the_badge_and_banner_take_the_control_radius(self):
        for selector in (".state-badge", ".banner"):
            with self.subTest(selector=selector):
                self.assertEqual(self.rule_for(selector).get("border-radius"), "var(--radius-control)")

    def test_the_banner_fills_its_48px_slot(self):
        self.assertEqual(self.rule_for(".banner").get("min-height"), "48px")

    def test_the_banner_time_is_semibold_without_an_error_token(self):
        rules = [
            (text, body)
            for text, body in self.all_rules
            if ".banner" in text and "banner-time" in text
        ]
        self.assertEqual(len(rules), 1)
        text, body = rules[0]
        self.assertEqual(declarations(body), {"font-weight": "var(--weight-semibold)"})

    def test_the_provisional_badge_and_placeholder_bars_keep_the_small_radius(self):
        for selector in (".provisional-badge", ".placeholder-bar"):
            with self.subTest(selector=selector):
                self.assertEqual(self.rule_for(selector).get("border-radius"), "var(--radius)")

    def test_the_large_monitor_tier_holds_exactly_two_rules(self):
        blocks = [span for span in self.spans if span[2] == TIER]
        self.assertEqual(len(blocks), 1)
        start, end, _ = blocks[0]
        inner = self.source[self.source.index("{", start) + 1:end - 1]
        rules = [(text.strip(), declarations(body)) for text, body in RULE.findall(inner)]
        self.assertEqual(
            rules,
            [
                (".page", {"padding-top": "var(--space-xl)"}),
                (".city-link", {"padding-block": "var(--space-xl)"}),
            ],
        )

    def test_the_tier_sits_above_the_reduced_motion_guard(self):
        tier = [span for span in self.spans if span[2] == TIER][0]
        last = max(self.spans, key=lambda span: span[0])
        self.assertLess(tier[0], last[0])


class PanelRuleTests(StylesheetTestCase):
    """UI-05, UI-13: the History city panel has 12px corners and a 4px top band that takes its
    role's edge colour from the panel's data-role, so it follows a live state change."""

    def test_the_panel_has_12px_corners_and_a_4px_neutral_top_band(self):
        panel = self.rule_for(".city-panel")
        self.assertEqual(panel.get("border-radius"), "var(--radius-card)")
        self.assertEqual(panel.get("border-top"), "4px solid var(--neutral-edge)")
        self.assertEqual(panel.get("border"), "1px solid var(--color-border)")

    def test_each_role_rule_sets_only_its_own_edge_colour(self):
        for role in ("info", "neutral", "caution"):
            with self.subTest(role=role):
                rules = [
                    declarations(body)
                    for text, body in self.all_rules
                    if text == f'.city-panel[data-role="{role}"]'
                ]
                self.assertEqual(rules, [{"border-top-color": f"var(--{role}-edge)"}])

    def test_no_panel_rule_uses_an_error_token_or_a_tint(self):
        for text, body in self.all_rules:
            if "city-panel" in text:
                with self.subTest(selector=text):
                    self.assertNotIn("--error-", body)
                    self.assertNotIn("-bg", body)


class FormTableRuleTests(StylesheetTestCase):
    """UI-05 to UI-08, UI-15: the select and primary button, the boxed empty state and the
    rounded Forecast table container, from the UI-SPEC Form, Empty state and Forecast table rows."""

    def assert_declares(self, selector, expected):
        rule = self.rule_for(selector)
        for name, value in expected.items():
            with self.subTest(selector=selector, declaration=name):
                self.assertEqual(rule.get(name), value)

    def test_the_select_is_192px_wide_with_8px_corners(self):
        self.assert_declares(
            ".city-form select",
            {
                "min-width": "192px",
                "border-radius": "var(--radius-control)",
                "height": "40px",
            },
        )

    def test_the_primary_button_is_system_blue_with_white_text(self):
        self.assert_declares(
            ".button-primary",
            {
                "background": "var(--color-system-blue)",
                "color": "var(--color-surface)",
                "border-radius": "var(--radius-control)",
                "height": "40px",
            },
        )

    def test_the_primary_button_turns_strong_blue_on_hover_and_press(self):
        for selector in (".button-primary:hover", ".button-primary:active"):
            self.assert_declares(selector, {"background": "var(--color-system-blue-strong)"})

    def test_the_empty_state_is_a_bordered_white_box(self):
        self.assert_declares(
            ".empty-state",
            {
                "max-width": "640px",
                "box-sizing": "border-box",
                "padding": "var(--space-lg)",
                "border": "1px solid var(--color-border)",
                "border-radius": "var(--radius-card)",
                "background": "var(--color-surface)",
            },
        )

    def test_the_table_container_is_a_rounded_white_box_up_to_960px(self):
        self.assert_declares(
            ".table-wrap",
            {
                "max-width": "960px",
                "box-sizing": "border-box",
                "border": "1px solid var(--color-border)",
                "border-radius": "var(--radius-card)",
                "background": "var(--color-surface)",
            },
        )

    def test_the_container_clips_from_768px_and_still_scrolls_below_it(self):
        wide = self.media_rule_for("min-width: 768px", ".table-wrap")
        self.assertEqual(wide, {"overflow": "hidden"})
        narrow = self.media_rule_for("max-width: 767px", ".table-wrap")
        self.assertEqual(narrow, {"overflow-x": "auto"})

    def test_the_caption_header_and_last_row_lines(self):
        self.assert_declares(
            ".data-table caption", {"padding": "var(--space-sm) var(--space-md)"}
        )
        self.assert_declares(".data-table th", {"border-bottom": "1px solid var(--color-hairline)"})
        self.assert_declares(".data-table td", {"border-bottom": "1px solid var(--color-hairline)"})
        self.assert_declares(".data-table tbody tr:last-child td", {"border-bottom": "0"})
