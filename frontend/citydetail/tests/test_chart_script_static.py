"""Source checks on chart.js: the window switch, the roving keyboard reading and the swap follow-up.

The same forbidden-token table as the other two scripts (imported, not copied), with exactly one
exception: chart.js may call the focus method once, inside ``moveTo``, and only the key handler
``onKeydown`` may call ``moveTo`` (owner decision OI-1, D-18). The script makes no request and
starts no timer: the refresh script owns both. It is read as text, so a forbidden construct fails
even inside a comment.
"""

import re
from pathlib import Path

from django.test import SimpleTestCase

from dlrcore.tests.test_script_static import FORBIDDEN

SCRIPT = Path(__file__).resolve().parents[1] / "static" / "citydetail" / "chart.js"

FOCUS_PATTERN = r"\.focus\("

REQUIRED = (
    "replaceState",
    "aria-current",
    "data-history-window",
    "keydown",
    "citydetail:history-swapped",
)

MAX_BYTES = 8 * 1000


def function_body(source, name):
    """The text between the braces of ``function name(...) { ... }`` (brace-matched), or None."""
    match = re.search(rf"function {name}\([^)]*\)\s*\{{", source)
    if not match:
        return None
    depth = 1
    index = match.end()
    while index < len(source) and depth:
        depth += {"{": 1, "}": -1}.get(source[index], 0)
        index += 1
    return source[match.end() : index - 1]


class ChartScriptSourceTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.source = SCRIPT.read_text(encoding="utf-8")

    def test_the_script_exists_and_is_not_empty(self):
        self.assertTrue(SCRIPT.is_file())
        self.assertGreater(len(self.source), 1000)

    def test_forbidden_tokens_are_absent_except_the_one_focus_call(self):
        for pattern, reason in FORBIDDEN.items():
            if pattern == FOCUS_PATTERN:
                continue
            with self.subTest(token=pattern):
                self.assertIsNone(
                    re.search(pattern, self.source), f"chart.js contains {pattern!r}: {reason}"
                )

    def test_the_focus_call_is_the_shared_table_entry(self):
        # Guard against the exception silently excusing a differently spelled pattern.
        self.assertIn(FOCUS_PATTERN, FORBIDDEN)

    def test_exactly_one_focus_call_and_it_is_inside_move_to(self):
        self.assertEqual(len(re.findall(FOCUS_PATTERN, self.source)), 1)
        body = function_body(self.source, "moveTo")
        self.assertIsNotNone(body, "function moveTo not found")
        self.assertEqual(len(re.findall(FOCUS_PATTERN, body)), 1)

    def test_move_to_is_called_only_from_the_key_handler(self):
        handler = function_body(self.source, "onKeydown")
        self.assertIsNotNone(handler, "function onKeydown not found")
        definition = re.search(r"function moveTo\(", self.source)
        self.assertIsNotNone(definition)
        calls = [m.start() for m in re.finditer(r"\bmoveTo\(", self.source)]
        self.assertEqual(len(calls), 2, "one definition and one call expected")
        start = self.source.index(handler)
        for position in calls:
            if position == definition.start() + len("function "):
                continue
            self.assertTrue(
                start <= position < start + len(handler),
                "moveTo is called outside onKeydown",
            )

    def test_the_script_makes_no_request_and_starts_no_timer(self):
        for token in ("fetch(", "XMLHttpRequest", "setTimeout", "requestAnimationFrame", "sendBeacon"):
            with self.subTest(token=token):
                self.assertNotIn(token, self.source)

    def test_required_tokens_are_present(self):
        for token in REQUIRED:
            with self.subTest(token=token):
                self.assertIn(token, self.source)

    def test_the_script_is_small(self):
        self.assertLess(len(SCRIPT.read_bytes()), MAX_BYTES)

    def test_the_address_parameter_is_built_with_url_search_params(self):
        self.assertIn("searchParams.set('window'", self.source)
        self.assertNotRegex(self.source, r"['\"]\?window=['\"]\s*\+")

    def test_the_handled_keys_are_the_documented_ones(self):
        for key in ("ArrowLeft", "ArrowRight", "Home", "End", "Escape"):
            with self.subTest(key=key):
                self.assertIn(f"'{key}'", self.source)

    def test_the_script_holds_no_wording_or_number_formatting(self):
        for pattern in (r"toFixed", r"Math\.round", r"\bmph\b", r"W/m", "No data", "Below normal"):
            with self.subTest(pattern=pattern):
                self.assertIsNone(re.search(pattern, self.source))

    def test_the_script_never_replaces_the_disclosure(self):
        for pattern in (r"replaceWith\(", r"replaceChild", r"\.remove\(\)", "details"):
            with self.subTest(pattern=pattern):
                self.assertIsNone(re.search(pattern, self.source))
