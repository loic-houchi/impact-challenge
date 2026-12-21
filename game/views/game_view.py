"""Views of the game loop (class-based). Owner: Loic.

Every view follows the same pattern:
  1. read the GameState from the session,
  2. call the engine (all game rules live in game/engine/),
  3. save the state back to the session,
  4. show the page (PlayView) or redirect to it (actions).
"""
import logging
import random

from django.http import Http404
from django.shortcuts import redirect
from django.views import View
from django.views.generic import TemplateView

from game.engine import config
from game.engine.predictor import advise, apply_plan
from game.engine.simulation import CENTRES_BY_KEY, DISTRICTS_BY_KEY, GameState

log = logging.getLogger(__name__)  # "game.views.game_view"

SESSION_KEY = "game_state"
AUTO_MODE_KEY = "auto_mode"  # True = the AI plays each hour


# --- Session helpers ----------------------------------------------------------

def new_state(num_days=config.NUM_DAYS):
    """New game with a random seed (the seed is shown, so a game can be replayed)."""
    state = GameState.new(seed=random.randint(1, 9999), num_days=num_days)
    log.info("new game: seed %s, %s day(s)", state.seed, num_days)
    return state


def load_state(request):
    """GameState of this browser; starts a game if there is none yet."""
    data = request.session.get(SESSION_KEY)
    return GameState.from_dict(data) if data else new_state()


def save_state(request, state):
    request.session[SESSION_KEY] = state.to_dict()


# --- Page -------------------------------------------------------------------

class PlayView(TemplateView):
    """The game page. Sends the template the variables listed in the UI specification."""

    template_name = "game/play.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        state = load_state(self.request)
        save_state(self.request, state)  # keeps the game started by the first visit
        context.update(build_context(state, auto_mode=self.request.session.get(AUTO_MODE_KEY, False)))
        return context


def build_context(state, auto_mode=False):
    """Turn the GameState into simple values for the template (no game logic in HTML)."""
    last_result = state.history[-1] if state.history else None
    last_load = last_result["load"] if last_result else None
    capacity = state.capacity()
    return {
        "seed": state.seed,
        "day": state.current_day(),
        "num_days": state.num_days,
        "hour": state.hour,
        "capacity": capacity,
        "score": state.score,
        "blackouts": state.blackouts,
        "max_blackouts": config.MAX_BLACKOUTS,
        "last_load": last_load,
        "load_percent": round(100 * last_load / capacity) if last_load is not None else None,
        "is_heat_hour": state.hour in config.HEAT_HOURS,
        "finished": state.finished,
        "won": state.won,
        "stars": state.stars(),
        "auto_mode": auto_mode,
        "advice": None if state.finished else advise(state),  # AI forecast + plan + explanation
        "last_result": last_result,
        "districts": [
            {
                "key": key,
                "name": district["name"],
                "population": district["population"],
                "points": district["population"] // config.PEOPLE_PER_POINT,
                "base_mw": district["base_mw"],  # size of the district (base demand), shown on its card
                "last_demand": state.last_demand[key] if state.last_demand else None,
                "powered": state.powered[key],
                "critical": district["critical"],
                "hours_cut": state.hours_cut[key],
            }
            for key, district in DISTRICTS_BY_KEY.items()
        ],
        "centres": [
            {
                "key": key,
                "name": centre["name"],
                "district_name": DISTRICTS_BY_KEY[centre["district"]]["name"],
                "open": state.centres_open[key],
                "working": key in state.working_centres(),
            }
            for key, centre in CENTRES_BY_KEY.items()
        ],
    }


# --- Player actions (POST only, then back to the page) ----------------------------

class GameActionView(View):
    """Base class of every action: load the state, act, save, redirect to the page."""

    http_method_names = ["post"]  # actions change the game, so never on a simple GET

    def post(self, request, *args, **kwargs):
        state = load_state(request)
        if not state.finished:
            self.act(state, **kwargs)
        save_state(request, state)
        return redirect("game:play")

    def act(self, state, **kwargs):
        raise NotImplementedError


class NewGameView(View):
    """Start a new game: mode=demo plays 1 day, anything else the full 5 days."""

    http_method_names = ["post"]

    def post(self, request):
        num_days = config.DEMO_DAYS if request.POST.get("mode") == "demo" else config.NUM_DAYS
        save_state(request, new_state(num_days))
        return redirect("game:play")


class ToggleDistrictView(GameActionView):
    def act(self, state, key):
        if key not in state.powered:
            raise Http404("Unknown district")
        state.toggle_district(key)
        log.info("player: %s %s", "restores" if state.powered[key] else "cuts", key)


class ToggleCentreView(GameActionView):
    def act(self, state, key):
        if key not in state.centres_open:
            raise Http404("Unknown cooling centre")
        state.toggle_centre(key)
        log.info("player: %s %s centre", "opens" if state.centres_open[key] else "closes", key)


class NextHourView(GameActionView):
    def act(self, state):
        if self.request.session.get(AUTO_MODE_KEY, False):
            apply_plan(state, advise(state))  # auto mode: the AI decides before the hour is played
        state.next_hour()
