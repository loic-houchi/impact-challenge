"""Django views (the "V" of MVT). Owner: Loic + Nadine.

Views stay thin: they read the GameState from the session, call the engine,
save the state back and render the template. No game rules here.
"""
from django.shortcuts import render


def play(request):
    """Main game page. Placeholder until step 2."""
    return render(request, "game/play.html")
