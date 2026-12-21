"""URLs of the game app. Owner: Loic + Nadine (agree before changing)."""
from django.urls import path

from . import views

app_name = "game"

urlpatterns = [
    path("", views.PlayView.as_view(), name="play"),
    # Player actions (POST forms)
    path("new/", views.NewGameView.as_view(), name="new"),
    path("district/<str:key>/", views.ToggleDistrictView.as_view(), name="toggle_district"),
    path("centre/<str:key>/", views.ToggleCentreView.as_view(), name="toggle_centre"),
    path("next/", views.NextHourView.as_view(), name="next_hour"),
    # TODO step 3: apply_advice, toggle_auto
]
