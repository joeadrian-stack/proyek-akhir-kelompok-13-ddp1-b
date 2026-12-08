import json

from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import BlockPuzzleScore, TypingScore


LEADERBOARD_LIMIT = 10
BLOCK_PUZZLE_DURATION_MS = 90_000


def _leaderboard():
    return TypingScore.objects.select_related("user").order_by(
        "-score",
        "-accuracy",
        "user__username",
    )[:LEADERBOARD_LIMIT]


def _leaderboard_data():
    return [
        {
            "username": entry.user.username,
            "score": entry.score,
            "accuracy": entry.accuracy,
        }
        for entry in _leaderboard()
    ]


def _puzzle_leaderboard():
    return BlockPuzzleScore.objects.select_related("user").order_by(
        "completion_time_ms",
        "user__username",
    )[:LEADERBOARD_LIMIT]


def _puzzle_leaderboard_data():
    return [
        {
            "username": entry.user.username,
            "completion_time_ms": entry.completion_time_ms,
        }
        for entry in _puzzle_leaderboard()
    ]


def index(request):
    return render(
        request,
        "games/index.html",
        {
            "leaderboard": _leaderboard(),
            "puzzle_leaderboard": _puzzle_leaderboard(),
        },
    )


def typing_game(request):
    return render(
        request,
        "games/typing.html",
        {"leaderboard": _leaderboard()},
    )


@require_POST
def submit_typing_score(request):
    if not request.user.is_authenticated:
        return JsonResponse(
            {"error": "Login diperlukan untuk menyimpan skor."},
            status=401,
        )

    try:
        payload = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "Data skor tidak valid."}, status=400)

    if not isinstance(payload, dict):
        return JsonResponse({"error": "Data skor tidak valid."}, status=400)

    correct_characters = payload.get("correct_characters")
    attempted_characters = payload.get("attempted_characters")
    errors = payload.get("errors")
    values = (correct_characters, attempted_characters, errors)
    if any(type(value) is not int for value in values):
        return JsonResponse(
            {"error": "Data skor harus berupa bilangan bulat."},
            status=400,
        )

    if (
        not 0 <= correct_characters <= 6000
        or not 0 <= attempted_characters <= 12000
        or not 0 <= errors <= attempted_characters
        or correct_characters > attempted_characters - errors
    ):
        return JsonResponse({"error": "Nilai skor berada di luar batas."}, status=400)

    score = (correct_characters + 2) // 5
    accuracy = (
        100
        if attempted_characters == 0
        else (
            (attempted_characters - errors) * 100 + attempted_characters // 2
        )
        // attempted_characters
    )
    entry, created = TypingScore.objects.get_or_create(
        user=request.user,
        defaults={
            "score": score,
            "accuracy": accuracy,
            "errors": errors,
        },
    )

    updated = created
    if not created:
        updated = (
            TypingScore.objects.filter(pk=entry.pk, score__lt=score).update(
                score=score,
                accuracy=accuracy,
                errors=errors,
                updated_at=timezone.now(),
            )
            > 0
        )
        entry.refresh_from_db()

    return JsonResponse(
        {
            "updated": updated,
            "score": entry.score,
            "accuracy": entry.accuracy,
            "leaderboard": _leaderboard_data(),
        }
    )

def block_puzzle(request):
    return render(
        request,
        "games/puzzle.html",
        {"puzzle_leaderboard": _puzzle_leaderboard()},
    )


@require_POST
def submit_block_puzzle_score(request):
    if not request.user.is_authenticated:
        return JsonResponse(
            {"error": "Login diperlukan untuk menyimpan rekor."},
            status=401,
        )

    try:
        payload = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "Data waktu tidak valid."}, status=400)

    if not isinstance(payload, dict):
        return JsonResponse({"error": "Data waktu tidak valid."}, status=400)

    completion_time_ms = payload.get("completion_time_ms")
    if (
        type(completion_time_ms) is not int
        or not 0 <= completion_time_ms <= BLOCK_PUZZLE_DURATION_MS
    ):
        return JsonResponse({"error": "Waktu penyelesaian tidak valid."}, status=400)

    entry, created = BlockPuzzleScore.objects.get_or_create(
        user=request.user,
        defaults={"completion_time_ms": completion_time_ms},
    )

    updated = created
    if not created:
        updated = (
            BlockPuzzleScore.objects.filter(
                pk=entry.pk,
                completion_time_ms__gt=completion_time_ms,
            ).update(
                completion_time_ms=completion_time_ms,
                updated_at=timezone.now(),
            )
            > 0
        )
        entry.refresh_from_db()

    return JsonResponse(
        {
            "updated": updated,
            "completion_time_ms": entry.completion_time_ms,
            "leaderboard": _puzzle_leaderboard_data(),
        }
    )