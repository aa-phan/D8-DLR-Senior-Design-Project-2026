"""URL conf for the per-city detail app (D-11).

No ``app_name`` namespace: the page view registers under the plain name ``city`` so
``reverse("city", args=[slug])`` in ``homepage/views.py`` keeps resolving once the shared
``frontend/frontend/urls.py`` include lands (plan 03). ``<str:slug>`` (not ``<slug:slug>``)
so an odd or unknown slug still reaches the view and renders the no-card page (D-11).
"""

from django.urls import path

from . import views

urlpatterns = [
    path("<str:slug>/", views.city_detail, name="city"),
    path("<str:slug>/data/", views.city_detail_data, name="city_data"),
]
