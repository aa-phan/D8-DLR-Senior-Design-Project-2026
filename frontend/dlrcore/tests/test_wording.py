"""Ch. 2.3 plain-language rule, STA-03: the operator-facing pages never use engineering words.

Every page is rendered in every state with the database stubbed. The text a visitor can read
(or a screen reader announces) is collected with the standard library parser and searched for
the forbidden vocabulary. Element text outside script and style counts, including the text in
template elements and hidden elements, and so do the title element and the title and
aria-label attributes. Class names, ids and other attributes are not text.
"""

import re
from html.parser import HTMLParser
from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase, TestCase, override_settings

from dlrcore.supabase import UpstreamError
from dlrcore.tests.fixtures import (
    ROW_AGE_NULL,
    ROW_BELOW_NORMAL,
    ROW_FALLBACK_EMPTY,
    ROW_FALLBACK_EXHAUSTED,
    ROW_FALLBACK_G4,
    ROW_FALLBACK_UNKNOWN,
    ROW_LATE_91,
    ROW_PROVISIONAL,
    ROW_SAME_AS_NORMAL,
    ROW_WEATHER_BASED,
    day_ahead_row,
    rows_all_states,
    rows_three_cities,
)

# Case-insensitive whole words (ch. 2.3 "never show the operator").
FORBIDDEN_WORDS = (
    "dynamic",
    "static",
    "DLR",
    "SLR",
    "ampacity",
    "fallback",
    "gate",
    "gates",
    "stale",
    "provisional",
    "UTC",
    "headroom",
    "uplift",
)
_WORD_PATTERN = re.compile(r"\b(" + "|".join(FORBIDDEN_WORDS) + r")\b", re.IGNORECASE)

# Case-sensitive tokens: raw codes, city keys and the stale flag's column name.
FORBIDDEN_TOKENS = (
    "G1", "G2", "G3", "G4", "G5", "G6",
    "EXHAUSTED",
    "AUSTIN", "CORPUS_CHRISTI", "MIDLAND", "EL_PASO",
    "is_stale",
)  # fmt: skip
_TOKEN_PATTERN = re.compile(r"(?<![A-Za-z0-9_])(" + "|".join(FORBIDDEN_TOKENS) + r")(?![A-Za-z0-9_])")

# A missing value must never reach the page as the word None.
_NONE_PATTERN = re.compile(r"\bNone\b")

_TEXT_ATTRIBUTES = ("title", "aria-label")


