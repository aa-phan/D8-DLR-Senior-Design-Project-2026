"""Source checks on detail.js: the automated half of DATA-07 and the UI-SPEC interaction rules.

The same forbidden-token table as the shared script's guard (imported, not copied, so the two
can never drift apart), plus the checks that are specific to the refresh script: it never
composes wording, its lifecycle constants match the shared script's, and it never replaces the
Technical-details element. The script is read as text, so a forbidden construct fails even inside
a comment: the script keeps its comments free of these words on purpose.
"""

import re
from pathlib import Path

from django.test import SimpleTestCase

from dlrcore.tests.test_script_static import FORBIDDEN

SCRIPT = Path(__file__).resolve().parents[1] / "static" / "citydetail" / "detail.js"

REQUIRED = (
    "performance.now",
    "textContent",
    "AbortController",
    "visibilitychange",
    "pageshow",
    "DOMParser",
    "replaceChildren",
)

# The script stays small and plain. Phase 2 adds the history and outlook fragment swap (as the
# shared guard's cap did for live.js), so the cap moves from 20,000 to 24,000 bytes.
MAX_BYTES = 24 * 1000


def code_of(source):
    """The script with block and line comments removed (only code and string literals remain)."""
    code = re.sub(r"/\*.*?\*/", "", source, flags=re.S)
    return re.sub(r"(?m)^\s*//.*$", "", code)


class DetailScriptSourceTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.source = SCRIPT.read_text(encoding="utf-8")
        cls.code = code_of(cls.source)

    def test_the_script_exists_and_is_not_empty(self):
        self.assertTrue(SCRIPT.is_file())
        self.assertGreater(len(self.source), 1000)

    def test_the_forbidden_table_is_the_shared_one(self):
        # Guard against the import silently becoming an empty table.
        for token in (
            r"\bDate\b",
            "innerHTML",
            "location.reload",
            "scrollTo",
            r"\.focus\(",
            "setInterval",
            "localStorage",
            "rating_amps",
            "static_rating_amps",
            r"\balert\(",
            r"\bconfirm\(",
            r"\bprompt\(",
            "new Audio",
        ):
            with self.subTest(token=token):
                self.assertIn(token, FORBIDDEN)

    def test_forbidden_tokens_are_absent(self):
        for pattern, reason in FORBIDDEN.items():
            with self.subTest(token=pattern):
                match = re.search(pattern, self.source)
                self.assertIsNone(match, f"detail.js contains {pattern!r}: {reason}")

    def test_required_tokens_are_present(self):
        for token in REQUIRED:
            with self.subTest(token=token):
                self.assertIn(token, self.source)

    def test_the_script_is_small(self):
        self.assertLess(len(SCRIPT.read_bytes()), MAX_BYTES)

    def test_the_plan_acceptance_tokens_are_all_absent(self):
        # The plan's own grep: no setInterval, innerHTML, new Date or localStorage anywhere.
        for token in ("setInterval", "innerHTML", "new Date", "localStorage"):
            with self.subTest(token=token):
                self.assertNotIn(token, self.source)

    def test_the_refresh_abort_is_at_most_10_s(self):
        match = re.search(r"\bABORT_MS\s*=\s*(\d+)\s*;", self.source)
        self.assertIsNotNone(match, "detail.js must define ABORT_MS as a number of milliseconds")
        self.assertLessEqual(int(match.group(1)), 10000)

    def test_the_poll_floor_is_60_s_and_the_default_is_120_s(self):
        floor = re.search(r"\bMIN_REFRESH_S\s*=\s*(\d+)\s*;", self.source)
        default = re.search(r"\bDEFAULT_REFRESH_S\s*=\s*(\d+)\s*;", self.source)
        self.assertIsNotNone(floor)
        self.assertIsNotNone(default)
        self.assertEqual(int(floor.group(1)), 60)
        self.assertEqual(int(default.group(1)), 120)

    def test_polling_is_a_chained_timer_that_never_runs_while_hidden(self):
        match = re.search(r"function schedule\(\) \{(.*?)\n  \}\n", self.source, re.S)
        self.assertIsNotNone(match, "schedule() not found")
        body = match.group(1)
        self.assertIn("setTimeout", body)
        self.assertIn("visibilityState === 'hidden'", body)
        self.assertIn("MIN_REFRESH_S", body)

    def test_one_request_at_a_time(self):
        match = re.search(r"function fetchOnce\(\) \{(.*?)\n  \}\n", self.source, re.S)
        self.assertIsNotNone(match, "fetchOnce() not found")
        body = match.group(1)
        self.assertRegex(body, r"if \(inFlight\) \{\s*return inFlight;")
        self.assertIn("signal: controller.signal", body)
        self.assertIn("'same-origin'", body)
        self.assertIn("'no-store'", body)

    def test_the_failure_handler_never_throws(self):
        match = re.search(r"\.catch\(function \(\) \{(.*?)\}\)\.then", self.source, re.S)
        self.assertIsNotNone(match, "the catch handler was not found")
        self.assertNotIn("throw", code_of(match.group(1)))

    def test_the_endpoint_address_comes_from_the_page_not_the_script(self):
        self.assertIn("data-detail-url", self.source)
        self.assertNotIn("/city/", self.code)
        self.assertNotIn("/data/", self.code)

    def test_the_technical_element_is_never_replaced(self):
        # Its contents are rewritten; the element is created only when the page had none.
        self.assertNotRegex(self.code, r"replaceChild\(\s*\w*details")
        self.assertNotRegex(self.code, r"details\.(remove|parentNode)")
        self.assertNotRegex(self.code, r"\.(open|removeAttribute\('open'\))")
        self.assertNotIn("setAttribute('open'", self.code)

    def test_the_fragment_swap_refuses_unsafe_markup_before_touching_the_page(self):
        # UI-SPEC Open Item 2: script, iframe, object, embed, on* attributes and javascript: URLs.
        for token in ("'script'", "'iframe'", "'object'", "'embed'", "indexOf('on') === 0", "javascript:"):
            with self.subTest(token=token):
                self.assertIn(token, self.code)
        # The markup is parsed into an inert document and imported; it is never assigned as text
        # to a live element.
        self.assertIn("parseFromString", self.code)
        self.assertIn("importNode", self.code)

    def test_only_the_children_of_the_body_regions_are_replaced(self):
        # The section, the window switch and the Show as table element are never replaced.
        self.assertEqual(self.code.count("replaceChildren("), 1)
        for pattern in (r"replaceWith\(", r"replaceChild\(", r"\.remove\(\)", r"\.after\(", r"\.before\("):
            with self.subTest(pattern=pattern):
                self.assertIsNone(re.search(pattern, self.code))
        for selector in ("[data-history-body]", "[data-history-tables]", "[data-outlook-body]"):
            with self.subTest(selector=selector):
                self.assertIn(selector, self.code)

    def test_the_script_announces_the_swap_to_the_chart_script(self):
        self.assertIn("citydetail:history-swapped", self.code)
        self.assertIn("dispatchEvent", self.code)

    def test_the_script_holds_no_state_wording(self):
        for words in (
            "Data late",
            "Use normal rating",
            "Weather-based",
            "Normal rating in use",
            "Below normal",
            "Data unavailable",
            "Loading",
            "Current until",
            "Provisional",
            "Model estimate",
            "Details for",
            "Details as of",
            "Details unavailable",
            "No weather reading",
            "No data",
            "Next hour",
            "above normal",
            "below normal",
        ):
            with self.subTest(words=words):
                self.assertNotIn(words, self.code)

    def test_the_script_composes_no_number_or_unit(self):
        # It never formats a number: no unit strings, no rounding, no percent sign in code.
        for pattern in (r"\bmph\b", r"W/m", "toFixed", "Math.round", "Math.floor", "%", r"°"):
            with self.subTest(pattern=pattern):
                self.assertIsNone(re.search(pattern, self.code))

    def test_the_script_only_writes_text_and_attributes(self):
        for pattern in (r"\.style\b", r"classList", r"\.animate\(", "transition", "requestAnimationFrame"):
            with self.subTest(pattern=pattern):
                self.assertIsNone(re.search(pattern, self.code))
