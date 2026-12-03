"""Ch. 2.3 plain-language rule (STA-03) re-run against the detail page's own output.

The foundation guard in ``dlrcore.tests.test_wording`` covers the overview, history and forecast
pages. This module renders ``/city/<slug>/`` in every state with both database reads stubbed and
runs the SAME checker (``visible_text`` + ``violations``, the full ``FORBIDDEN_WORDS`` list,
unchanged) over the plain-language regions of the page.

Two regions are exempt, and they are removed BY SELECTOR before scanning (RESEARCH Pitfall 2),
never by loosening the word list and never through ``allow=`` (which exists only for the
capitalised "Provisional" badge):

* the native ``<details>`` block, i.e. Technical details (DET-06), where engineering vocabulary
  such as "UTC" and the raw column names are required by the spec; and
* the ``rating_basis`` body of "About this rating" (DET-05), which is the pipeline's own text
  shown character for character and may contain any wording.
"""

import re
from contextlib import ExitStack
from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase, override_settings

from citydetail.tests.fixtures import (
    ROW_FALLBACK,
    ROW_FORECAST_COLD_START,
    ROW_FORECAST_FAILED,
    ROW_FORECAST_NULL,
    ROW_FORECAST_PARTIAL,
    ROW_LATE,
    ROW_MISSING_ALL_DRIVERS,
    ROW_MISSING_ONE_DRIVER,
    ROW_POPULATED,
    _fake_day_ahead,
    _fake_history,
    _fake_newest,
    _fake_status,
    city_rating_row,
    without,
)
from citydetail.tests.test_view import _APPS
from dlrcore.supabase import UpstreamError
from dlrcore.tests.fixtures import (
    ROW_BELOW_NORMAL,
    ROW_FALLBACK_EMPTY,
    ROW_FALLBACK_EXHAUSTED,
    ROW_FALLBACK_G4,
    ROW_FALLBACK_UNKNOWN,
    ROW_LATE_91,
    ROW_PROVISIONAL,
    ROW_SAME_AS_NORMAL,
    ROW_WEATHER_BASED,
)
from dlrcore.tests.test_wording import visible_text, violations

# --- The two exempt regions, as selectors over the rendered HTML. -------------------------------

# Technical details: the whole native <details> element (it never nests another <details>).
_DETAILS_BLOCK = re.compile(r"<details\b.*?</details>", re.DOTALL | re.IGNORECASE)
# About this rating: the rating_basis paragraph, found by its data-detail-slot hook (present for
# both the populated text and the missing-value dash).
_RATING_BASIS_BODY = re.compile(
    r"<p\b[^>]*data-detail-slot=\"rating-basis\"[^>]*>.*?</p>", re.DOTALL | re.IGNORECASE
)

# Every technical column; the 19 fields, so a "without" row can drop them all.
_TECHNICAL_COLUMNS = (
    "station_id", "observation_time", "temp_source", "wind_source", "solar_source",
    "wind_speed_ms", "wind_direction_deg", "alerts", "detector_signal", "rating_mw",
    "static_rating_mw", "line_voltage_kv", "power_factor", "forecast_method",
    "forecast_horizon_min", "config_version", "run_id", "pipeline_version", "computed_at",
)  # fmt: skip


def plain_language_html(html):
    """The page with the Technical-details block and the rating_basis body removed by selector."""
    html = _DETAILS_BLOCK.sub(" ", html)
    return _RATING_BASIS_BODY.sub(" ", html)


def plain_language_text(html):
    """Readable text of the plain-language regions only (what ch. 2.3 constrains)."""
    return visible_text(plain_language_html(html))


# --- The detail page in every state. Shared with test_no_secret_in_output. ----------------------


