"""Dashboard-side end-to-end observation of one hourly write (D-12, SW-F12).

    manage.py observe_refresh --bar-s 300 [--window-s 4500] [--out report.md]

Run it across one hourly write of the Data Science pipeline. It starts the real dashboard in this
process on 127.0.0.1 with the real clock, opens the overview in headless Chromium and watches:

* when a city's new valid time reaches the dashboard server (the dashboard's own reads, seen
  through a pass-through spy on ``dlrcore.supabase.fetch``);
* when that city's card shows it ("Current until" equals the new valid time plus 90 minutes);
* the write time (computed_at), read at most once per 60 s and only after a change is seen.

It reports write-to-server, server-to-page and write-to-page seconds per city against the bar.
Nothing in the pipeline is triggered or changed, nothing is written, and the command never reads
the address or key settings, so neither can reach its output. Exit status: 0 all four cities within
the bar, 1 a city over the bar, 2 a city not observed.
"""

import os

os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")

import threading  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402
from unittest import mock  # noqa: E402

from django.contrib.staticfiles.handlers import StaticFilesHandler  # noqa: E402
from django.core.cache import cache  # noqa: E402
from django.core.management.base import BaseCommand, CommandError  # noqa: E402
from django.test.testcases import LiveServerThread  # noqa: E402
from django.test.utils import modify_settings  # noqa: E402

from dlrcore import supabase  # noqa: E402
from dlrcore.tests.observation import (  # noqa: E402
    Tracker,
    format_observation,
    lag_rows,
    observation_exit,
    utc_now,
)
from dlrcore.tests.valuematch import until_text  # noqa: E402

HOST = "127.0.0.1"
POLL_S = 5  # how often the page and the spy's records are checked
COMPUTED_AT_EVERY_S = 60  # DATA-05: never read faster than this, and only after a change is seen
DEFAULT_WINDOW_S = 4500  # 75 minutes: one hourly write plus the dashboard's own lag
LATEST_TABLE = "latest_rating"
COMPUTED_AT_SELECT = "city,valid_time,computed_at"
NO_PLAYWRIGHT = (
    "Playwright is not installed; run .venv/bin/python -m playwright install chromium."
)

# One evaluate: each card's state and its "Current until" text, keyed by city.
READ_CARDS = """() => {
  const found = {};
  for (const card of document.querySelectorAll('section.city-card')) {
    const slot = card.querySelector("[data-slot='until-time']");
    found[card.getAttribute('data-city')] = [
      card.getAttribute('data-state') || '',
      slot ? (slot.textContent || '').replace(/\\s+/g, ' ').trim() : '',
    ];
  }
  return found;
}"""


class Spy:
    """A pass-through for ``dlrcore.supabase.fetch`` that notes each read the dashboard makes.

    It runs in the server's threads, so it only appends to a list under a lock; the command's own
    thread drains the list and writes the output."""

    def __init__(self, original):
        self._original = original
        self._lock = threading.Lock()
        self._events = []

    def __call__(self, table, params=None):
        try:
            rows = self._original(table, params)
        except supabase.UpstreamError as error:
            self._note(table, None, error.kind)
            raise
        except Exception as error:
            self._note(table, None, type(error).__name__)  # the type name only, never its text
            raise
        times = {}
        if table == LATEST_TABLE:
            times = {
                row.get("city"): row.get("valid_time")
                for row in rows
                if isinstance(row, dict) and isinstance(row.get("city"), str)
            }
        self._note(table, times, None)
        return rows

    def _note(self, table, valid_times, failure):
        with self._lock:
            self._events.append((utc_now(), table, valid_times, failure))

    def drain(self):
        with self._lock:
            events, self._events = self._events, []
        return events


def stamp(moment):
    return f"[{moment.strftime('%H:%M:%S')} UTC]"


