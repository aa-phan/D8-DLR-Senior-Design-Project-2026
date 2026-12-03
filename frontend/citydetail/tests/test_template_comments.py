"""No template comment text reaches the page or the refresh endpoint.

Django's single-brace comment form is a comment only on one line; a multi-line one prints as page
text (it did, in every Phase 1 section). Every state the other guards use is rendered here.
"""

import re
from pathlib import Path

from django.test import TestCase

from citydetail.tests.test_wording import detail_get, fragments_of, new_section_states

TEMPLATES = Path(__file__).resolve().parent.parent / "templates"
LEAK = re.compile(r"\{#|#\}|\{%\s*(end)?comment")


class TemplateCommentTests(TestCase):
    def test_no_multi_line_single_brace_comment_in_any_template(self):
        for path in TEMPLATES.rglob("*.html"):
            for body in re.findall(r"\{#([\s\S]*?)#\}", path.read_text(encoding="utf-8")):
                self.assertNotIn("\n", body, f"{path.name}: multi-line {{# #}} comment prints as text")

    def test_no_comment_text_on_the_page_in_any_state(self):
        for label, kwargs in new_section_states():
            with self.subTest(label):
                html = detail_get(self.client, **kwargs).content.decode()
                self.assertIsNone(LEAK.search(html), label)

    def test_no_comment_text_in_any_endpoint_fragment(self):
        from citydetail.tests.test_endpoint import data_get

        for label, kwargs in new_section_states():
            with self.subTest(label):
                for name, markup in fragments_of(data_get(self.client, **kwargs).json()):
                    self.assertIsNone(LEAK.search(markup), f"{label} {name}")