class _VisibleText(HTMLParser):
    """Collects readable text: element text, the title element and the text attributes."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self._skip = 0  # depth inside script or style
        self._in_head = False
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name in _TEXT_ATTRIBUTES and value:
                self.parts.append(value)
        if tag in ("script", "style"):
            self._skip += 1
        elif tag == "head":
            self._in_head = True
        elif tag == "title":
            self._in_title = True

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._skip:
            self._skip -= 1
        elif tag == "head":
            self._in_head = False
        elif tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._skip:
            return
        if self._in_head and not self._in_title:
            return
        self.parts.append(data)


def visible_text(html):
    """All text a visitor or a screen reader can meet in a page."""
    parser = _VisibleText()
    parser.feed(html)
    parser.close()
    return re.sub(r"\s+", " ", " ".join(parser.parts)).strip()


def violations(text, allow=()):
    """Every forbidden word, token or 'None' found in a piece of page text.

    Each phrase in ``allow`` (exact and case-sensitive) is replaced with a space before matching,
    so ch. 2.3's one exception ("provisional" except the badge in STA-05) allows only the
    capitalised badge text, never the lower-case word.
    """
    for phrase in allow:
        text = text.replace(phrase, " ")
    found = [match.group(0) for match in _WORD_PATTERN.finditer(text)]
    found += [match.group(0) for match in _TOKEN_PATTERN.finditer(text)]
    found += [match.group(0) for match in _NONE_PATTERN.finditer(text)]
    return found


# ---------------------------------------------------------------------------
# The pages in every state. Shared with test_no_secret_in_output.
# ---------------------------------------------------------------------------

LATEST_ROWS = {
    "weather-based": ROW_WEATHER_BASED,
    "below normal": ROW_BELOW_NORMAL,
    "same as normal": ROW_SAME_AS_NORMAL,
    "normal rating in use, G4": ROW_FALLBACK_G4,
    "normal rating in use, exhausted": ROW_FALLBACK_EXHAUSTED,
    "normal rating in use, unknown code": ROW_FALLBACK_UNKNOWN,
    "normal rating in use, no reason": ROW_FALLBACK_EMPTY,
    "data late (91 min)": ROW_LATE_91,
    "age missing": ROW_AGE_NULL,
    "provisional": ROW_PROVISIONAL,
}

OUTLOOK = [
    day_ahead_row("AUSTIN", "2026-11-27T21:00:00+00:00", 2100, 390, 1950, 2250),
    {**day_ahead_row("AUSTIN", "2026-11-27T22:00:00+00:00", 2000, 450), "forecast_ci_lower_amps": None},
    {**day_ahead_row("AUSTIN", "2026-11-27T23:00:00+00:00", 1900, 510), "valid_time": "bad"},
]


def _get(client, url, *, rows=None, error=None, **settings_overrides):
    """One GET with the database stubbed; returns the response."""
    patch = {"side_effect": UpstreamError(error)} if error else {"return_value": rows}
    with override_settings(**settings_overrides):
        with mock.patch("dlrcore.supabase.fetch", **patch):
            return client.get(url)


def city_page_responses(client, page):
    """Yield (label, response) for one city page ('/' or '/history/') in every state."""
    url = f"{page}?category=Austin"
    for label, source in LATEST_ROWS.items():
        cache.clear()
        yield f"{page} {label}", _get(client, url, rows=[source])
    cache.clear()
    yield f"{page} missing city", _get(client, f"{page}?category=El Paso", rows=rows_three_cities())
    cache.clear()
    yield f"{page} data unavailable", _get(client, url, error="connection")
    cache.clear()
    yield f"{page} loading", _get(client, url, error="timeout")
    cache.clear()
    _get(client, url, rows=[ROW_WEATHER_BASED])
    yield f"{page} database banner", _get(client, url, error="connection", DLR_CACHE_TTL_S=0)
    cache.clear()
    yield f"{page} no city chosen", _get(client, page, rows=[ROW_WEATHER_BASED])


def overview_responses(client):
    """Yield (label, response) for the overview at '/' in every state (15 responses)."""
    for label, source in LATEST_ROWS.items():
        cache.clear()
        yield f"overview {label}", _get(client, "/", rows=[source])
    cache.clear()
    yield "overview missing city", _get(client, "/", rows=rows_three_cities())
    cache.clear()
    yield "overview all states", _get(client, "/", rows=rows_all_states())
    cache.clear()
    yield "overview data unavailable", _get(client, "/", error="connection")
    cache.clear()
    yield "overview loading", _get(client, "/", error="timeout")
    cache.clear()
    _get(client, "/", rows=[ROW_WEATHER_BASED])
    yield "overview database banner", _get(client, "/", error="connection", DLR_CACHE_TTL_S=0)


def forecast_responses(client):
    """Yield (label, response) for the Forecast page in every state."""
    url = "/forecast/?category=Austin"
    cache.clear()
    yield "forecast with rows", _get(client, url, rows=OUTLOOK)
    cache.clear()
    yield "forecast none", _get(client, url, rows=[])
    cache.clear()
    yield "forecast failure", _get(client, url, error="connection")
    cache.clear()
    _get(client, url, rows=OUTLOOK)
    yield "forecast database banner", _get(client, url, error="connection", DLR_CACHE_TTL_S=0)
    cache.clear()
    yield "forecast no city chosen", _get(client, "/forecast/", rows=OUTLOOK)


def detail_page_responses(client):
    """Yield (label, response) for the city detail page (`/city/<slug>/`) in every state.

    The page makes two reads (the latest ratings and the city's newest row); the stub answers
    both with the same rows, which gives the detail sections their "no reading" states.
    """
    url = "/city/austin/"
    for label, source in LATEST_ROWS.items():
        cache.clear()
        yield f"detail {label}", _get(client, url, rows=[source])
    cache.clear()
    yield "detail data unavailable", _get(client, url, error="connection")
    cache.clear()
    yield "detail loading", _get(client, url, error="timeout")
    cache.clear()
    _get(client, url, rows=[ROW_WEATHER_BASED])
    yield "detail database banner", _get(client, url, error="connection", DLR_CACHE_TTL_S=0)
    cache.clear()
    yield "detail unknown city", _get(client, "/city/atlantis/", rows=[ROW_WEATHER_BASED])


# The detail page's two regions that ch. 2.3 does not constrain, removed by selector before the
# scan (never by loosening the word list): Technical details (DET-06, engineering words by spec)
# and the rating_basis text of "About this rating" (DET-05, the pipeline's own words verbatim).
_DETAIL_EXEMPT = (
    re.compile(r"<details\b.*?</details>", re.DOTALL | re.IGNORECASE),
    re.compile(r"<p\b[^>]*data-detail-slot=\"rating-basis\"[^>]*>.*?</p>", re.DOTALL | re.IGNORECASE),
)


def plain_language_html(label, html):
    """The page as ch. 2.3 constrains it: the detail page loses its two exempt regions."""
    if label.startswith("detail "):
        for region in _DETAIL_EXEMPT:
            html = region.sub(" ", html)
    return html


def every_page_response(client):
    """Yield (label, response) for the Overview, History, Forecast and city detail pages in
    every state."""
    yield from overview_responses(client)
    yield from city_page_responses(client, "/history/")
    yield from forecast_responses(client)
    yield from detail_page_responses(client)


class CheckerTests(SimpleTestCase):
    """The checker itself: it must find what it is meant to find, and ignore what it should."""

    def test_forbidden_words_are_found_case_insensitively_as_whole_words(self):
        for word in FORBIDDEN_WORDS:
            for form in (word, word.upper(), word.capitalize()):
                with self.subTest(form=form):
                    self.assertTrue(violations(f"The {form} rating"), form)

    def test_words_inside_longer_words_are_not_flagged(self):
        self.assertEqual(violations("Navigate to the aggregate statics page"), [])

    def test_codes_keys_and_none_are_found(self):
        for text in ("Code G4 here", "EXHAUSTED", "CORPUS_CHRISTI", "is_stale", "value None"):
            with self.subTest(text=text):
                self.assertTrue(violations(text))

    def test_the_allow_list_is_exact_and_case_sensitive(self):
        self.assertEqual(violations("A Provisional badge", allow=("Provisional",)), [])
        for text in ("a provisional rating", "A PROVISIONAL rating"):
            with self.subTest(text=text):
                self.assertTrue(violations(text, allow=("Provisional",)), text)
        self.assertTrue(violations("A Provisional badge"))

    def test_visible_text_reads_titles_templates_and_hidden_elements_not_scripts(self):
        html = (
            "<html><head><title>Page T</title><style>.x{}</style></head><body>"
            '<p title="Tip A">Body B</p><template><b>Template C</b></template>'
            '<span hidden>Hidden D</span><script>var s = "Script E";</script>'
            '<nav aria-label="Label F"></nav></body></html>'
        )
        text = visible_text(html)
        for expected in ("Page T", "Tip A", "Body B", "Template C", "Hidden D", "Label F"):
            self.assertIn(expected, text)
        self.assertNotIn("Script E", text)
        self.assertNotIn(".x", text)


class WordingTests(TestCase):
    """No page, in any state, shows an engineering word, a raw code, a city key or 'None'."""

    def setUp(self):
        cache.clear()

    def test_every_page_in_every_state_is_free_of_forbidden_wording(self):
        seen = 0
        for label, response in every_page_response(self.client):
            with self.subTest(page=label):
                self.assertEqual(response.status_code, 200)
                text = visible_text(plain_language_html(label, response.content.decode()))
                self.assertTrue(text)
                # ch. 2.3: "Provisional" is allowed only as the STA-05 badge on overview pages.
                allow = ("Provisional",) if label.startswith("overview ") else ()
                self.assertEqual(violations(text, allow), [], f"{label}: {text}")
            seen += 1
        # Overview: 10 rows, missing city, all states, unavailable, loading, banner = 15.
        # History: 10 rows, missing city, unavailable, loading, banner, no city = 15. Forecast 5.
        # Detail: 10 rows, unavailable, loading, banner, unknown city = 14.
        self.assertEqual(seen, 15 + 15 + 5 + 14)
