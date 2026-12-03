"""Start-up checks (SW-NF6, DATA-01): run manage.py in a subprocess with an explicit environment.

python-dotenv never overrides a variable that already exists, even an empty one, so every
relevant variable is set explicitly here and a developer's real .env cannot change a result.
These tests never read, open or print .env and never print the environment.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

FRONTEND_DIR = Path(settings.BASE_DIR)
FAKE_KEY = "TEST-KEY-NOT-REAL"
LONG_SECRET = "s" * 50


def run_manage(*args, **overrides):
    """Run manage.py with the five relevant variables set explicitly; return the process."""
    environment = dict(os.environ)
    environment.update(
        {
            "SUPABASE_URL": "https://supabase.invalid",
            "SUPABASE_PUBLISHABLE_KEY": FAKE_KEY,
            "DJANGO_DEBUG": "",
            "DJANGO_SECRET_KEY": LONG_SECRET,
            "DJANGO_ALLOWED_HOSTS": "localhost",
        }
    )
    environment.update(overrides)
    return subprocess.run(
        [sys.executable, "manage.py", *args],
        cwd=FRONTEND_DIR,
        env=environment,
        capture_output=True,
        text=True,
        timeout=60,
    )


def print_settings(**overrides):
    return run_manage(
        "shell",
        "-c",
        "from django.conf import settings; "
        "print('DEBUG=%r' % settings.DEBUG); "
        "print('HOSTS=%r' % settings.ALLOWED_HOSTS)",
        **overrides,
    )


class MissingKeyTests(SimpleTestCase):
    def test_empty_key_stops_with_a_message_naming_the_variable_and_readme(self):
        result = run_manage("check", SUPABASE_PUBLISHABLE_KEY="", DJANGO_DEBUG="true")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("SUPABASE_PUBLISHABLE_KEY", result.stderr)
        self.assertIn("frontend/README.md", result.stderr)

    def test_empty_url_stops_with_a_message_naming_the_variable(self):
        result = run_manage("check", SUPABASE_URL="", DJANGO_DEBUG="true")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("SUPABASE_URL", result.stderr)
        self.assertIn("frontend/README.md", result.stderr)

    def test_message_never_contains_a_key_value(self):
        result = run_manage("check", SUPABASE_PUBLISHABLE_KEY="", DJANGO_SECRET_KEY="")
        self.assertNotIn(LONG_SECRET, result.stderr)
        self.assertNotIn(FAKE_KEY, result.stderr)


class SecretKeyAndDebugTests(SimpleTestCase):
    def test_no_secret_key_with_debug_off_stops_naming_the_variable(self):
        result = run_manage("check", DJANGO_DEBUG="", DJANGO_SECRET_KEY="")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DJANGO_SECRET_KEY", result.stderr)

    def test_production_like_environment_starts_with_debug_off(self):
        check = run_manage("check")
        self.assertEqual(check.returncode, 0, check.stderr)
        shown = print_settings()
        self.assertEqual(shown.returncode, 0, shown.stderr)
        self.assertIn("DEBUG=False", shown.stdout)
        self.assertIn("HOSTS=['localhost']", shown.stdout)

    def test_debug_is_on_only_for_one_true_or_yes(self):
        for value in ("1", "true", "yes", "TRUE"):
            with self.subTest(value=value):
                shown = print_settings(DJANGO_DEBUG=value)
                self.assertEqual(shown.returncode, 0, shown.stderr)
                self.assertIn("DEBUG=True", shown.stdout)
        for value in ("0", "false", "no", "", "nope"):
            with self.subTest(value=value):
                shown = print_settings(DJANGO_DEBUG=value)
                self.assertEqual(shown.returncode, 0, shown.stderr)
                self.assertIn("DEBUG=False", shown.stdout)

    def test_debug_without_secret_or_hosts_uses_development_defaults(self):
        shown = print_settings(DJANGO_DEBUG="1", DJANGO_SECRET_KEY="", DJANGO_ALLOWED_HOSTS="")
        self.assertEqual(shown.returncode, 0, shown.stderr)
        self.assertIn("HOSTS=['localhost', '127.0.0.1']", shown.stdout)

    def test_hosts_come_from_a_comma_separated_variable(self):
        shown = print_settings(DJANGO_ALLOWED_HOSTS="a.example,,b.example")
        self.assertEqual(shown.returncode, 0, shown.stderr)
        self.assertIn("HOSTS=['a.example', 'b.example']", shown.stdout)

    def test_no_hosts_and_debug_off_leaves_the_list_empty(self):
        shown = print_settings(DJANGO_ALLOWED_HOSTS="")
        self.assertEqual(shown.returncode, 0, shown.stderr)
        self.assertIn("HOSTS=[]", shown.stdout)


class SettingsSourceTests(SimpleTestCase):
    def setUp(self):
        self.source = (FRONTEND_DIR / "frontend" / "settings.py").read_text(encoding="utf-8")

    def test_no_committed_django_secret_literal(self):
        self.assertNotIn("django-insecure", self.source)

    def test_old_supabase_key_name_is_gone(self):
        self.assertIsNone(re.search(r"\bSUPABASE_KEY\b", self.source))
