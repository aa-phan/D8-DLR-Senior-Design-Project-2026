"""Doc-to-code checks for FOUNDATION-INTERFACE.md (plan 01-09, D-01).

The interface document is what the dashboard-detail workstream reads instead of the code. These
checks tie it to the code in both directions: every key ``build_payload`` produces is named in the
document, and the document names no key the payload does not produce.
"""

import ast
import re
from datetime import datetime, timezone
from pathlib import Path

from django.conf import settings
from django.template.loader import render_to_string
from django.test import SimpleTestCase

from dlrcore.datalayer import LatestRatings
from dlrcore.payload import build_payload

from .fixtures import rows_all_four

WORKSTREAM = Path(settings.BASE_DIR).parent / ".planning" / "workstreams" / "software-dashboard"
INTERFACE_PATH = WORKSTREAM / "docs" / "FOUNDATION-INTERFACE.md"
DLRCORE = Path(settings.BASE_DIR) / "dlrcore"
TEMPLATES = DLRCORE / "templates" / "dlrcore"
PYTHON_MODULES = ("datalayer.py", "states.py", "formatting.py", "payload.py", "supabase.py")

EM_DASH = chr(0x2014)  # built from the code point so this file holds neither dash
EN_DASH = chr(0x2013)
NOW = datetime(2026, 11, 26, 20, 2, tzinfo=timezone.utc)


def section(text, heading):
    """The text under one heading, up to the next heading of the same or a higher level."""
    level = len(heading) - len(heading.lstrip("#"))
    start = text.index(f"\n{heading}\n") + 1
    rest = text[start + len(heading) + 1:]
    following = re.search(rf"^#{{1,{level}}} ", rest, flags=re.MULTILINE)
    return rest if following is None else rest[: following.start()]


def table_names(block):
    """The backticked first cell of every table row in a block of text."""
    return re.findall(r"^\| `([^`]+)` \|", block, flags=re.MULTILINE)


def healthy_payload():
    result = LatestRatings(
        rows_by_city={r["city"]: r for r in rows_all_four()},
        elapsed_s=0.0,
        db_ok=True,
        last_success_utc=NOW,
        never_had_data=False,
        timed_out=False,
    )
    return build_payload(result, now_utc=NOW)


def never_had_data_payload():
    result = LatestRatings(
        rows_by_city={},
        elapsed_s=0.0,
        db_ok=False,
        last_success_utc=None,
        never_had_data=True,
        timed_out=False,
    )
    return build_payload(result, now_utc=NOW)


def all_keys(value):
    """Every key of every dict inside a JSON value, at any depth."""
    if isinstance(value, dict):
        for key, inner in value.items():
            yield key
            yield from all_keys(inner)
    elif isinstance(value, list):
        for inner in value:
            yield from all_keys(inner)


class JsonContractDocumentTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.text = INTERFACE_PATH.read_text(encoding="utf-8")
        cls.payloads = (healthy_payload(), never_had_data_payload())

    def test_every_payload_key_is_named_in_backticks(self):
        for payload in self.payloads:
            for key in set(all_keys(payload)):
                with self.subTest(key=key):
                    self.assertIn(f"`{key}`", self.text)

    def test_each_field_table_matches_the_payload_exactly(self):
        fields = section(self.text, "### Fields")
        tables = (
            ("#### Top level", lambda p: set(p)),
            ("#### database", lambda p: set(p["database"])),
            ("#### cities[]", lambda p: set(p["cities"][0])),
            ("#### late", lambda p: set(p["cities"][0]["late"])),
        )
        for heading, keys_of in tables:
            documented = table_names(section(fields, heading))
            self.assertEqual(len(documented), len(set(documented)), f"{heading} repeats a field")
            for payload in self.payloads:
                with self.subTest(heading=heading):
                    self.assertEqual(set(documented), keys_of(payload))

    def test_every_city_entry_has_the_same_keys(self):
        for payload in self.payloads:
            self.assertEqual(len(payload["cities"]), 4)
            first = payload["cities"][0]
            for entry in payload["cities"]:
                self.assertEqual(set(entry), set(first))
                self.assertEqual(set(entry["late"]), set(first["late"]))

    def test_the_endpoint_and_the_schema_are_named(self):
        self.assertIn("/api/ratings/", self.text)
        self.assertIn("schema", self.text)
        self.assertEqual(self.payloads[0]["schema"], 1)

    def test_no_em_or_en_dash_in_the_document(self):
        self.assertNotIn(EM_DASH, self.text)
        self.assertNotIn(EN_DASH, self.text)


