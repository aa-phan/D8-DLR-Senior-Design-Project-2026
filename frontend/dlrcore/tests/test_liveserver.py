"""WR-05: the live commands report a server that did not start and a browser that did not launch, each on its own."""

import threading
from unittest import mock

from django.core.management.base import CommandError
from django.test import SimpleTestCase

from . import liveserver


class FakeServer:
    def __init__(self, *, ready=True, error=None):
        self.is_ready = threading.Event()
        if ready:
            self.is_ready.set()
        self.error = error
        self.terminated = False

    def terminate(self):
        self.terminated = True


class WaitForServerTests(SimpleTestCase):
    def test_a_ready_server_passes(self):
        liveserver.wait_for_server(FakeServer())

    def test_a_server_that_never_becomes_ready_stops_the_command_with_its_own_message(self):
        with mock.patch.object(liveserver, "SERVER_WAIT_S", 0):
            with self.assertRaises(CommandError) as caught:
                liveserver.wait_for_server(FakeServer(ready=False))
        self.assertEqual(str(caught.exception), liveserver.NO_SERVER)
        self.assertIn("did not start", str(caught.exception))
        self.assertNotIn("Playwright", str(caught.exception))

    def test_a_server_start_error_is_raised_unchanged(self):
        problem = OSError("address already in use")
        with self.assertRaises(OSError) as caught:
            liveserver.wait_for_server(FakeServer(error=problem))
        self.assertIs(caught.exception, problem)

    def test_a_start_error_wins_over_a_timeout(self):
        problem = OSError("address already in use")
        with mock.patch.object(liveserver, "SERVER_WAIT_S", 0):
            with self.assertRaises(OSError):
                liveserver.wait_for_server(FakeServer(ready=False, error=problem))


class StopServerTests(SimpleTestCase):
    def test_a_running_server_is_terminated(self):
        server = FakeServer()
        liveserver.stop_server(server)
        self.assertTrue(server.terminated)

    def test_a_server_that_never_became_ready_is_left_alone_not_waited_for(self):
        server = FakeServer(ready=False)
        liveserver.stop_server(server)
        self.assertFalse(server.terminated)

    def test_no_server_is_fine(self):
        liveserver.stop_server(None)


class LaunchChromiumTests(SimpleTestCase):
    def test_the_options_reach_the_launch_and_the_browser_comes_back(self):
        playwright = mock.Mock()
        browser = liveserver.launch_chromium(playwright, headless=True, args=["--kiosk"])
        playwright.chromium.launch.assert_called_once_with(headless=True, args=["--kiosk"])
        self.assertIs(browser, playwright.chromium.launch.return_value)

    def test_a_launch_failure_is_a_chromium_message_not_a_missing_playwright(self):
        playwright = mock.Mock()
        playwright.chromium.launch.side_effect = RuntimeError("Executable doesn't exist at /secret/path")
        with self.assertRaises(CommandError) as caught:
            liveserver.launch_chromium(playwright, headless=True)
        message = str(caught.exception)
        self.assertEqual(message, liveserver.NO_CHROMIUM)
        self.assertIn("Chromium could not be started", message)
        self.assertNotIn("is not installed", message)  # the missing-package message is another failure
        self.assertNotIn("/secret/path", message)  # the original error text is not echoed
