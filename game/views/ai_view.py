"""Views of the AI advisor (class-based). Owner: Loic."""
import logging

from django.shortcuts import redirect
from django.views import View

from game.engine.predictor import advise, apply_plan

from .game_view import AUTO_MODE_KEY, GameActionView

log = logging.getLogger(__name__)


class ApplyAdviceView(GameActionView):
    """The player accepts the AI plan: districts and centres are set as the AI proposes."""

    def act(self, state):
        apply_plan(state, advise(state))


class ToggleAutoModeView(View):
    """Auto mode on/off: when on, the AI applies its plan before every hour."""

    http_method_names = ["post"]

    def post(self, request):
        request.session[AUTO_MODE_KEY] = not request.session.get(AUTO_MODE_KEY, False)
        log.info("auto mode %s", "on" if request.session[AUTO_MODE_KEY] else "off")
        return redirect("game:play")
