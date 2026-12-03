"""The loading shell: every section waits with a placeholder, none says "Details unavailable".

The unavailable sentence is for a detail read that really failed after the card loaded. While the
card itself is still loading (timed out with nothing cached), the four Phase 1 sections show the
same placeholder bar the history and outlook sections show, and Technical details stays a
disclosure, so its Day-ahead group is reachable once data arrives (deferred item 6, UI-SPEC E6).
"""

from django.test import TestCase

from citydetail.tests.fixtures import _fake_day_ahead, _fake_history, _fake_newest, _fake_status
from citydetail.tests.test_wording import detail_get

# The start of views._SECTION_UNAVAILABLE, before the apostrophe the template escapes.
UNAVAILABLE = "Details unavailable right now"

FAILED = dict(never_had_data=True, db_ok=False, timed_out=True)


def _section(html, name):
    start = html.index(f'data-detail-section="{name}"')
    return html[start : html.index("</section>", start)]


class LoadingShellTests(TestCase):
    def get(self, card_error):
        return detail_get(
            self.client,
            card_error=card_error,
            newest=_fake_newest(row=None, never_had_data=True, timed_out=True),
            history=_fake_history(**FAILED),
            upcoming=_fake_day_ahead(**FAILED),
            status=_fake_status(**FAILED),
        ).content.decode()

    def test_loading_sections_show_a_placeholder_not_the_unavailable_sentence(self):
        html = self.get("timeout")
        self.assertNotIn(UNAVAILABLE, html)
        for name in ("drivers", "forecast", "about", "technical"):
            with self.subTest(name):
                section = _section(html, name)
                self.assertIn('class="section-loading" aria-busy="true"', section)
                self.assertIn("placeholder-bar", section)

    def test_loading_technical_details_is_a_closed_disclosure(self):
        section = _section(self.get("timeout"), "technical")
        self.assertIn('<details class="technical">', section)
        self.assertIn("<summary>Technical details</summary>", section)

    def test_a_failed_detail_read_after_the_card_loaded_still_says_unavailable(self):
        html = detail_get(
            self.client, newest=_fake_newest(row=None, never_had_data=True)
        ).content.decode()
        self.assertIn(UNAVAILABLE, html)
        self.assertNotIn("section-loading", html)
