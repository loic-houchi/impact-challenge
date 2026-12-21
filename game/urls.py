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
    # AI advisor
    path("ai/apply/", views.ApplyAdviceView.as_view(), name="apply_advice"),
    path("ai/auto/", views.ToggleAutoModeView.as_view(), name="toggle_auto"),
]