class Command(BaseCommand):
    help = (
        "D-12, SW-F12: watch the real dashboard across one hourly write and report, per city, "
        "when the new row reached the server and the page, against --bar-s seconds. Dashboard "
        "side only; nothing in the pipeline is triggered or changed. Exit 0 within the bar, "
        "1 over the bar, 2 not observed."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--bar-s", type=int, required=True,
            help="The bar in seconds (fixed at the plan 03-07 decision), at least 1.",
        )
        parser.add_argument(
            "--window-s", type=int, default=DEFAULT_WINDOW_S,
            help=f"How long to watch, in seconds (default {DEFAULT_WINDOW_S}), at least 1.",
        )
        parser.add_argument("--out", metavar="PATH", help="Also write the report to this file.")

    def handle(self, *args, **options):
        bar_s = options["bar_s"]
        window_s = options["window_s"]
        if bar_s < 1:
            raise CommandError("--bar-s must be at least 1 second.")
        if window_s < 1:
            raise CommandError("--window-s must be at least 1 second.")
        try:
            from playwright.sync_api import Error as PlaywrightError
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise CommandError(NO_PLAYWRIGHT) from None

        out_path = Path(options["out"]) if options["out"] else None
        original = supabase.fetch
        spy = Spy(original)
        cache.clear()
        patcher = mock.patch("dlrcore.supabase.fetch", side_effect=spy)
        patcher.start()
        hosts = modify_settings(ALLOWED_HOSTS={"append": HOST})
        hosts.enable()
        tracker = Tracker()
        server = None
        playwright = None
        browser = None
        start_utc = utc_now()
        try:
            server = LiveServerThread(HOST, StaticFilesHandler, connections_override={}, port=0)
            server.daemon = True
            server.start()
            server.is_ready.wait(10)
            if server.error:
                raise server.error
            base_url = f"http://{HOST}:{server.port}"

            playwright = sync_playwright().start()
            browser = playwright.chromium.launch(headless=True)
            context = browser.new_context(service_workers="block")
            page = context.new_page()
            self.stdout.write(f"{stamp(start_utc)} watching for {window_s} s, bar {bar_s} s")
            page.goto(f"{base_url}/")

            deadline = time.monotonic() + window_s
            last_computed_read = None
            while True:
                self._drain(spy, tracker)
                self._look_at_page(page, tracker, PlaywrightError)
                last_computed_read = self._read_computed_at(
                    original, tracker, last_computed_read
                )
                remaining = deadline - time.monotonic()
                if tracker.everything_seen() or remaining <= 0:
                    break
                time.sleep(POLL_S if remaining > POLL_S else remaining)
            self._drain(spy, tracker)
            self._finish_computed_at(original, tracker, last_computed_read)
        finally:
            if browser is not None:
                browser.close()
            if playwright is not None:
                playwright.stop()
            if server is not None:
                server.terminate()
            hosts.disable()
            patcher.stop()

        rows = lag_rows(tracker.changes(), bar_s)
        meta = {"bar_s": bar_s, "start_utc": start_utc, "end_utc": utc_now()}
        report = format_observation(rows, meta)
        self.stdout.write(report)
        if out_path is not None:
            out_path.write_text(report, encoding="utf-8")
        code = observation_exit(rows)
        if code:
            message = (
                "A city was not observed: no new valid time reached the page in the window."
                if code == 2
                else "At least one city was over the bar."
            )
            raise CommandError(message, returncode=code)

    def _drain(self, spy, tracker):
        """Write one line per read the dashboard made and feed the tracker."""
        for when, table, valid_times, failure in spy.drain():
            if failure is not None:
                self.stdout.write(f"{stamp(when)} server read {table} failed ({failure})")
                continue
            if table != LATEST_TABLE:
                self.stdout.write(f"{stamp(when)} server read {table}")
                continue
            self.stdout.write(f"{stamp(when)} server read {table} ({len(valid_times)} rows)")
            for key in tracker.note_read(when, valid_times):
                self.stdout.write(f"{stamp(when)} server has a new valid time for {key}")

    def _look_at_page(self, page, tracker, playwright_error):
        if not tracker.changed:
            return
        try:
            cards = {key: tuple(value) for key, value in page.evaluate(READ_CARDS).items()}
        except playwright_error:
            return  # the page was busy; look again at the next poll
        now = utc_now()
        for key in tracker.note_page(now, cards, until_text):
            self.stdout.write(f"{stamp(now)} page shows the new valid time for {key}")

    def _read_computed_at(self, original, tracker, last_read):
        """One extra read of computed_at, at most once per 60 s and only after a change is seen."""
        if not tracker.wants_computed_at():
            return last_read
        now = time.monotonic()
        if last_read is not None and now - last_read < COMPUTED_AT_EVERY_S:
            return last_read
        try:
            rows = original(LATEST_TABLE, {"select": COMPUTED_AT_SELECT, "order": "city"})
        except Exception:  # computed_at stays empty; the report says "no write time"
            return now
        tracker.note_computed(rows)
        self.stdout.write(f"{stamp(utc_now())} read computed_at ({len(tracker.computed_at)} known)")
        return now

    def _finish_computed_at(self, original, tracker, last_read):
        """After the watch: make the one remaining read if a change still lacks its write time."""
        if not tracker.wants_computed_at():
            return
        if last_read is not None:
            wait = COMPUTED_AT_EVERY_S - (time.monotonic() - last_read)
            if wait > 0:
                time.sleep(wait)
        self._read_computed_at(original, tracker, None)
