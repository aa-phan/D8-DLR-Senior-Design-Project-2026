"""A local database server that answers slowly, for the UI-18 timing tests.

``SlowDatabase`` stands in for the Supabase REST interface on 127.0.0.1. Its modes:

- ``ok``: answers at once with ``body``.
- ``silent``: says nothing for ``hold_s`` seconds, then answers.
- ``trickle_body``: sends the status line and headers, then one byte of body every
  ``step_s`` seconds, so no single receive ever waits long.
- ``trickle_headers``: sends one byte of the header block every ``step_s`` seconds.

This file is a helper, not a test module (the name does not start with ``test``).
"""

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from django.core.cache import cache
from django.test import override_settings

MODES = ("ok", "silent", "trickle_body", "trickle_headers")


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        owner = self.server.owner
        with owner.count_lock:
            owner.requests_seen += 1
        try:
            getattr(self, f"_mode_{owner.mode}")()
        except OSError:
            # The client gave up and closed the socket; that is the point of these tests.
            pass

    def log_message(self, *args):
        pass

    def _send_ok(self):
        body = self.server.owner.body
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _trickle(self, payload):
        """Write ``payload`` one byte per step until stopped or three hold periods pass."""
        owner = self.server.owner
        limit = 3 * owner.hold_s
        waited = 0.0
        for index in range(len(payload)):
            if owner.stop_event.wait(owner.step_s) or waited >= limit:
                return
            waited += owner.step_s
            self.wfile.write(payload[index : index + 1])

    def _mode_ok(self):
        self._send_ok()

    def _mode_silent(self):
        owner = self.server.owner
        waited = 0.0
        while waited < owner.hold_s:
            if owner.stop_event.wait(0.1):
                return
            waited += 0.1
        self._send_ok()

    def _mode_trickle_body(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", "100000")
        self.end_headers()
        self._trickle(b" " * 100000)

    def _mode_trickle_headers(self):
        self.wfile.write(b"HTTP/1.1 200 OK\r\n")
        self._trickle(b"X-Slow: " + b"a" * 100000)


class _Server(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        # A client that gave up makes the write fail; that is expected.
        pass


class SlowDatabase:
    """A scripted slow database on 127.0.0.1 (port chosen by the system)."""

    def __init__(self, mode="ok", body=b"[]", hold_s=7.0, step_s=0.5):
        if mode not in MODES:
            raise ValueError(f"unknown mode {mode!r}")
        self.mode = mode
        self.body = body
        self.hold_s = hold_s
        self.step_s = step_s
        self.requests_seen = 0
        self.stop_event = threading.Event()
        self.count_lock = threading.Lock()
        self._server = _Server(("127.0.0.1", 0), _Handler)
        self._server.owner = self  # the handler reads mode, body and timings live from here
        self._thread = None

    def start(self):
        self._thread = threading.Thread(
            target=self._server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True
        )
        self._thread.start()
        return self

    def stop(self):
        self.stop_event.set()
        self._server.shutdown()
        self._server.server_close()
        if self._thread is not None:
            self._thread.join(5)

    @property
    def url(self):
        return f"http://127.0.0.1:{self._server.server_address[1]}"


def use_slow_database(test_case, mode, **attributes):
    """Start a SlowDatabase for ``test_case`` and point SUPABASE_URL at it, and only that.

    It never overrides SUPABASE_TIMEOUT or SUPABASE_DEADLINE_S, so a test that uses it
    proves the production timing. Cleanup stops the server and restores the settings.
    """
    server = SlowDatabase(mode=mode, **attributes).start()
    override = override_settings(SUPABASE_URL=server.url)
    override.enable()
    test_case.addCleanup(override.disable)
    test_case.addCleanup(server.stop)
    cache.clear()
    return server
