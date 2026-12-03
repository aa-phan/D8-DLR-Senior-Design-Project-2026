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

# Technical details: the native <details class="technical"> element only (it never nests another
# <details>). The history's "Show as table" disclosure (class chart-table) is NOT exempt, so its
# table is scanned like the rest of the page (ch. 2.3).
_DETAILS_BLOCK = re.compile(
    r"<details\b[^>]*\bclass=\"technical\"[^>]*>.*?</details>", re.DOTALL | re.IGNORECASE
)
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
        self.assertIn('<details class="technical"', html)
        self.assertIn("Zebra basis text 7QX", html)
        stripped = plain_language_html(html)
        self.assertNotIn('<details class="technical"', stripped)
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


# --- Plan 02-06: every Rating history and Tomorrow's outlook state, on the page and in the -------
# --- endpoint fragments. -------------------------------------------------------------------------

from citydetail.tests.fixtures import (  # noqa: E402
    HISTORY_BACKFILL_ROWS,
    HISTORY_SINGLE_ROW,
    HISTORY_UI09_ROWS,
    history_rows,
    status_row,
    upcoming_row,
)

_OUTLOOK_TIMES = (
    "2026-12-03T00:00:00+00:00",
    "2026-12-03T06:00:00+00:00",
    "2026-12-03T12:00:00+00:00",
    "2026-12-03T18:00:00+00:00",
)


def _outlook_reads(city="AUSTIN", count=4, **status_overrides):
    rows = tuple(upcoming_row(time, city=city) for time in _OUTLOOK_TIMES[:count])
    return {
        "upcoming": _fake_day_ahead({city: rows}),
        "status": _fake_status({city: status_row(city=city, **status_overrides)}),
    }


def _populated(**overrides):
    """Healthy history and outlook reads for Austin; ``overrides`` replace any one of them."""
    reads = {"history": _fake_history(rows=HISTORY_UI09_ROWS), **_outlook_reads()}
    reads.update(overrides)
    return reads


# (label, keyword arguments for ``detail_get`` and ``test_endpoint.data_get``).
NEW_SECTION_STATES = (
    ("history UI-09 populated", _populated()),
    ("history archive rows", _populated(history=_fake_history(rows=HISTORY_BACKFILL_ROWS))),
    ("history single row", _populated(history=_fake_history(rows=HISTORY_SINGLE_ROW))),
    ("history 168 rows", _populated(history=_fake_history(rows=history_rows(168)))),
    ("history zero rows", _populated(history=_fake_history())),
    (
        "history never succeeded",
        _populated(history=_fake_history(db_ok=False, never_had_data=True)),
    ),
    (
        "history failed after success",
        _populated(history=_fake_history(rows=HISTORY_UI09_ROWS, db_ok=False)),
    ),
    (
        "history Data late card",
        _populated(card_rows=[ROW_LATE_91], newest=_fake_newest(row=ROW_LATE)),
    ),
    (
        "history loading",
        {
            "card_error": "timeout",
            "newest": _fake_newest(row=None, never_had_data=True, timed_out=True),
        },
    ),
    ("outlook rows", _populated()),
    ("outlook is late", _populated(**_outlook_reads(is_late=True))),
    ("outlook empty", _populated(upcoming=_fake_day_ahead())),
    (
        "outlook never succeeded",
        _populated(upcoming=_fake_day_ahead(db_ok=False, never_had_data=True)),
    ),
    (
        "outlook failed after success",
        _populated(
            upcoming=_fake_day_ahead(
                {"AUSTIN": tuple(upcoming_row(time) for time in _OUTLOOK_TIMES)}, db_ok=False
            )
        ),
    ),
    ("outlook one row", _populated(**_outlook_reads(count=1))),
    ("El Paso", {"slug": "el-paso", **_outlook_reads(city="EL_PASO")}),
)  # fmt: skip


def new_section_states():
    """Yield (label, kwargs) for the history and outlook states (shared with the other guards)."""
    yield from NEW_SECTION_STATES


def fragments_of(body):
    """Every endpoint fragment as (name, markup); a block with no fragments yields nothing."""
    for block, names in (("history", ("body", "tables")), ("outlook", ("body",))):
        fragments = body[block]["fragments"]
        if fragments:
            for name in names:
                yield f"{block}.{name}", fragments[name]


