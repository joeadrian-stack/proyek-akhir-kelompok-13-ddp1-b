import json

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import BlockPuzzleScore, TypingScore


class BlockPuzzleTests(TestCase):
    def test_puzzle_page_renders_game_board(self):
        response = self.client.get(reverse("games:puzzle"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-block-puzzle')
        self.assertContains(response, 'data-puzzle-board')
        self.assertContains(response, "Leaderboard puzzle blok")

    def test_game_index_shows_puzzle_leaderboard(self):
        response = self.client.get(reverse("games:index"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Leaderboard puzzle blok")
        self.assertNotContains(
            response,
            '{% include "games/_puzzle_leaderboard.html" %}',
        )


class BlockPuzzleScoreTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="pemain",
            password="test-password",
        )
        self.score_url = reverse("games:submit_block_puzzle_score")

    def post_score(self, completion_time_ms):
        return self.client.post(
            self.score_url,
            data=json.dumps({"completion_time_ms": completion_time_ms}),
            content_type="application/json",
        )

    def test_guest_cannot_save_puzzle_score(self):
        response = self.post_score(24_500)

        self.assertEqual(response.status_code, 401)
        self.assertEqual(BlockPuzzleScore.objects.count(), 0)

    def test_only_fastest_completion_is_kept_for_each_user(self):
        self.client.force_login(self.user)

        first_response = self.post_score(24_500)
        slower_response = self.post_score(30_000)
        faster_response = self.post_score(20_000)

        self.assertEqual(first_response.status_code, 200)
        self.assertTrue(first_response.json()["updated"])
        self.assertEqual(slower_response.status_code, 200)
        self.assertFalse(slower_response.json()["updated"])
        self.assertEqual(faster_response.status_code, 200)
        self.assertTrue(faster_response.json()["updated"])

        score = BlockPuzzleScore.objects.get(user=self.user)
        self.assertEqual(score.completion_time_ms, 20_000)

    def test_invalid_completion_time_is_rejected(self):
        self.client.force_login(self.user)

        response = self.post_score(90_001)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(BlockPuzzleScore.objects.count(), 0)

    def test_puzzle_leaderboard_orders_fastest_time_first(self):
        other_user = get_user_model().objects.create_user(
            username="juara",
            password="test-password",
        )
        BlockPuzzleScore.objects.create(
            user=self.user,
            completion_time_ms=25_000,
        )
        BlockPuzzleScore.objects.create(
            user=other_user,
            completion_time_ms=12_000,
        )

        response = self.client.get(reverse("games:puzzle"))

        self.assertEqual(response.status_code, 200)
        leaderboard = list(response.context["puzzle_leaderboard"])
        self.assertEqual(
            [entry.user.username for entry in leaderboard],
            ["juara", "pemain"],
        )


class TypingScoreTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="pemain",
            password="test-password",
        )
        self.score_url = reverse("games:submit_typing_score")

    def post_score(self, correct_characters, attempted_characters, errors):
        return self.client.post(
            self.score_url,
            data=json.dumps(
                {
                    "correct_characters": correct_characters,
                    "attempted_characters": attempted_characters,
                    "errors": errors,
                }
            ),
            content_type="application/json",
        )

    def test_guest_cannot_save_score(self):
        response = self.post_score(250, 280, 20)

        self.assertEqual(response.status_code, 401)
        self.assertEqual(TypingScore.objects.count(), 0)

    def test_only_highest_score_is_kept_for_each_user(self):
        self.client.force_login(self.user)

        first_response = self.post_score(350, 400, 20)
        lower_response = self.post_score(250, 300, 10)
        higher_response = self.post_score(400, 450, 15)

        self.assertEqual(first_response.status_code, 200)
        self.assertTrue(first_response.json()["updated"])
        self.assertEqual(lower_response.status_code, 200)
        self.assertFalse(lower_response.json()["updated"])
        self.assertEqual(higher_response.status_code, 200)
        self.assertTrue(higher_response.json()["updated"])

        self.assertEqual(TypingScore.objects.count(), 1)
        score = TypingScore.objects.get(user=self.user)
        self.assertEqual(score.score, 80)
        self.assertEqual(score.accuracy, 97)
        self.assertEqual(score.errors, 15)

    def test_invalid_score_payload_is_rejected(self):
        self.client.force_login(self.user)

        response = self.post_score(300, 250, 20)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(TypingScore.objects.count(), 0)

    def test_leaderboard_shows_each_users_best_score_in_order(self):
        other_user = get_user_model().objects.create_user(
            username="juara",
            password="test-password",
        )
        TypingScore.objects.create(
            user=self.user,
            score=50,
            accuracy=96,
            errors=5,
        )
        TypingScore.objects.create(
            user=other_user,
            score=80,
            accuracy=92,
            errors=10,
        )

        response = self.client.get(reverse("games:typing"))

        self.assertEqual(response.status_code, 200)
        leaderboard = list(response.context["leaderboard"])
        self.assertEqual(
            [entry.user.username for entry in leaderboard],
            ["juara", "pemain"],
        )
