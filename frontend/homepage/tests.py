import ast
import json
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.cache import cache
from django.test import SimpleTestCase, TestCase, override_settings

from dlrcore.datalayer import get_latest_ratings
from dlrcore.payload import build_payload, build_unavailable_payload
from dlrcore.supabase import UpstreamError
from dlrcore.tests.browser import ONE_CARD_URL, one_card_path
from dlrcore.tests.fixtures import (
    ROW_AGE_NULL,
    ROW_EXTRA_COLUMN,
    ROW_FALLBACK_EMPTY,
    ROW_FALLBACK_EXHAUSTED_G4,
    ROW_FALLBACK_G4,
    ROW_FALLBACK_G4_G1,
    ROW_FALLBACK_NO_STATIC,
    ROW_LATE_91,
    ROW_WEATHER_BASED,
    rows_three_cities,
)


# ---------------------------------------------------------------------------
# Page parsing helpers. The standard library parser builds a small element tree so the
# tests can ask what a visitor sees (hidden elements, scripts and templates excluded).
# ---------------------------------------------------------------------------

_VOID = {"meta", "link", "br", "hr", "img", "input", "area", "base", "col", "embed", "source"}
_INLINE = {"span", "a", "b", "strong", "em", "small", "code"}
_NOT_TEXT = {"script", "style", "template", "head"}


class Node:
    def __init__(self, tag, attrs=(), parent=None):
        self.tag = tag
        self.attrs = {key: ("" if value is None else value) for key, value in attrs}
        self.parent = parent
        self.children = []

    def get(self, name):
        return self.attrs.get(name)

    def has(self, name):
        return name in self.attrs

    def hidden(self):
        node = self
        while node is not None:
            if "hidden" in node.attrs:
                return True
            node = node.parent
        return False

    def walk(self):
        yield self
        for child in self.children:
            if isinstance(child, Node):
                yield from child.walk()

    def find_all(self, tag=None, class_=None, **attrs):
        wanted = {key.replace("_", "-"): value for key, value in attrs.items()}
        found = []
        for node in self.walk():
            if node is self or (tag is not None and node.tag != tag):
                continue
            if class_ is not None and class_ not in node.attrs.get("class", "").split():
                continue
            if all(node.attrs.get(key) == value for key, value in wanted.items()):
                found.append(node)
        return found

    def one(self, tag=None, class_=None, **attrs):
        found = self.find_all(tag, class_, **attrs)
        if len(found) != 1:
            raise AssertionError(f"expected one {tag} {class_} {attrs}, found {len(found)}")
        return found[0]

    def text(self, visible=True):
        parts = []
        self._collect(parts, visible)
        return re.sub(r"\s+", " ", "".join(parts)).strip()

    def raw_text(self):
        return "".join(child for child in self.children if isinstance(child, str))

    def _collect(self, parts, visible):
        if visible and (self.tag in _NOT_TEXT or "hidden" in self.attrs):
            return
        block = self.tag not in _INLINE
        if block:
            parts.append(" ")
        for child in self.children:
            if isinstance(child, str):
                parts.append(child)
            else:
                child._collect(parts, visible)
        if block:
            parts.append(" ")


class _Builder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("[document]")
        self.current = self.root

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs, self.current)
        self.current.children.append(node)
        if tag not in _VOID:
            self.current = node

    def handle_startendtag(self, tag, attrs):
        self.current.children.append(Node(tag, attrs, self.current))

    def handle_endtag(self, tag):
        node = self.current
        while node is not self.root and node.tag != tag:
            node = node.parent
        if node is not self.root:
            self.current = node.parent

    def handle_data(self, data):
        self.current.children.append(data)


def parse(html):
    builder = _Builder()
    builder.feed(html)
    builder.close()
    return builder.root


def panel_of(root):
    return root.one("section", class_="city-panel")


def slot(node, name):
    return node.one(data_slot=name)


def banners_in_slot(root):
    return root.one(class_="banner-slot").find_all(class_="banner")


def visible_reasons(panel):
    return [li.text() for li in panel.find_all("li", data_slot="reason") if not li.hidden()]


def panel_html(body):
    start = body.index('<section class="city-panel"')
    return body[start : body.index("</section>", start) + len("</section>")]


class PageTestCase(TestCase):
    """Fetches a page with the database stubbed and returns the parsed tree."""

    def setUp(self):
        cache.clear()

    def render(self, url, rows):
        with mock.patch("dlrcore.supabase.fetch", return_value=rows) as fetch:
            response = self.client.get(url)
        self.assertEqual(response.status_code, 200, url)
        return response, parse(response.content.decode()), fetch

    def render_error(self, url, kind):
        with mock.patch("dlrcore.supabase.fetch", side_effect=UpstreamError(kind)) as fetch:
            response = self.client.get(url)
        self.assertEqual(response.status_code, 200, url)
        return response, parse(response.content.decode()), fetch


