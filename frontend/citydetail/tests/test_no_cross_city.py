"""DATA-06 / T-01-04, re-run against the ``citydetail`` app: no code combines cities' values.

The foundation scan (``dlrcore.tests.test_no_cross_city``) walks ``dlrcore`` and ``homepage`` only.
This module reuses its AST scanner (``find_combinations``) over this app's own modules (tests and
migrations excluded). The detail read, ``get_city_newest``, is single-city by construction; this
checks that nothing in the app then sums, takes the min or max of, or averages city values.

NOTE for Aaron: add ``citydetail`` to the foundation ``SCANNED`` tuple in
``dlrcore/tests/test_no_cross_city.py`` once the app is wired in (plan 03) so the shared scan
covers it too. This plan deliberately edits no ``dlrcore`` file.
"""

from pathlib import Path

from django.test import SimpleTestCase

from dlrcore.tests.test_no_cross_city import SKIPPED_DIRS, find_combinations

ROOT = Path(__file__).resolve().parents[2]  # the frontend directory
PACKAGE = "citydetail"


def citydetail_files():
    for path in sorted((ROOT / PACKAGE).rglob("*.py")):
        if not SKIPPED_DIRS.intersection(path.relative_to(ROOT).parts):
            yield path


class CityDetailScanTests(SimpleTestCase):
    def test_application_files_are_found(self):
        names = {path.name for path in citydetail_files()}
        self.assertTrue({"views.py", "formatting.py", "urls.py", "apps.py"} <= names)

    def test_tests_are_skipped(self):
        names = {path.name for path in citydetail_files()}
        self.assertFalse({"test_view.py", "fixtures.py", "test_no_cross_city.py"} & names)

    def test_the_scanner_can_fail_on_this_apps_own_vocabulary(self):
        # The scan has to be able to fail, or a pass means nothing.
        self.assertTrue(find_combinations("x = max(r['rating_amps'] for r in rows)"))
        self.assertTrue(find_combinations("x = sum(c['static_rating_amps'] for c in cities)"))

    def test_no_citydetail_code_combines_cities(self):
        offenders = []
        for path in citydetail_files():
            offenders += find_combinations(
                path.read_text(encoding="utf-8"), str(path.relative_to(ROOT))
            )
        self.assertEqual(
            offenders,
            [],
            "calls that combine city values (DATA-06):\n"
            + "\n".join(f"{name}:{line}: {text}" for name, line, text in offenders),
        )
