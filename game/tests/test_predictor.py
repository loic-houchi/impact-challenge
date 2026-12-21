"""Tests for the AI advisor (prediction + planning). Owner: Loic."""
from unittest import TestCase

from game.engine import config
from game.engine.predictor import advise, apply_plan, forecast_district, safety_margin
from game.engine.simulation import GameState


def light_game(seed):
    """Game with Mile 17 and Great Soppo cut: never blacks out on day 1."""
    state = GameState.new(seed=seed)
    state.toggle_district("mile17")
    state.toggle_district("soppo")
    return state


def play_ai_game(seed, num_days=config.NUM_DAYS):
    state = GameState.new(seed=seed, num_days=num_days)
    while not state.finished:
        apply_plan(state, advise(state))
        state.next_hour()
    return state


class ForecastTests(TestCase):
    def test_first_hour_uses_base_demand_and_profile(self):
        # No data yet: Molyko at 12:00 = 30 MW x 0.80
        self.assertAlmostEqual(forecast_district([], 1, 12, "molyko"), 24.0)

    def test_market_closing_is_in_the_forecast(self):
        self.assertLess(forecast_district([], 1, 20, "muea"), 4)

    def test_forecast_learns_from_history(self):
        state = light_game(seed=5)
        for _ in range(6):
            state.next_hour()
        actual = state.history[-1]["demand"]["molyko"]
        # Forecast of an hour already played, using only the hours before it: within 15 %
        predicted = forecast_district(state.history[:-1], 1, 17, "molyko")
        self.assertLess(abs(predicted - actual) / actual, 0.15)

    def test_margin_comes_from_past_errors(self):
        state = light_game(seed=5)
        for _ in range(5):
            state.next_hour()
        self.assertGreater(safety_margin(state.history, 90), 0)


class PlanTests(TestCase):
    def test_plan_never_cuts_the_hospital(self):
        state = GameState.new(seed=3)
        state.day, state.hour = 5, 20  # hardest hour
        self.assertTrue(advise(state)["powered"]["hospital"])

    def test_plan_stays_under_capacity_minus_margin(self):
        state = GameState.new(seed=3)
        state.day, state.hour = 5, 20
        plan = advise(state)
        self.assertLessEqual(plan["planned_load"], plan["capacity"] - plan["margin"] + 0.1)
        self.assertTrue(plan["cuts"])

    def test_no_cut_when_demand_is_low(self):
        self.assertEqual(advise(GameState.new(seed=3))["cuts"], [])  # day 1, 12:00: about 76 MW

    def test_explanation_says_why(self):
        state = GameState.new(seed=3)
        state.day, state.hour = 5, 20
        text = advise(state)["explanation"]
        self.assertIn("Forecast 20:00", text)
        self.assertIn("I cut", text)

    def test_apply_plan_sets_districts_and_centres(self):
        state = GameState.new(seed=3)
        state.hour = 14
        plan = advise(state)
        apply_plan(state, plan)
        self.assertEqual(state.powered, plan["powered"])
        self.assertEqual(state.working_centres(), plan["centres"])


class AiGameTests(TestCase):
    def test_ai_wins_a_full_game(self):
        state = play_ai_game(seed=1)
        self.assertTrue(state.won)
        self.assertLess(state.blackouts, config.MAX_BLACKOUTS)