def _scanned(markup):
    """Visible text, title and aria-label text of a piece of markup (no exemption at all)."""
    return visible_text(markup)


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class NewSectionWordingTests(SimpleTestCase):
    """Rating history and Tomorrow's outlook, in every state, obey ch. 2.3 on the page and in the
    refresh fragments (SVG text, title and aria-label included)."""

    def setUp(self):
        cache.clear()

    def test_every_new_state_on_the_page_is_free_of_forbidden_wording(self):
        seen = 0
        for label, kwargs in new_section_states():
            with self.subTest(page=label):
                response = detail_get(self.client, **kwargs)
                self.assertEqual(response.status_code, 200)
                text = plain_language_text(response.content.decode())
                self.assertEqual(violations(text), [], f"{label}: {text}")
            seen += 1
        self.assertEqual(seen, len(NEW_SECTION_STATES))

    def test_every_new_state_in_the_endpoint_fragments_is_free_of_forbidden_wording(self):
        from citydetail.tests.test_endpoint import body_of, data_get

        scanned = 0
        for label, kwargs in new_section_states():
            body = body_of(data_get(self.client, **kwargs))
            for name, markup in fragments_of(body):
                with self.subTest(state=label, fragment=name):
                    text = _scanned(markup)
                    self.assertEqual(violations(text), [], f"{label} {name}: {text}")
                scanned += 1
            for name in ("history", "outlook"):
                with self.subTest(state=label, block=name):
                    for key in ("time_line", "notice"):
                        value = body[name].get(key)
                        if value:
                            self.assertEqual(violations(value), [], f"{label} {name}.{key}")
        self.assertGreater(scanned, 20)

    def test_the_history_captions_in_the_endpoint_are_free_of_forbidden_wording(self):
        from citydetail.tests.test_endpoint import body_of, data_get

        body = body_of(data_get(self.client, **_populated()))
        for key, caption in body["history"]["captions"].items():
            with self.subTest(window=key):
                self.assertTrue(caption)
                self.assertEqual(violations(caption), [])

    def test_the_fragments_hold_text_the_scan_can_see(self):
        # The scan means nothing if it reads an empty string.
        from citydetail.tests.test_endpoint import body_of, data_get

        body = body_of(data_get(self.client, **_populated()))
        body_text = _scanned(body["history"]["fragments"]["body"])
        self.assertIn("Weather-based rating", body_text)
        self.assertIn("Rating history, newest first", _scanned(body["history"]["fragments"]["tables"]))
        self.assertIn("Predicted", _scanned(body["outlook"]["fragments"]["body"]))
        # A chart point's aria-label is read too.
        self.assertRegex(body["history"]["fragments"]["body"], r'aria-label="[^"]+"')


@override_settings(ROOT_URLCONF="citydetail.tests.urls", INSTALLED_APPS=_APPS)
class NewSectionGuardCanFailTests(SimpleTestCase):
    """The guard has to be able to fail where the new sections can carry a word."""

    def setUp(self):
        cache.clear()

    def _page(self, **kwargs):
        return detail_get(self.client, **(kwargs or _populated())).content.decode()

    def test_show_as_table_disclosure_is_scanned(self):
        crafted = (
            '<details class="technical"><summary>Technical details</summary>'
            "<p>Times in UTC, station_id, dynamic line rating</p></details>"
            '<details class="chart-table"><summary>Show as table</summary>'
            '<div data-history-tables><table><tbody><tr><td>fallback hour</td></tr></tbody></table>'
            "</div></details>"
        )
        found = violations(plain_language_text(crafted))
        # The disclosure's table cell is reported ...
        self.assertIn("fallback", found)
        # ... while the Technical details block beside it is still exempt.
        self.assertNotIn("UTC", found)
        self.assertNotIn("dynamic", found)
        # On the real page the disclosure survives the exemption and its table is scanned.
        stripped = plain_language_html(self._page())
        self.assertIn('<details class="chart-table"', stripped)
        self.assertIn("data-history-row", stripped)

    def test_a_forbidden_word_in_the_history_table_is_caught(self):
        page = self._page()
        match = re.search(r'<tr data-history-row[^>]*><td>([^<]+)</td>', page)
        self.assertIsNotNone(match)
        injected = page.replace(match.group(0), match.group(0) + "<td>dynamic</td>", 1)
        self.assertTrue(violations(plain_language_text(injected)))

    def test_a_forbidden_word_in_a_history_tooltip_is_caught(self):
        page = self._page()
        match = re.search(r'<g data-point [^>]*aria-label="([^"]+)"', page)
        self.assertIsNotNone(match)
        injected = page.replace(match.group(1), match.group(1) + " UTC", 1)
        self.assertTrue(violations(plain_language_text(injected)))

    def test_a_forbidden_word_in_the_outlook_notice_is_caught(self):
        page = self._page(**_populated(**_outlook_reads(is_late=True)))
        notice = "Outlook delayed. Some expected values have not arrived yet."
        self.assertIn(notice, page)
        self.assertTrue(violations(plain_language_text(page.replace(notice, notice + " fallback"))))

    def test_a_forbidden_word_in_an_endpoint_fragment_is_caught(self):
        from citydetail.tests.test_endpoint import body_of, data_get

        body = body_of(data_get(self.client, **_populated()))
        markup = body["outlook"]["fragments"]["body"]
        self.assertEqual(violations(_scanned(markup)), [])
        self.assertTrue(violations(_scanned(markup.replace("Predicted", "Predicted UTC"))))
