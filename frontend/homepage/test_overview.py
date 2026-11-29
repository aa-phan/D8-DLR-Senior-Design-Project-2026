"""Server-render tests for the overview at ``/`` (plan 02-04).

The helpers come from ``homepage.tests`` (importing a TestCase class that has tests would run it
twice). Every test stubs ``dlrcore.supabase.fetch`` and parses the page the way a visitor reads it.
"""

import re
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.cache import cache

from dlrcore.states import REASON_TEXT, REASON_NOT_RECORDED, STATION_UNREACHABLE, UNKNOWN_CHECK
from dlrcore.supabase import UpstreamError
from dlrcore.tests.browser import one_card_path
from dlrcore.tests.fixtures import (
    CITY_KEYS,
    ROW_AGE_NULL,
    ROW_FALLBACK_EMPTY,
    ROW_FALLBACK_EXHAUSTED,
    ROW_FALLBACK_G4,
    ROW_FALLBACK_NO_STATIC,
    ROW_FALLBACK_UNKNOWN,
    ROW_LATE_91,
    ROW_WEATHER_BASED,
    row,
    rows_all_states,
    rows_three_cities,
)
from homepage.tests import PageTestCase, parse, slot

NAMES = ("Austin", "Corpus Christi", "Midland", "El Paso")
HREFS = ("/city/austin/", "/city/corpus-christi/", "/city/midland/", "/city/el-paso/")


def all_cities(**overrides):
    """One row per city with the same overrides (each city keeps its own key)."""
    return [row(key, **overrides) for key in CITY_KEYS]


def cards_in(root):
    return root.find_all("section", class_="city-card")


def card_for(root, key):
    return next(card for card in cards_in(root) if card.get("data-city") == key)


def link_of(card):
    return card.one("a", class_="city-link")


def get_overview(case, rows=None, error=None, params=None):
    """GET / with the database stubbed; returns (response, parsed tree, fetch mock)."""
    cache.clear()
    patch = {"side_effect": UpstreamError(error)} if error else {"return_value": rows or []}
    with mock.patch("dlrcore.supabase.fetch", **patch) as fetch:
        response = case.client.get("/", params or {})
    case.assertEqual(response.status_code, 200)
    return response, parse(response.content.decode()), fetch


def badge_html(body):
    start = body.index('<p class="state-badge"')
    return body[start : body.index("</p>", start) + len("</p>")]


class OverviewTracerTests(PageTestCase):
    """OVR-01: four cards in a fixed order, each one link, in the shared shell."""

    def test_four_cards_in_the_fixed_order_with_one_link_each(self):
        _, root, _ = get_overview(self, all_cities())
        cards = cards_in(root)
        self.assertEqual([card.get("data-city") for card in cards], list(CITY_KEYS))
        self.assertEqual([link_of(card).get("href") for card in cards], list(HREFS))
        self.assertEqual([card.one("h2").text() for card in cards], list(NAMES))

    def test_no_select_no_form_and_the_title_and_heading(self):
        response, root, _ = get_overview(self, all_cities())
        self.assertEqual(root.find_all("select"), [])
        self.assertEqual(root.find_all("form"), [])
        self.assertIn("<title>Line ratings</title>", response.content.decode())
        self.assertEqual(root.one("h1").text(), "Line ratings")

    def test_templates_and_the_live_shell(self):
        response, root, _ = get_overview(self, all_cities())
        for name in ("overview.html", "dlrcore/base.html", "dlrcore/_state_badge.html"):
            self.assertTemplateUsed(response, name)
        self.assertTrue(root.one("main").has("data-live-root"))
        root.one("script", id="dlr-initial-payload")
        announcer = slot(root, "announcer")
        self.assertEqual(len(announcer.find_all("p")), 4)

    def test_the_link_is_named_by_its_content(self):
        _, root, _ = get_overview(self, all_cities())
        for card, name in zip(cards_in(root), NAMES):
            link = link_of(card)
            with self.subTest(city=name):
                self.assertFalse(link.has("aria-label"))
                self.assertFalse(link.has("aria-labelledby"))
                text = link.text()
                for expected in (name, "Weather-based rating", "+18%", "Updated 12 min ago"):
                    self.assertIn(expected, text)


