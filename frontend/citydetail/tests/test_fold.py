"""The folded reading sections: markup on the page, the swap path, and the wide-window script."""

from pathlib import Path

from django.test import TestCase

from citydetail.tests.test_wording import detail_get

STATIC = Path(__file__).resolve().parent.parent / "static" / "citydetail"
SECTIONS = ("drivers", "forecast", "about")


def _section(html, name):
    start = html.index(f'data-detail-section="{name}"')
    return html[start : html.index("</section>", start)]


class FoldMarkupTests(TestCase):
    def test_each_reading_section_is_an_open_disclosure_headed_by_its_heading(self):
        html = detail_get(self.client).content.decode()
        for name in SECTIONS:
            with self.subTest(name):
                section = _section(html, name)
                self.assertIn('<details class="fold" data-fold open>', section)
                self.assertIn(f'<summary class="fold-summary"><h2 id="{name}-heading">', section)
                # The time line lives inside the fold, so a closed fold shows only its heading.
                self.assertGreater(section.index("details-time"), section.index("<details"))

    def test_technical_details_is_not_a_fold(self):
        self.assertNotIn("data-fold", _section(detail_get(self.client).content.decode(), "technical"))

    def test_the_fold_script_is_loaded_on_a_city_page(self):
        self.assertIn("citydetail/fold.js", detail_get(self.client).content.decode())


class FoldScriptTests(TestCase):
    code = (STATIC / "fold.js").read_text(encoding="utf-8")

    def test_it_only_closes_folds_on_a_wide_window(self):
        self.assertIn("(min-width: 1600px)", self.code)
        self.assertIn("details[data-fold]", self.code)
        self.assertIn("fold.open = false", self.code)

    def test_it_makes_no_requests_and_sets_no_timers(self):
        for token in ("fetch", "XMLHttpRequest", "setTimeout", "setInterval", "innerHTML", "localStorage"):
            with self.subTest(token=token):
                self.assertNotIn(token, self.code)
