"""D-09 value-match checker: the fixture twin and the negative controls.

``ValueMatchTwinTests`` (browser tag) renders fixture rows through a live server and asks
``valuematch.run_value_match`` to compare every displayed value with the oracle; a twin that
reports zero mismatches and zero unclaimed slots is what keeps the live command from rotting.
``ValueMatchOracleTests`` and ``ValueMatchNegativeControlTests`` (no browser) check the oracle
against the requirement text and prove the comparer can fail.

Run the twin with ``manage.py test dlrcore.tests.test_valuematch --tag browser``.
"""

import json
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from django.test import SimpleTestCase, tag

from dlrcore.supabase import UpstreamError

from . import valuematch as vm
from .fixtures import (
    CITY_KEYS,
    day_ahead_row,
    row,
    rows_all_four,
    rows_all_states,
    rows_three_cities,
)
from .test_live_browser import START, LiveTestCase

TESTS = Path(__file__).resolve().parent
SUMMARY_VECTORS = json.loads((TESTS / "summary_vectors.json").read_text(encoding="utf-8"))
AGE_VECTORS = json.loads((TESTS / "age_phrase_vectors.json").read_text(encoding="utf-8"))
AUSTIN = "AUSTIN"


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


def in_minutes(minutes):
    """An ISO valid time that many minutes after the fake clock's start."""
    return (START + timedelta(minutes=minutes)).isoformat()