class RedirectTests(PageTestCase):
    """D-01, D-05, T-02-06, T-02-07, T-02-08: redirects built only from the city list."""

    def _get(self, url, params=None):
        cache.clear()
        with mock.patch("dlrcore.supabase.fetch", return_value=all_cities()) as fetch:
            response = self.client.get(url, params or {})
        return response, fetch

    def test_a_display_name_as_category_redirects_to_the_city(self):
        for name, href in zip(NAMES, HREFS):
            with self.subTest(name=name):
                response, fetch = self._get("/", {"category": name})
                self.assertEqual(response.status_code, 302)
                self.assertEqual(response["Location"], href)
                self.assertEqual(fetch.call_count, 0)

    def test_an_unknown_or_tampered_category_renders_the_overview(self):
        for value in ("Atlantis", "AUSTIN", "austin", "", "' OR 1=1 --", "<script>x</script>"):
            with self.subTest(value=value):
                response, _ = self._get("/", {"category": value})
                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(response, "overview.html")
                if value in ("Atlantis", "' OR 1=1 --", "<script>x</script>"):
                    # T-02-07: request text is never echoed (the page has no such text itself).
                    self.assertNotIn(value, response.content.decode())
                    self.assertNotIn("1=1", response.content.decode())

    def test_each_slug_redirects_to_history_for_its_city(self):
        expected = {
            "austin": "/history/?category=Austin",
            "corpus-christi": "/history/?category=Corpus+Christi",
            "midland": "/history/?category=Midland",
            "el-paso": "/history/?category=El+Paso",
        }
        for slug, location in expected.items():
            with self.subTest(slug=slug):
                response, fetch = self._get(f"/city/{slug}/")
                self.assertEqual(response.status_code, 302)
                self.assertEqual(response["Location"], location)
                self.assertEqual(fetch.call_count, 0)

    def test_an_unknown_slug_redirects_to_the_overview(self):
        for slug in ("atlantis", "AUSTIN", "el_paso", "Austin"):
            with self.subTest(slug=slug):
                response, fetch = self._get(f"/city/{slug}/")
                self.assertEqual(response.status_code, 302)
                self.assertEqual(response["Location"], "/")
                self.assertEqual(fetch.call_count, 0)

    def test_nothing_is_cached(self):
        overview, _ = self._get("/")
        by_name, _ = self._get("/", {"category": "Austin"})
        by_slug, _ = self._get("/city/austin/")
        unknown, _ = self._get("/city/atlantis/")
        for response in (overview, by_name, by_slug, unknown):
            self.assertIn("no-store", response["Cache-Control"])

    def test_following_a_city_link_ends_on_history_with_that_panel(self):
        cache.clear()
        with mock.patch("dlrcore.supabase.fetch", return_value=all_cities()):
            response = self.client.get("/city/midland/", follow=True)
        self.assertEqual(response.redirect_chain, [("/history/?category=Midland", 302)])
        root = parse(response.content.decode())
        self.assertEqual(root.one("section", class_="city-panel").get("data-city"), "MIDLAND")


