"""Start-up checks the three live commands share (value_match, observe_refresh, usability_session).

Each command starts an in-process server and a Chromium. Two things can go wrong there that read
alike on screen but have different cures: the server never comes up (nothing to do with Playwright)
and the browser cannot start (a missing or blocked Chromium, not a missing Playwright package). The
checks live here so the commands stay thin and each failure keeps its own message.
"""

from django.core.management.base import CommandError

SERVER_WAIT_S = 10
NO_SERVER = f"The local server did not start within {SERVER_WAIT_S} seconds."
NO_CHROMIUM = (
    "Chromium could not be started through Playwright (the browser is missing or blocked); "
    "run .venv/bin/python -m playwright install chromium."
)


def wait_for_server(server):
    """Block until the in-process server is ready; a server error or a timeout stops the command.

    Django's server thread sets ``is_ready`` after storing any start-up error, so the error is
    checked first and the original exception is raised unchanged.
    """
    ready = server.is_ready.wait(SERVER_WAIT_S)
    if server.error:
        raise server.error
    if not ready:
        raise CommandError(NO_SERVER)


def stop_server(server):
    """Stop the server if it ever came up. One that never became ready is a daemon thread with no
    socket to close (``terminate`` would wait for it forever), so it is left to die with the process."""
    if server is not None and server.is_ready.is_set():
        server.terminate()


def launch_chromium(playwright, **options):
    """Launch bundled Chromium; a failure is "Chromium could not be started", not a missing Playwright."""
    try:
        return playwright.chromium.launch(**options)
    except Exception:
        raise CommandError(NO_CHROMIUM) from None