def day_ahead_fixture():
    """Day-ahead rows exercising the Forecast rules.

    Austin has one used-up row (lead 0) and five upcoming rows, so the four-row limit and the
    dropped row both show. Corpus Christi spans minutes, hours and days. Midland has one row.
    El Paso has none, so its page shows the empty sentence.
    """
    austin = [day_ahead_row("AUSTIN", in_minutes(0), 1900, lead_minutes=0)]
    austin += [
        day_ahead_row("AUSTIN", in_minutes(lead), 2000 + 10 * number, lead_minutes=lead)
        for number, lead in enumerate((45, 105, 165, 225, 285))
    ]
    corpus = [
        day_ahead_row("CORPUS_CHRISTI", in_minutes(lead), 1500 + number, lead_minutes=lead,
                      low=1400, high=1700)
        for number, lead in enumerate((59, 390, 1500, 1620))
    ]
    midland = [day_ahead_row("MIDLAND", in_minutes(120), 1825, lead_minutes=120)]
    return austin + corpus + midland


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
        bad = [r for r in results if r.verdict != vm.MATCH]
        self.assertEqual(bad, [], "non-MATCH results:\n" + failures(results))
        self.assertGreaterEqual(len(results), minimum, "too few fields were checked")

    def find(self, results, city, field, page="overview"):
        found = [r for r in results if r.city == city and r.field == field and r.page == page]
        self.assertEqual(len(found), 1, f"{page} {city} {field}: {found}")
        return found[0]

    def open_overview(self):
        """Open ``/`` under the fake clock; returns the page and the monotonic time before goto."""
        page = self.new_page()
        page.clock.install(time=START)
        before = time.monotonic()
        page.goto(f"{self.live_server_url}/")
        return page, before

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

    def test_every_page_of_fixture_a_matches_with_the_summary_wording(self):
        """Overview, History and Forecast for every city: all fields match, nothing unclaimed."""
        results = self.run_match(rows_all_states(), day_ahead_fixture())
        self.assert_clean(results, minimum=100)
        pages = {r.page for r in results}
        self.assertEqual(
            pages,
            {"overview"}
            | {f"history ({name})" for _, name in vm.CITIES}
            | {f"forecast ({name})" for _, name in vm.CITIES},
        )
        vector = next(v for v in SUMMARY_VECTORS if v["name"] == "late_and_below")
        self.assertEqual(self.find(results, "(page)", "summary-count").displayed, vector["count"])
        self.assertEqual(self.find(results, "(page)", "summary-named").displayed, vector["named"])
        self.assertEqual(
            self.find(results, "(page)", "card order").displayed,
            "AUSTIN, CORPUS_CHRISTI, MIDLAND, EL_PASO",
        )

    def test_history_panels_have_no_until_slot(self):
        results = self.run_match(rows_all_states())
        for _, name in vm.CITIES:
            fields = {r.field for r in results if r.page == f"history ({name})"}
            self.assertNotIn("until", fields)
            self.assertNotIn("until-time", fields)
            self.assertNotIn("provisional", fields)
            self.assertIn("headline", fields)

    def test_forecast_rows_limit_drop_and_spans(self):
        """At most four rows, the used-up row absent, lead times rounded up, every city checked."""
        results = self.run_match(rows_all_states(), day_ahead_fixture())
        self.assert_clean(results, minimum=100)
        austin = "forecast (Austin)"
        self.assertEqual(self.find(results, AUSTIN, "table rows", page=austin).displayed, "4")
        self.assertEqual(
            self.find(results, AUSTIN, "row 1 time", page=austin).displayed,
            "Nov 26, 2:45 PM CST",
        )
        self.assertEqual(self.find(results, AUSTIN, "row 1 from now", page=austin).displayed,
                         "in 45 min")
        corpus = "forecast (Corpus Christi)"
        spans = [
            self.find(results, "CORPUS_CHRISTI", f"row {n} from now", page=corpus).displayed
            for n in (1, 2, 3, 4)
        ]
        self.assertEqual(spans, ["in 59 min", "in 6 h 30 min", "in 1 d 1 h", "in 1 d 3 h"])
        self.assertEqual(
            self.find(results, "EL_PASO", "empty state", page="forecast (El Paso)").displayed,
            "No day-ahead outlook is available for El Paso right now.",
        )

    def test_summer_row_shows_current_until_in_cdt(self):
        """A July valid time is CDT: 20:00Z is 3:00 PM CDT, so Current until is 4:30 PM CDT."""
        summer = "2026-07-15T20:00:00+00:00"
        rows = [row(key, valid_time=summer) for key in CITY_KEYS]
        day = [day_ahead_row("AUSTIN", summer, lead_minutes=45)]
        results = self.run_match(rows, day)
        self.assert_clean(results, minimum=100)
        self.assertEqual(self.find(results, AUSTIN, "until-time").displayed, "4:30 PM CDT")
        self.assertEqual(
            self.find(results, AUSTIN, "row 1 time", page="forecast (Austin)").displayed,
            "Jul 15, 3:00 PM CDT",
        )

    def test_current_until_across_the_march_dst_change(self):
        """2027-03-14T07:00Z is 1:00 AM CST; 90 minutes later is 3:30 AM CDT (the hour is skipped)."""
        rows = [row("AUSTIN", valid_time="2027-03-14T07:00:00+00:00")] + [
            row(key) for key in CITY_KEYS[1:]
        ]
        day = [
            day_ahead_row("AUSTIN", "2027-03-14T07:59:00+00:00", lead_minutes=45),
            day_ahead_row("AUSTIN", "2027-03-14T08:00:00+00:00", lead_minutes=105),
        ]
        results = self.run_match(rows, day)
        self.assert_clean(results, minimum=100)
        self.assertEqual(self.find(results, AUSTIN, "until-time").displayed, "3:30 AM CDT")
        austin = "forecast (Austin)"
        self.assertEqual(self.find(results, AUSTIN, "row 1 time", page=austin).displayed,
                         "Mar 14, 1:59 AM CST")
        self.assertEqual(self.find(results, AUSTIN, "row 2 time", page=austin).displayed,
                         "Mar 14, 3:00 AM CDT")

    def test_a_city_with_no_row_is_data_late_with_no_rating_received_yet(self):
        results = self.run_match(rows_three_cities(), day_ahead_fixture())
        self.assert_clean(results, minimum=100)
        self.assertEqual(self.find(results, "EL_PASO", "label").displayed, "Data late")
        self.assertEqual(self.find(results, "EL_PASO", "age").displayed, "No rating received yet")
        self.assertEqual(self.find(results, "EL_PASO", "amps-missing").verdict, vm.MATCH)
        history = "history (El Paso)"
        self.assertEqual(self.find(results, "EL_PASO", "age", page=history).displayed,
                         "No rating received yet")

    def test_every_city_has_a_row_and_a_forecast(self):
        day = [
            day_ahead_row(key, in_minutes(60 + 30 * n), 1800 + n, lead_minutes=60 + 30 * n)
            for key in CITY_KEYS
            for n in range(2)
        ]
        results = self.run_match(rows_all_four(), day)
        self.assert_clean(results, minimum=100)
        for key, name in vm.CITIES:
            rows_shown = self.find(results, key, "table rows", page=f"forecast ({name})")
            self.assertEqual(rows_shown.displayed, "2")

    def test_unavailable_cards_and_the_never_banner_when_the_database_never_answered(self):
        self.stub_fetch(error=UpstreamError("connection"))
        results = vm.run_value_match(
            self.live_server_url, self._browser, None, None, clock_utc=START
        )
        self.assert_clean(results, minimum=40)
        for key in CITY_KEYS:
            self.assertEqual(self.find(results, key, "label").displayed, "Data unavailable")
        banner = self.find(results, "(page)", "banner")
        self.assertEqual(
            banner.displayed,
            "Can't reach the rating database. No ratings have been received yet.",
        )

    def test_database_banner_after_a_failed_refresh_keeps_the_values(self):
        """A good read, then a failed refresh: the banner time is the last read in Central Time."""
        rows = rows_all_states()
        self.stub_fetch()
        self.fetch.side_effect = answering(rows, ())
        utc_before = datetime.now(timezone.utc)
        page, before = self.open_overview()
        utc_after = datetime.now(timezone.utc)
        self.ttl_zero()
        self.fetch.side_effect = UpstreamError("connection")
        self.poll(page)
        results = vm.check_overview_page(
            page, rows, vm.Bracket(0, time.monotonic() - before),
            banner=("database", (utc_before, utc_after)),
        )
        self.assert_clean(results, minimum=30)
        banner = self.find(results, "(page)", "banner")
        self.assertRegex(
            banner.displayed,
            r"^Can't reach the rating database since \d{1,2}:\d{2} [AP]M C[SD]T\. "
            r"Ratings below are from the last successful update\.$",
        )
        # The cards kept their values: Austin still shows its weather-based rating.
        self.assertEqual(self.find(results, AUSTIN, "amps").displayed,
                         "2,150 A per wire · normal 1,825 A")

    def test_cards_are_matched_by_city_key_and_the_order_is_checked_separately(self):
        """Move the first card to the end: every card still matches, only the order fails."""
        rows = rows_all_states()
        self.stub_fetch()
        self.fetch.side_effect = answering(rows, ())
        page, before = self.open_overview()
        page.evaluate(
            "() => { const grid = document.querySelector('.city-grid');"
            " grid.appendChild(grid.firstElementChild); }"
        )
        results = vm.check_overview_page(page, rows, vm.Bracket(0, time.monotonic() - before))
        bad = [r for r in results if r.verdict != vm.MATCH]
        self.assertEqual([(r.field, r.verdict) for r in bad], [("card order", vm.MISMATCH)],
                         failures(results))
        self.assertEqual(bad[0].displayed, "CORPUS_CHRISTI, MIDLAND, EL_PASO, AUSTIN")


    def test_a_page_altered_after_render_is_caught_end_to_end(self):
        """Edit the live DOM: a wrong amps text is a MISMATCH and an extra visible slot is UNCLAIMED."""
        rows = rows_all_states()
        self.stub_fetch()
        self.fetch.side_effect = answering(rows, ())
        page, before = self.open_overview()
        page.evaluate(
            """() => {
              const amps = document.querySelector("[data-city='AUSTIN'] [data-slot='amps']");
              amps.firstChild.nodeValue = '2,151 A per wire · normal 1,825 A';
              const extra = document.createElement('span');
              extra.setAttribute('data-slot', 'mystery');
              extra.textContent = '42';
              document.querySelector("[data-city='MIDLAND']").appendChild(extra);
            }"""
        )
        results = vm.check_overview_page(page, rows, vm.Bracket(0, time.monotonic() - before))
        bad = {(r.city, r.field, r.verdict) for r in results if r.verdict != vm.MATCH}
        self.assertEqual(
            bad,
            {("AUSTIN", "amps", vm.MISMATCH), ("MIDLAND", "mystery", vm.UNCLAIMED)},
            failures(results),
        )
        self.assertEqual(vm.exit_code(results), 1)


