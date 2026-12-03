"""Chart colour pairs and the detail stylesheet's token-only rule (plan 02-04, UI-05, UI-11, D-16).

The history chart paints with existing tokens only; this file pins the pairs it uses to the
contrast the UI-SPEC promises, and keeps ``detail.css`` free of hex values, new custom properties
and motion. The helpers come from the foundation's own contrast guard.
"""

import re
from pathlib import Path

from django.test import SimpleTestCase

from dlrcore.tests.test_contrast import contrast_ratio, root_colours

DETAIL_CSS = Path(__file__).resolve().parent.parent / "static" / "citydetail" / "detail.css"

# (foreground token, background token, minimum ratio)
CHART_PAIRS = (
    ("--info-edge", "--color-surface", 3.0),
    ("--caution-edge", "--color-surface", 3.0),
    ("--neutral-edge", "--color-surface", 3.0),
    ("--color-text-muted", "--color-surface", 3.0),
    ("--color-border", "--color-surface", 3.0),
    ("--color-system-blue", "--color-surface", 3.0),
    ("--neutral-edge", "--neutral-bg", 3.0),
    ("--color-border", "--neutral-bg", 3.0),
    ("--color-border", "--color-page", 3.0),
    ("--caution-text", "--caution-bg", 4.5),
    ("--color-text", "--color-track", 4.5),
)


class ChartContrastTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.colours = root_colours()

    def test_every_chart_pair_meets_its_minimum(self):
        for foreground, background, minimum in CHART_PAIRS:
            with self.subTest(pair=f"{foreground} on {background}"):
                ratio = contrast_ratio(self.colours[foreground], self.colours[background])
                self.assertGreaterEqual(ratio, minimum, f"{ratio:.2f} is below {minimum}")


class DetailStylesheetTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.source = re.sub(r"/\*.*?\*/", "", DETAIL_CSS.read_text(encoding="utf-8"), flags=re.S)

    def test_no_hex_colour_literal(self):
        self.assertEqual(re.findall(r"#[0-9A-Fa-f]{3,8}\b", self.source), [])

    def test_no_custom_property_is_declared(self):
        self.assertEqual(re.findall(r"(?:^|[;{\s])(--[\w-]+)\s*:", self.source), [])

    def test_nothing_transitions_or_animates(self):
        for word in ("transition", "animation", "@keyframes"):
            with self.subTest(word=word):
                self.assertNotIn(word, self.source)


class HistoryStylesheetTests(SimpleTestCase):
    """The history rules the UI-SPEC locks (layout, paint, tooltip show rules)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.source = re.sub(r"/\*.*?\*/", "", DETAIL_CSS.read_text(encoding="utf-8"), flags=re.S)

    def rules(self, selector):
        """The declaration bodies of every rule whose selector list holds ``selector``."""
        found = []
        for chunk, body in re.findall(r"([^{}]+)\{([^{}]*)\}", self.source):
            if selector in [part.strip() for part in chunk.split(",")]:
                found.append(body)
        return " ".join(found)

    def test_the_column_is_960_wide_and_phase_one_children_keep_640(self):
        self.assertIn("max-width: 960px", self.rules(".detail-column"))
        self.assertIn("max-width: 640px", self.rules(".detail-column > *"))
        both = self.rules('.detail-column > [data-detail-section="history"]')
        self.assertIn("max-width: none", both)
        self.assertIn('.detail-column > [data-detail-section="outlook"]', self.source)

    def test_the_hit_rectangle_is_transparent_and_takes_pointer_events(self):
        body = self.rules(".point-hit")
        self.assertIn("fill: transparent", body)
        self.assertIn("pointer-events: all", body)

    def test_tooltip_ring_dot_and_crosshair_are_hidden_until_hover_or_focus(self):
        for part in (".point-cross", ".point-ring", ".point-dot", "[data-tip]"):
            with self.subTest(part=part):
                self.assertIn("display: none", self.rules(part))
        shown = self.rules("[data-point]:hover [data-tip]")
        self.assertIn("display:", shown)
        self.assertIn("[data-point]:focus [data-tip]", self.source)

    def test_a_hovered_chart_hides_a_focused_points_tooltip(self):
        self.assertIn(":has([data-point]:hover)", self.source)
        rule = self.rules(
            ".history-chart:has([data-point]:hover) [data-point]:focus:not(:hover) [data-tip]"
        )
        self.assertIn("display: none", rule)

    def test_the_focus_ring_circle_is_the_visible_focus_indicator(self):
        self.assertIn("outline: none", self.rules("[data-point]:focus"))
        self.assertIn("var(--color-system-blue)", self.rules(".point-ring"))

    def test_the_switch_track_and_segments_use_the_locked_sizes(self):
        track = self.rules(".window-switch")
        self.assertIn("height: 40px", track)
        self.assertIn("var(--color-track)", track)
        segment = self.rules(".window-switch a")
        self.assertIn("height: 32px", segment)
        self.assertIn("min-width: 120px", segment)

    def test_the_body_states_hold_the_locked_heights(self):
        self.assertIn("min-height: 480px", self.rules(".history-state"))
        self.assertIn("height: 312px", self.rules(".history-state .placeholder-bar"))
        self.assertIn("max-height: 400px", self.rules(".table-scroll"))
        self.assertIn("min-height: 40px", self.rules(".history-head"))
