"""UI-05: an automated contrast check over the real :root tokens of the shared stylesheet.

The check reads frontend/homepage/static/css/style.css, takes the custom properties of the
:root rule whose value is a six-digit hex colour, and measures every pairing the pages use by
the WCAG 2.1 formula. Text pairs must reach 4.5 to 1. Non-text pairs (status edges and icons,
the border, the D-11 hover border, the focus ring) must reach 3 to 1.

A pairing names its tokens, and a token missing from :root fails the run instead of being
skipped, so a renamed token cannot pass by disappearing. The thresholds are asserted, not the
ratios measured at planning time.
"""

import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

TEXT_MINIMUM = 4.5
NON_TEXT_MINIMUM = 3.0

ROLES = ("info", "neutral", "caution", "error")
TINTS = tuple(f"--{role}-bg" for role in ROLES)

# Text pairs: (foreground token, background token). Minimum 4.5 to 1.
TEXT_PAIRS = (
    *((f"--{role}-text", f"--{role}-bg") for role in ROLES),
    ("--color-text", "--color-surface"),
    ("--color-text", "--color-page"),
    ("--color-text-muted", "--color-surface"),
    ("--color-text-muted", "--color-page"),
    ("--color-accent", "--color-surface"),
    ("--color-accent", "--color-page"),
    ("--color-surface", "--color-accent"),  # button text on the accent fill
    # Phase 4 (UI-SPEC): white button text on the system-blue fills.
    ("--color-surface", "--color-system-blue"),
    ("--color-surface", "--color-system-blue-strong"),
    # Phase 4 (UI-SPEC): nav text on the segmented-navigation track.
    ("--color-text", "--neutral-bg"),
    ("--color-accent", "--neutral-bg"),
)

# Non-text pairs: (foreground token, background token). Minimum 3 to 1.
NON_TEXT_PAIRS = (
    *((f"--{role}-edge", f"--{role}-bg") for role in ROLES),
    # The D-09 band on a white card.
    ("--info-edge", "--color-surface"),
    ("--neutral-edge", "--color-surface"),
    ("--caution-edge", "--color-surface"),
    # The border and the D-11 hover border (the text colour) on white and on the page.
    ("--color-border", "--color-surface"),
    ("--color-border", "--color-page"),
    ("--color-text", "--color-surface"),
    ("--color-text", "--color-page"),
    # The focus ring (the accent) against the surfaces and every tint.
    ("--color-accent", "--color-surface"),
    ("--color-accent", "--color-page"),
    *(("--color-accent", tint) for tint in TINTS),
    # Phase 4 (UI-SPEC): the system-blue focus ring against the surfaces and every tint.
    ("--color-system-blue", "--color-surface"),
    ("--color-system-blue", "--color-page"),
    *(("--color-system-blue", tint) for tint in TINTS),
    # Phase 4 (UI-SPEC): the selected segment's edge against the nav track.
    ("--color-border", "--neutral-bg"),
)


def relative_luminance(hex_colour):
    """WCAG 2.1 relative luminance of ``#RRGGBB``."""
    digits = hex_colour.lstrip("#")
    channels = []
    for start in (0, 2, 4):
        value = int(digits[start:start + 2], 16) / 255
        if value <= 0.04045:
            channels.append(value / 12.92)
        else:
            channels.append(((value + 0.055) / 1.055) ** 2.4)
    red, green, blue = channels
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast_ratio(first, second):
    """WCAG 2.1 contrast ratio of two ``#RRGGBB`` colours, always at least 1."""
    lighter, darker = sorted(
        (relative_luminance(first), relative_luminance(second)), reverse=True
    )
    return (lighter + 0.05) / (darker + 0.05)


def root_colours():
    """Every hex colour custom property declared by the :root rule of style.css."""
    path = Path(settings.BASE_DIR) / "homepage" / "static" / "css" / "style.css"
    source = re.sub(r"/\*.*?\*/", "", path.read_text(), flags=re.S)
    colours = {}
    for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", source):
        if ":root" not in [part.strip() for part in selector.split(",")]:
            continue
        for chunk in body.split(";"):
            if ":" not in chunk:
                continue
            name, value = chunk.split(":", 1)
            name, value = name.strip(), value.strip()
            if name.startswith("--") and re.fullmatch(r"#[0-9A-Fa-f]{6}", value):
                colours[name] = value
    return colours


class ContrastTests(SimpleTestCase):
    """UI-05: every colour pairing the overview and its neighbours use is readable."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.colours = root_colours()

    def check_pairs(self, pairs, minimum):
        for foreground, background in pairs:
            with self.subTest(foreground=foreground, background=background):
                self.assertIn(foreground, self.colours, f"{foreground} is not in :root")
                self.assertIn(background, self.colours, f"{background} is not in :root")
                ratio = contrast_ratio(self.colours[foreground], self.colours[background])
                self.assertGreaterEqual(
                    ratio,
                    minimum,
                    f"{foreground} {self.colours[foreground]} on {background} "
                    f"{self.colours[background]} is {ratio:.2f} to 1, needs {minimum} to 1",
                )

    def test_text_pairs_reach_4_5_to_1(self):
        self.check_pairs(TEXT_PAIRS, TEXT_MINIMUM)

    def test_non_text_pairs_reach_3_to_1(self):
        self.check_pairs(NON_TEXT_PAIRS, NON_TEXT_MINIMUM)

    def test_every_named_token_is_in_root(self):
        named = {token for pair in TEXT_PAIRS + NON_TEXT_PAIRS for token in pair}
        self.assertTrue(named)
        for token in sorted(named):
            with self.subTest(token=token):
                self.assertIn(token, self.colours, f"{token} is not a hex colour in :root")

    def test_the_formula(self):
        self.assertAlmostEqual(contrast_ratio("#000000", "#FFFFFF"), 21.0, delta=0.01)
        self.assertAlmostEqual(contrast_ratio("#FFFFFF", "#000000"), 21.0, delta=0.01)
        self.assertAlmostEqual(contrast_ratio("#7C8696", "#7C8696"), 1.0, delta=0.0001)