# ---------------------------------------------------------------------------
# Task 1: the tracer
# ---------------------------------------------------------------------------


class HomePageTest(TestCase):
    def test_uses_overview_template(self):
        cache.clear()
        with mock.patch("dlrcore.supabase.fetch", return_value=[]):
            response = self.client.get("/")
        self.assertTemplateUsed(response, "overview.html")


class OneCardTracerTests(TestCase):
    """The one-card page: one city's panel is filled by Django from the shared payload inside
    the shared shell."""

    def setUp(self):
        cache.clear()

    def test_austin_panel_renders_inside_the_shared_shell(self):
        with mock.patch("dlrcore.supabase.fetch", return_value=[ROW_WEATHER_BASED]):
            response = self.client.get(one_card_path("Austin"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "history.html")
        self.assertTemplateUsed(response, "dlrcore/base.html")
        body = response.content.decode()
        self.assertTrue(body.startswith("<!DOCTYPE html>"))
        self.assertIn('<html lang="en">', body)
        self.assertIn("<title>Rating history - Line ratings</title>", body)
        self.assertIn('data-city="AUSTIN"', body)
        self.assertIn("Weather-based rating", body)
        self.assertIn("+18% above normal", body)
        self.assertIn("2,150 A per wire · normal 1,825 A", body)
        self.assertIn("Updated 12 min ago", body)
        self.assertNotIn("Dynamic Line Rating", body)

    def test_five_page_views_make_one_database_request(self):
        with mock.patch("dlrcore.supabase.fetch", return_value=[ROW_WEATHER_BASED]) as fetch:
            for _ in range(5):
                self.assertEqual(self.client.get(one_card_path("Austin")).status_code, 200)
        self.assertEqual(fetch.call_count, 1)


# ---------------------------------------------------------------------------
# Task 2: fail-safe states and banners
# ---------------------------------------------------------------------------


class LoadingStateTests(PageTestCase):
    """UI-13: a first answer that times out gives the Loading shell and no initial payload."""

    def test_first_answer_timing_out_shows_loading(self):
        _, root, _ = self.render_error(one_card_path("Austin"), "timeout")
        panel = panel_of(root)
        self.assertEqual(panel.get("data-state"), "loading")
        self.assertEqual(panel.get("data-role"), "neutral")
        self.assertEqual(panel.get("aria-busy"), "true")
        self.assertEqual(slot(panel, "label").text(), "Loading")
        bars = [bar for bar in panel.find_all(data_slot="placeholder") if not bar.hidden()]
        self.assertEqual(len(bars), 3)
        self.assertTrue(all(svg.has("hidden") for svg in panel.find_all("svg")))
        self.assertEqual(banners_in_slot(root), [])
        self.assertEqual(root.find_all(id="dlr-initial-payload"), [])

    def test_loading_panel_text_is_only_the_name_and_loading(self):
        _, root, _ = self.render_error(one_card_path("Austin"), "timeout")
        text = panel_of(root).text()
        self.assertEqual(text, "Austin Loading")
        # EDGE UI-13 encoding: isdigit() also catches full-width and other Unicode digits.
        self.assertFalse(any(ch.isdigit() for ch in text))

    def test_fast_failure_is_not_loading(self):
        _, root, _ = self.render_error(one_card_path("Austin"), "connection")
        self.assertEqual(panel_of(root).get("data-state"), "data_unavailable")
        self.assertFalse(panel_of(root).has("aria-busy"))


class DataUnavailableTests(PageTestCase):
    """The database was never reached and failed fast: an explicit, calm state."""

    def test_panel_shows_data_unavailable_with_the_sentence(self):
        _, root, _ = self.render_error(one_card_path("Austin"), "connection")
        panel = panel_of(root)
        self.assertEqual(slot(panel, "label").text(), "Data unavailable")
        self.assertEqual(slot(panel, "headline").text(), "Use normal rating")
        dash = slot(panel, "amps-missing")
        self.assertFalse(dash.hidden())
        self.assertEqual(dash.get("title"), "No data")
        self.assertIn("No data", dash.text(visible=False))
        self.assertEqual(
            slot(panel, "age").text(),
            "Can't show a rating for Austin right now. "
            "This page updates automatically when the rating is back.",
        )
        self.assertTrue(slot(panel, "amps").hidden())

    def test_banner_says_no_ratings_have_been_received(self):
        _, root, _ = self.render_error(one_card_path("Austin"), "connection")
        (banner,) = banners_in_slot(root)
        self.assertEqual(banner.get("data-banner"), "never")
        self.assertEqual(
            banner.text(), "Can't reach the rating database. No ratings have been received yet."
        )
        self.assertEqual(root.one("script", id="dlr-initial-payload").get("type"), "application/json")


class DatabaseBannerTests(PageTestCase):
    """UI-14, D-05, D-07: the last values, aged, under the database banner."""

    def test_healthy_database_has_the_slot_but_no_banner(self):
        _, root, _ = self.render(one_card_path("Austin"), [ROW_WEATHER_BASED])
        slot_element = root.one(class_="banner-slot")
        self.assertEqual(slot_element.get("data-slot"), "banner")
        self.assertEqual(slot_element.get("role"), "status")
        self.assertEqual(slot_element.get("aria-live"), "polite")
        self.assertEqual(banners_in_slot(root), [])

    def test_failure_after_success_keeps_values_under_the_database_banner(self):
        success_time = datetime(2026, 11, 26, 20, 5, tzinfo=timezone.utc)
        with mock.patch("dlrcore.datalayer._utcnow", return_value=success_time):
            _, before, _ = self.render(one_card_path("Austin"), [ROW_WEATHER_BASED])
        with override_settings(DLR_CACHE_TTL_S=0):
            _, after, _ = self.render_error(one_card_path("Austin"), "connection")

        self.assertEqual(banners_in_slot(before), [])
        (banner,) = banners_in_slot(after)
        self.assertEqual(banner.get("data-banner"), "database")
        self.assertEqual(
            banner.text(),
            "Can't reach the rating database since 2:05 PM CST. "
            "Ratings below are from the last successful update.",
        )
        self.assertEqual(slot(banner, "banner-time").text(), "2:05 PM CST")
        self.assertEqual(slot(panel_of(after), "headline").text(), "+18% above normal")

        def minutes(root):
            return int(re.search(r"(\d+) min ago", slot(panel_of(root), "age").text()).group(1))

        self.assertGreaterEqual(minutes(after), minutes(before))

    def test_the_banner_never_closes(self):
        _, root, _ = self.render_error(one_card_path("Austin"), "connection")
        (banner,) = banners_in_slot(root)
        self.assertEqual(banner.find_all("button"), [])
        self.assertEqual(banner.find_all("a"), [])


class MissingCityTests(PageTestCase):
    def test_city_with_no_row_shows_data_late_and_no_rating_yet(self):
        _, root, _ = self.render(one_card_path("El Paso"), rows_three_cities())
        panel = panel_of(root)
        self.assertEqual(slot(panel, "label").text(), "Data late")
        self.assertEqual(slot(panel, "headline").text(), "Use normal rating")
        self.assertFalse(slot(panel, "amps-missing").hidden())
        self.assertEqual(slot(panel, "age").text(), "No rating received yet")
        self.assertEqual(panel.get("data-state"), "data_late")


class LatePageTests(PageTestCase):
    def test_a_91_minute_row_shows_only_the_normal_rating(self):
        response, root, _ = self.render(one_card_path("Austin"), [ROW_LATE_91])
        panel = panel_of(root)
        self.assertEqual(slot(panel, "label").text(), "Data late")
        self.assertEqual(slot(panel, "headline").text(), "Use normal rating")
        self.assertEqual(slot(panel, "amps").text(), "1,825 A per wire")
        self.assertEqual(slot(panel, "age").text(), "Last updated 1 h 31 min ago")
        self.assertNotIn("2,150", root.text())
        self.assertNotIn("2,150", response.content.decode())
        self.assertNotIn("2150", response.content.decode())

    def test_late_is_the_caution_role_not_an_error(self):
        _, root, _ = self.render(one_card_path("Austin"), [ROW_LATE_91])
        self.assertEqual(panel_of(root).get("data-role"), "caution")
        self.assertEqual(banners_in_slot(root), [])


class FallbackPageTests(PageTestCase):
    """STA-03: Normal rating in use is the safe outcome and is never styled as a problem."""

    def test_fallback_shows_normal_rating_in_use_with_its_reason(self):
        _, root, _ = self.render(one_card_path("Austin"), [ROW_FALLBACK_G4])
        panel = panel_of(root)
        self.assertEqual(slot(panel, "label").text(), "Normal rating in use")
        self.assertEqual(slot(panel, "headline").text(), "At normal rating")
        self.assertEqual(slot(panel, "amps").text(), "1,825 A per wire")
        self.assertEqual(slot(panel, "reasons-label").text(), "Reason")
        self.assertFalse(slot(panel, "reasons-label").hidden())
        self.assertEqual(
            visible_reasons(panel), ["The calculated rating was outside the believable range"]
        )

    def test_fallback_is_neutral_and_never_an_error(self):
        _, root, _ = self.render(one_card_path("Austin"), [ROW_FALLBACK_G4])
        panel = panel_of(root)
        self.assertEqual(panel.get("data-role"), "neutral")
        self.assertEqual(slot(panel, "badge").get("data-role"), "neutral")
        self.assertEqual(root.find_all(data_role="caution"), [])
        self.assertEqual(root.find_all(data_role="error"), [])
        for node in root.walk():
            self.assertNotIn("error", node.attrs.get("class", ""))
            self.assertNotIn("warning", node.attrs.get("class", ""))
        visible_icons = [svg.get("data-icon") for svg in panel.find_all("svg") if not svg.hidden()]
        self.assertEqual(visible_icons, ["equal"])

    def test_fallback_row_that_is_not_late_has_no_banner(self):
        _, root, _ = self.render(one_card_path("Austin"), [ROW_FALLBACK_G4])
        self.assertEqual(banners_in_slot(root), [])


class ReasonBlockTests(PageTestCase):
    def test_two_codes_show_two_lines_in_check_order(self):
        _, root, _ = self.render(one_card_path("Austin"), [ROW_FALLBACK_G4_G1])
        self.assertEqual(
            visible_reasons(panel_of(root)),
            [
                "Weather sensor did not report in time",
                "The calculated rating was outside the believable range",
            ],
        )

    def test_empty_gates_say_reason_not_recorded(self):
        _, root, _ = self.render(one_card_path("Austin"), [ROW_FALLBACK_EMPTY])
        self.assertEqual(visible_reasons(panel_of(root)), ["Reason not recorded"])

    def test_exhausted_shows_only_the_station_line(self):
        _, root, _ = self.render(one_card_path("Austin"), [ROW_FALLBACK_EXHAUSTED_G4])
        self.assertEqual(
            visible_reasons(panel_of(root)), ["No weather station could be reached"]
        )

    def test_the_list_always_holds_at_least_six_slots(self):
        for row_ in (ROW_FALLBACK_G4, ROW_FALLBACK_G4_G1, ROW_FALLBACK_EMPTY, ROW_WEATHER_BASED):
            cache.clear()
            with self.subTest(status=row_["status"], gates=row_["fallback_gates"]):
                _, root, _ = self.render(one_card_path("Austin"), [row_])
                slots = panel_of(root).find_all("li", data_slot="reason")
                self.assertGreaterEqual(len(slots), 6)

    def test_weather_based_hides_the_reason_label_and_list(self):
        _, root, _ = self.render(one_card_path("Austin"), [ROW_WEATHER_BASED])
        panel = panel_of(root)
        self.assertTrue(slot(panel, "reasons-label").hidden())
        self.assertTrue(slot(panel, "reason-list").hidden())
        self.assertEqual(visible_reasons(panel), [])


class MissingValueTests(PageTestCase):
    def test_a_missing_age_shows_the_dash_and_never_none(self):
        response, root, _ = self.render(one_card_path("Austin"), [ROW_AGE_NULL])
        panel = panel_of(root)
        dash = slot(panel, "age-missing")
        self.assertFalse(dash.hidden())
        self.assertEqual(dash.get("title"), "No data")
        self.assertEqual(dash.text(), "— No data")
        self.assertTrue(slot(panel, "age").hidden())
        self.assertNotIn("None", response.content.decode())

    def test_a_missing_normal_rating_shows_the_dash_and_never_zero(self):
        response, root, _ = self.render(one_card_path("Austin"), [ROW_FALLBACK_NO_STATIC])
        panel = panel_of(root)
        self.assertFalse(slot(panel, "amps-missing").hidden())
        self.assertTrue(slot(panel, "amps").hidden())
        self.assertNotIn(" 0 A", panel.text())
        self.assertNotIn("None", response.content.decode())

    def test_a_present_value_hides_the_dash(self):
        _, root, _ = self.render(one_card_path("Austin"), [ROW_WEATHER_BASED])
        panel = panel_of(root)
        self.assertTrue(slot(panel, "amps-missing").hidden())
        self.assertTrue(slot(panel, "age-missing").hidden())
        self.assertFalse(slot(panel, "amps").hidden())
        self.assertEqual(
            slot(panel, "amps").get("title"), "The current on each wire, not the whole line's total"
        )


class UnknownColumnTests(PageTestCase):
    def test_extra_columns_leave_the_panel_byte_identical(self):
        plain, _, _ = self.render(one_card_path("Austin"), [ROW_WEATHER_BASED])
        cache.clear()
        extra, _, _ = self.render(one_card_path("Austin"), [ROW_EXTRA_COLUMN])
        self.assertEqual(panel_html(extra.content.decode()), panel_html(plain.content.decode()))


class FailureMatrixTests(PageTestCase):
    """SW-NF1, success criterion 3: every page and city answers 200 for every failure."""

    URLS = ("/", ONE_CARD_URL, one_card_path("Austin"), one_card_path("El Paso"))

    def _each_url(self, **patch_kwargs):
        for url in self.URLS:
            cache.clear()
            with self.subTest(url=url):
                with mock.patch("dlrcore.supabase.fetch", **patch_kwargs):
                    response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.content.decode().startswith("<!DOCTYPE html>"))

    def test_timeout(self):
        self._each_url(side_effect=UpstreamError("timeout"))

    def test_connection_error(self):
        self._each_url(side_effect=UpstreamError("connection"))

    def test_http_error(self):
        self._each_url(side_effect=UpstreamError("http"))

    def test_bad_json(self):
        self._each_url(side_effect=UpstreamError("decode"))

    def test_non_list_answer(self):
        self._each_url(side_effect=UpstreamError("shape"))

    def test_empty_answer(self):
        self._each_url(return_value=[])

    def test_answer_missing_a_city(self):
        self._each_url(return_value=rows_three_cities())


