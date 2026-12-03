"""SW-NF6, threats T-01-17 and T-01-18, defect X6: repository and source hygiene.

* No tracked file holds a committed Django secret key (the generated "insecure" prefix
  followed by key material).
* No application code calls print (the debug output of defect X6).
* Only dlrcore/supabase.py imports requests, and nothing imports the removed
  homepage.supabase_utils module (one database client, one place that holds the key).
"""

import ast
import re
import shutil
import subprocess
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

FRONTEND_DIR = Path(settings.BASE_DIR).resolve()
REPO_ROOT = FRONTEND_DIR.parent

SCANNED = ("dlrcore", "homepage", "frontend", "citydetail")
SKIPPED_DIRS = {"tests", "migrations", "__pycache__", ".venv", "node_modules"}
SKIPPED_FILES = {"tests.py"}

# Django's startproject writes SECRET_KEY = "<prefix>-<50 key characters>". The prefix is
# split here so this file does not match itself. Prose that merely names the prefix has a
# space after it and is not a key.
_PREFIX = b"django-" + b"insecure-"
SECRET_KEY_LITERAL = re.compile(re.escape(_PREFIX) + rb"[^\s'\"]{20,}")


def application_files():
    """Every application .py file (tests and migrations excluded)."""
    for name in SCANNED:
        for path in sorted((FRONTEND_DIR / name).rglob("*.py")):
            relative = path.relative_to(FRONTEND_DIR / name).parts[:-1]
            if SKIPPED_DIRS.intersection(relative) or path.name in SKIPPED_FILES:
                continue
            yield path


def every_python_file():
    """Every .py file under the scanned packages, tests included."""
    for name in SCANNED:
        for path in sorted((FRONTEND_DIR / name).rglob("*.py")):
            folders = set(path.relative_to(FRONTEND_DIR / name).parts[:-1])
            if (SKIPPED_DIRS - {"tests"}) & folders:
                continue
            yield path


def _tree(path):
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


class TrackedSecretTests(SimpleTestCase):
    def _tracked_files(self):
        if shutil.which("git") is None:
            self.skipTest("git is not available on this machine")
        completed = subprocess.run(
            ["git", "ls-files", "-z"], cwd=REPO_ROOT, capture_output=True, check=False
        )
        if completed.returncode != 0:
            self.skipTest("this checkout is not a git repository")
        names = [n for n in completed.stdout.split(b"\0") if n]
        return [REPO_ROOT / n.decode("utf-8", "surrogateescape") for n in names]

    def test_no_tracked_file_holds_a_django_secret_key_literal(self):
        files = self._tracked_files()
        self.assertGreater(len(files), 10)
        offenders = []
        for path in files:
            if not path.is_file():
                continue
            try:
                content = path.read_bytes()
            except OSError:
                continue
            if SECRET_KEY_LITERAL.search(content):
                offenders.append(str(path.relative_to(REPO_ROOT)))
        self.assertEqual(offenders, [])

    def test_the_search_matches_a_generated_key_and_not_prose(self):
        key = _PREFIX + b"abc123!@#$%^&*(-_=+)abc123xyz789abc123xyz789"
        self.assertTrue(SECRET_KEY_LITERAL.search(b'SECRET_KEY = "' + key + b'"'))
        self.assertIsNone(SECRET_KEY_LITERAL.search(b"has no django-insecure literal"))
        self.assertIsNone(SECRET_KEY_LITERAL.search(b"the django-insecure- prefix"))


class NoPrintTests(SimpleTestCase):
    def test_application_code_never_calls_print(self):
        files = list(application_files())
        self.assertGreater(len(files), 5)
        offenders = []
        for path in files:
            for node in ast.walk(_tree(path)):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name)
                    and node.func.id == "print"
                ):
                    offenders.append(f"{path.relative_to(FRONTEND_DIR)}:{node.lineno}")
        self.assertEqual(offenders, [])

    def test_the_scan_covers_every_scanned_package(self):
        packages = {path.relative_to(FRONTEND_DIR).parts[0] for path in application_files()}
        self.assertEqual(packages, set(SCANNED))


class SingleClientTests(SimpleTestCase):
    @staticmethod
    def _imported_modules(path):
        modules = []
        for node in ast.walk(_tree(path)):
            if isinstance(node, ast.Import):
                modules += [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                base = node.module or ""
                modules.append(base)
                modules += [f"{base}.{alias.name}".strip(".") for alias in node.names]
                if node.level and path.parent.name == "homepage":
                    # "from .supabase_utils import x" inside the homepage package
                    modules += [f"homepage.{base}".strip(".")]
        return modules

    def test_only_the_data_client_imports_requests(self):
        importers = set()
        for path in application_files():
            for module in self._imported_modules(path):
                if module == "requests" or module.startswith("requests."):
                    importers.add(path.relative_to(FRONTEND_DIR).as_posix())
        self.assertEqual(importers, {"dlrcore/supabase.py"})

    def test_nothing_imports_the_removed_homepage_client(self):
        offenders = []
        for path in every_python_file():
            for module in self._imported_modules(path):
                if module == "homepage.supabase_utils" or module.startswith(
                    "homepage.supabase_utils."
                ):
                    offenders.append(path.relative_to(FRONTEND_DIR).as_posix())
        self.assertEqual(offenders, [])
        self.assertFalse((FRONTEND_DIR / "homepage" / "supabase_utils.py").exists())
