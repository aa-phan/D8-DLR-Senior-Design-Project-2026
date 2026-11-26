"""The one place that talks to the Supabase REST interface.

Only this module imports ``requests``. Every call builds its own headers, sends the
publishable key in the ``apikey`` header and nowhere else, and fails with an
``UpstreamError`` that names a kind and never a URL, a header or a key.
"""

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


def fetch(table, params):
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