class EmptyStateTests(PageTestCase):
    def test_no_category_shows_the_empty_state(self):
        _, root, fetch = self.render(ONE_CARD_URL, [ROW_WEATHER_BASED])
        empty = root.one(class_="empty-state")
        self.assertEqual(empty.one("h2").text(), "Choose a city")
        self.assertEqual(
            empty.one("p").text(), "Pick a city and select Show rating to see its current rating."
        )
        self.assertEqual(root.find_all("section", class_="city-panel"), [])
        self.assertEqual(fetch.call_count, 0)

    def test_unknown_category_is_the_empty_state_with_no_request(self):
        for value in ("Atlantis", "AUSTIN", "austin", "Austin%20", "'%20OR%201=1%20--", ""):
            cache.clear()
            with self.subTest(value=value):
                _, root, fetch = self.render(one_card_path(value), [ROW_WEATHER_BASED])
                self.assertEqual(root.one(class_="empty-state").one("h2").text(), "Choose a city")
                self.assertEqual(root.find_all("section", class_="city-panel"), [])
                self.assertEqual(fetch.call_count, 0)

    def test_placeholder_is_disabled_and_selected_when_nothing_is_chosen(self):
        _, root, _ = self.render(one_card_path("Atlantis"), [])
        option = root.one("select").find_all("option")[0]
        self.assertTrue(option.has("disabled"))
        self.assertTrue(option.has("selected"))
        self.assertEqual(option.text(), "Choose a city")

    def test_city_form_is_a_plain_get_form(self):
        _, root, _ = self.render(one_card_path("Austin"), [ROW_WEATHER_BASED])
        form = root.one("form")
        self.assertEqual(form.get("method"), "get")
        label = form.one("label")
        self.assertEqual(label.text(), "City")
        self.assertEqual(label.get("for"), "city-select")
        select = form.one("select")
        self.assertEqual(select.get("id"), "city-select")
        self.assertFalse(select.has("onchange"))
        names = [o.text() for o in select.find_all("option")[1:]]
        self.assertEqual(names, ["Austin", "Corpus Christi", "Midland", "El Paso"])
        selected = [o.text() for o in select.find_all("option") if o.has("selected")]
        self.assertEqual(selected, ["Austin"])
        button = form.one("button")
        self.assertEqual(button.text(), "Show rating")
        self.assertEqual(button.get("type"), "submit")