def detail_get(
    client,
    *,
    card_rows=None,
    card_error=None,
    newest=None,
    history=None,
    upcoming=None,
    status=None,
    slug="austin",
):
    """One GET of ``/city/<slug>/`` with the card read and every detail read stubbed.

    ``get_city_newest``, ``get_city_history``, ``get_day_ahead_upcoming`` and
    ``get_day_ahead_status`` are each patched (``create=True``) with an explicit envelope, so no
    unstubbed read ever reaches the patched ``supabase.fetch`` (RESEARCH Pitfall 13). Pass an
    envelope to override a default (an empty, healthy one).
    """
    cache.clear()
    fetch = (
        {"side_effect": UpstreamError(card_error)}
        if card_error
        else {"return_value": card_rows if card_rows is not None else [ROW_WEATHER_BASED]}
    )
    with ExitStack() as stack:
        stack.enter_context(mock.patch("dlrcore.supabase.fetch", **fetch))
        stack.enter_context(
            mock.patch(
                "dlrcore.datalayer.get_city_newest",
                create=True,
                return_value=newest if newest is not None else _fake_newest(row=ROW_POPULATED),
            )
        )
        for name, result in (
            ("get_city_history", history if history is not None else _fake_history()),
            (
                "get_day_ahead_upcoming",
                upcoming if upcoming is not None else _fake_day_ahead(),
            ),
            ("get_day_ahead_status", status if status is not None else _fake_status()),
        ):
            stack.enter_context(
                mock.patch(f"dlrcore.datalayer.{name}", create=True, return_value=result)
            )
        return client.get(f"/city/{slug}/")


# A detail row with every Technical field and the rating_basis column the database did not send.
ROW_MISSING_TECHNICAL = without(ROW_POPULATED, "rating_basis", *_TECHNICAL_COLUMNS)

# (label, card rows, card error, detail newest). The card read decides the top-of-page state; the
# detail read fills the four sections.
DETAIL_STATES = (
    ("populated", [ROW_WEATHER_BASED], None, _fake_newest(row=ROW_POPULATED)),
    ("below normal", [ROW_BELOW_NORMAL], None, _fake_newest(row=ROW_POPULATED)),
    ("same as normal", [ROW_SAME_AS_NORMAL], None, _fake_newest(row=ROW_POPULATED)),
    ("normal rating in use, G4", [ROW_FALLBACK_G4], None, _fake_newest(row=ROW_FALLBACK)),
    (
        "normal rating in use, exhausted",
        [ROW_FALLBACK_EXHAUSTED],
        None,
        _fake_newest(row=ROW_FALLBACK),
    ),
    (
        "normal rating in use, unknown code",
        [ROW_FALLBACK_UNKNOWN],
        None,
        _fake_newest(row=ROW_FALLBACK),
    ),
    (
        "normal rating in use, no reason",
        [ROW_FALLBACK_EMPTY],
        None,
        _fake_newest(row=ROW_FALLBACK),
    ),
    ("data late", [ROW_LATE_91], None, _fake_newest(row=ROW_LATE)),
    ("provisional", [ROW_PROVISIONAL], None, _fake_newest(row=ROW_POPULATED)),
    ("one driver missing", [ROW_WEATHER_BASED], None, _fake_newest(row=ROW_MISSING_ONE_DRIVER)),
    ("all drivers missing", [ROW_WEATHER_BASED], None, _fake_newest(row=ROW_MISSING_ALL_DRIVERS)),
    ("forecast cold start", [ROW_WEATHER_BASED], None, _fake_newest(row=ROW_FORECAST_COLD_START)),
    ("forecast failed", [ROW_WEATHER_BASED], None, _fake_newest(row=ROW_FORECAST_FAILED)),
    ("forecast NULL", [ROW_WEATHER_BASED], None, _fake_newest(row=ROW_FORECAST_NULL)),
    ("forecast partial", [ROW_WEATHER_BASED], None, _fake_newest(row=ROW_FORECAST_PARTIAL)),
    ("technical and basis missing", [ROW_WEATHER_BASED], None, _fake_newest(row=ROW_MISSING_TECHNICAL)),
    (
        "details read failed, last values kept",
        [ROW_WEATHER_BASED],
        None,
        _fake_newest(row=ROW_POPULATED, db_ok=False),
    ),
    (
        "details never succeeded",
        [ROW_WEATHER_BASED],
        None,
        _fake_newest(row=None, db_ok=False, never_had_data=True),
    ),
    ("details have no row", [ROW_WEATHER_BASED], None, _fake_newest(row=None)),
    ("card data unavailable", None, "connection", _fake_newest(row=ROW_POPULATED)),
    ("card loading", None, "timeout", _fake_newest(row=None, never_had_data=True, timed_out=True)),
)  # fmt: skip