class CardStateTests(PageTestCase):
    """A card is a link in every state, and it shows the server's words (STA-04, HEAD-01, UI-06)."""

    def _austin(self, austin_row, **kwargs):
        _, root, _ = get_overview(self, [austin_row] if austin_row else [], **kwargs)
        return card_for(root, "AUSTIN")

    def test_every_state_is_a_link_and_there_are_always_four_cards(self):
        scenarios = {
            "all states": dict(rows=rows_all_states()),
            "loading": dict(error="timeout"),
            "data unavailable": dict(error="connection"),
            "three cities": dict(rows=rows_three_cities()),
            "zero rows": dict(rows=[]),
        }
        for label, kwargs in scenarios.items():
            with self.subTest(scenario=label):
                _, root, _ = get_overview(self, **kwargs)
                cards = cards_in(root)
                self.assertEqual([c.get("data-city") for c in cards], list(CITY_KEYS))
                for card in cards:
                    self.assertEqual(len(card.find_all("a", class_="city-link")), 1)
                    self.assertTrue(link_of(card).get("href").startswith("/city/"))

    def test_the_states_by_label(self):
        _, root, _ = get_overview(self, rows_all_states())
        labels = {
            card.get("data-city"): slot(card, "label").text() for card in cards_in(root)
        }
        self.assertEqual(
            labels,
            {
                "AUSTIN": "Weather-based rating",
                "CORPUS_CHRISTI": "Below normal",
                "MIDLAND": "Normal rating in use",
                "EL_PASO": "Data late",
            },
        )

    def test_a_missing_city_is_data_late(self):
        _, root, _ = get_overview(self, rows_three_cities())
        card = card_for(root, "EL_PASO")
        self.assertEqual(slot(card, "label").text(), "Data late")
        self.assertEqual(slot(card, "age").text(), "No rating received yet")
        self.assertEqual(len(cards_in(root)), 4)

    def test_below_normal_and_same_as_normal(self):
        card = self._austin(row(rating_amps=1500))
        self.assertEqual(slot(card, "label").text(), "Below normal")
        self.assertEqual(slot(card, "headline-figure").text(), "18%")
        self.assertEqual(slot(card, "headline-words").text(), "below normal")
        self.assertEqual(card.get("data-role"), "caution")
        card = self._austin(row(rating_amps=1824))
        self.assertEqual(slot(card, "label").text(), "Weather-based rating")
        self.assertEqual(slot(card, "headline-figure").text(), "Same as normal")
        self.assertTrue(slot(card, "headline-words").hidden())
        self.assertEqual(card.get("data-role"), "info")

    def test_the_whole_percent_rounds_half_away_from_zero(self):
        cases = (
            (1990, "Below normal", "1%", "below normal"),  # -0.5%
            (1991, "Weather-based rating", "Same as normal", None),  # -0.45%
            (2010, "Weather-based rating", "+1%", "above normal"),  # +0.5%
        )
        for amps, label, figure, words in cases:
            with self.subTest(amps=amps):
                card = self._austin(row(rating_amps=amps, static_rating_amps=2000))
                self.assertEqual(slot(card, "label").text(), label)
                self.assertEqual(slot(card, "headline-figure").text(), figure)
                if words:
                    self.assertEqual(slot(card, "headline-words").text(), words)
                else:
                    self.assertTrue(slot(card, "headline-words").hidden())

    def test_the_headline_and_the_amps_line(self):
        card = self._austin(ROW_WEATHER_BASED)
        self.assertEqual(slot(card, "headline-figure").text(), "+18%")
        self.assertEqual(slot(card, "headline-words").text(), "above normal")
        amps = slot(card, "amps")
        self.assertEqual(amps.text(), "2,150 A per wire · normal 1,825 A")
        self.assertEqual(amps.get("title"), "The current on each wire, not the whole line's total")

    def test_word_only_headlines_fill_the_figure_slot(self):
        for source, text in (
            (ROW_FALLBACK_G4, "At normal rating"),
            (row(rating_amps=1825), "Same as normal"),
        ):
            with self.subTest(text=text):
                card = self._austin(source)
                figure = slot(card, "headline-figure")
                self.assertEqual(figure.text(), text)
                self.assertTrue(slot(card, "headline-words").hidden())

    def test_amps_are_rounded_half_up(self):
        for amps, text in ((2150.4, "2,150 A"), (2150.5, "2,151 A")):
            with self.subTest(amps=amps):
                card = self._austin(row(rating_amps=amps))
                self.assertTrue(slot(card, "amps").text().startswith(text + " per wire"))

    def test_the_percent_rounds_before_it_shows(self):
        card = self._austin(row(rating_amps=2164.45))
        self.assertEqual(slot(card, "headline-figure").text(), "+19%")
        self.assertEqual(slot(card, "headline-words").text(), "above normal")

    def test_a_missing_value_shows_a_dash_never_zero_or_none(self):
        cases = {
            "age missing": ROW_AGE_NULL,
            "normal rating missing": ROW_FALLBACK_NO_STATIC,
            "no row": None,
        }
        for label, source in cases.items():
            with self.subTest(case=label):
                card = self._austin(source)
                text = card.text()
                self.assertNotIn("None", text)
                self.assertIsNone(re.search(r"\b0\b", text), text)
                missing = [
                    node
                    for node in card.find_all(class_="missing")
                    if not node.hidden()
                ]
                self.assertTrue(missing, label)
                for node in missing:
                    self.assertEqual(node.get("title"), "No data")
                    self.assertIn("No data", node.text(visible=False))
                    self.assertIn("—", node.text())

    def test_a_normal_rating_in_use_card_lists_the_reasons_and_stays_neutral(self):
        cases = (
            (ROW_FALLBACK_G4, [REASON_TEXT["G4"]]),
            (ROW_FALLBACK_EXHAUSTED, [STATION_UNREACHABLE]),
            (ROW_FALLBACK_UNKNOWN, [UNKNOWN_CHECK]),
            (ROW_FALLBACK_EMPTY, [REASON_NOT_RECORDED]),
        )
        for source, expected in cases:
            with self.subTest(expected=expected):
                card = self._austin(source)
                reasons = [
                    li.text()
                    for li in card.find_all("li", data_slot="reason")
                    if not li.hidden()
                ]
                self.assertEqual(reasons, expected)
                self.assertEqual(card.get("data-role"), "neutral")
                self.assertEqual(slot(card, "label").text(), "Normal rating in use")

    def test_the_card_badge_is_the_panel_badge(self):
        cache.clear()
        with mock.patch("dlrcore.supabase.fetch", return_value=all_cities()):
            overview = self.client.get("/").content.decode()
        cache.clear()
        with mock.patch("dlrcore.supabase.fetch", return_value=all_cities()):
            panel = self.client.get(one_card_path("Austin")).content.decode()
        self.assertEqual(badge_html(overview), badge_html(panel))

    def test_a_late_row_hides_its_weather_figures(self):
        card = self._austin(ROW_LATE_91)
        self.assertEqual(slot(card, "label").text(), "Data late")
        self.assertNotIn("2,150", card.text())

    def test_loading_has_neutral_badges_and_placeholders_and_no_digit(self):
        _, root, _ = get_overview(self, error="timeout")
        for card in cards_in(root):
            self.assertEqual(card.get("aria-busy"), "true")
            self.assertEqual(card.get("data-state"), "loading")
            self.assertEqual(card.get("data-role"), "neutral")
            self.assertEqual(slot(card, "label").text(), "Loading")
            for icon in card.find_all("svg"):
                self.assertTrue(icon.hidden())
        self.assertIsNone(re.search(r"\d", root.one("main").text()))

    def test_a_fast_failure_is_data_unavailable_with_use_normal_rating(self):
        _, root, _ = get_overview(self, error="connection")
        for card in cards_in(root):
            self.assertEqual(slot(card, "label").text(), "Data unavailable")
            self.assertEqual(slot(card, "headline-figure").text(), "Use normal rating")


