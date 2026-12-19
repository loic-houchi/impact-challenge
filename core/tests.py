from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse


class PageTests(TestCase):
    def test_home_is_public(self):
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, "HTL Team")

    def test_dashboard_requires_login(self):
        url = reverse("core:dashboard")
        self.assertRedirects(
            self.client.get(url), f"{reverse('users:login')}?next={url}"
        )

    def test_dashboard_for_logged_in_user(self):
        self.client.force_login(get_user_model().objects.create_user("demo"))
        self.assertContains(self.client.get(reverse("core:dashboard")), "demo")

    def test_vendor_files_are_found(self):
        for path in (
            "vendor/bootstrap/bootstrap.min.css",
            "vendor/bootstrap/bootstrap.bundle.min.js",
            "vendor/bootstrap-icons/bootstrap-icons.min.css",
            "vendor/chartjs/chart.umd.min.js",
        ):
            self.assertIsNotNone(finders.find(path), path)
