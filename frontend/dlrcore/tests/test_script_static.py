"""Source checks on live.js: the automated half of DATA-07 and the UI-SPEC interaction rules.

The other half of DATA-07 ("no arithmetic on rating values") is code review. These tests read
the script as text, so a forbidden construct fails even inside a comment: the script keeps
its comments free of these words on purpose.
"""

import re
from pathlib import Path

from django.test import SimpleTestCase

SCRIPT = Path(__file__).resolve().parents[1] / "static" / "dlrcore" / "live.js"

# Token -> why it is forbidden.
FORBIDDEN = {
    r"\bDate\b": "reads the wall clock (D-04, FRESH-02)",
    "innerHTML": "writes markup from server strings (T-01-19)",
    "outerHTML": "writes markup from server strings (T-01-19)",
    "insertAdjacentHTML": "writes markup from server strings (T-01-19)",
    "document.write": "writes markup from server strings (T-01-19)",
    "location.reload": "UI-SPEC: refresh in place, never reload",
    "scrollTo": "UI-SPEC: never moves the scroll position",
    "scrollIntoView": "UI-SPEC: never moves the scroll position",
    r"\.focus\(": "UI-SPEC: never moves focus",
    "setInterval": "a chained timer never overlaps (DATA-05)",
    "localStorage": "keeps no state outside the page",
    "sessionStorage": "keeps no state outside the page",
    r"eval\(": "runs text as code (T-01-19)",
    "new Function": "runs text as code (T-01-19)",
    "rating_amps": "no arithmetic on rating values (DATA-07)",
    "static_rating_amps": "no arithmetic on rating values (DATA-07)",
    r"\balert\(": "no pop-up on a state change (UI-12)",
    r"\bconfirm\(": "no pop-up on a state change (UI-12)",
    r"\bprompt\(": "no pop-up on a state change (UI-12)",
    "new Audio": "no sound on a state change (UI-12)",
}

REQUIRED = (
    "performance.now",
    "textContent",
    "AbortController",
    "visibilitychange",
    "pageshow",
    "renderSummary",
    "summaryLines",
)

# Phase 2 adds the summary recount and the overview card slots; it is still a small plain script.
MAX_BYTES = 26 * 1000


class LiveScriptSourceTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.source = SCRIPT.read_text(encoding="utf-8")

    def test_the_script_exists_and_is_not_empty(self):
        self.assertTrue(SCRIPT.is_file())
        self.assertGreater(len(self.source), 1000)

    def test_forbidden_tokens_are_absent(self):
        for pattern, reason in FORBIDDEN.items():
            with self.subTest(token=pattern):
                match = re.search(pattern, self.source)
                self.assertIsNone(match, f"live.js contains {pattern!r}: {reason}")

    def test_required_tokens_are_present(self):
        for token in REQUIRED:
            with self.subTest(token=token):
                self.assertIn(token, self.source)

    def test_the_script_is_small(self):
        self.assertLess(len(SCRIPT.read_bytes()), MAX_BYTES)

    def test_ui_18_the_refresh_abort_is_at_most_10_s(self):
        # UI-18: a refresh shows its values or an explicit state within 10 seconds.
        match = re.search(r"\bABORT_MS\s*=\s*(\d+)\s*;", self.source)
        self.assertIsNotNone(match, "live.js must define ABORT_MS as a number of milliseconds")
        self.assertLessEqual(int(match.group(1)), 10000)

    def test_the_tick_timer_reschedules_in_a_finally_block(self):
        # FRESH-02, WR-02: a tick that throws must not end the ticker.
        match = re.search(r"function scheduleTick\(\) \{(.*?)\n  \}\n", self.source, re.S)
        self.assertIsNotNone(match, "scheduleTick not found")
        self.assertRegex(match.group(1), r"finally\s*\{\s*scheduleTick\(\)")

    def test_banner_copy_is_cloned_from_server_templates(self):
        # The script holds template ids, never the banner sentences themselves.
        self.assertIn("dlr-banner-server", self.source)
        self.assertNotIn("Can't reach", self.source)
        self.assertNotIn("Ratings below", self.source)

    def test_the_script_holds_no_state_wording(self):
        # Comments are not shipped wording; only code and string literals count here.
        code = re.sub(r"/\*.*?\*/", "", self.source, flags=re.S)
        code = re.sub(r"(?m)^\s*//.*$", "", code)
        for words in ("Data late", "Use normal rating", "Weather-based", "Normal rating in use",
                      "Below normal", "Data unavailable", "Loading",
                      "Current until", "Provisional", "Model estimate"):
            with self.subTest(words=words):
                self.assertNotIn(words, code)
