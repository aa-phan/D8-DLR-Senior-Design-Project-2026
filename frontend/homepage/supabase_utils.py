import requests

from dlrcore import supabase


def fetch_from_supabase(table_name, params=None):
    """Legacy entry point for the old pages; delegates to dlrcore.supabase.fetch.

    Keeps raising requests.RequestException on failure so the unchanged views keep
    their current error handling. Plan 01-06 deletes this module with its last caller.
    """
    try:
        return supabase.fetch(table_name, params or {})
    except supabase.UpstreamError as error:
        raise requests.RequestException(error.kind) from None