class LiveHooksTests(PageTestCase):
    """The DOM contract plan 01-07's script and dashboard-detail rely on."""

    def _healthy(self):
        with mock.patch("dlrcore.datalayer._monotonic", return_value=1000.0):
            return self.render(one_card_path("Austin"), [ROW_WEATHER_BASED])

    def test_main_carries_the_live_attributes(self):
        _, root, _ = self._healthy()
        main = root.one("main")
        self.assertEqual(main.get("id"), "main")
        self.assertTrue(main.has("data-live-root"))
        self.assertEqual(main.get("data-api-url"), "/api/ratings/")
        self.assertRegex(main.get("data-generated-display"), r"^\d{1,2}:\d{2} [AP]M C[SD]T$")

    def test_the_three_banner_templates_exist_with_empty_time_spans(self):
        _, root, _ = self._healthy()
        for kind in ("database", "never", "server"):
            with self.subTest(kind=kind):
                template = root.one("template", id=f"dlr-banner-{kind}")
                banner = template.one(class_="banner")
                self.assertEqual(banner.get("data-banner"), kind)
                if kind == "never":
                    self.assertEqual(banner.find_all(data_slot="banner-time"), [])
                else:
                    self.assertEqual(slot(banner, "banner-time").text(), "")

    def test_the_announcer_holds_one_empty_paragraph_per_panel(self):
        _, root, _ = self._healthy()
        announcer = root.one(data_slot="announcer")
        self.assertIn("sr-only", announcer.get("class").split())
        self.assertEqual(announcer.get("aria-live"), "polite")
        paragraphs = announcer.find_all("p")
        self.assertEqual([p.get("data-announce-city") for p in paragraphs], ["AUSTIN"])
        self.assertEqual(paragraphs[0].text(), "")

    def test_the_initial_payload_equals_the_built_payload(self):
        _, root, _ = self._healthy()
        script = root.one("script", id="dlr-initial-payload")
        self.assertEqual(script.get("type"), "application/json")
        embedded = json.loads(script.raw_text())
        with mock.patch("dlrcore.supabase.fetch", return_value=[ROW_WEATHER_BASED]):
            with mock.patch("dlrcore.datalayer._monotonic", return_value=1000.0):
                expected = build_payload(get_latest_ratings())
        self.assertEqual(
            embedded["generated_display"], root.one("main").get("data-generated-display")
        )
        embedded.pop("generated_display")
        expected.pop("generated_display")
        self.assertEqual(embedded, expected)

    def test_responses_are_never_cached(self):
        response, _, _ = self._healthy()
        self.assertIn("no-store", response["Cache-Control"])

    def test_panel_hooks(self):
        _, root, _ = self._healthy()
        panel = panel_of(root)
        self.assertEqual(panel.get("data-city"), "AUSTIN")
        self.assertEqual(panel.get("data-state"), "weather_based")
        self.assertEqual(panel.get("data-role"), "info")
        self.assertEqual(panel.get("aria-labelledby"), "city-AUSTIN-name")
        self.assertFalse(panel.has("aria-busy"))
        self.assertEqual(panel.one("h2").get("id"), "city-AUSTIN-name")
        icons = {svg.get("data-icon"): svg for svg in panel.find_all("svg")}
        self.assertEqual(set(icons), {"info", "equal", "down", "clock"})
        self.assertEqual([k for k, svg in icons.items() if not svg.has("hidden")], ["info"])
        self.assertTrue(all(svg.get("aria-hidden") == "true" for svg in icons.values()))
        placeholders = panel.find_all(data_slot="placeholder")
        self.assertEqual(len(placeholders), 3)
        self.assertTrue(
            all(bar.has("hidden") and bar.get("aria-hidden") == "true" for bar in placeholders)
        )


