"""Tests of the game page (HTML): each state of the interface shows the right text. Owner: Nadine.

The engine and the views have their own tests. Here we only check what the player sees.
To get a state, a test plays through the real routes or edits the game stored in the session.
"""
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse

from game.views.game_view import SESSION_KEY


TEST_SEED = 2024  # a fixed seed, so the demand (and so every test) is always the same


class PageTestCase(TestCase):
    def setUp(self):
        # New games pick a random seed in the view: pin it so the tests are repeatable.
        patcher = patch("game.views.game_view.random.randint", return_value=TEST_SEED)
        patcher.start()
        self.addCleanup(patcher.stop)

    def open_page(self):
        return self.client.get(reverse("game:play"))

    def edit_state(self, **changes):
        """Start a game, then change values of the game stored in the session."""
        self.open_page()
        session = self.client.session
        state = session[SESSION_KEY]
        for name, value in changes.items():
            if isinstance(value, dict):
                state[name].update(value)
            else:
                state[name] = value
        session[SESSION_KEY] = state
        session.save()

    def play_hours(self, count):
        for _ in range(count):
            self.client.post(reverse("game:next_hour"))

    def play_until_first_blackout(self):
        """Play with nothing cut until the first blackout (the game is still running)."""
        for _ in range(12):
            self.play_hours(1)
            if self.open_page().context["blackouts"] == 1:
                return
        self.fail("no blackout happened")


class StatusBarTests(PageTestCase):
    def test_first_turn_shows_numbers_and_new_game_buttons(self):
        response = self.open_page()
        self.assertContains(response, "Buea Power Manager")
        self.assertContains(response, "1/5")
        self.assertContains(response, "12:00")
        self.assertContains(response, "0/3")
        self.assertContains(response, "New game")
        self.assertContains(response, "Demo (1 day)")
        self.assertContains(response, 'name="mode" value="demo"')

    def test_no_result_strip_on_first_turn(self):
        response = self.open_page()
        self.assertNotContains(response, "result-strip")
        self.assertNotContains(response, "BLACKOUT at")

    def test_heat_badge_only_in_heat_hours(self):
        self.assertNotContains(self.open_page(), "Heat hour")  # 12:00
        self.play_hours(1)  # 13:00
        self.assertContains(self.open_page(), "Heat hour")

    def test_blackouts_turn_red(self):
        self.edit_state(blackouts=1)
        self.assertContains(self.open_page(), "text-danger\">1/3")


class DistrictCardTests(PageTestCase):
    def test_six_cards_with_state_words(self):
        response = self.open_page()
        for name in ("Regional Hospital", "Molyko (University)", "Mile 17",
                     "Great Soppo", "Muea (market)", "Buea Town"):
            self.assertContains(response, name)
        self.assertContains(response, "ON", count=None)
        self.assertNotContains(response, "CUT")

    def test_every_card_shows_its_base_demand(self):
        response = self.open_page()
        base = {d["key"]: d["base_mw"] for d in response.context["districts"]}
        self.assertEqual(base, {"hospital": 10, "molyko": 30, "mile17": 20, "soppo": 15, "muea": 10, "town": 10})
        self.assertContains(response, "MW base", count=6)
        self.assertContains(response, "30 MW base")

    def test_hospital_is_marked_critical(self):
        self.assertContains(self.open_page(), "Critical - do not cut")

    def test_cut_district_shows_cut_word(self):
        self.client.post(reverse("game:toggle_district", args=["mile17"]))
        response = self.open_page()
        self.assertContains(response, "CUT")
        self.assertContains(response, "is-off")

    def test_every_card_is_a_post_form_with_csrf_token(self):
        response = self.client.get(reverse("game:play"), enforce_csrf_checks=True)
        html = response.content.decode()
        self.assertEqual(html.count('action="/district/'), 6)
        self.assertGreaterEqual(html.count("csrfmiddlewaretoken"), 6)

    def test_badges_follow_hours_cut(self):
        self.edit_state(powered={"mile17": False, "soppo": False}, hours_cut={"mile17": 2, "soppo": 4})
        response = self.open_page()
        self.assertContains(response, "Cut for 2 h")
        self.assertContains(response, "Protesting!")

    def test_no_badge_for_one_hour_cut(self):
        self.edit_state(powered={"mile17": False}, hours_cut={"mile17": 1})
        response = self.open_page()
        self.assertNotContains(response, "Cut for")
        self.assertNotContains(response, "Protesting!")


class GaugeTests(PageTestCase):
    def test_first_turn_has_no_data(self):
        self.assertContains(self.open_page(), "No data yet")

    def test_gauge_shows_load_over_capacity(self):
        self.play_hours(1)
        response = self.open_page()
        self.assertContains(response, f"{response.context['last_load']} / {response.context['capacity']} MW")
        self.assertContains(response, "You only see last hour")

    def test_gauge_is_red_after_a_blackout(self):
        self.play_until_first_blackout()  # nothing cut: demand goes over capacity
        response = self.open_page()
        self.assertFalse(response.context["finished"])
        self.assertGreater(response.context["last_load"], response.context["capacity"])
        self.assertContains(response, "progress-bar bg-danger")


