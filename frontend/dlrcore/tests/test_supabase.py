"""DATA-01 wire-level proof: what the client really sends, checked against a local HTTP server.

Nothing here reaches the real database: SUPABASE_URL points at 127.0.0.1 and the key is the
fake TEST-KEY-NOT-REAL that settings force under the test runner.
"""

import json
import os
import socket
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

import requests
from django.conf import settings
from django.test import SimpleTestCase, override_settings

from dlrcore import supabase

from .slow_db import SlowDatabase

FAKE_KEY = "TEST-KEY-NOT-REAL"


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        server = self.server
        server.captured.append(
            {
                "path": self.path,
                "headers": {name.lower(): value for name, value in self.headers.items()},
            }
        )
        if server.delay:
            time.sleep(server.delay)
        self.send_response(server.status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(server.body)))
        self.end_headers()
        self.wfile.write(server.body)

    def log_message(self, *args):
        pass


class _Server(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        # A client that gave up (timeout test) makes the write fail; that is expected.
        pass


class WireTestCase(SimpleTestCase):
    """Runs a scripted HTTP server on 127.0.0.1 and points the client at it."""

    def setUp(self):
        self.server = _Server(("127.0.0.1", 0), _Handler)
        self.server.captured = []
        self.server.status = 200
        self.server.body = b"[]"
        self.server.delay = 0
        self.port = self.server.server_address[1]
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join, 5)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        override = override_settings(
            SUPABASE_URL=f"http://127.0.0.1:{self.port}", SUPABASE_TIMEOUT=(0.5, 0.5)
        )
        override.enable()
        self.addCleanup(override.disable)

    def script(self, status=200, body=b"[]", delay=0):
        self.server.status = status
        self.server.body = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.server.delay = delay

    def assertErrorKind(self, kind, body=None, status=200, delay=0):
        if body is not None:
            self.script(status=status, body=body, delay=delay)
        else:
            self.script(status=status, delay=delay)
        with self.assertRaises(supabase.UpstreamError) as caught:
            supabase.fetch("latest_rating", {"select": "city"})
        error = caught.exception
        self.assertEqual(error.kind, kind)
        self.assertNotIn(FAKE_KEY, str(error))
        self.assertNotIn("127.0.0.1", str(error))
        self.assertTrue(error.__suppress_context__, "error must be raised with `from None`")
        return error


class WireHeaderTests(WireTestCase):
    def test_key_travels_in_apikey_header_only(self):
        self.script(body=[{"city": "AUSTIN"}])
        rows = supabase.fetch("latest_rating", {"select": "city", "order": "city"})

        self.assertEqual(rows, [{"city": "AUSTIN"}])
        self.assertEqual(len(self.server.captured), 1)
        sent = self.server.captured[0]
        self.assertEqual(sent["headers"]["apikey"], FAKE_KEY)
        self.assertEqual(sent["headers"]["accept"], "application/json")
        self.assertNotIn("authorization", sent["headers"])
        self.assertTrue(sent["path"].startswith("/rest/v1/latest_rating?"))
        self.assertNotIn(FAKE_KEY, sent["path"])

    def test_netrc_entry_adds_no_authorization_header(self):
        with tempfile.TemporaryDirectory() as folder:
            netrc = os.path.join(folder, "netrc")
            with open(netrc, "w", encoding="utf-8") as handle:
                handle.write("machine 127.0.0.1 login netrc-user password netrc-pass\n")
            os.chmod(netrc, 0o600)
            with mock.patch.dict(os.environ, {"NETRC": netrc}):
                supabase.fetch("latest_rating", {"select": "city"})

        self.assertNotIn("authorization", self.server.captured[0]["headers"])

    def test_netrc_control_a_default_session_would_add_authorization(self):
        # Proves the netrc test above can fail: without trust_env False the header appears.
        with tempfile.TemporaryDirectory() as folder:
            netrc = os.path.join(folder, "netrc")
            with open(netrc, "w", encoding="utf-8") as handle:
                handle.write("machine 127.0.0.1 login netrc-user password netrc-pass\n")
            os.chmod(netrc, 0o600)
            environment = {"NETRC": netrc, "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"}
            with mock.patch.dict(os.environ, environment):
                requests.get(f"http://127.0.0.1:{self.port}/control", timeout=2)

        self.assertIn("authorization", self.server.captured[0]["headers"])


