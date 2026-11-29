"""The overview's foundation contract: the summary composer, the headline split and the city slugs."""

import json
from pathlib import Path

from django.test import SimpleTestCase

from dlrcore.formatting import split_headline
from dlrcore.payload import SUMMARY_SEPARATOR, build_unavailable_payload, summary_lines
from dlrcore.states import CITIES, CITY_SLUGS, key_for_slug, slug_for_key

VECTORS = json.loads(
    Path(__file__).with_name("summary_vectors.json").read_text(encoding="utf-8")
)
NAMES = {
    "four_weather_based", "d12_example", "late_and_below", "two_late", "four_unavailable",
    "two_below", "unknown_code", "no_cards",
}


class SummaryVectorTests(SimpleTestCase):
    """The shared vectors: the script half of the composer is tested on the same file (plan 02-05)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.summary = build_unavailable_payload()["summary"]

    def test_the_vectors_hold_the_named_cases(self):
        self.assertTrue(NAMES <= {vector["name"] for vector in VECTORS})

    def test_every_vector_gives_its_two_lines(self):
        for vector in VECTORS:
            with self.subTest(vector=vector["name"]):
                cards = [(card["name"], card["state"]) for card in vector["cards"]]
                self.assertEqual(
                    summary_lines(self.summary, cards), (vector["count"], vector["named"])
                )

    def test_the_separator_is_the_middle_dot(self):
        self.assertEqual(SUMMARY_SEPARATOR, " · ")

    def test_a_malformed_summary_gives_two_empty_lines(self):
        cards = [("Austin", "weather_based"), ("Midland", "data_late")]
        for summary in (
            {}, None, [], "summary", {"count": []}, {"named": []},
            {"count": "x", "named": []}, {"count": [], "named": None},
        ):
            with self.subTest(summary=summary):
                self.assertEqual(summary_lines(summary, cards), ("", ""))

    def test_no_rating_or_number_reaches_the_lines(self):
        cards = [(name, "below_normal") for _, name in CITIES]
        count, named = summary_lines(self.summary, cards)
        self.assertEqual(count, "4 below normal")
        self.assertEqual(named, "Below normal: Austin, Corpus Christi, Midland, El Paso")

    def test_a_page_where_every_city_shares_one_unnamed_state_names_no_city(self):
        for state in ("weather_based", "normal_in_use", "data_unavailable"):
            with self.subTest(state=state):
                cards = [(name, state) for _, name in CITIES]
                self.assertEqual(summary_lines(self.summary, cards)[1], "")


class SplitHeadlineTests(SimpleTestCase):
    def test_a_figure_and_words(self):
        for headline, expected in (
            ("+18% above normal", ("+18%", "above normal")),
            ("18% below normal", ("18%", "below normal")),
            ("+1% above normal", ("+1%", "above normal")),
            ("1% below normal", ("1%", "below normal")),
        ):
            with self.subTest(headline=headline):
                self.assertEqual(split_headline(headline), expected)

    def test_a_word_only_headline_comes_back_whole(self):
        for headline in ("Same as normal", "At normal rating", "Use normal rating", ""):
            with self.subTest(headline=headline):
                self.assertEqual(split_headline(headline), (headline, None))

    def test_a_non_string_never_raises(self):
        self.assertEqual(split_headline(None), (None, None))
        self.assertEqual(split_headline(5), (5, None))

    def test_a_percent_with_nothing_after_it_is_word_only(self):
        self.assertEqual(split_headline("18% "), ("18% ", None))
        self.assertEqual(split_headline("18%"), ("18%", None))


class CitySlugTests(SimpleTestCase):
    def test_the_slugs_in_city_order(self):
        self.assertEqual(
            [slug_for_key(key) for key, _ in CITIES],
            ["austin", "corpus-christi", "midland", "el-paso"],
        )
        self.assertEqual(list(CITY_SLUGS.values()), ["austin", "corpus-christi", "midland", "el-paso"])

    def test_the_two_lookups_round_trip(self):
        for key, _ in CITIES:
            with self.subTest(key=key):
                self.assertEqual(key_for_slug(slug_for_key(key)), key)

    def test_an_unknown_or_non_string_slug_is_no_city(self):
        for slug in ("atlantis", "Austin", "AUSTIN", "el_paso", "", None, 5, ["austin"]):
            with self.subTest(slug=slug):
                self.assertIsNone(key_for_slug(slug))

    def test_an_unknown_or_non_string_key_has_no_slug(self):
        for key in ("Austin", "austin", "", None, 5, ["AUSTIN"]):
            with self.subTest(key=key):
                self.assertIsNone(slug_for_key(key))