class CoolingCentreTests(PageTestCase):
    def test_closed_centres(self):
        response = self.open_page()
        self.assertContains(response, "Molyko school")
        self.assertContains(response, "Buea Town church")
        self.assertContains(response, "+5 MW each")
        self.assertContains(response, "is-closed", count=2)

    def test_working_centre(self):
        self.client.post(reverse("game:toggle_centre", args=["school"]))
        response = self.open_page()
        self.assertContains(response, "Protecting people, +10 pts")
        self.assertContains(response, "is-working")

    def test_open_centre_without_power(self):
        self.client.post(reverse("game:toggle_centre", args=["school"]))
        self.client.post(reverse("game:toggle_district", args=["molyko"]))
        response = self.open_page()
        self.assertContains(response, "No power")
        self.assertContains(response, "is-nopower")

    def test_heat_warning_without_working_centre(self):
        self.play_hours(1)  # 13:00, no centre open
        self.assertContains(self.open_page(), "Elderly people are suffering from the heat")

    def test_no_heat_warning_with_a_working_centre(self):
        self.client.post(reverse("game:toggle_centre", args=["school"]))
        self.play_hours(1)
        self.assertNotContains(self.open_page(), "Elderly people are suffering from the heat")

    def test_no_heat_warning_outside_heat_hours(self):
        self.assertNotContains(self.open_page(), "Elderly people are suffering from the heat")


class NextHourAndResultTests(PageTestCase):
    def test_next_hour_button_shows_the_coming_hour(self):
        self.assertContains(self.open_page(), "Next hour")
        self.assertContains(self.open_page(), "12:00")
        self.play_hours(1)
        self.assertContains(self.open_page(), "13:00")

    def test_result_strip_after_a_normal_hour(self):
        self.play_hours(1)
        response = self.open_page()
        self.assertContains(response, "12:00")
        self.assertContains(response, "points")
        self.assertNotContains(response, "BLACKOUT at")

    def test_blackout_alert(self):
        self.play_until_first_blackout()
        response = self.open_page()
        self.assertContains(response, "BLACKOUT at")
        self.assertContains(response, "alert-danger")
        self.assertContains(response, "-100 points")

    def test_protest_message_is_shown(self):
        self.client.post(reverse("game:toggle_district", args=["mile17"]))
        self.play_hours(4)
        self.assertContains(self.open_page(), "Mile 17 is protesting!")

    def test_at_most_three_messages_with_a_more_line(self):
        self.edit_state(
            powered={k: False for k in ("molyko", "mile17", "soppo", "muea", "town")},
            hours_cut={k: 5 for k in ("molyko", "mile17", "soppo", "muea", "town")},
        )
        self.play_hours(1)
        response = self.open_page()
        self.assertContains(response, "alert alert-warning py-0", count=3)
        self.assertContains(response, "more")


class EndScreenTests(PageTestCase):
    def test_lost_game(self):
        self.play_hours(12)  # nothing cut: three blackouts end the game
        response = self.open_page()
        self.assertTrue(response.context["finished"])
        self.assertContains(response, "Game over: 3 blackouts")
        self.assertContains(response, "Final score")
        self.assertContains(response, "Play again")
        self.assertContains(response, "Finished")  # top bar shows a word, not the reset clock
        self.assertNotContains(response, "bi-star")
        self.assertNotContains(response, 'action="/next/"')
        self.assertNotContains(response, "Cooling centres")

    def test_won_game_shows_stars(self):
        self.client.post(reverse("game:new"), {"mode": "demo"})
        self.client.post(reverse("game:toggle_auto"))
        self.play_hours(12)
        response = self.open_page()
        self.assertTrue(response.context["won"])
        self.assertContains(response, "Buea survived the heatwave!")
        self.assertContains(response, f"{response.context['stars']} / 3 stars")
        self.assertContains(response, "Game seed")
        self.assertNotContains(response, "AI advisor")

    def test_star_icons_match_the_number_of_stars(self):
        # The view computes the stars from the score: the filled icons must match its value.
        for score in (0, 100000):
            self.edit_state(finished=True, won=True, score=score)
            response = self.open_page()
            filled = response.content.decode().count("bi-star-fill")
            self.assertEqual(filled, response.context["stars"])
            self.assertEqual(response.content.decode().count("bi-star"), 3)


class AiPanelTests(PageTestCase):
    def test_panel_shows_forecast_cuts_and_explanation(self):
        response = self.open_page()
        self.assertContains(response, "AI advisor")
        self.assertContains(response, "Forecast:")
        self.assertContains(response, "Proposed cuts")
        self.assertContains(response, response.context["advice"]["explanation"])
        self.assertContains(response, "Apply AI plan")

    def test_forecast_line_has_no_error_margin(self):
        response = self.open_page()
        forecast = response.context["advice"]["forecast"]
        self.assertContains(response, f'<div class="ai-forecast">Forecast: {forecast} MW</div>', html=True)

    def test_error_margin_is_nowhere_on_the_page(self):
        self.assertNotContains(self.open_page(), "\u00b1")  # the plus-minus sign

    def test_no_cuts_needed_text(self):
        response = self.open_page()
        if not response.context["advice"]["cuts"]:
            self.assertContains(response, "No cuts needed")

    def test_auto_mode_off_then_on(self):
        response = self.open_page()
        self.assertContains(response, "Auto mode: OFF")
        self.assertNotContains(response, "(AI plays)")
        self.client.post(reverse("game:toggle_auto"))
        response = self.open_page()
        self.assertContains(response, "Auto mode: ON")
        self.assertContains(response, "(AI plays)")

    def test_apply_plan_changes_the_cards(self):
        self.edit_state(day=5, hour=20)  # the AI must cut here
        before = self.open_page().content.decode().count("is-off")
        self.client.post(reverse("game:apply_advice"))
        after = self.open_page().content.decode().count("is-off")
        self.assertGreater(after, before)