def d12_rows():
    """The D-12 example: two fresh cities, Midland 91 min late, El Paso on its normal rating."""
    return [
        row("AUSTIN"),
        row("CORPUS_CHRISTI"),
        row("MIDLAND", age_minutes=91, is_stale=True),
        row("EL_PASO", status="fallback", fallback_gates=["G4"], rating_amps=1825),
    ]


class SummaryTests(PageTestCase):
    """OVR-02, D-12, D-13, D-15, D-17: the first render counts and names, in words."""

    def _lines(self, root):
        return slot(root, "summary-count"), slot(root, "summary-named")

    def test_the_d12_example(self):
        _, root, _ = get_overview(self, d12_rows())
        count, named = self._lines(root)
        self.assertEqual(count.text(), "2 weather-based · 1 normal rating in use · 1 data late")
        self.assertEqual(named.text(), "Data late: Midland")

    def test_all_four_states_name_the_late_and_the_below_normal_city(self):
        _, root, _ = get_overview(self, rows_all_states())
        count, named = self._lines(root)
        self.assertEqual(
            count.text(),
            "1 weather-based · 1 below normal · 1 normal rating in use · 1 data late",
        )
        self.assertEqual(named.text(), "Data late: El Paso · Below normal: Corpus Christi")

    def test_four_weather_based_cities_leave_the_named_line_empty_but_present(self):
        _, root, _ = get_overview(self, all_cities())
        count, named = self._lines(root)
        self.assertEqual(count.text(), "4 weather-based")
        self.assertEqual(named.text(), "")
        self.assertFalse(named.hidden())

    def test_neither_line_is_a_live_region_or_has_a_role(self):
        _, root, _ = get_overview(self, d12_rows())
        container = root.one(class_="overview-summary")
        for node in (container, *self._lines(root)):
            self.assertFalse(node.has("aria-live"))
            self.assertFalse(node.has("role"))

    def test_loading_reads_loading_ratings_with_no_digit(self):
        _, root, _ = get_overview(self, error="timeout")
        count, named = self._lines(root)
        self.assertEqual(count.text(), "Loading ratings")
        self.assertEqual(named.text(), "")
        self.assertIsNone(re.search(r"\d", root.one("main").text()))

    def test_a_fast_failure_counts_four_unavailable(self):
        _, root, _ = get_overview(self, error="connection")
        count, named = self._lines(root)
        self.assertEqual(count.text(), "4 data unavailable")

    def test_the_summary_shows_no_amps_figure_and_no_percentage(self):
        for rows in (d12_rows(), rows_all_states(), all_cities()):
            _, root, _ = get_overview(self, rows)
            text = root.one(class_="overview-summary").text()
            self.assertNotIn("%", text)
            self.assertIsNone(re.search(r"\d\s*A\b", text), text)