class UnavailablePayloadTests(PageTestCase):
    """Every live page carries the server's own Data unavailable entries (WR-02, WR-04), so a
    card the script cannot fill still shows the server's words."""

    def test_a_healthy_page_embeds_the_unavailable_payload(self):
        _, root, _ = self.render(one_card_path("Austin"), [ROW_WEATHER_BASED])
        script = root.one("script", id="dlr-unavailable-payload")
        self.assertEqual(script.get("type"), "application/json")
        embedded = json.loads(script.raw_text())
        self.assertEqual(len(embedded["cities"]), 4)
        self.assertEqual({entry["state"] for entry in embedded["cities"]}, {"data_unavailable"})
        self.assertEqual(embedded["cities"], build_unavailable_payload()["cities"])
        # D-14: keys are only added; the page embeds exactly what build_unavailable_payload builds.
        self.assertEqual(set(embedded), set(build_unavailable_payload()))

    def test_the_loading_page_embeds_it_and_still_shows_only_loading(self):
        _, root, _ = self.render_error(one_card_path("Austin"), "timeout")
        text = panel_of(root).text()
        self.assertEqual(text, "Austin Loading")
        self.assertFalse(any(ch.isdigit() for ch in text))
        self.assertEqual(root.find_all(id="dlr-initial-payload"), [])
        script = root.one("script", id="dlr-unavailable-payload")
        self.assertEqual(script.get("type"), "application/json")
        cities = json.loads(script.raw_text())["cities"]
        self.assertEqual({entry["state"] for entry in cities}, {"data_unavailable"})


