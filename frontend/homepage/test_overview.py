"""Server-render tests for the overview at ``/`` (plan 02-04).

The helpers come from ``homepage.tests`` (importing a TestCase class that has tests would run it
twice). Every test stubs ``dlrcore.supabase.fetch`` and parses the page the way a visitor reads it.
"""

import re
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.cache import cache
from django.test import SimpleTestCase

from dlrcore.states import REASON_TEXT, REASON_NOT_RECORDED, STATION_UNREACHABLE, UNKNOWN_CHECK
from dlrcore.supabase import UpstreamError
from dlrcore.tests.browser import ONE_CARD_URL, one_card_path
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

    def test_each_slug_serves_the_detail_page_for_its_city(self):
        # The detail view (dashboard-detail) took /city/<slug>/ over from the old History redirect.
        for slug, key in zip(("austin", "corpus-christi", "midland", "el-paso"), CITY_KEYS):
            with self.subTest(slug=slug):
                response, _ = self._get(f"/city/{slug}/")
                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(response, "citydetail/detail.html")
                root = parse(response.content.decode())
                self.assertEqual(root.one("section", class_="city-panel").get("data-city"), key)

    def test_an_unknown_slug_shows_the_empty_page_without_a_database_read(self):
        for slug in ("atlantis", "AUSTIN", "el_paso", "Austin"):
            with self.subTest(slug=slug):
                response, fetch = self._get(f"/city/{slug}/")
                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(response, "citydetail/detail.html")
                self.assertEqual(fetch.call_count, 0)
                self.assertNotIn("city-panel", response.content.decode())

    def test_nothing_is_cached(self):
        overview, _ = self._get("/")
        by_name, _ = self._get("/", {"category": "Austin"})
        by_slug, _ = self._get("/city/austin/")
        unknown, _ = self._get("/city/atlantis/")
        for response in (overview, by_name, by_slug, unknown):
            self.assertIn("no-store", response["Cache-Control"])

    def test_following_a_city_link_ends_on_the_detail_page_with_that_panel(self):
        cache.clear()
        with mock.patch("dlrcore.supabase.fetch", return_value=all_cities()):
            response = self.client.get("/city/midland/", follow=True)
        self.assertEqual(response.redirect_chain, [])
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


# ---------------------------------------------------------------------------
# Task 3: layout, band, hover, nav and the absence of controls
# ---------------------------------------------------------------------------

# Selectors of the rules this phase adds; their spacing values are checked.
_NEW_RULE_WORDS = (
    "city-grid",
    "city-card",
    "city-link",
    "overview-summary",
    "summary-count",
    "summary-named",
    "card-name-row",
    "provisional-badge",
    "headline-figure",
    "headline-words",
    "until-line",
)
_SPACING_PROPERTIES = re.compile(r"^(margin|padding|gap|row-gap|column-gap)(-[a-z]+)?$")
_SPACE_VALUE = re.compile(r"^(0|auto|var\(--space-[a-z0-9]+\))$")


