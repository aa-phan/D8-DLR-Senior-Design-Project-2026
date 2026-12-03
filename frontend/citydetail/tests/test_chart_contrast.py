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
