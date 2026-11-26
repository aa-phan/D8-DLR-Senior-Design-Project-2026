from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from .datalayer import get_latest_ratings
from .payload import build_payload


@require_GET
@never_cache
def ratings_json(request):
    """The schema 1 ratings payload. Reads no query parameter; never cached."""
    return JsonResponse(build_payload(get_latest_ratings()))
