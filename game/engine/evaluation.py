"""Headless evaluation: play many games with each strategy on the same seeds (M3).
Owner: Loic. Used by `python manage.py evaluate`.
"""
from . import config
from .baseline import STRATEGIES
from .predictor import advise, apply_plan
from .simulation import GameState


def ai_strategy(state):
    """The AI advisor in auto mode."""
    apply_plan(state, advise(state))


def play_game(strategy, seed, num_days):
    """Play one full game where `strategy` decides every hour."""
    state = GameState.new(seed=seed, num_days=num_days)
    while not state.finished:
        strategy(state)
        state.next_hour()
    return state


def evaluate(num_games=20, num_days=config.NUM_DAYS):
    """Same seeds (= same demand) for every strategy, so the comparison is fair."""
    strategies = {**STRATEGIES, "AI advisor": ai_strategy}
    results = {}
    for name, strategy in strategies.items():
        games = [play_game(strategy, seed, num_days) for seed in range(1, num_games + 1)]
        results[name] = {
            "blackouts": sum(g.blackouts for g in games),
            "mean_score": sum(g.score for g in games) / num_games,
            "won": sum(g.won for g in games),
            "mean_hours": sum(len(g.history) for g in games) / num_games,
            "hospital_cuts": sum(1 for g in games for r in g.history if not r["powered"]["hospital"]),
        }
    return results