def detail_responses(client):
    """Yield (label, response) for the detail page in every state, plus the unknown slug."""
    for label, card_rows, card_error, newest in DETAIL_STATES:
        yield (
            f"detail {label}",
            detail_get(client, card_rows=card_rows, card_error=card_error, newest=newest),
        )
    for slug in ("corpus-christi", "midland", "el-paso"):
        yield f"detail {slug}", detail_get(client, slug=slug)
    yield "detail unknown slug", detail_get(client, slug="atlantis")
    yield "detail odd slug", detail_get(client, slug="%3Cscript%3E")


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class SelectorScopeTests(SimpleTestCase):
    """The scoping has to be real, or a clean pass means nothing."""

    def setUp(self):
        cache.clear()

    def _html(self, row):
        response = detail_get(self.client, newest=_fake_newest(row=row))
        self.assertEqual(response.status_code, 200)
        return response.content.decode()

    def test_the_exempt_regions_legitimately_hold_engineering_vocabulary(self):
        row = city_rating_row(rating_basis="A dynamic line rating (DLR) in UTC with ampacity.")
        html = self._html(row)
        # Unscoped, the page trips the guard: UTC, column names and the basis text are all there.
        unscoped = violations(visible_text(html))
        self.assertTrue(unscoped, "the exempt regions should carry words the guard forbids")
        self.assertIn("UTC", unscoped)
        # Scoped to the plain-language regions only, it is clean.
        self.assertEqual(violations(plain_language_text(html)), [])

    def test_both_exempt_regions_are_actually_removed(self):
        html = self._html(city_rating_row(rating_basis="Zebra basis text 7QX"))
        self.assertIn("<details", html)
        self.assertIn("Zebra basis text 7QX", html)
        stripped = plain_language_html(html)
        self.assertNotIn("<details", stripped)
        self.assertNotIn("Zebra basis text 7QX", stripped)
        self.assertNotIn("station_id", stripped)

    def test_the_missing_value_basis_body_is_also_removed(self):
        html = self._html(without(ROW_POPULATED, "rating_basis"))
        self.assertIn('data-detail-slot="rating-basis"', html)
        self.assertNotIn('data-detail-slot="rating-basis"', plain_language_html(html))

    def test_the_scoping_keeps_the_plain_language_sections(self):
        text = plain_language_text(self._html(ROW_POPULATED))
        for expected in (
            "Why the rating is what it is",
            "Air temperature",
            "Next hour",
            "About this rating",
            "Hotter air lowers the rating.",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)

    def test_a_forbidden_word_in_a_plain_language_section_is_still_caught(self):
        html = self._html(ROW_POPULATED)
        for original, injected in (
            ("Hotter air lowers the rating.", "Hotter air lowers the dynamic rating."),
            ("Next hour", "Next hour UTC"),
            ("Air temperature", "Air temperature AUSTIN"),
        ):
            with self.subTest(injected=injected):
                self.assertIn(original, html)
                self.assertTrue(violations(plain_language_text(html.replace(original, injected))))

    def test_the_word_list_is_the_foundation_one_unchanged(self):
        from dlrcore.tests.test_wording import FORBIDDEN_WORDS

        for word in ("dynamic", "static", "DLR", "ampacity", "fallback", "stale", "UTC", "headroom"):
            with self.subTest(word=word):
                self.assertIn(word, FORBIDDEN_WORDS)


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class DetailWordingTests(SimpleTestCase):
    """No detail page, in any state, shows an engineering word, a raw code, a key or 'None'."""

    def setUp(self):
        cache.clear()

    def test_every_detail_page_in_every_state_is_free_of_forbidden_wording(self):
        seen = 0
        for label, response in detail_responses(self.client):
            with self.subTest(page=label):
                self.assertEqual(response.status_code, 200)
                text = plain_language_text(response.content.decode())
                self.assertTrue(text)
                # ch. 2.3: "Provisional" is allowed only as the STA-05 badge on overview pages,
                # so no allow= here: the detail page must not show it at all.
                self.assertEqual(violations(text), [], f"{label}: {text}")
            seen += 1
        self.assertEqual(seen, len(DETAIL_STATES) + 5)
