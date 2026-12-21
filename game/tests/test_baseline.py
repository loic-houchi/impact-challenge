"""Tests for the baselines and the evaluation (requirement M3). Owner: Loic."""
from io import StringIO
from unittest import TestCase

from django.core.management import call_command

from game.engine import config
from game.engine.baseline import greedy_last_hour, rotation
from game.engine.evaluation import evaluate
from game.engine.simulation import GameState


class BaselineTests(TestCase):
    def test_rotation_cuts_a_different_district_each_hour(self):
        state = GameState.new(seed=1)
        cut = []
        for _ in range(5):
            rotation(state)
            cut += [k for k, on in state.powered.items() if not on]
            state.next_hour()
        self.assertEqual(len(set(cut)), 5)
        self.assertNotIn("hospital", cut)

    def test_greedy_cuts_nothing_on_first_hour(self):
        state = GameState.new(seed=1)
        greedy_last_hour(state)
        self.assertTrue(all(state.powered.values()))

    def test_greedy_cuts_when_last_hour_was_over_capacity(self):
        state = GameState.new(seed=1)
        state.day, state.hour = 5, 19
        state.next_hour()  # all on at the evening peak: blackout, last_demand is high
        greedy_last_hour(state)
        self.assertIn(False, state.powered.values())


class EvaluationTests(TestCase):
    def test_ai_beats_rotation_on_the_same_games(self):
        results = evaluate(num_games=5, num_days=config.DEMO_DAYS)
        self.assertLess(results["AI advisor"]["blackouts"], results["Rotation (today)"]["blackouts"])
        self.assertGreater(results["AI advisor"]["mean_score"], results["Rotation (today)"]["mean_score"])

    def test_command_prints_a_table(self):
        out = StringIO()
        call_command("evaluate", "--games", "2", "--days", "1", stdout=out)
        self.assertIn("AI advisor", out.getvalue())
