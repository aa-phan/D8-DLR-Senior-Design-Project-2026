"""DATA-06, automated half: no code path combines cities' rating or capacity values.

Reads the source of every application module (tests and migrations excluded) and reports any
call to sum, min, max or a statistics function whose arguments mention a rating value or the
per-city collections. Counting cities per state is allowed because it names none of these.
The requirement's Done-when is a code review, which stays a human check.
"""

import ast
from pathlib import Path

from django.test import SimpleTestCase

ROOT = Path(__file__).resolve().parents[2]  # the frontend directory
SCANNED = ("dlrcore", "homepage", "citydetail")
SKIPPED_DIRS = {"tests", "migrations", "__pycache__", ".venv"}

COMBINERS = {
    "sum", "min", "max", "fsum", "mean", "fmean", "median", "median_low", "median_high",
    "median_grouped", "mode", "multimode", "harmonic_mean", "geometric_mean", "stdev",
    "pstdev", "variance", "pvariance", "quantiles", "average", "prod",
}
MENTIONS = ("rating_amps", "static_rating_amps", "amps", "rows_by_city", "cities", "CITIES")


def _call_name(call):
    func = call.func
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        return func.attr
    return None


def find_combinations(source, filename="<source>"):
    """(filename, line, call text) for each combining call that mentions a city value."""
    offenders = []
    for node in ast.walk(ast.parse(source, filename)):
        if not isinstance(node, ast.Call) or _call_name(node) not in COMBINERS:
            continue
        parts = [ast.unparse(arg) for arg in node.args]
        parts += [ast.unparse(keyword.value) for keyword in node.keywords]
        text = " ".join(parts)
        if any(word in text for word in MENTIONS):
            offenders.append((filename, node.lineno, ast.unparse(node)))
    return offenders


def application_files():
    for package in SCANNED:
        for path in sorted((ROOT / package).rglob("*.py")):
            if not SKIPPED_DIRS.intersection(path.relative_to(ROOT).parts):
                yield path


class ScannerTests(SimpleTestCase):
    """The scan has to be able to fail, or a pass means nothing."""

    def flagged(self, source):
        return find_combinations(source)

    def test_flags_max_over_ratings(self):
        self.assertTrue(self.flagged("x = max(r['rating_amps'] for r in rows)"))

    def test_flags_sum_over_the_city_rows(self):
        self.assertTrue(self.flagged("x = sum(result.rows_by_city.values())"))

    def test_flags_statistics_calls_by_attribute(self):
        self.assertTrue(self.flagged("x = statistics.mean([a['static_rating_amps'] for a in c])"))
        self.assertTrue(self.flagged("x = fmean(amps)"))

    def test_flags_a_keyword_argument(self):
        self.assertTrue(self.flagged("x = max(0, key=lambda c: c.rating_amps)"))

    def test_flags_min_over_the_city_list(self):
        self.assertTrue(self.flagged("x = min(CITIES)"))

    def test_allows_counting_cities_and_unrelated_arithmetic(self):
        self.assertEqual(self.flagged("n = len(cities)"), [])
        self.assertEqual(self.flagged("n = sum(1 for c in states if c.code == 'data_late')"), [])
        self.assertEqual(self.flagged("x = max(0, floor(LATE_AFTER_S - effective_s))"), [])

    def test_reports_file_and_line(self):
        (offender,) = find_combinations("a = 1\nb = max(amps)\n", "demo.py")
        self.assertEqual(offender[:2], ("demo.py", 2))


class NoCrossCityTests(SimpleTestCase):
    def test_files_are_found(self):
        names = {path.name for path in application_files()}
        self.assertTrue({"states.py", "payload.py", "datalayer.py", "views.py"} <= names)

    def test_no_application_code_combines_cities(self):
        offenders = []
        for path in application_files():
            offenders += find_combinations(
                path.read_text(encoding="utf-8"), str(path.relative_to(ROOT))
            )
        self.assertEqual(
            offenders,
            [],
            "calls that combine city values (DATA-06):\n"
            + "\n".join(f"{name}:{line}: {text}" for name, line, text in offenders),
        )
