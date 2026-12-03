"""The one place that talks to the Supabase REST interface.

Only this module imports ``requests``. Every call builds its own headers, sends the
publishable key in the ``apikey`` header and nowhere else, and fails with an
``UpstreamError`` that names a kind and never a URL, a header or a key.

One call waits at most ``settings.SUPABASE_DEADLINE_S`` in total (UI-18: a page answers
within 5 seconds). ``requests`` applies its read timeout to each receive, so a server that
sends one byte before every timeout never trips it, and its connect timeout does not cover
the name lookup. So the request runs in a short-lived daemon thread and ``fetch`` joins it
for the deadline. A worker still running at the deadline is abandoned: it touches no cache
and no lock, it ends at its own connect or read wait or when the server closes, and the
data layer's back-off keeps a second request for that endpoint from starting meanwhile.
"""

import threading

import requests
from django.conf import settings

# The five ways a request can fail. Callers branch on ``UpstreamError.kind``.
KINDS = ("timeout", "connection", "http", "decode", "shape")


class UpstreamError(Exception):
    """Any failure to get a usable answer from the database.

    The message is the kind only: it never carries a URL, a header or the key.
    """

    def __init__(self, kind):
        super().__init__(kind)
        self.kind = kind


def _request(table, params):
    """GET ``<SUPABASE_URL>/rest/v1/<table>`` and return the decoded list of rows.

    Raises ``UpstreamError`` (kind ``timeout``, ``connection``, ``http``, ``decode`` or
    ``shape``) on any failure. The error is raised outside the ``except`` block with
    ``from None`` so no chained exception message can carry the URL.
    """
    failure = None
    rows = None
    with requests.Session() as session:
        # No netrc or proxy-derived credentials: the request carries only apikey.
        session.trust_env = False
        try:
            response = session.get(
                f"{settings.SUPABASE_URL}/rest/v1/{table}",
                headers={
                    "apikey": settings.SUPABASE_PUBLISHABLE_KEY,
                    "Accept": "application/json",
                },
                params=params,
                timeout=settings.SUPABASE_TIMEOUT,
            )
            response.raise_for_status()
            rows = response.json()
        except requests.Timeout:
            failure = "timeout"
        except requests.ConnectionError:
            failure = "connection"
        except requests.HTTPError:
            failure = "http"
        except requests.exceptions.JSONDecodeError:
            failure = "decode"
        except requests.RequestException:
            failure = "connection"
        except ValueError:
            failure = "decode"
    if failure is not None:
        raise UpstreamError(failure) from None
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise UpstreamError("shape") from None
    return rows


def fetch(table, params):
    """Return the decoded list of rows for ``table``, waiting at most the total deadline.

    Raises ``UpstreamError`` of kind ``timeout`` when ``SUPABASE_DEADLINE_S`` passes, and
    of the kind ``_request`` found otherwise. The error raised here is always a fresh
    ``UpstreamError`` with ``from None``, so its message is the kind only.
    """
    outcome = {}

    def work():
        try:
            outcome["rows"] = _request(table, params)
        except BaseException as error:  # handed to the caller's thread below
            outcome["error"] = error

    worker = threading.Thread(target=work, name=f"dlr-db-{table}", daemon=True)
    worker.start()
    worker.join(settings.SUPABASE_DEADLINE_S)
    if worker.is_alive():
        raise UpstreamError("timeout") from None
    error = outcome.get("error")
    if isinstance(error, UpstreamError):
        raise UpstreamError(error.kind) from None
    if error is not None:
        raise error
    return outcome["rows"]
