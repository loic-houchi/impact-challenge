"""Views of the game loop. Owner: Loic + Nadine.

TODO step 2: NewGameView, ToggleDistrictView, ToggleCentreView, NextHourView.
"""
from django.views.generic import TemplateView


class PlayView(TemplateView):
    """Main game page. Placeholder until step 2."""

    template_name = "game/play.html"
