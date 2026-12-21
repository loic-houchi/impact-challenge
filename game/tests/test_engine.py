"""Tests for the game engine (run with: python manage.py test game). Owner: Loic."""
from unittest import TestCase

from game.engine import config
from game.engine.simulation import GameState, district_demand, fairness_penalty

SMALL_DISTRICTS = ["mile17", "soppo", "muea", "town"]


def cut(state, keys):
    for key in keys:
        state.toggle_district(key)


class DemandTests(TestCase):
    def test_same_seed_gives_same_demand(self):
        self.assertEqual(district_demand(7, 2, 20, "molyko"), district_demand(7, 2, 20, "molyko"))

    def test_demand_stays_within_noise(self):
        # Molyko, day 1, 15:00: base 30 x 1.00 x 1.00 = 30 MW, +-10 %
        self.assertTrue(27 <= district_demand(1, 1, 15, "molyko") <= 33)

    def test_market_demand_drops_after_closing(self):
        # Muea at 20:00 is 10 x 1.15 x 0.3 = 3.45 MW, +-10 %
        self.assertLess(district_demand(1, 1, 20, "muea"), 4)


class BlackoutTests(TestCase):
    def test_everything_on_at_evening_peak_is_a_blackout(self):
        state = GameState.new(seed=1)
        state.day, state.hour = 5, 20  # about 131 MW wanted, 78 MW capacity
        result = state.next_hour()
        self.assertTrue(result["blackout"])
        self.assertEqual(result["points"], config.BLACKOUT_PENALTY)
        self.assertEqual(state.blackouts, 1)

    def test_three_blackouts_end_the_game(self):
        state = GameState.new(seed=1)
        state.day, state.hour = 5, 19
        for _ in range(3):
            state.next_hour()
        self.assertTrue(state.finished)
        self.assertFalse(state.won)
        self.assertEqual(state.stars(), 0)


class ScoreTests(TestCase):
    def test_powered_districts_give_population_points(self):
        state = GameState.new(seed=1)  # day 1, 12:00, not a heat hour
        cut(state, SMALL_DISTRICTS)    # keep hospital + Molyko: about 32 MW
        result = state.next_hour()
        self.assertFalse(result["blackout"])
        self.assertEqual(result["points"], 30)  # Molyko 3000 / 100, first cut hour costs 0

    def test_cutting_the_hospital_costs_50(self):
        state = GameState.new(seed=1)
        cut(state, ["hospital"] + SMALL_DISTRICTS)
        self.assertEqual(state.next_hour()["points"], 30 + config.HOSPITAL_CUT_PENALTY)


class FairnessTests(TestCase):
    def test_penalty_grows_with_consecutive_hours(self):
        self.assertEqual([fairness_penalty(h) for h in range(1, 6)], [0, -5, -10, -20, -20])

    def test_protest_after_four_hours_and_reset_when_powered(self):
        state = GameState.new(seed=1)
        cut(state, ["soppo", "mile17"])  # keeps the load far under capacity (no blackout)
        for _ in range(4):
            result = state.next_hour()
        self.assertIn("Great Soppo is protesting!", result["messages"])
        state.toggle_district("soppo")
        self.assertFalse(state.next_hour()["blackout"])
        self.assertEqual(state.hours_cut["soppo"], 0)

    def test_night_powers_everything_again(self):
        state = GameState.new(seed=1)
        state.hour = config.LAST_HOUR
        cut(state, SMALL_DISTRICTS)
        state.next_hour()
        self.assertEqual(state.day, 2)
        self.assertTrue(all(state.powered.values()))


class CoolingCentreTests(TestCase):
    def setUp(self):
        self.state = GameState.new(seed=1)
        self.state.hour = 13  # heat hour
        cut(self.state, SMALL_DISTRICTS)  # low load, no blackout

    def test_open_centre_in_powered_district_gives_bonus(self):
        self.state.toggle_centre("school")  # Molyko is powered
        result = self.state.next_hour()
        self.assertEqual(result["points"], 30 + config.CENTRE_BONUS)
        self.assertEqual(result["centres"], ["school"])

    def test_centre_in_cut_district_does_not_work(self):
        self.state.toggle_centre("church")  # Buea Town is cut
        result = self.state.next_hour()
        self.assertEqual(result["centres"], [])
        self.assertEqual(result["points"], 30 + config.NO_CENTRE_PENALTY)

    def test_open_centre_adds_load(self):
        before = GameState.new(seed=1)
        before.hour = 13
        cut(before, SMALL_DISTRICTS)
        self.state.toggle_centre("school")
        self.assertAlmostEqual(self.state.next_hour()["load"] - before.next_hour()["load"], config.CENTRE_MW)


class GameTests(TestCase):
    def test_state_survives_dict_round_trip(self):
        state = GameState.new(seed=3, num_days=1)
        state.next_hour()
        self.assertEqual(GameState.from_dict(state.to_dict()), state)

    def test_finishing_all_days_wins(self):
        state = GameState.new(seed=1, num_days=1)
        cut(state, ["mile17", "soppo"])  # 60 MW max at peak, under 90 MW
        while not state.finished:
            state.next_hour()
        self.assertTrue(state.won)
        self.assertGreaterEqual(state.stars(), 1)