# ---------------------------------------------------------------------------
# Task 3: History on the same panel, and the shared stylesheet tokens
# ---------------------------------------------------------------------------


class HistoryTests(PageTestCase):
    """History no longer crashes (X1) and shows the rating it reads (X2)."""

    def test_history_renders_the_shared_panel(self):
        history, root, _ = self.render(one_card_path("Austin"), [ROW_WEATHER_BASED])
        self.assertTemplateUsed(history, "history.html")
        self.assertTemplateUsed(history, "dlrcore/_city_panel.html")
        panel = panel_of(root)
        self.assertEqual(slot(panel, "label").text(), "Weather-based rating")
        self.assertEqual(slot(panel, "headline").text(), "+18% above normal")
        self.assertEqual(slot(panel, "amps").text(), "2,150 A per wire · normal 1,825 A")
        self.assertEqual(slot(panel, "age").text(), "Updated 12 min ago")

    def test_history_titles_nav_and_note(self):
        response, root, _ = self.render(one_card_path("Austin"), [ROW_WEATHER_BASED])
        self.assertIn("<title>Rating history - Line ratings</title>", response.content.decode())
        self.assertEqual(root.one("h1").text(), "Rating history")
        nav = root.one("nav")
        self.assertEqual(nav.get("aria-label"), "Pages")
        current = [a.text() for a in nav.find_all("a") if a.get("aria-current") == "page"]
        self.assertEqual(current, ["History"])
        self.assertEqual([a.text() for a in nav.find_all("a")], ["Overview", "History", "Forecast"])
        self.assertEqual(
            root.one(class_="note").text(), "Rating history is not available on this page yet."
        )

    def test_history_has_no_old_wording_or_broken_link(self):
        response, root, _ = self.render(one_card_path("Austin"), [ROW_WEATHER_BASED])
        body = response.content.decode()
        for old in ("View details", "Trusted Duration", "Thermal Limit", "Dynamic Line Rating"):
            self.assertNotIn(old, body)
        self.assertEqual(root.one("main").find_all("a"), [])

    def test_history_without_a_city_shows_the_empty_state(self):
        response, root, fetch = self.render(ONE_CARD_URL, [ROW_WEATHER_BASED])
        self.assertEqual(root.one(class_="empty-state").one("h2").text(), "Choose a city")
        self.assertEqual(fetch.call_count, 0)

    def test_overview_marks_overview_as_the_current_page(self):
        _, root, _ = self.render("/", [])
        current = [a.text() for a in root.one("nav").find_all("a") if a.has("aria-current")]
        self.assertEqual(current, ["Overview"])

    def test_history_shows_data_unavailable_instead_of_crashing_on_a_failed_read(self):
        _, root, _ = self.render_error(one_card_path("El Paso"), "connection")
        self.assertEqual(slot(panel_of(root), "label").text(), "Data unavailable")


