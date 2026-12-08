from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class ThemeToggleTests(TestCase):
    def test_toggle_appears_after_register_link_for_anonymous_users(self):
        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        markup = response.content
        self.assertIn(b'data-theme-toggle', markup)
        self.assertLess(markup.index(b"Daftar"), markup.index(b"data-theme-toggle"))

    def test_toggle_appears_after_logout_button_for_authenticated_users(self):
        user = get_user_model().objects.create_user(
            username="tema",
            password="test-password",
        )
        self.client.force_login(user)

        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        markup = response.content
        self.assertLess(markup.index(b"Keluar"), markup.index(b"data-theme-toggle"))
