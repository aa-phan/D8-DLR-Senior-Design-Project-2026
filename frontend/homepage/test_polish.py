"""Phase 4 (UI polish): the static contract of the shared stylesheet, from 04-UI-SPEC.md.

These tests read frontend/homepage/static/css/style.css and need no browser. They pin the
owner-approved macOS revision (2026-12-01, plan 04-05): the token table, the translucent static
toolbar and the segmented control, the card surface with its 3:1 edge and layered shadow, the
capsule status pills, the popup and push buttons and the striped table, and what the contract
still forbids (sticky bars, web fonts, imports, motion, colour outside the tokens).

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

# The tokens 04-UI-SPEC adds to the Phase 1 set, with their exact values (token table).
PHASE_4_TOKENS = {
    "--space-2xs": "2px",
    "--space-smd": "12px",
    "--space-mdl": "20px",
    "--text-footnote": "13px",
    "--text-subhead": "14px",
    "--text-name": "19px",
    "--text-title": "22px",
    "--weight-medium": "500",
    "--weight-bold": "700",
    "--color-divider": "#C7C7CC",
    "--color-track": "#E8E8EB",
    "--color-track-hover": "#DEDEE1",
    "--color-row-stripe": "#F7F7F9",
    "--color-toolbar": "rgba(255, 255, 255, 0.74)",
    "--error-line": "#EDB0B0",
    "--color-system-blue": "#0066CC",
    "--color-system-blue-strong": "#0058B0",
    "--color-system-blue-light": "#1773DE",
    "--radius-control": "7px",
    "--radius-track": "9px",
    "--radius-card": "14px",
    "--radius-capsule": "999px",
    "--shadow-card": (
        "0 1px 2px rgba(0, 0, 0, 0.06), 0 4px 12px rgba(0, 0, 0, 0.05), "
        "0 12px 32px rgba(0, 0, 0, 0.045)"
    ),
    "--shadow-card-hover": (
        "0 2px 4px rgba(0, 0, 0, 0.08), 0 8px 20px rgba(0, 0, 0, 0.08), "
        "0 18px 44px rgba(0, 0, 0, 0.07)"
    ),
    "--shadow-control": "0 1px 1.5px rgba(0, 0, 0, 0.1)",
    "--shadow-segment": "0 1px 2px rgba(0, 0, 0, 0.14), 0 0 0 0.5px rgba(0, 0, 0, 0.08)",
    "--shadow-button": "0 1px 1.5px rgba(0, 0, 0, 0.16), inset 0 0.5px 0 rgba(255, 255, 255, 0.28)",
    "--shadow-toolbar": "0 1px 3px rgba(0, 0, 0, 0.03)",
    "--shadow-banner": "0 1px 2px rgba(0, 0, 0, 0.04)",
}

FONT_STACK = (
    '-apple-system, BlinkMacSystemFont, system-ui, "Segoe UI", Roboto, "Helvetica Neue", '
    "Arial, sans-serif"
)
TOOLBAR_BLUR = "saturate(180%) blur(20px)"
# The popup chevron: an inline SVG whose well is the system blue (#0066CC, URL-encoded).
CHEVRON = (
    "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='20' height='20' "
    "viewBox='0 0 20 20'%3E%3Crect width='20' height='20' rx='5' fill='%230066CC'/%3E%3Cpath "
    "d='M6.5 8 10 4.75 13.5 8M6.5 12 10 15.25 13.5 12' fill='none' stroke='white' "
    "stroke-width='1.7' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E\")"
)
CARD_SURFACE_SELECTORS = (".city-panel", ".city-link", ".empty-state", ".table-wrap")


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
    """UI-SPEC "Color", "Typography" and "Design System": the Phase 1 names at their revised
    values, the Phase 4 additions, and nothing else in :root."""

    def root(self):
        return self.rule_for(":root")

    def test_the_phase_1_tokens_take_the_revised_values(self):
        root = self.root()
        pinned = dict(_TOKENS)
        pinned.update({"--weight-regular": "400", "--weight-semibold": "600"})
        self.assertEqual(len(pinned), 33)
        for name, value in pinned.items():
            with self.subTest(token=name):
                self.assertIn(name, root)
                self.assertEqual(root[name].upper(), value.upper())

    def test_the_phase_4_tokens_are_declared_with_the_contract_values(self):
        root = self.root()
        self.assertEqual(len(PHASE_4_TOKENS), 29)
        for name, value in PHASE_4_TOKENS.items():
            with self.subTest(token=name):
                self.assertIn(name, root)
                self.assertEqual(root[name].upper(), value.upper())

    def test_root_declares_exactly_the_contract_tokens(self):
        expected = set(_TOKENS) | set(PHASE_4_TOKENS) | {
            "--weight-regular",
            "--weight-semibold",
            "--font-body",
        }
        self.assertEqual(set(self.root()), expected)

    def test_the_accent_is_the_label_colour_not_the_system_blue(self):
        root = self.root()
        self.assertEqual(root["--color-accent"].upper(), "#1D1D1F")
        self.assertNotEqual(root["--color-accent"].upper(), root["--color-system-blue"].upper())

    def test_the_font_stack_is_the_system_stack(self):
        self.assertEqual(self.root()["--font-body"], FONT_STACK)

    def test_body_and_title_take_the_mac_text_settings(self):
        body = self.rule_for("body")
        self.assertEqual(body.get("-webkit-font-smoothing"), "antialiased")
        self.assertEqual(body.get("font-size"), "var(--text-body)")
        self.assertEqual(body.get("line-height"), "1.5")
        h1 = self.rule_for("h1")
        self.assertEqual(h1.get("font-size"), "var(--text-display)")
        self.assertEqual(h1.get("font-weight"), "var(--weight-bold)")


class PolishGuardTests(StylesheetTestCase):
    """UI-04, UI-11, UI-18, UI-16: what the stylesheet must never contain."""

    def test_no_sticky_or_fixed_bar_smooth_scroll_web_font_or_import(self):
        for forbidden in (
            "scroll-behavior",
            "position: sticky",
            "position: fixed",
            "@font-face",
            "@import",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, self.source)

    def test_the_only_blur_is_the_static_toolbar(self):
        """UI-04, UI-11: the toolbar's blur is the one backdrop-filter, and the toolbar stays in
        the normal flow (no position), so nothing ever scrolls under it and it never changes."""
        users = [
            (text, name)
            for text, body in self.all_rules
            for name in declarations(body)
            if "backdrop-filter" in name
        ]
        self.assertEqual(
            sorted(users),
            [(".site-header", "-webkit-backdrop-filter"), (".site-header", "backdrop-filter")],
        )
        header = self.rule_for(".site-header")
        self.assertEqual(header.get("backdrop-filter"), TOOLBAR_BLUR)
        self.assertEqual(header.get("-webkit-backdrop-filter"), TOOLBAR_BLUR)
        for text, body in self.all_rules:
            if "site-header" in text:
                with self.subTest(selector=text):
                    self.assertNotIn("position", declarations(body))

    def test_the_only_url_is_the_inline_popup_chevron(self):
        """UI-18: nothing is downloaded. The one ``url(`` is a data URI on the city select, and its
        well is drawn in the system-blue token's colour."""
        self.assertEqual(self.source.count("url("), 1)
        users = [text for text, body in self.all_rules if "url(" in body]
        self.assertEqual(users, [".city-form select"])
        self.assertEqual(self.rule_for(".city-form select").get("background-image"), CHEVRON)
        blue = self.rule_for(":root")["--color-system-blue"]
        self.assertIn(f"fill='%23{blue.lstrip('#')}'", CHEVRON)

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

    def test_the_header_is_a_three_column_toolbar_with_the_nav_centred(self):
        header = self.rule_for(".site-header")
        expected = {
            "display": "grid",
            "grid-template-columns": "minmax(0, 1fr) auto minmax(0, 1fr)",
            "align-items": "center",
            "column-gap": "var(--space-md)",
            "row-gap": "var(--space-sm)",
            "min-height": "52px",
            "box-sizing": "border-box",
            "padding-block": "var(--space-sm)",
            "background": "var(--color-toolbar)",
            "border-bottom": "1px solid var(--color-hairline)",
            "box-shadow": "var(--shadow-toolbar)",
        }
        for name, value in expected.items():
            with self.subTest(declaration=name):
                self.assertEqual(header.get(name), value)
        self.assertEqual(self.rule_for(".site-header h1").get("grid-column"), "1")
        self.assertEqual(self.rule_for(".site-header .site-nav").get("grid-column"), "2")

    def test_below_768px_the_header_wraps_as_a_flex_row(self):
        narrow = self.media_rule_for("max-width: 767px", ".site-header")
        self.assertEqual(
            narrow,
            {"display": "flex", "flex-wrap": "wrap", "justify-content": "space-between"},
        )

    def test_the_header_title_lines_up_with_the_page_content_edge(self):
        self.assertEqual(
            self.rule_for(".site-header").get("padding-inline"), PADDING_INLINE_FORMULA
        )

    def test_the_nav_is_a_segmented_track(self):
        nav = self.rule_for(".site-nav")
        expected = {
            "display": "inline-flex",
            "flex-wrap": "wrap",
            "gap": "var(--space-2xs)",
            "padding": "var(--space-2xs)",
            "margin-top": "0",
            "border-radius": "var(--radius-track)",
            "background": "var(--color-track)",
        }
        for name, value in expected.items():
            with self.subTest(declaration=name):
                self.assertEqual(nav.get(name), value)

    def test_each_nav_link_is_a_28px_segment_in_16px_type(self):
        link = self.rule_for(".site-nav a")
        expected = {
            "position": "relative",
            "display": "inline-flex",
            "align-items": "center",
            "justify-content": "center",
            "box-sizing": "border-box",
            "min-width": "96px",
            "height": "28px",
            "padding-inline": "var(--space-md)",
            "border-radius": "var(--radius-control)",
            "color": "var(--color-text)",
            "font-size": "var(--text-body)",
            "font-weight": "var(--weight-medium)",
            "text-decoration": "none",
        }
        for name, value in expected.items():
            with self.subTest(declaration=name):
                self.assertEqual(link.get(name), value)

    def test_the_segments_tighten_below_768px(self):
        narrow = self.media_rule_for("max-width: 767px", ".site-nav a")
        self.assertEqual(narrow, {"min-width": "0", "padding-inline": "var(--space-sm)"})

    def test_unselected_segments_have_a_divider_and_an_instant_hover_fill(self):
        divider = self.rule_for(
            '.site-nav a:not([aria-current="page"]) + a:not([aria-current="page"])::before'
        )
        self.assertEqual(divider.get("background"), "var(--color-divider)")
        self.assertEqual(divider.get("width"), "1px")
        hover = self.rule_for('.site-nav a:hover:not([aria-current="page"])')
        self.assertEqual(hover, {"background": "var(--color-track-hover)"})

    def test_the_current_page_is_the_raised_white_bold_segment_with_a_blue_underline(self):
        """Owner decision 3: the raised white segment and a 2px system-blue underline, so the
        current page is never shown by weight alone."""
        current = self.rule_for('.site-nav a[aria-current="page"]')
        self.assertEqual(
            current,
            {
                "background": "var(--color-surface)",
                "box-shadow": "var(--shadow-segment)",
                "font-weight": "var(--weight-bold)",
                "text-decoration": "underline",
                "text-decoration-color": "var(--color-system-blue)",
                "text-decoration-thickness": "2px",
                "text-underline-offset": "4px",
            },
        )
        self.assertEqual(self.rule_for(":root")["--color-system-blue"].upper(), "#0066CC")

    def test_no_grid_rule_is_added_for_the_toolbar(self):
        grids = [text for text, _ in self.all_rules if ".city-grid" in text]
        self.assertEqual(len(grids), 3)


class CardRuleTests(StylesheetTestCase):
    """UI-SPEC "City card" row and the "Spacing" height budget: the shared card surface."""

    def test_the_four_surfaces_share_one_card_rule(self):
        """Owner decision 2: a 1px edge in --color-border (3:1 against the page, measured by
        test_contrast) on every card surface, in addition to the layered shadow."""
        shared = [
            declarations(body)
            for text, body in self.base_rules
            if sorted(part.strip() for part in text.split(",")) == sorted(CARD_SURFACE_SELECTORS)
        ]
        self.assertEqual(
            shared,
            [
                {
                    "border": "1px solid var(--color-border)",
                    "border-radius": "var(--radius-card)",
                    "background": "var(--color-surface)",
                    "box-shadow": "var(--shadow-card)",
                }
            ],
        )

    def test_no_surface_rule_overrides_the_edge_or_the_corners(self):
        for text, body in self.all_rules:
            parts = [part.strip() for part in text.split(",")]
            if sorted(parts) == sorted(CARD_SURFACE_SELECTORS):
                continue
            if any(part in CARD_SURFACE_SELECTORS for part in parts):
                with self.subTest(selector=text):
                    for name in declarations(body):
                        self.assertFalse(name.startswith("border"), f"{text} {name}")

    def test_the_card_has_24px_padding(self):
        self.assertEqual(self.rule_for(".city-link").get("padding"), "var(--space-lg)")

    def test_the_summary_block_keeps_20px_below_it(self):
        self.assertEqual(
            self.rule_for(".overview-summary").get("margin-bottom"), "var(--space-mdl)"
        )

    def test_the_estimate_label_is_a_13px_footnote_under_a_hairline(self):
        label = self.rule_for(".city-link > .estimate-label")
        self.assertEqual(label.get("font-size"), "var(--text-footnote)")
        self.assertEqual(label.get("border-top"), "1px solid var(--color-hairline)")
        self.assertEqual(label.get("margin-top"), "auto")


TIER = "(min-width: 1600px) and (min-height: 900px)"


class SummaryBannerRuleTests(StylesheetTestCase):
    """UI-SPEC "Typography" rules and the Overview summary, State badge, Banner, Estimate label
    rows, plus the large-monitor tier of "Spacing"."""

    def test_the_count_line_is_a_22px_bold_tabular_line(self):
        count = self.rule_for(".summary-count")
        self.assertEqual(count.get("font-size"), "var(--text-title)")
        self.assertEqual(count.get("line-height"), "28px")
        self.assertEqual(count.get("min-height"), "28px")
        self.assertEqual(count.get("font-variant-numeric"), "tabular-nums")
        self.assertEqual(count.get("font-weight"), "var(--weight-bold)")

    def test_the_named_line_has_tabular_numerals_at_the_body_size(self):
        named = self.rule_for(".summary-named")
        self.assertEqual(named.get("font-variant-numeric"), "tabular-nums")
        self.assertNotIn("font-size", named)  # 16px body: it names cities, so it is primary text

    def test_the_summary_lines_carry_no_status_colour(self):
        for selector in (".overview-summary", ".overview-summary p", ".summary-count", ".summary-named"):
            with self.subTest(selector=selector):
                rule = self.rule_for(selector)
                for role in ("--info-", "--neutral-", "--caution-", "--error-"):
                    self.assertNotIn(role, " ".join(rule.values()))
                self.assertIn(rule.get("color"), (None, "var(--color-text-muted)"))
        self.assertEqual(self.rule_for(".summary-named").get("color"), "var(--color-text-muted)")

    def test_the_headline_is_tightened_and_balanced(self):
        headline = self.rule_for(".headline")
        self.assertEqual(headline.get("letter-spacing"), "-0.03em")
        self.assertEqual(headline.get("text-wrap"), "balance")
        self.assertEqual(headline.get("font-size"), "var(--text-headline)")
        self.assertEqual(headline.get("font-weight"), "var(--weight-bold)")
        self.assertEqual(headline.get("line-height"), "1.1")

    def test_the_estimate_label_is_balanced(self):
        self.assertEqual(self.rule_for(".city-link > .estimate-label").get("text-wrap"), "balance")

    def test_letter_spacing_is_declared_only_by_the_contract_rules(self):
        users = {
            text: declarations(body)["letter-spacing"]
            for text, body in self.all_rules
            if "letter-spacing" in body
        }
        self.assertEqual(
            users,
            {
                "body": "-0.01em",
                "h1": "-0.02em",
                ".city-panel .city-name": "-0.02em",
                ".headline": "-0.03em",
                ".summary-count": "-0.02em",
                ".city-link .city-name": "-0.02em",
                ".headline-words": "-0.01em",
                ".empty-state h2": "-0.02em",
            },
        )

    def test_the_badge_is_a_tinted_capsule_and_the_banner_takes_the_card_radius(self):
        badge = self.rule_for(".state-badge")
        self.assertEqual(badge.get("border-radius"), "var(--radius-capsule)")
        self.assertEqual(badge.get("border"), "0")
        self.assertEqual(badge.get("font-size"), "var(--text-body)")
        self.assertEqual(badge.get("align-self"), "flex-start")
        self.assertEqual(self.rule_for(".banner").get("border-radius"), "var(--radius-card)")

    def test_each_badge_role_takes_its_tint_text_and_icon_colour(self):
        for role in ("info", "neutral", "caution"):
            with self.subTest(role=role):
                self.assertEqual(
                    self.rule_for(f'.state-badge[data-role="{role}"]'),
                    {"background": f"var(--{role}-bg)", "color": f"var(--{role}-text)"},
                )
                self.assertEqual(
                    self.rule_for(f'.state-badge[data-role="{role}"] svg'),
                    {"color": f"var(--{role}-edge)"},
                )

    def test_the_banner_edge_is_the_error_line(self):
        banner = self.rule_for(".banner")
        self.assertEqual(banner.get("border"), "1px solid var(--error-line)")
        self.assertEqual(banner.get("background"), "var(--error-bg)")
        self.assertEqual(banner.get("color"), "var(--error-text)")
        self.assertEqual(self.rule_for(".banner-icon").get("color"), "var(--error-edge)")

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

    def test_the_provisional_badge_is_a_16px_capsule_and_placeholder_bars_keep_the_small_radius(self):
        provisional = self.rule_for(".provisional-badge")
        self.assertEqual(provisional.get("border-radius"), "var(--radius-capsule)")
        self.assertEqual(provisional.get("font-size"), "var(--text-body)")
        self.assertEqual(provisional.get("background"), "var(--neutral-bg)")
        self.assertEqual(provisional.get("color"), "var(--neutral-text)")
        self.assertEqual(self.rule_for(".placeholder-bar").get("border-radius"), "var(--radius)")

    def test_the_large_monitor_tier_holds_exactly_two_rules(self):
        blocks = [span for span in self.spans if span[2] == TIER]
        self.assertEqual(len(blocks), 1)
        start, end, _ = blocks[0]
        inner = self.source[self.source.index("{", start) + 1:end - 1]
        rules = [(text.strip(), declarations(body)) for text, body in RULE.findall(inner)]
        self.assertEqual(
            rules,
            [
                (".page", {"padding-top": "var(--space-lg)"}),
                (".city-link", {"padding": "var(--space-xl)"}),
            ],
        )

    def test_the_tier_sits_above_the_reduced_motion_guard(self):
        tier = [span for span in self.spans if span[2] == TIER][0]
        last = max(self.spans, key=lambda span: span[0])
        self.assertLess(tier[0], last[0])


class PanelRuleTests(StylesheetTestCase):
    """UI-05, UI-13: the History city panel is the shared card surface. The role shows in its
    state capsule (icon, word and tint), which follows a live state change; the 4px role band
    is retired by the approved design, so no rule recolours the panel by role."""

    def test_the_panel_is_the_card_surface(self):
        panel = self.rule_for(".city-panel")
        self.assertEqual(panel.get("border"), "1px solid var(--color-border)")
        self.assertEqual(panel.get("border-radius"), "var(--radius-card)")
        self.assertEqual(panel.get("box-shadow"), "var(--shadow-card)")
        self.assertNotIn("border-top", panel)

    def test_no_rule_recolours_the_panel_or_the_card_by_role(self):
        for text, _ in self.all_rules:
            with self.subTest(selector=text):
                self.assertNotIn(".city-panel[data-role", text)
                self.assertNotIn(".city-card[data-role", text)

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

    def test_the_select_is_a_32px_popup_button_208px_wide(self):
        self.assert_declares(
            ".city-form select",
            {
                "-webkit-appearance": "none",
                "appearance": "none",
                "min-width": "208px",
                "border": "1px solid var(--color-border)",
                "border-radius": "var(--radius-control)",
                "height": "32px",
                "background-color": "var(--color-surface)",
                "box-shadow": "var(--shadow-control)",
            },
        )
        self.assert_declares(".city-form select:hover", {"border-color": "var(--color-text-muted)"})

    def test_the_label_select_and_button_sit_on_one_line(self):
        self.assert_declares(".city-form", {"align-items": "center"})
        self.assert_declares(".city-field", {"flex-direction": "row", "align-items": "center"})

    def test_the_primary_button_is_system_blue_with_white_text(self):
        self.assert_declares(
            ".button-primary",
            {
                "background": (
                    "var(--color-system-blue) linear-gradient(180deg, "
                    "var(--color-system-blue-light), var(--color-system-blue))"
                ),
                "box-shadow": "var(--shadow-button)",
                "color": "var(--color-surface)",
                "border-radius": "var(--radius-control)",
                "height": "32px",
            },
        )

    def test_the_primary_button_turns_strong_blue_on_hover_and_press(self):
        for selector in (".button-primary:hover", ".button-primary:active"):
            self.assert_declares(selector, {"background": "var(--color-system-blue-strong)"})

    def test_the_empty_state_is_a_white_card(self):
        self.assert_declares(
            ".empty-state",
            {
                "max-width": "640px",
                "box-sizing": "border-box",
                "padding": "var(--space-lg)",
                "border": "1px solid var(--color-border)",
                "border-radius": "var(--radius-card)",
                "background": "var(--color-surface)",
                "box-shadow": "var(--shadow-card)",
            },
        )

    def test_the_table_container_is_a_white_card_up_to_960px(self):
        self.assert_declares(
            ".table-wrap",
            {
                "max-width": "960px",
                "box-sizing": "border-box",
                "border": "1px solid var(--color-border)",
                "border-radius": "var(--radius-card)",
                "background": "var(--color-surface)",
                "box-shadow": "var(--shadow-card)",
            },
        )

    def test_the_container_clips_from_768px_and_still_scrolls_below_it(self):
        wide = self.media_rule_for("min-width: 768px", ".table-wrap")
        self.assertEqual(wide, {"overflow": "hidden"})
        narrow = self.media_rule_for("max-width: 767px", ".table-wrap")
        self.assertEqual(narrow, {"overflow-x": "auto"})

    def test_the_caption_header_line_and_row_stripes(self):
        """NSTableView look: one hairline under the header, no row lines, even rows striped."""
        self.assert_declares(
            ".data-table caption",
            {
                "padding": "var(--space-smd) var(--space-md) var(--space-sm)",
                "font-size": "var(--text-subhead)",
                "color": "var(--color-text-muted)",
            },
        )
        self.assert_declares(
            ".data-table th",
            {
                "border-bottom": "1px solid var(--color-hairline)",
                "background": "var(--color-surface)",
                "font-size": "var(--text-footnote)",
                "color": "var(--color-text-muted)",
            },
        )
        self.assert_declares(".data-table td", {"border-bottom": "0", "height": "40px"})
        self.assertNotIn("font-size", self.rule_for(".data-table td"))  # cells stay 16px body
        self.assert_declares(
            ".data-table tbody tr:nth-child(even) td", {"background": "var(--color-row-stripe)"}
        )


# Owner decision 1: secondary text may be 13 to 15px; these are the only rules that use the two
# small sizes, each with exactly this token. Everything else is 16px or larger.
SECONDARY_TEXT = {
    ".reasons": "var(--text-subhead)",
    ".reasons-label": "var(--text-footnote)",
    ".city-link > .estimate-label": "var(--text-footnote)",
    ".data-table caption": "var(--text-subhead)",
    ".data-table th": "var(--text-footnote)",
}
PRIMARY_SIZES = {
    "--text-body": "16px",
    "--text-heading": "17px",
    "--text-name": "19px",
    "--text-display": "20px",
    "--text-title": "22px",
    "--text-headline": "44px",
}


class TypeFloorRuleTests(StylesheetTestCase):
    """UI-02 and owner decision 1: primary text is at least 16px; footnotes, captions, table
    headers and reasons are the only text allowed at 13 or 14px."""

    def test_the_small_sizes_are_used_only_by_secondary_text(self):
        users = {}
        for text, body in self.all_rules:
            size = declarations(body).get("font-size", "")
            if size in ("var(--text-footnote)", "var(--text-subhead)"):
                users[text] = size
        self.assertEqual(users, SECONDARY_TEXT)

    def test_every_other_size_token_is_16px_or_more(self):
        root = self.rule_for(":root")
        sizes = {name: value for name, value in root.items() if name.startswith("--text-")}
        self.assertEqual(
            sizes,
            {**PRIMARY_SIZES, "--text-footnote": "13px", "--text-subhead": "14px"},
        )
        for name, value in PRIMARY_SIZES.items():
            with self.subTest(token=name):
                self.assertGreaterEqual(int(value.rstrip("px")), 16)

    def test_every_font_size_is_a_text_token(self):
        for text, body in self.all_rules:
            size = declarations(body).get("font-size")
            if size is not None:
                with self.subTest(selector=text):
                    self.assertRegex(size, r"^var\(--text-[a-z]+\)$")
