"""D-09 value-match checker: the fixture twin and the negative controls.

``ValueMatchTwinTests`` (browser tag) renders fixture rows through a live server and asks
``valuematch.run_value_match`` to compare every displayed value with the oracle; a twin that
reports zero mismatches and zero unclaimed slots is what keeps the live command from rotting.
``ValueMatchNegativeControlTests`` (no browser) proves the comparer can fail.

Run the twin with ``manage.py test dlrcore.tests.test_valuematch --tag browser``.
"""

from django.test import tag

from . import valuematch as vm
from .fixtures import rows_all_states
from .test_live_browser import START, LiveTestCase


def answering(latest, day_ahead):
    """A ``supabase.fetch`` replacement that answers by table name, like the real database."""

    def fetch(table, params=None):
        if table == "latest_rating":
            return list(latest)
        if table == "day_ahead_upcoming":
            return list(day_ahead)
        raise AssertionError(f"unexpected table {table}")

    return fetch


def failures(results):
    """Every result that is not a MATCH, as lines for a failure message."""
    return "\n".join(
        f"{r.verdict} {r.page} {r.city} {r.field}: shown {r.displayed!r}, expected {r.expected!r}"
        for r in results
        if r.verdict != vm.MATCH
    )


@tag("browser")
class ValueMatchTwinTests(LiveTestCase):
    """The driver against fixture rows, in headless Chromium under the fake clock."""

    def run_match(self, latest, day_ahead=(), **options):
        self.stub_fetch()
        self.fetch.side_effect = answering(latest, day_ahead)
        return vm.run_value_match(
            self.live_server_url, self._browser, latest, day_ahead, clock_utc=START, **options
        )

    def assert_clean(self, results, minimum=1):
        """Zero MISMATCH, zero UNCLAIMED and nothing INDETERMINATE, with enough fields checked."""
        self.assertGreaterEqual(len(results), minimum, "too few fields were checked")
        bad = [r for r in results if r.verdict != vm.MATCH]
        self.assertEqual(bad, [], "non-MATCH results:\n" + failures(results))

    def find(self, results, city, field, page="overview"):
        found = [r for r in results if r.city == city and r.field == field and r.page == page]
        self.assertEqual(len(found), 1, f"{page} {city} {field}: {found}")
        return found[0]

    def test_overview_fixture_a_matches(self):
        """Tracer: fixture A on the overview, every field claimed and matching."""
        results = self.run_match(rows_all_states())
        overview = [r for r in results if r.page == "overview"]
        self.assert_clean(overview, minimum=30)
        late = {
            field: self.find(results, "EL_PASO", field)
            for field in ("label", "headline", "amps", "age")
        }
        self.assertEqual(late["label"].displayed, "Data late")
        self.assertEqual(late["headline"].displayed, "Use normal rating")
        self.assertEqual(late["amps"].displayed, "1,825 A per wire")
        self.assertTrue(late["age"].displayed.startswith("Last updated 1 h 3"))
        for result in late.values():
            self.assertEqual(result.verdict, vm.MATCH)