def template_text(name):
    return (TEMPLATES / name).read_text(encoding="utf-8")


def public_names(filename):
    """Every top-level function and class of a dlrcore module whose name has no leading underscore."""
    tree = ast.parse((DLRCORE / filename).read_text(encoding="utf-8"))
    return [
        node.name
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and not node.name.startswith("_")
    ]


def names_in_backticks(text, name):
    """True when the name appears inside a backticked span, alone or inside a longer one."""
    return re.search(rf"`[^`]*\b{re.escape(name)}\b[^`]*`", text) is not None


class InterfaceCoverageTests(SimpleTestCase):
    """Task 2: the Python, template and script interfaces cannot go missing from the document."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.text = INTERFACE_PATH.read_text(encoding="utf-8")
        cls.templates = {
            name: template_text(name)
            for name in ("base.html", "_city_panel.html", "_banner.html", "_state_badge.html")
        }
        cls.all_templates = "\n".join(cls.templates.values())

    def test_the_sections_are_present_in_order(self):
        headings = re.findall(r"^## (.+)$", self.text, flags=re.MULTILINE)
        self.assertEqual(
            headings,
            [
                "JSON endpoint",
                "Python interface",
                "Templates",
                "Browser script",
                "Tests you can reuse",
                "Changing the foundation",
            ],
        )

    def test_every_data_slot_value_is_named(self):
        values = set(re.findall(r'data-slot="([a-z-]+)"', self.all_templates))
        self.assertTrue({"badge", "label", "headline", "banner", "announcer"} <= values)
        for value in sorted(values):
            with self.subTest(slot=value):
                self.assertIn(f"`{value}`", self.text)

    def test_every_slot_the_script_writes_is_named(self):
        # The script writes the overview's slots as well as the panel's, and the overview's
        # template is not one of the foundation templates scanned above, so read the script.
        script = (DLRCORE / "static" / "dlrcore" / "live.js").read_text(encoding="utf-8")
        names = set(re.findall(r"\bslots?\(\s*\w+\s*,\s*'([a-z-]+)'\s*\)", script))
        new_slots = {
            "headline-figure",
            "headline-words",
            "until",
            "until-time",
            "provisional",
            "summary-count",
            "summary-named",
        }
        self.assertTrue(new_slots <= names, sorted(new_slots - names))
        for name in sorted(names):
            with self.subTest(slot=name):
                self.assertIn(f"`{name}`", self.text)

    def test_every_hook_attribute_and_icon_is_named(self):
        attributes = set(re.findall(r"\bdata-[a-z][a-z-]*", self.all_templates))
        self.assertTrue({"data-slot", "data-icon", "data-state", "data-role", "data-city"} <= attributes)
        for attribute in sorted(attributes):
            with self.subTest(attribute=attribute):
                self.assertIn(f"`{attribute}`", self.text)
        icons = set(re.findall(r'data-icon="([a-z]+)"', self.templates["_state_badge.html"]))
        self.assertEqual(icons, {"info", "equal", "down", "clock"})
        for icon in sorted(icons):
            with self.subTest(icon=icon):
                self.assertIn(f"`{icon}`", self.text)

    def test_blocks_ids_and_banner_kinds_are_named(self):
        base = self.templates["base.html"]
        for block in re.findall(r"\{% block (\w+) %\}", base):
            with self.subTest(block=block):
                self.assertIn(f"`{block}`", self.text)
        for element_id in re.findall(r'<template id="([a-z-]+)"', base) + ["dlr-initial-payload"]:
            with self.subTest(element_id=element_id):
                self.assertIn(f"`{element_id}`", self.text)
        for kind in ("database", "never", "server"):
            with self.subTest(kind=kind):
                html = render_to_string("dlrcore/_banner.html", {"kind": kind, "time": ""})
                self.assertIn(f'data-banner="{kind}"', html)
                self.assertIn(f"`{kind}`", self.text)

    def test_every_context_variable_the_templates_read_is_named(self):
        base = self.templates["base.html"]
        names = set(re.findall(r"\{\{\s*([a-z_]+)", base))
        names |= set(re.findall(r"\{%\s*if\s+([a-z_]+)", base))
        names |= set(re.findall(r"\{%\s*for\s+\w+\s+in\s+([a-z_]+)", base))
        names -= {"key"}  # the loop variable, not a context variable
        self.assertTrue({"nav", "live", "banner", "payload", "panel_cities"} <= names)
        for name in sorted(names):
            with self.subTest(variable=name):
                self.assertIn(f"`{name}`", self.text)
        panel = self.templates["_city_panel.html"] + self.templates["_state_badge.html"]
        for attribute in sorted(set(re.findall(r"\bcity\.([a-z_]+)", panel))):
            with self.subTest(city_attribute=attribute):
                self.assertIn(f"`city.{attribute}`", self.text)
        self.assertIn("`loading`", self.text)

    def test_the_panel_includes_the_shared_badge(self):
        panel = self.templates["_city_panel.html"]
        badge = self.templates["_state_badge.html"]
        self.assertIn('{% include "dlrcore/_state_badge.html" %}', panel)
        self.assertIn('data-slot="badge"', badge)
        self.assertNotIn('data-slot="badge"', panel)
        self.assertIn("`_state_badge.html`", self.text)

    def test_every_public_function_and_class_is_named(self):
        total = 0
        for filename in PYTHON_MODULES:
            for name in public_names(filename):
                total += 1
                with self.subTest(module=filename, name=name):
                    self.assertTrue(names_in_backticks(self.text, name), name)
        self.assertGreaterEqual(total, 15)

    def test_the_named_entry_points_and_helpers_are_there(self):
        for name in ("decide_state", "PlaywrightTestCase", "build_payload", "banner_for", "CityState"):
            with self.subTest(name=name):
                self.assertIn(name, self.text)
        self.assertIn("dlrcore.supabase.fetch", self.text)


FRONTEND = Path(settings.BASE_DIR)
README_PATH = FRONTEND / "README.md"
SETTINGS_PATH = FRONTEND / "frontend" / "settings.py"
HANDOFF_PATH = FRONTEND.parent / "docs" / "integration" / "software-team-handoff.md"
# Places a path written in the README may be relative to.
README_BASES = (
    FRONTEND,
    FRONTEND / "dlrcore",
    FRONTEND / "dlrcore" / "tests",
    FRONTEND / "homepage",
    FRONTEND / "frontend",
    FRONTEND.parent,
)


def environment_names(source):
    """Every variable name the settings read with os.getenv, os.environ.get or os.environ[...]."""
    names = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            target = ast.unparse(node.func)
            if target in ("os.getenv", "os.environ.get") and node.args:
                first = node.args[0]
                if isinstance(first, ast.Constant) and isinstance(first.value, str):
                    names.add(first.value)
        if isinstance(node, ast.Subscript) and ast.unparse(node.value) == "os.environ":
            if isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str):
                names.add(node.slice.value)
    return names


class ReadmeAndHandoffTests(SimpleTestCase):
    """Task 3: the README and the handoff's key notes describe the app as it is."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.readme = README_PATH.read_text(encoding="utf-8")
        cls.handoff = HANDOFF_PATH.read_text(encoding="utf-8")
        cls.settings_source = SETTINGS_PATH.read_text(encoding="utf-8")

    def test_every_environment_variable_settings_reads_is_in_the_readme(self):
        names = environment_names(self.settings_source)
        self.assertGreaterEqual(
            names,
            {
                "DJANGO_DEBUG",
                "SUPABASE_URL",
                "SUPABASE_PUBLISHABLE_KEY",
                "DJANGO_SECRET_KEY",
                "DJANGO_ALLOWED_HOSTS",
            },
        )
        for name in sorted(names):
            with self.subTest(variable=name):
                self.assertIn(f"`{name}`", self.readme)

    def test_the_readme_shows_no_key_and_no_url_value(self):
        for forbidden in ("supabase.co", "supabase.invalid", "sb_", "eyJ"):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, self.readme)
        for url in re.findall(r"https?://[^\s)`]+", self.readme):
            with self.subTest(url=url):
                self.assertTrue(url.startswith("http://127.0.0.1:8000"), url)
        assignments = re.findall(
            r"^(SUPABASE_URL|SUPABASE_PUBLISHABLE_KEY|DJANGO_SECRET_KEY)=(.*)$",
            self.readme,
            flags=re.MULTILINE,
        )
        self.assertGreaterEqual(len(assignments), 2)
        for name, value in assignments:
            with self.subTest(variable=name):
                self.assertTrue(value.startswith("<") and value.endswith(">"), value)

    def test_the_readme_quotes_the_start_up_messages_the_settings_raise(self):
        fragments = (
            "must be set in the repo-root .env or the host",
            "DJANGO_SECRET_KEY is not set. Set it in the repo-root .env or the host",
            "(see frontend/README.md)",
        )
        for fragment in fragments:
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, self.settings_source)
                self.assertIn(fragment, self.readme)

    def test_the_readme_commands_and_topics_are_there(self):
        for needed in (
            "manage.py test dlrcore homepage --exclude-tag browser",
            "manage.py test dlrcore.tests.test_live_browser --tag browser",
            "playwright install chromium",
            "--with-deps",
            "DJANGO_ALLOWED_HOSTS",
            "SUPABASE_KEY",
            "Data late",
            "switching to another tab and back marks every card",
            "one server process running several threads",
            "No workflow in `.github/workflows` runs the frontend tests",
            ".venv\\Scripts\\python",
        ):
            with self.subTest(needed=needed):
                self.assertIn(needed, self.readme)
        for stale in ("Not started", "React"):
            with self.subTest(stale=stale):
                self.assertNotIn(stale, self.readme)
        self.assertTrue((FRONTEND / "dlrcore" / "tests" / "test_live_browser.py").is_file())
        self.assertTrue(list((FRONTEND.parent / ".github" / "workflows").glob("*.yml")))

    def test_every_path_and_link_the_readme_cites_exists(self):
        for target in re.findall(r"\]\(([^)]+)\)", self.readme):
            with self.subTest(link=target):
                self.assertTrue((README_PATH.parent / target).resolve().exists(), target)
        checked = 0
        for token in re.findall(r"`([^`\s]+)`", self.readme):
            looks_like_path = "/" in token or token.endswith((".py", ".js", ".css", ".txt", ".html"))
            if not looks_like_path or token.startswith((".venv", "/", "~", "http", "-")):
                continue
            if any(mark in token for mark in ("\\", "<", "=", "(", "*", "?")) or token.endswith(".md"):
                continue
            with self.subTest(path=token):
                checked += 1
                self.assertTrue(any((base / token).exists() for base in README_BASES), token)
        self.assertGreaterEqual(checked, 8)

    def test_no_em_or_en_dash_in_the_readme_or_the_handoff(self):
        for label, text in (("README", self.readme), ("handoff", self.handoff)):
            with self.subTest(document=label):
                self.assertNotIn(EM_DASH, text)
                self.assertNotIn(EN_DASH, text)

    def test_the_handoff_states_how_the_django_dashboard_handles_the_key(self):
        self.assertIn("SUPABASE_PUBLISHABLE_KEY", self.handoff)
        self.assertIn("apikey", self.handoff)
        self.assertIn("never sends it to the browser", self.handoff)
        self.assertIn("from the server in the `apikey` header only", self.handoff)
        step = next(line for line in self.handoff.splitlines() if line.startswith("3. **Send the key"))
        self.assertIn("never in an `Authorization` header", step)
