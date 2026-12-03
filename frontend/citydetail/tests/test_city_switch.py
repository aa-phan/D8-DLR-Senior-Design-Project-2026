"""The city selector on the city page: four links in the fixed order, the shown city marked."""

import re

from django.test import TestCase

from citydetail.tests.test_wording import detail_get

NAMES = ["Austin", "Corpus Christi", "Midland", "El Paso"]
SLUGS = ["austin", "corpus-christi", "midland", "el-paso"]


def _links(html):
    nav = html[html.index('class="city-switch"') :]
    nav = nav[: nav.index("</nav>")]
    return re.findall(r'<a href="([^"]+)"( aria-current="page")?>([^<]+)</a>', nav)


class CitySwitchTests(TestCase):
    def test_four_links_in_the_fixed_order_to_the_city_pages(self):
        links = _links(detail_get(self.client).content.decode())
        self.assertEqual([name for _h, _c, name in links], NAMES)
        self.assertEqual([href for href, _c, _n in links], [f"/city/{s}/" for s in SLUGS])

    def test_only_the_shown_city_is_current(self):
        for slug, name in zip(SLUGS, NAMES):
            with self.subTest(slug):
                links = _links(detail_get(self.client, slug=slug).content.decode())
                self.assertEqual([n for _h, c, n in links if c], [name])

    def test_an_unknown_city_page_still_offers_every_city_and_marks_none(self):
        links = _links(detail_get(self.client, slug="atlantis").content.decode())
        self.assertEqual([name for _h, _c, name in links], NAMES)
        self.assertEqual([n for _h, c, n in links if c], [])

    def test_the_selector_is_a_labelled_navigation_landmark(self):
        html = detail_get(self.client).content.decode()
        self.assertIn('<nav class="city-switch" aria-label="Cities">', html)
