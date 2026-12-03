"""Live value match: every number the pages show against the rows the database returned (D-09, SW-F12 criterion 1).

    manage.py value_match [--viewport 1366x768] [--out report.md]

The command reads ``latest_rating`` and ``day_ahead_upcoming`` once through the dashboard's own
data layer, keeps the rows it was given, and serves those same rows to an in-process server bound
to 127.0.0.1. Headless Chromium renders the overview, History and Forecast for every city, and
``dlrcore.tests.valuematch`` compares each displayed value with what the requirement text says it
must be. The pages and the oracle see identical rows, so no second real read happens.

Exit status: 0 every field matched; 1 a mismatch or an unclaimed slot; 3 only indeterminate
fields (rerun); 2 nothing was observed (a failed or empty read). A failed read is never a pass.

Never run it through ``manage.py test``: the test runner replaces the database address and key
with fakes. The command only reads, through ``dlrcore.supabase.fetch``, and it never touches the
address or key settings, so neither can reach the report.
"""

import copy
import os

os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")

import time  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
from pathlib import Path  # noqa: E402
from unittest import mock  # noqa: E402

from django.contrib.staticfiles.handlers import StaticFilesHandler  # noqa: E402
from django.core.cache import cache  # noqa: E402
from django.core.management.base import BaseCommand, CommandError  # noqa: E402
from django.test.testcases import LiveServerThread  # noqa: E402
from django.test.utils import modify_settings, override_settings  # noqa: E402

from dlrcore import datalayer, supabase  # noqa: E402
from dlrcore.tests.liveserver import launch_chromium, stop_server, wait_for_server  # noqa: E402
from dlrcore.tests.valuematch import exit_code, format_report, run_value_match  # noqa: E402

HOST = "127.0.0.1"
VIEWPORTS = ("1366x768", "1920x1080")
LATEST_TABLE = "latest_rating"
DAY_AHEAD_TABLE = "day_ahead_upcoming"
RERUN = "rerun value_match on a machine that can read the live database (plan 03-07)"
NO_PLAYWRIGHT = (
    "Playwright is not installed; run .venv/bin/python -m playwright install chromium."
)
RETURNCODE_MESSAGES = {
    1: "Value match found mismatches or unclaimed slots (see the report).",
    3: "Value match is indeterminate: a minute or the 90-minute boundary fell inside the read "
    "window. Wait at least 60 s and rerun.",
}


def no_observation_report(reason, run_utc):
    """The report for a run that read nothing usable. Carries the reason kind, never error text."""
    return "\n".join([
        "# Live value match",
        "",
        "Source: live",
        "Result: no observation",
        f"Reason: {reason}",
        f"Run (UTC): {run_utc.strftime('%Y-%m-%d %H:%M:%S')} UTC",
        f"PENDING-HUMAN: {RERUN}",
        "",
    ])


class Recorder:
    """A pass-through for ``dlrcore.supabase.fetch``: keeps each table's rows and any failure kind."""

    def __init__(self, original):
        self._original = original
        self.rows = {}
        self.failures = {}

    def __call__(self, table, params=None):
        try:
            rows = self._original(table, params)
        except supabase.UpstreamError as error:
            self.failures[table] = error.kind
            raise
        except Exception as error:
            # The type name only: the text of an unexpected error could carry an address.
            self.failures[table] = type(error).__name__
            raise
        self.rows[table] = copy.deepcopy(list(rows))
        return rows


def frozen_fetch(rows):
    """A ``fetch`` that answers each table with its frozen rows, and fails for a table that never answered."""

    def fetch(table, params=None):
        if table not in rows:
            raise supabase.UpstreamError("connection")
        return copy.deepcopy(rows[table])

    return fetch


class Command(BaseCommand):
    help = (
        "Live value match (D-09, SW-F12 criterion 1): read latest_rating and day_ahead_upcoming "
        "once, render the pages from those same rows in headless Chromium and compare every "
        "displayed value with the requirement. Read only. Exit 0 all match, 1 mismatch, "
        "3 indeterminate (rerun), 2 no observation. Never run it through manage.py test."
    )

    def add_arguments(self, parser):
        parser.add_argument("--viewport", choices=VIEWPORTS, default=VIEWPORTS[0])
        parser.add_argument("--out", metavar="PATH", help="Also write the report to this file.")

    def handle(self, *args, **options):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise CommandError(NO_PLAYWRIGHT) from None

        width, height = (int(part) for part in options["viewport"].split("x"))
        out_path = Path(options["out"]) if options["out"] else None
        cache.clear()

        recorder = Recorder(supabase.fetch)
        reader = mock.patch("dlrcore.supabase.fetch", side_effect=recorder)
        reader.start()
        try:
            run_utc = datetime.now(timezone.utc)
            start = time.monotonic()
            latest = datalayer.get_latest_ratings()
            latest_end = time.monotonic()
            day_ahead = datalayer.get_day_ahead_upcoming()
            day_end = time.monotonic()
        finally:
            reader.stop()

        reason = self._unusable(latest, day_ahead, recorder)
        if reason is not None:
            self._emit(no_observation_report(reason, run_utc), out_path)
            raise CommandError("No observation: the live read did not return usable rows.", returncode=2)

        frozen = mock.patch(
            "dlrcore.supabase.fetch", side_effect=frozen_fetch(recorder.rows)
        )
        frozen.start()
        hosts = modify_settings(ALLOWED_HOSTS={"append": HOST})
        hosts.enable()
        # The panel checks drive one card through /one-card/, which only the test URLconf mounts.
        # The server here is local and short-lived; production never loads this URLconf.
        urlconf = override_settings(ROOT_URLCONF="frontend.testing")
        urlconf.enable()
        server = None
        playwright = None
        browser = None
        try:
            server = LiveServerThread(HOST, StaticFilesHandler, connections_override={}, port=0)
            server.daemon = True
            server.start()
            wait_for_server(server)
            base_url = f"http://{HOST}:{server.port}"

            playwright = sync_playwright().start()
            browser = launch_chromium(playwright, headless=True)
            results = run_value_match(
                base_url,
                browser,
                recorder.rows[LATEST_TABLE],
                recorder.rows[DAY_AHEAD_TABLE],
                (start, latest_end),
                viewport=(width, height),
                clock_utc=datetime.now(timezone.utc),
                day_ahead_read_window=(latest_end, day_end),
            )
        finally:
            if browser is not None:
                browser.close()
            if playwright is not None:
                playwright.stop()
            stop_server(server)
            urlconf.disable()
            hosts.disable()
            frozen.stop()

        meta = {
            "source": "live",
            "run_utc": run_utc,
            "row_counts": {table: len(rows) for table, rows in recorder.rows.items()},
            "viewport": (width, height),
        }
        self._emit(format_report(results, meta), out_path)
        code = exit_code(results)
        if code:
            raise CommandError(RETURNCODE_MESSAGES[code], returncode=code)

    @staticmethod
    def _unusable(latest, day_ahead, recorder):
        """None when both reads gave rows to check; otherwise a short reason without any error text."""
        for table, result in ((LATEST_TABLE, latest), (DAY_AHEAD_TABLE, day_ahead)):
            if not result.db_ok or result.never_had_data:
                kind = recorder.failures.get(table, "no answer")
                return f"{table} read failed ({kind})"
        if not recorder.rows.get(LATEST_TABLE):
            return f"{LATEST_TABLE} returned no rows"
        return None

    def _emit(self, report, out_path):
        self.stdout.write(report)
        if out_path is not None:
            out_path.write_text(report, encoding="utf-8")