class OverviewStylesheetTests(SimpleTestCase):
    """UI-01, UI-11, D-09, D-11: the overview rules add no colour, size or spacing value."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        path = Path(settings.BASE_DIR) / "homepage" / "static" / "css" / "style.css"
        cls.source = re.sub(r"/\*.*?\*/", "", path.read_text(), flags=re.S)
        cls.rules = [
            (selector.strip(), body)
            for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", cls.source)
        ]

    def declarations(self, body):
        found = {}
        for chunk in body.split(";"):
            if ":" in chunk:
                name, value = chunk.split(":", 1)
                found[name.strip()] = " ".join(value.split())
        return found

    def rules_for(self, selector):
        """The declarations of each rule whose selector list names exactly ``selector``."""
        return [
            self.declarations(body)
            for text, body in self.rules
            if selector in [part.strip() for part in text.split(",")]
        ]

    def rule_for(self, selector):
        merged = {}
        for declarations in self.rules_for(selector):
            merged.update(declarations)
        return merged

    def test_the_grid_and_its_two_breakpoints(self):
        base, medium, small = [r["grid-template-columns"] for r in self.rules_for(".city-grid")]
        self.assertEqual(base, "repeat(4, minmax(0, 1fr))")
        self.assertEqual(medium, "repeat(2, minmax(0, 1fr))")
        self.assertEqual(small, "minmax(0, 1fr)")
        self.assertIn("@media (max-width: 1099px)", self.source)
        self.assertIn("@media (max-width: 767px)", self.source)
        self.assertEqual(self.rule_for(".city-grid").get("display"), "grid")

    def test_no_rule_gives_the_card_a_role_colour(self):
        """D-09: the card surface is the same in every role; the role shows in the state capsule.
        (The 4px role band is retired by the owner-approved macOS design, 2026-12-01.)"""
        for text, body in self.rules:
            if "city-card" in text or "city-link" in text:
                with self.subTest(selector=text):
                    self.assertNotIn("data-role", text)
                    for role in ("--info-", "--neutral-", "--caution-", "--error-"):
                        self.assertNotIn(role, body)

    def test_hover_deepens_the_shadow_only(self):
        """D-11, UI-04: hover changes the shadow and the cursor, instantly; no border or size."""
        hover = self.rule_for(".city-link:hover")
        self.assertEqual(hover, {"box-shadow": "var(--shadow-card-hover)", "cursor": "pointer"})

    def test_the_card_has_a_one_pixel_edge_and_a_surface_background(self):
        """Owner decision 2: a 1px --color-border edge on every side plus the card shadow."""
        link = self.rule_for(".city-link")
        self.assertEqual(link["border"], "1px solid var(--color-border)")
        self.assertNotIn("border-top", link)
        self.assertEqual(link["background"], "var(--color-surface)")
        self.assertEqual(link["box-shadow"], "var(--shadow-card)")

    def test_no_card_rule_uses_a_tint(self):
        for text, body in self.rules:
            if "city-link" in text or "city-card" in text:
                with self.subTest(selector=text):
                    self.assertNotIn("-bg", body)

    def test_no_colour_size_or_shadow_outside_the_tokens(self):
        outside_root = re.sub(r":root\s*\{[^}]*\}", "", self.source)
        self.assertEqual(re.findall(r"#[0-9A-Fa-f]{3,8}\b", outside_root), [])
        self.assertEqual(re.findall(r"\b(?:rgba?|hsla?)\(", outside_root), [])
        for value in re.findall(r"font-size:\s*([^;]+);", self.source):
            self.assertTrue(value.startswith("var(--text-"), value)
        shadows = re.findall(r"box-shadow:\s*([^;]+);", outside_root)
        self.assertTrue(shadows, "the cards, controls and toolbar use the shadow tokens")
        for value in shadows:
            self.assertRegex(value.strip(), r"^var\(--shadow-[a-z-]+\)$")

    def test_spacing_of_the_new_rules_uses_only_space_tokens_zero_or_auto(self):
        checked = 0
        for text, body in self.rules:
            if not any(word in text for word in _NEW_RULE_WORDS):
                continue
            for name, value in self.declarations(body).items():
                if _SPACING_PROPERTIES.match(name):
                    checked += 1
                    for part in value.split():
                        self.assertRegex(part, _SPACE_VALUE, f"{text} {name}: {value}")
        self.assertGreater(checked, 8)

    def test_reserved_rows(self):
        self.assertEqual(self.rule_for(".overview-summary p").get("min-height"), "24px")
        self.assertEqual(self.rule_for(".until-line").get("min-height"), "24px")
        self.assertEqual(self.rule_for(".card-name-row").get("min-height"), "28px")
        self.assertEqual(
            self.rule_for(".city-link .headline").get("min-height"),
            "calc(var(--text-headline) * 1.1 * 2)",
        )


class NavTests(PageTestCase):
    """D-06 and D-03: the nav is the way back to the Overview on every page. History and Forecast
    left the nav when they became sections of the city detail page (dashboard-detail D-27)."""

    def test_the_nav_reads_overview_only_everywhere(self):
        for url in ("/", ONE_CARD_URL):
            with self.subTest(url=url):
                _, root, _ = self.render(url, all_cities())
                links = root.one("nav").find_all("a")
                self.assertEqual([a.text() for a in links], ["Overview"])
                self.assertEqual(links[0].get("href"), "/")

    def test_the_overview_link_is_current_on_the_overview(self):
        _, root, _ = self.render("/", all_cities())
        current = [a for a in root.one("nav").find_all("a") if a.has("aria-current")]
        self.assertEqual([a.text() for a in current], ["Overview"])
        self.assertEqual(current[0].get("aria-current"), "page")


class NoControlsTests(PageTestCase):
    """UI-12: the overview has nothing to press, type into or play."""

    def test_no_control_elements(self):
        for kwargs in (dict(rows=all_cities()), dict(error="timeout"), dict(error="connection")):
            with self.subTest(kwargs=kwargs):
                _, root, _ = get_overview(self, **kwargs)
                for tag in ("button", "form", "select", "input", "textarea", "dialog", "audio", "video"):
                    self.assertEqual(root.find_all(tag), [], tag)
