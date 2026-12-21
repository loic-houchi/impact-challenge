"""Tests for the Django views: a game played through the browser routes. Owner: Loic."""
from django.test import TestCase
from django.urls import reverse

from game.views.game_view import SESSION_KEY


class ViewTests(TestCase):
    def state(self):
        return self.client.session[SESSION_KEY]

    def test_first_visit_starts_a_game(self):
        response = self.client.get(reverse("game:play"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["districts"]), 6)
        self.assertEqual(len(response.context["centres"]), 2)
        self.assertEqual(response.context["hour"], 12)
        self.assertIsNone(response.context["last_result"])

    def test_actions_refuse_get(self):
        self.assertEqual(self.client.get(reverse("game:next_hour")).status_code, 405)

    def test_toggle_district_and_centre(self):
        self.client.post(reverse("game:toggle_district", args=["mile17"]))
        self.client.post(reverse("game:toggle_centre", args=["school"]))
        self.assertFalse(self.state()["powered"]["mile17"])
        self.assertTrue(self.state()["centres_open"]["school"])

    def test_unknown_district_is_404(self):
        self.client.get(reverse("game:play"))
        response = self.client.post(reverse("game:toggle_district", args=["paris"]))
        self.assertEqual(response.status_code, 404)

    def test_next_hour_moves_the_clock_and_shows_the_result(self):
        self.client.post(reverse("game:next_hour"))
        response = self.client.get(reverse("game:play"))
        self.assertEqual(response.context["hour"], 13)
        self.assertEqual(response.context["last_result"]["hour"], 12)
        self.assertIsNotNone(response.context["districts"][0]["last_demand"])

    def test_demo_game_can_be_played_to_the_end(self):
        self.client.post(reverse("game:new"), {"mode": "demo"})
        for key in ["mile17", "soppo"]:  # light enough to never black out on day 1
            self.client.post(reverse("game:toggle_district", args=[key]))
        for _ in range(12):
            self.client.post(reverse("game:next_hour"))
        response = self.client.get(reverse("game:play"))
        self.assertTrue(response.context["finished"])
        self.assertTrue(response.context["won"])
        self.assertEqual(response.context["day"], 1)
        self.assertGreaterEqual(response.context["stars"], 1)


class AiViewTests(TestCase):
    def test_page_shows_ai_advice(self):
        advice = self.client.get(reverse("game:play")).context["advice"]
        self.assertIn("Forecast 12:00", advice["explanation"])

    def test_apply_advice_sets_the_plan(self):
        self.client.get(reverse("game:play"))
        session = self.client.session
        state = session[SESSION_KEY]
        state["day"], state["hour"] = 5, 20  # the AI must cut here
        session[SESSION_KEY] = state
        session.save()
        self.client.post(reverse("game:apply_advice"))
        self.assertIn(False, self.client.session[SESSION_KEY]["powered"].values())

    def test_auto_mode_plays_a_demo_game_without_blackout(self):
        self.client.post(reverse("game:new"), {"mode": "demo"})
        self.client.post(reverse("game:toggle_auto"))
        for _ in range(12):
            self.client.post(reverse("game:next_hour"))
        response = self.client.get(reverse("game:play"))
        self.assertTrue(response.context["auto_mode"])
        self.assertTrue(response.context["finished"])
        self.assertTrue(response.context["won"])
