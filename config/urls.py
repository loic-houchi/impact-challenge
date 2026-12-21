"""Root URLs: the whole site is the game."""
from django.urls import include, path

urlpatterns = [
    path("", include("game.urls")),
]
