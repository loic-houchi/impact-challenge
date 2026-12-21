"""URLs of the game app. Owner: Loic + Nadine (agree before changing)."""
from django.urls import path

from . import views

app_name = "game"

urlpatterns = [
    path("", views.PlayView.as_view(), name="play"),
    # TODO step 2: new game, toggle district, toggle centre, next hour
    # TODO step 3: toggle AI auto-mode, show AI advice
]
