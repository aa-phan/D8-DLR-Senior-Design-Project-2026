"""D-19 checks on the vendored axe-core file, and a browser smoke run of the helper.

The hash pin keeps the supply-chain approval meaningful: a later change to the file fails the
suite. The never-served checks keep a test asset away from operators (T-02-03).
"""

import inspect
from pathlib import Path

from django.contrib.staticfiles import finders
from django.test import SimpleTestCase, tag

from . import axe
from .axe import AXE_PATH, AXE_SRI, AXE_TAGS, axe_findings, sri_of
from .browser import PlaywrightTestCase, one_card_path
from .fixtures import row

APPS_ROOT = Path(__file__).resolve().parents[2]
SERVED_DIRS = [
    APPS_ROOT / app / kind for app in ("dlrcore", "homepage") for kind in ("templates", "static")
]


class AxeVendorTests(SimpleTestCase):
    def test_the_file_matches_the_pinned_release_hash(self):
        self.assertEqual(sri_of(AXE_PATH), AXE_SRI)

    def test_the_version_constant_names_the_vendored_release(self):
        self.assertEqual(axe.AXE_VERSION, "4.14.1")
        self.assertIn(AXE_SRI, (AXE_PATH.parent / "SOURCE.md").read_text(encoding="utf-8"))

    def test_the_licence_is_beside_it(self):
        licence = AXE_PATH.parent / "LICENSE-axe-core.txt"
        self.assertTrue(licence.is_file())
        self.assertIn("Mozilla Public License", licence.read_text(encoding="utf-8"))

    def test_it_is_never_served(self):
        for finder in finders.get_finders():
            for path, _storage in finder.list([]):
                self.assertFalse(
                    path.endswith(AXE_PATH.name), f"static finder {finder!r} lists {path}"
                )
        needles = (AXE_PATH.name.encode(), b"axe.run")
        for directory in SERVED_DIRS:
            if not directory.is_dir():
                continue
            for file in directory.rglob("*"):
                if not file.is_file():
                    continue
                self.assertNotEqual(file.name, AXE_PATH.name, f"{file} is a copy of the file")
                data = file.read_bytes()
                for needle in needles:
                    self.assertNotIn(needle, data, f"{file} mentions {needle.decode()}")

    def test_the_helper_uses_the_four_wcag_tags(self):
        self.assertEqual(AXE_TAGS, ("wcag2a", "wcag2aa", "wcag21a", "wcag21aa"))
        source = inspect.getsource(axe)
        self.assertIn("add_script_tag", source)
        self.assertIn("runOnly", source)


@tag("browser")
class AxeHelperBrowserTests(PlaywrightTestCase):
    def test_axe_runs_against_a_live_page(self):
        self.stub_fetch([row()])
        page = self.new_page()
        page.goto(f"{self.live_server_url}{one_card_path('Austin')}")
        findings = axe_findings(page)
        # This proves the helper runs. The zero-violation scans of the overview are plan 02-07's.
        found = ", ".join(v["id"] for v in findings["violations"]) or "none"
        self.assertGreater(findings["passes"], 0, f"axe violations: {found}")
        self.assertIsInstance(findings["violations"], list, f"axe violations: {found}")
        self.assertIsInstance(findings["incomplete"], list)
