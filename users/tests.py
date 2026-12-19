from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class AuthTests(TestCase):
    password = "Str0ng-Test-Pass!"

    def test_register_logs_user_in(self):
        response = self.client.post(
            reverse("users:register"),
            {
                "username": "demo",
                "email": "demo@example.com",
                "password1": self.password,
                "password2": self.password,
            },
        )
        self.assertRedirects(response, reverse("core:dashboard"))

    def test_login_and_logout(self):
        get_user_model().objects.create_user("demo", password=self.password)
        response = self.client.post(
            reverse("users:login"), {"username": "demo", "password": self.password}
        )
        self.assertRedirects(response, reverse("core:dashboard"))
        response = self.client.post(reverse("users:logout"))
        self.assertRedirects(response, reverse("core:home"))

    def test_wrong_password_shows_error(self):
        response = self.client.post(
            reverse("users:login"), {"username": "demo", "password": "wrong"}
        )
        self.assertContains(response, "alert-danger")
