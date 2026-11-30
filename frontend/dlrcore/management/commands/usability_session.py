"""Serve a usability-session fixture locally and show it for an exact five seconds (D-06, D-07, UI-03).

    manage.py usability_session --fixture a [--viewport 1366x768] [--browser chromium]
    manage.py usability_session --fixture b

The command serves fixed test ratings (fixtures A and B), so it must never run in a deployed copy.
It refuses to start unless ``settings.DEBUG`` is true, adds no URL pattern, view, template or
setting, binds its server to 127.0.0.1 only, and patches ``dlrcore.supabase.fetch`` for the whole
run so no database is ever contacted and no key is ever sent.
"""

import os

os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")

import time  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
from unittest import mock  # noqa: E402

from django.conf import settings  # noqa: E402
from django.contrib.staticfiles.handlers import StaticFilesHandler  # noqa: E402
from django.core.cache import cache  # noqa: E402
from django.core.management.base import BaseCommand, CommandError  # noqa: E402
from django.test.testcases import LiveServerThread  # noqa: E402
from django.test.utils import modify_settings  # noqa: E402

from dlrcore.tests.usability_fixtures import fixture_fetch  # noqa: E402

# UI-03: the overview is on screen for exactly this many seconds.
EXPOSURE_S = 5.0
HOST = "127.0.0.1"
VIEWPORTS = ("1920x1080", "1366x768")
BROWSERS = ("chrome", "chromium")
CARD_COUNT = 4

NOT_DEBUG = (
    "usability_session runs only with DJANGO_DEBUG on. "
    "It serves fixed test ratings and must never run in a deployed copy."
)
NO_CHROME = (
    "Google Chrome could not be started through Playwright. "
    "Rerun with --browser chromium and record 'chromium' in the recording sheet."
)
NO_PLAYWRIGHT = (
    "Playwright is not installed; run .venv/bin/python -m playwright install chromium."
)


class Command(BaseCommand):
    help = (
        "Serve usability-session fixture A or B on 127.0.0.1 with fixed test ratings (D-06). "
        "Fixture A shows the overview for five seconds, then a blank page; fixture B leaves it "
        "on screen. Refuses to run unless DJANGO_DEBUG is on."
    )

    def add_arguments(self, parser):
        parser.add_argument("--fixture", choices=("a", "b"), required=True)
        parser.add_argument("--viewport", choices=VIEWPORTS, default=VIEWPORTS[0])
        parser.add_argument("--browser", choices=BROWSERS, default="chrome")
        parser.add_argument(
            "--headless", action="store_true", help="No window (automated checks only)."
        )
        parser.add_argument(
            "--no-wait",
            action="store_true",
            help="Skip the Enter prompts (automated checks only).",
        )

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError(NOT_DEBUG)
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise CommandError(NO_PLAYWRIGHT) from None

        fixture = options["fixture"]
        width, height = (int(part) for part in options["viewport"].split("x"))
        launch_utc = datetime.now(timezone.utc)
        cache.clear()
        patcher = mock.patch(
            "dlrcore.supabase.fetch", side_effect=fixture_fetch(fixture, launch_utc)
        )
        patcher.start()
        # The server answers only on 127.0.0.1, so that is the one host it must accept, whatever
        # DJANGO_ALLOWED_HOSTS says. The change lasts for this run and is never written anywhere.
        hosts = modify_settings(ALLOWED_HOSTS={"append": HOST})
        hosts.enable()
        server = None
        playwright = None
        browser = None
        try:
            server = LiveServerThread(
                HOST, StaticFilesHandler, connections_override={}, port=0
            )
            server.daemon = True
            server.start()
            server.is_ready.wait(10)
            if server.error:
                raise server.error
            base_url = f"http://{HOST}:{server.port}"

            playwright = sync_playwright().start()
            browser = self._launch(playwright, options)
            self.stdout.write(f"Browser: {options['browser']}")
            context = browser.new_context(
                service_workers="block", viewport={"width": width, "height": height}
            )
            page = context.new_page()
            wait = not options["no_wait"]
            if fixture == "a":
                self._run_a(page, base_url, wait)
            else:
                self._run_b(page, base_url, wait)
        finally:
            if browser is not None:
                browser.close()
            if playwright is not None:
                playwright.stop()
            if server is not None:
                server.terminate()
            hosts.disable()
            patcher.stop()

    def _launch(self, playwright, options):
        headless = options["headless"]
        args = [] if headless else ["--kiosk"]
        if options["browser"] == "chrome":
            try:
                return playwright.chromium.launch(channel="chrome", headless=headless, args=args)
            except Exception:
                raise CommandError(NO_CHROME) from None
        try:
            return playwright.chromium.launch(headless=headless, args=args)
        except Exception:
            raise CommandError(NO_PLAYWRIGHT) from None

    def _show_overview(self, page, base_url):
        """Load the overview and wait until all four cards are on screen and none is loading."""
        page.goto(f"{base_url}/")
        page.wait_for_function(
            "(count) => {"
            "  const cards = document.querySelectorAll('[data-city]');"
            "  return cards.length === count && Array.from(cards).every("
            "    (c) => !c.hasAttribute('aria-busy') && c.getBoundingClientRect().height > 0);"
            "}",
            arg=CARD_COUNT,
            timeout=15000,
        )

    def _run_a(self, page, base_url, wait):
        page.goto("about:blank")
        if wait:
            input_prompt(self, "Press Enter to show the overview for five seconds.")
        self._show_overview(page, base_url)
        start = time.monotonic()
        remaining = EXPOSURE_S - (time.monotonic() - start)
        if remaining > 0:
            time.sleep(remaining)
        page.goto("about:blank")
        exposure = time.monotonic() - start
        self.stdout.write(f"Exposure: {exposure:.2f} s")
        self.stdout.write("Screen hidden. Ask the three questions.")
        if wait:
            input_prompt(self, "Press Enter to close.")

    def _run_b(self, page, base_url, wait):
        self._show_overview(page, base_url)
        self.stdout.write("Fixture B on screen. Press Enter after the last task to close.")
        if wait:
            input_prompt(self, None)


def input_prompt(command, message):
    """Wait for the facilitator to press Enter. The message goes out through the command's stdout."""
    if message:
        command.stdout.write(message)
    command.stdout.flush()
    input()
