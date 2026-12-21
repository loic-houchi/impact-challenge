"""Django views (the "V" of MVT), one file per topic, class-based.

Views stay thin: they read the GameState from the session, call the engine,
save the state back and render the template. No game rules here.
"""
from .ai_view import ApplyAdviceView, ToggleAutoModeView
from .game_view import NewGameView, NextHourView, PlayView, ToggleCentreView, ToggleDistrictView

__all__ = ["PlayView", "NewGameView", "ToggleDistrictView", "ToggleCentreView", "NextHourView",
           "ApplyAdviceView", "ToggleAutoModeView"]