class ValueMatchOracleTests(SimpleTestCase):
    """The oracle against the requirement text, with literal expectations."""

    def test_requirement_examples(self):
        """UI-06, UI-07, FRESH-01 and HEAD-01 Done-when examples, written out by hand."""
        # UI-06: 2150.4 A shows as "2,150 A"; 18.6% above normal shows as "+19% above normal".
        self.assertEqual(vm.amps_text(2150.4), "2,150 A")
        card = vm.expected_card("AUSTIN", "Austin", row(rating_amps=2164.45), vm.Bracket(0, 0))
        self.assertEqual(card.slots["headline-figure"], ["+19%"])
        # UI-07: one valid time in each zone.
        self.assertEqual(vm.clock_text(vm.parse_iso("2026-11-11T20:00:00+00:00")), "2:00 PM CST")
        self.assertEqual(vm.clock_text(vm.parse_iso("2026-07-15T20:00:00+00:00")), "3:00 PM CDT")
        # FRESH-01: valid time 20:00Z shows "Current until 3:30 PM CST".
        self.assertEqual(vm.until_text("2026-11-11T20:00:00+00:00"), "3:30 PM CST")
        # HEAD-01.
        card = vm.expected_card("AUSTIN", "Austin", row(), vm.Bracket(0, 0))
        self.assertEqual(card.slots["headline-figure"], ["+18%"])
        self.assertEqual(card.slots["headline-words"], ["above normal"])
        self.assertEqual(card.slots["amps"], ["2,150 A per wire · normal 1,825 A"])
        self.assertEqual(card.slots["until-time"], ["2:30 PM CST"])
        # STA-04: 1,500 of 1,825 is 18% below normal; 1,824 of 1,825 is Same as normal.
        below = vm.expected_card("AUSTIN", "Austin", row(rating_amps=1500), vm.Bracket(0, 0))
        self.assertEqual((below.state, below.slots["headline-figure"]), ("below_normal", ["18%"]))
        same = vm.expected_card("AUSTIN", "Austin", row(rating_amps=1824), vm.Bracket(0, 0))
        self.assertEqual((same.state, same.slots["headline-figure"]),
                         ("weather_based", ["Same as normal"]))

    def test_age_phrases_match_every_vector(self):
        for vector in AGE_VECTORS:
            self.assertEqual(vm.age_text(vector["minutes"]), vector["short"], vector)

    def test_summary_lines_match_every_vector(self):
        for vector in SUMMARY_VECTORS:
            cards = [(c["name"], c["state"]) for c in vector["cards"]]
            self.assertEqual(
                vm.expected_summary(cards), (vector["count"], vector["named"]), vector["name"]
            )

    def test_a_row_at_exactly_90_minutes_of_effective_age_is_data_late(self):
        card = vm.expected_card("AUSTIN", "Austin", row(age_minutes=90), vm.Bracket(0, 0))
        self.assertEqual(card.state, "data_late")
        self.assertEqual(card.slots["amps"], ["1,825 A per wire"])
        self.assertEqual(card.slots["age"], ["Last updated 1 h 30 min ago"])

    def test_no_row_and_never_had_data(self):
        none = vm.expected_card("EL_PASO", "El Paso", None, vm.Bracket(0, 0))
        self.assertEqual(none.state, "data_late")
        self.assertEqual(none.slots["age"], ["No rating received yet"])
        self.assertEqual(none.slots["amps"], [])
        self.assertEqual(none.slots["amps-missing"], [vm.MISSING_TEXT])
        never = vm.expected_card(
            "EL_PASO", "El Paso", None, vm.Bracket(0, 0), never_had_data=True
        )
        self.assertEqual(never.state, "data_unavailable")
        self.assertEqual(never.slots["label"], ["Data unavailable"])
        self.assertEqual(
            never.slots["age"],
            ["Can't show a rating for El Paso right now. "
             "This page updates automatically when the rating is back."],
        )
