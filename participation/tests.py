from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta

from .models import (
    ActivityLog,
    Task,
    TaskAssignment,
    Team,
    TeamMembership,
)


class DashboardTests(TestCase):
    def test_dashboard_loads_its_stylesheet_for_authenticated_user(self):
        user = get_user_model().objects.create_user(
            username="pemain",
            password="test-password",
        )
        self.client.force_login(user)

        response = self.client.get(reverse("participation:dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "/static/participation/css/dashboard.css?v=2")


class ParticipationWorkflowTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(
            username="pemilik",
            password="test-password",
        )
        self.member = User.objects.create_user(
            username="anggota",
            password="test-password",
        )
        self.team = Team.objects.create(
            name="Tim Uji",
            course_name="DDP1",
            created_by=self.owner,
        )
        TeamMembership.objects.create(team=self.team, user=self.owner)
        TeamMembership.objects.create(team=self.team, user=self.member)
        self.task = Task.objects.create(
            team=self.team,
            created_by=self.owner,
            title="Tugas Uji",
            deadline=timezone.now() + timedelta(days=1),
        )
        TaskAssignment.objects.create(task=self.task, user=self.member)

    def test_owner_can_change_deadline_and_log_old_and_new_values(self):
        self.client.force_login(self.owner)
        new_deadline = timezone.now() + timedelta(days=4)

        response = self.client.post(
            reverse(
                "participation:update_task_deadline",
                args=[self.task.id],
            ),
            {"deadline": new_deadline.strftime("%Y-%m-%dT%H:%M")},
        )

        self.assertEqual(response.status_code, 302)
        self.task.refresh_from_db()
        self.assertEqual(
            self.task.peer_review_deadline,
            self.task.deadline + timedelta(days=3),
        )
        self.assertTrue(
            ActivityLog.objects.filter(
                description__contains="Deadline tugas diubah dari"
            ).exists()
        )