class FreshnessTests(PageTestCase):
    """FRESH-01 and UI-07: 'Updated N min ago' and 'Current until <time>' in Central Time."""

    def _austin(self, source=None, **kwargs):
        _, root, _ = get_overview(self, [source] if source else [], **kwargs)
        return card_for(root, "AUSTIN")

    def test_winter_time_is_cst(self):
        card = self._austin(row(valid_time="2026-11-11T20:00:00+00:00"))
        self.assertEqual(slot(card, "age").text(), "Updated 12 min ago")
        self.assertEqual(slot(card, "until").text(), "Current until 3:30 PM CST")
        self.assertEqual(slot(card, "until-time").text(), "3:30 PM CST")

    def test_summer_time_is_cdt(self):
        card = self._austin(row(valid_time="2026-07-15T20:00:00+00:00"))
        self.assertEqual(slot(card, "until").text(), "Current until 4:30 PM CDT")

    def test_a_late_unavailable_or_loading_card_hides_the_text_and_keeps_the_line(self):
        cases = {
            "late": self._austin(ROW_LATE_91),
            "unavailable": self._austin(None, error="connection"),
            "loading": self._austin(None, error="timeout"),
        }
        for label, card in cases.items():
            with self.subTest(card=label):
                card.one("p", class_="until-line")
                self.assertTrue(slot(card, "until").hidden())


class ProvisionalTests(PageTestCase):
    """STA-05 and D-18: the badge shows for a provisional rating only."""

    TITLE = "Calculated before the latest re-check of the rating method."

    def _austin(self, source=None, **kwargs):
        _, root, _ = get_overview(self, [source] if source else [], **kwargs)
        return card_for(root, "AUSTIN")

    def test_a_provisional_row_shows_the_badge_in_the_name_row(self):
        card = self._austin(row(is_provisional=True))
        badge = slot(card.one(class_="card-name-row"), "provisional")
        self.assertFalse(badge.hidden())
        self.assertEqual(badge.text(), "Provisional")
        self.assertEqual(badge.get("title"), self.TITLE)

    def test_a_current_row_and_a_loading_card_hide_it(self):
        self.assertTrue(slot(self._austin(row()), "provisional").hidden())
        self.assertTrue(slot(self._austin(None, error="timeout"), "provisional").hidden())


class EstimateLabelTests(PageTestCase):
    """LBL-01 and D-10: every card says it is a model estimate, and the text is written once."""

    LABEL = "Model estimate · not a verified line limit"

    def test_the_label_is_on_every_card_in_every_state(self):
        scenarios = {
            "all states": dict(rows=rows_all_states()),
            "loading": dict(error="timeout"),
            "fast failure": dict(error="connection"),
            "three cities": dict(rows=rows_three_cities()),
        }
        for label, kwargs in scenarios.items():
            with self.subTest(scenario=label):
                _, root, _ = get_overview(self, **kwargs)
                for card in cards_in(root):
                    self.assertEqual(card.one("p", class_="estimate-label").text(), self.LABEL)

    def test_the_label_is_written_once_in_application_code(self):
        base = Path(settings.BASE_DIR)
        found = []
        for folder in ("dlrcore", "homepage"):
            for path in (base / folder).rglob("*"):
                if path.suffix not in (".py", ".html", ".js") or not path.is_file():
                    continue
                relative = path.relative_to(base)
                name = path.name
                if "tests" in relative.parts or name == "tests.py" or name.startswith("test"):
                    continue
                count = path.read_text(encoding="utf-8").count(self.LABEL)
                found.extend([relative.as_posix()] * count)
        self.assertEqual(found, ["homepage/views.py"])