class ViewsModuleTests(SimpleTestCase):
    """Defect X7: the old helpers and unused imports are gone; the Forecast page is retired (D-27)."""

    def _tree(self):
        return ast.parse((Path(settings.BASE_DIR) / "homepage" / "views.py").read_text())

    def test_old_helpers_are_removed(self):
        names = {
            node.name for node in ast.walk(self._tree()) if isinstance(node, ast.FunctionDef)
        }
        self.assertNotIn("get_rating_row", names)
        assigned = {
            target.id
            for node in ast.walk(self._tree())
            if isinstance(node, ast.Assign)
            for target in node.targets
            if isinstance(target, ast.Name)
        }
        self.assertNotIn("DYNAMIC_LABEL", assigned)
        self.assertNotIn("STATIC_LABEL", assigned)

    def test_unused_imports_are_removed(self):
        imported = set()
        for node in ast.walk(self._tree()):
            if isinstance(node, ast.Import):
                imported.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                imported.update(alias.name for alias in node.names)
        # "redirect" is not in this list: D-01 and D-05 use it for the overview and city routes.
        for unused in ("HttpResponse", "time", "Decimal", "ROUND_DOWN"):
            self.assertNotIn(unused, imported)

    def test_the_forecast_page_code_is_gone(self):
        """/forecast/ is only a redirect now (citydetail.redirects); nothing of the page remains."""
        tree = self._tree()
        names = {node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)}
        assigned = {
            target.id
            for node in ast.walk(tree)
            if isinstance(node, ast.Assign)
            for target in node.targets
            if isinstance(target, ast.Name)
        }
        self.assertNotIn("forecast", names)
        self.assertNotIn("_outlook_rows", names)
        self.assertNotIn("FORECAST_ROW_LIMIT", assigned)
        self.assertFalse((Path(settings.BASE_DIR) / "homepage" / "templates" / "forecast.html").exists())


