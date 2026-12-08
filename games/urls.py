from django.urls import path

from . import views

app_name = "games"

urlpatterns = [
    path("", views.index, name="index"),
    path("mengetik/", views.typing_game, name="typing"),
    path("mengetik/skor/", views.submit_typing_score, name="submit_typing_score"),
    path("blok/", views.block_puzzle, name="puzzle"),
    path(
        "blok/skor/",
        views.submit_block_puzzle_score,
        name="submit_block_puzzle_score",
    ),
]