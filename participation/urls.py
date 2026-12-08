
from django.urls import path
from . import views

app_name = "participation"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),

    path(
        "buat-kelompok/",
        views.create_team,
        name="create_team"
    ),

    path(
        "kelompok/<int:team_id>/tambah-anggota/",
        views.add_member,
        name="add_member"
    ),

    path(
        "gabung-kelompok/",
        views.join_team,
        name="join_team"
    ),

    path(
        "kelompok/<int:team_id>/buat-tugas/",
        views.create_task,
        name="create_task"
    ),

    path(
        "kelompok/<int:team_id>/tugas/",
        views.task_list,
        name="task_list"
    ),

    path(
        "penugasan/<int:assignment_id>/update-status/",
        views.update_task_status,
        name="update_task_status"
    ),

    path(
        "penugasan/<int:assignment_id>/update-progress/",
        views.update_task_progress,
        name="update_task_progress"
    ),

    path(
        "penugasan/<int:assignment_id>/peer-review/",
        views.submit_peer_review,
        name="submit_peer_review"
    ),

    path(
        "tugas/<int:task_id>/ubah-deadline/",
        views.update_task_deadline,
        name="update_task_deadline"
    ),

    path(
        "penugasan/<int:assignment_id>/kontribusi-pribadi/",
        views.update_self_contribution,
        name="update_self_contribution"
    ),
]