# The Phase 1 token names, at the values of the owner-approved macOS revision (04-UI-SPEC.md,
# 2026-12-01). Every name is kept so dashboard-detail's own stylesheet keeps resolving them.
_TOKENS = {
    "--space-xs": "4px", "--space-sm": "8px", "--space-md": "16px", "--space-lg": "24px",
    "--space-xl": "32px", "--space-2xl": "48px", "--space-3xl": "64px",
    "--text-body": "16px", "--text-heading": "17px", "--text-display": "20px",
    "--text-headline": "44px",
    "--color-page": "#F2F2F5", "--color-surface": "#FFFFFF", "--color-accent": "#1D1D1F",
    "--color-text": "#1D1D1F", "--color-text-muted": "#636366", "--color-border": "#86868B",
    "--color-hairline": "#E5E5EA",
    "--info-text": "#0A3F82", "--info-bg": "#E2EDFC", "--info-edge": "#0A62CC",
    "--neutral-text": "#3A3A3C", "--neutral-bg": "#EAEAEE", "--neutral-edge": "#636366",
    "--caution-text": "#643E00", "--caution-bg": "#FFEFCF", "--caution-edge": "#9E5A00",
    "--error-text": "#8A1111", "--error-bg": "#FDEBEA", "--error-edge": "#C4161C",
    "--radius": "6px",
}


class StylesheetTests(SimpleTestCase):
    """The UI-SPEC token block and the rules that keep a state change from moving anything."""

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
                found[name.strip()] = value.strip()
        return found

    def rule_for(self, selector):
        """The declarations of every rule whose selector list names exactly ``selector``."""
        merged = {}
        for text, body in self.rules:
            if selector in [part.strip() for part in text.split(",")]:
                merged.update(self.declarations(body))
        return merged

    def reduced_motion_spans(self):
        spans = []
        for match in re.finditer(r"@media[^{]*prefers-reduced-motion[^{]*\{", self.source):
            depth, index = 1, match.end()
            while depth and index < len(self.source):
                depth += {"{": 1, "}": -1}.get(self.source[index], 0)
                index += 1
            spans.append((match.start(), index))
        return spans

    def test_root_declares_every_token_with_the_ui_spec_value(self):
        root = self.rule_for(":root")
        for name, value in _TOKENS.items():
            with self.subTest(token=name):
                self.assertIn(name, root)
                self.assertEqual(root[name].upper(), value.upper())

    def test_error_tokens_are_used_only_by_banner_rules(self):
        users = [text for text, body in self.rules if "var(--error-" in body]
        self.assertTrue(users, "the banner rules should use the error tokens")
        for selector in users:
            with self.subTest(selector=selector):
                self.assertIn(".banner", selector)

    def test_neutral_badge_rules_use_only_neutral_tokens(self):
        neutral = [
            (text, body)
            for text, body in self.rules
            if "state-badge" in text and re.search(r"data-role=[\"']?neutral", text)
        ]
        self.assertTrue(neutral, "there should be a neutral badge rule")
        for text, body in neutral:
            for other in ("--info-", "--caution-", "--error-"):
                self.assertNotIn(other, body, text)
            self.assertIn("--neutral-", body)

    def test_nothing_animates(self):
        self.assertNotIn("@keyframes", self.source)
        spans = self.reduced_motion_spans()
        self.assertTrue(spans, "a prefers-reduced-motion guard is expected")
        for match in re.finditer(r"(?<![-\w])(transition|animation)[\w-]*\s*:", self.source):
            with self.subTest(declaration=match.group(0)):
                self.assertTrue(any(a <= match.start() < b for a, b in spans))

    def test_banner_slot_and_reason_block_reserve_48px(self):
        for selector in (".banner-slot", ".reasons"):
            with self.subTest(selector=selector):
                self.assertEqual(self.rule_for(selector).get("min-height"), "48px")

    def test_headline_uses_the_headline_size_and_reserves_a_line(self):
        headline = self.rule_for(".headline")
        self.assertEqual(headline.get("font-size"), "var(--text-headline)")
        self.assertIn("min-height", headline)

    def test_hidden_attribute_wins_over_component_display_rules(self):
        hidden = self.rule_for("[hidden]")
        self.assertEqual(hidden.get("display"), "none !important")

    def test_layout_locks(self):
        self.assertEqual(self.rule_for(".city-panel").get("max-width"), "640px")
        self.assertEqual(self.rule_for(".page").get("max-width"), "1440px")
        self.assertEqual(self.rule_for(".state-badge").get("display"), "inline-flex")

    def test_numbers_use_tabular_figures(self):
        for selector in (".headline", ".amps-line", ".age-line"):
            with self.subTest(selector=selector):
                self.assertEqual(
                    self.rule_for(selector).get("font-variant-numeric"), "tabular-nums"
                )
