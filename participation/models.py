
import uuid

from django.conf import settings
from django.db import models


def generate_invite_code():
    return uuid.uuid4().hex[:8].upper()


class Team(models.Model):
    name = models.CharField(max_length=100)
    course_name = models.CharField(max_length=150)
    created_at = models.DateTimeField(auto_now_add=True)
    invite_code = models.CharField(
        max_length=8,
        unique=True,
        default=generate_invite_code
    )
    description = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="created_teams"
    )

    def __str__(self):
        return f"{self.name} - {self.course_name}"


class TeamMembership(models.Model):
    team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name="memberships"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="team_memberships"
    )
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["team", "user"],
                name="unique_team_member"
            )
        ]

    def __str__(self):
        return f"{self.user} - {self.team}"


class Task(models.Model):
    team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name="tasks"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_tasks"
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    deadline = models.DateTimeField(null=True, blank=True)
    peer_review_deadline = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class TaskAssignment(models.Model):
    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name="assignments"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="task_assignments"
    )
    status = models.CharField(
        max_length=20,
        choices=[
            ("not_started", "Belum dimulai"),
            ("in_progress", "Sedang dikerjakan"),
            ("completed", "Selesai"),
        ],
        default="not_started"
    )
    progress = models.PositiveSmallIntegerField(
        default=0,
        help_text="Progres pekerjaan dalam persen"
    )
    contribution_note = models.TextField(
        blank=True,
        help_text="Catatan kontribusi pribadi pada tugas ini"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["task", "user"],
                name="unique_task_assignment"
            )
        ]

    def __str__(self):
        return f"{self.user} - {self.task}"


class ActivityLog(models.Model):
    assignment = models.ForeignKey(
        TaskAssignment,
        on_delete=models.CASCADE,
        related_name="activities"
    )
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Aktivitas {self.assignment}"


class Evidence(models.Model):
    activity = models.ForeignKey(
        ActivityLog,
        on_delete=models.CASCADE,
        related_name="evidences"
    )
    file = models.FileField(upload_to="participation/evidence/")
    description = models.CharField(max_length=255, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Bukti {self.activity}"


class ProgressHistory(models.Model):
    assignment = models.ForeignKey(
        TaskAssignment,
        on_delete=models.CASCADE,
        related_name="progress_history"
    )
    progress = models.PositiveSmallIntegerField()
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.assignment} - {self.progress}%"


class PeerReview(models.Model):
    assignment = models.ForeignKey(
        TaskAssignment,
        on_delete=models.CASCADE,
        related_name="peer_reviews",
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="participation_peer_reviews",
    )
    score = models.PositiveSmallIntegerField(
        help_text="Penilaian anonim dari 0 sampai 100"
    )
    work_description = models.TextField(
        help_text="Menurutmu, apa saja yang dikerjakan anggota ini?"
    )
    self_contribution = models.TextField(
        blank=True,
        help_text="Ceritakan kontribusimu sendiri tanpa penilaian angka"
    )
    message = models.TextField(
        blank=True,
        help_text="Pesan tambahan yang ingin disampaikan"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["assignment", "reviewer"],
                name="unique_peer_review_per_assignment",
            )
        ]
        ordering = ["-updated_at"]

    def __str__(self):
        return f"Peer review {self.assignment} - {self.score}"