class WireErrorTests(WireTestCase):
    def test_http_error_status(self):
        self.assertErrorKind("http", body=b"[]", status=500)

    def test_non_json_body(self):
        self.assertErrorKind("decode", body=b"this is not json")

    def test_json_object_is_wrong_shape(self):
        self.assertErrorKind("shape", body={"city": "AUSTIN"})

    def test_json_null_is_wrong_shape(self):
        self.assertErrorKind("shape", body=b"null")

    def test_list_holding_a_number_is_wrong_shape(self):
        self.assertErrorKind("shape", body=[1])

    def test_slow_answer_is_a_timeout(self):
        self.assertErrorKind("timeout", body=b"[]", delay=1.5)

    def test_closed_port_is_a_connection_error(self):
        probe = socket.socket()
        probe.bind(("127.0.0.1", 0))
        closed_port = probe.getsockname()[1]
        probe.close()
        with override_settings(SUPABASE_URL=f"http://127.0.0.1:{closed_port}"):
            with self.assertRaises(supabase.UpstreamError) as caught:
                supabase.fetch("latest_rating", {"select": "city"})
        self.assertEqual(caught.exception.kind, "connection")
        self.assertNotIn(FAKE_KEY, str(caught.exception))
        self.assertNotIn("127.0.0.1", str(caught.exception))

    def test_error_message_is_the_kind_only(self):
        error = self.assertErrorKind("http", body=b"[]", status=503)
        self.assertEqual(str(error), "http")


class DeadlineTests(SimpleTestCase):
    """UI-18: one call waits at most SUPABASE_DEADLINE_S in total, at whatever stage it stalls."""

    def test_a_trickling_body_ends_at_the_deadline_not_at_a_receive_timeout(self):
        server = SlowDatabase("trickle_body", step_s=0.2).start()
        self.addCleanup(server.stop)

        with override_settings(
            SUPABASE_URL=server.url, SUPABASE_TIMEOUT=(0.5, 0.5), SUPABASE_DEADLINE_S=1.0
        ):
            started = time.monotonic()
            with self.assertRaises(supabase.UpstreamError) as caught:
                supabase.fetch("latest_rating", {"select": "city"})
            elapsed = time.monotonic() - started

        # A byte every 0.2 s never lets the 0.5 s receive wait expire; only the deadline can.
        self.assertLess(elapsed, 1.5)
        self.assertGreaterEqual(elapsed, 0.9)
        error = caught.exception
        self.assertEqual(error.kind, "timeout")
        self.assertEqual(str(error), "timeout")
        self.assertTrue(error.__suppress_context__, "error must be raised with `from None`")
        self.assertNotIn("127.0.0.1", str(error))
        self.assertEqual(server.requests_seen, 1)

    def test_a_blocked_request_function_is_cut_off_at_the_deadline(self):
        # Stands in for a stalled name lookup or connect: _request itself never returns.
        release = threading.Event()
        self.addCleanup(release.set)

        with mock.patch(
            "dlrcore.supabase._request", side_effect=lambda table, params: release.wait(10)
        ):
            with override_settings(SUPABASE_DEADLINE_S=0.5):
                started = time.monotonic()
                with self.assertRaises(supabase.UpstreamError) as caught:
                    supabase.fetch("latest_rating", {"select": "city"})
                elapsed = time.monotonic() - started

        self.assertLess(elapsed, 1.0)
        self.assertEqual(caught.exception.kind, "timeout")
        self.assertEqual(str(caught.exception), "timeout")

    def test_an_unexpected_error_in_the_worker_reaches_the_caller_unchanged(self):
        with mock.patch("dlrcore.supabase._request", side_effect=RuntimeError("boom")):
            with self.assertRaises(RuntimeError):
                supabase.fetch("latest_rating", {"select": "city"})

    def test_rows_from_the_worker_are_returned(self):
        with mock.patch("dlrcore.supabase._request", return_value=[{"city": "AUSTIN"}]):
            self.assertEqual(
                supabase.fetch("latest_rating", {"select": "city"}), [{"city": "AUSTIN"}]
            )


class TestSettingsFakeKeyTests(SimpleTestCase):
    def test_test_runner_uses_fake_key_and_unroutable_url(self):
        self.assertTrue(settings.TESTING)
        self.assertEqual(settings.SUPABASE_PUBLISHABLE_KEY, FAKE_KEY)
        self.assertEqual(settings.SUPABASE_URL, "https://supabase.invalid")
