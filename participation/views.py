from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Prefetch
from django.utils import timezone
from datetime import timedelta
from django.views.decorators.http import require_POST

from .models import (
    Team,
    TeamMembership,
    Task,
    TaskAssignment,
    ProgressHistory,
    ActivityLog,
    Evidence,
    PeerReview,
)

from .forms import (
    TeamForm,
    AddMemberForm,
    JoinTeamForm,
    TaskForm,
    ProgressUpdateForm,
    PeerReviewForm,
    TaskDeadlineForm,
    SelfContributionForm,
)


@login_required
def dashboard(request):
    teams = Team.objects.filter(
        memberships__user=request.user
    ).distinct()

    tasks = Task.objects.filter(team__in=teams).prefetch_related("assignments")
    assignments = TaskAssignment.objects.filter(task__team__in=teams)
    total_assignments = assignments.count()
    completed_assignments = assignments.filter(status="completed").count()
    progress_total = sum(
        100 if assignment.status == "completed" else assignment.progress
        for assignment in assignments
    )
    progress = round(progress_total / total_assignments) if total_assignments else 0

    recent_activities = ActivityLog.objects.filter(
        assignment__task__team__in=teams
    ).select_related(
        "assignment__user",
        "assignment__task",
    ).order_by("-created_at")[:5]
    recent_evidence = Evidence.objects.filter(
        activity__assignment__task__team__in=teams
    ).select_related(
        "activity__assignment__user",
        "activity__assignment__task",
    ).order_by("-uploaded_at")[:5]

    return render(
        request,
        "participation/dashboard.html",
        {
            "teams": teams,
            "dashboard_stats": {
                "teams": teams.count(),
                "tasks": tasks.count(),
                "members": TeamMembership.objects.filter(team__in=teams).count(),
                "completed": completed_assignments,
                "progress": progress,
            },
            "recent_activities": recent_activities,
            "recent_evidence": recent_evidence,
        }
    )


@login_required
@transaction.atomic
def create_team(request):
    if request.method == "POST":
        form = TeamForm(request.POST)

        if form.is_valid():
            team = form.save(commit=False)
            team.created_by = request.user
            team.save()

            TeamMembership.objects.create(
                team=team,
                user=request.user
            )

            return redirect("participation:dashboard")

    else:
        form = TeamForm()

    return render(
        request,
        "participation/create_team.html",
        {"form": form}
    )


@login_required
def add_member(request, team_id):
    team = get_object_or_404(Team, id=team_id)

    # Hanya pembuat kelompok yang boleh menambahkan anggota
    if team.created_by != request.user:
        raise PermissionDenied

    if request.method == "POST":
        form = AddMemberForm(request.POST, team=team)

        if form.is_valid():
            user = form.cleaned_data["username"]

            TeamMembership.objects.create(
                team=team,
                user=user
            )

            return redirect("participation:dashboard")

    else:
        form = AddMemberForm(team=team)

    return render(
        request,
        "participation/add_member.html",
        {
            "form": form,
            "team": team
        }
    )


@login_required
def join_team(request):
    if request.method == "POST":
        form = JoinTeamForm(request.POST)

        if form.is_valid():
            team = form.cleaned_data["invite_code"]

            if team.memberships.filter(user=request.user).exists():
                form.add_error(
                    "invite_code",
                    "Kamu sudah menjadi anggota kelompok ini."
                )
            else:
                TeamMembership.objects.create(
                    team=team,
                    user=request.user
                )

                return redirect("participation:dashboard")

    else:
        form = JoinTeamForm()

    return render(
        request,
        "participation/join_team.html",
        {"form": form}
    )


@login_required
def create_task(request, team_id):
    team = get_object_or_404(Team, id=team_id)

    # Pastikan pengguna merupakan anggota kelompok
    if not team.memberships.filter(user=request.user).exists():
        raise PermissionDenied

    if request.method == "POST":
        form = TaskForm(request.POST, team=team)

        if form.is_valid():
            task = form.save(commit=False)
            task.team = team
            task.created_by = request.user
            if not task.peer_review_deadline and task.deadline:
                task.peer_review_deadline = task.deadline + timedelta(days=3)
            task.save()

            # Membuat penugasan untuk setiap anggota terpilih
            for membership in form.cleaned_data["assignees"]:
                TaskAssignment.objects.create(
                    task=task,
                    user=membership.user
                )

            return redirect(
                "participation:task_list",
                team_id=team.id
            )

    else:
        form = TaskForm(team=team)

    return render(
        request,
        "participation/create_task.html",
        {
            "form": form,
            "team": team
        }
    )


@login_required
def task_list(request, team_id):
    team = get_object_or_404(Team, id=team_id)

    # Pastikan pengguna merupakan anggota kelompok
    if not team.memberships.filter(user=request.user).exists():
        raise PermissionDenied

    history_queryset = ProgressHistory.objects.order_by("created_at")
    evidence_queryset = Evidence.objects.order_by("-uploaded_at")
    activity_queryset = ActivityLog.objects.prefetch_related(
        Prefetch("evidences", queryset=evidence_queryset)
    ).order_by("-created_at")
    review_queryset = PeerReview.objects.order_by("-updated_at")
    assignment_queryset = TaskAssignment.objects.select_related(
        "user"
    ).prefetch_related(
        Prefetch("progress_history", queryset=history_queryset),
        Prefetch("activities", queryset=activity_queryset),
        Prefetch("peer_reviews", queryset=review_queryset),
    )
    tasks = list(
        Task.objects.filter(team=team)
        .order_by("-created_at")
        .prefetch_related(
            Prefetch("assignments", queryset=assignment_queryset)
        )
    )

    now = timezone.now()
    total_assignments = 0
    total_progress = 0
    completed_task_count = 0
    overdue_task_count = 0

    for task in tasks:
        task.review_deadline = task.peer_review_deadline
        if not task.review_deadline and task.deadline:
            task.review_deadline = task.deadline + timedelta(days=3)
        task.peer_review_open = bool(
            task.deadline
            and task.review_deadline
            and now >= task.deadline
            and now <= task.review_deadline
        )
        task.peer_review_waiting = bool(
            task.deadline and now < task.deadline
        )
        task.peer_review_closed = bool(
            task.review_deadline and now > task.review_deadline
        )
        assignments = list(task.assignments.all())
        task.rows = assignments
        task.assignment_count = len(assignments)
        task.completed_assignment_count = sum(
            assignment.status == "completed"
            for assignment in assignments
        )
        task.average_progress = 0

        for assignment in assignments:
            assignment.display_progress = (
                100
                if assignment.status == "completed"
                else min(100, max(0, assignment.progress))
            )
            total_progress += assignment.display_progress
            assignment.progress = assignment.display_progress
            assignment.is_mine = assignment.user_id == request.user.id
            assignment.history = list(assignment.progress_history.all())
            assignment.activity_items = list(assignment.activities.all())[:5]
            assignment.peer_review_items = list(assignment.peer_reviews.all())
            assignment.review_count = len(assignment.peer_review_items)
            assignment.review_average = (
                round(
                    sum(review.score for review in assignment.peer_review_items)
                    / assignment.review_count
                )
                if assignment.review_count
                else None
            )
            assignment.my_review = next(
                (
                    review
                    for review in assignment.peer_review_items
                    if review.reviewer_id == request.user.id
                ),
                None,
            )
            previous_progress = 0
            for history in assignment.history:
                history.previous_progress = previous_progress
                previous_progress = history.progress

        if assignments:
            task.average_progress = round(
                sum(
                    assignment.display_progress
                    for assignment in assignments
                ) / len(assignments)
            )

        if assignments and all(
            assignment.status == "completed"
            or assignment.display_progress == 100
            for assignment in assignments
        ):
            task.progress_status = "completed"
            task.progress_status_label = "Selesai"
            completed_task_count += 1
        elif any(
            assignment.status == "in_progress"
            or assignment.display_progress > 0
            for assignment in assignments
        ):
            task.progress_status = "in_progress"
            task.progress_status_label = "Sedang berjalan"
        else:
            task.progress_status = "not_started"
            task.progress_status_label = "Belum dimulai"

        task.is_overdue = bool(
            task.deadline
            and task.deadline < now
            and task.progress_status != "completed"
        )
        overdue_task_count += task.is_overdue
        total_assignments += len(assignments)
        task.status = task.progress_status
        task.status_display = task.progress_status_label
        task.progress = task.average_progress

    team_progress = (
        round(total_progress / total_assignments)
        if total_assignments
        else 0
    )

    return render(
        request,
        "participation/task_list.html",
        {
            "team": team,
            "tasks": tasks,
            "summary": {
                "total": len(tasks),
                "members": team.memberships.count(),
                "completed": completed_task_count,
                "need_news": overdue_task_count,
            },
        }
    )


@login_required
@require_POST
def update_task_status(request, assignment_id):
    assignment = get_object_or_404(
        TaskAssignment,
        id=assignment_id,
        user=request.user
    )

    if request.method == "POST":
        new_status = request.POST.get("status")

        allowed_statuses = dict(
            TaskAssignment._meta.get_field("status").choices
        )

        if new_status in allowed_statuses:
            previous_status = assignment.status
            assignment.status = new_status
            update_fields = ["status"]
            if new_status == "completed":
                assignment.progress = 100
                update_fields.append("progress")
            elif new_status == "not_started":
                assignment.progress = 0
                update_fields.append("progress")
            assignment.save(update_fields=update_fields)
            if previous_status != new_status:
                ActivityLog.objects.create(
                    assignment=assignment,
                    description=(
                        f"Status tugas diperbarui menjadi "
                        f"{allowed_statuses[new_status]}."
                    ),
                )

    return redirect(
        "participation:task_list",
        team_id=assignment.task.team_id
    )


@login_required
@require_POST
def update_task_progress(request, assignment_id):
    assignment = get_object_or_404(
        TaskAssignment,
        id=assignment_id,
        user=request.user
    )

    form = ProgressUpdateForm(request.POST, request.FILES)
    if form.is_valid():
        new_progress = form.cleaned_data["progress"]
        note = form.cleaned_data["note"].strip()
        evidence_file = form.cleaned_data.get("evidence_file")
        evidence_description = form.cleaned_data[
            "evidence_description"
        ].strip()

        assignment.progress = new_progress
        if new_progress == 100:
            assignment.status = "completed"
        elif new_progress > 0:
            assignment.status = "in_progress"
        else:
            assignment.status = "not_started"
        assignment.save(update_fields=["progress", "status"])

        ProgressHistory.objects.create(
            assignment=assignment,
            progress=new_progress,
            note=note
        )

        activity_description = f"Progres diperbarui menjadi {new_progress}%."
        if note:
            activity_description += f" {note}"
        activity = ActivityLog.objects.create(
            assignment=assignment,
            description=activity_description,
        )

        if evidence_file:
            Evidence.objects.create(
                activity=activity,
                file=evidence_file,
                description=evidence_description,
            )

    return redirect(
        "participation:task_list",
        team_id=assignment.task.team_id
    )


@login_required
@require_POST
def submit_peer_review(request, assignment_id):
    assignment = get_object_or_404(
        TaskAssignment.objects.select_related("task"),
        id=assignment_id,
    )
    if not assignment.task.team.memberships.filter(user=request.user).exists():
        raise PermissionDenied
    if assignment.user_id == request.user.id:
        raise PermissionDenied

    now = timezone.now()
    review_deadline = assignment.task.peer_review_deadline
    if not review_deadline and assignment.task.deadline:
        review_deadline = assignment.task.deadline + timedelta(days=3)
    if (
        not assignment.task.deadline
        or now < assignment.task.deadline
        or not review_deadline
        or now > review_deadline
    ):
        return redirect(
            "participation:task_list",
            team_id=assignment.task.team_id,
        )

    form = PeerReviewForm(request.POST)
    if form.is_valid():
        PeerReview.objects.update_or_create(
            assignment=assignment,
            reviewer=request.user,
            defaults=form.cleaned_data,
        )

    return redirect(
        "participation:task_list",
        team_id=assignment.task.team_id,
    )


@login_required
@require_POST
def update_task_deadline(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    if task.created_by_id != request.user.id:
        raise PermissionDenied

    form = TaskDeadlineForm(request.POST)
    if form.is_valid():
        old_deadline = task.deadline
        old_review_deadline = task.peer_review_deadline
        new_deadline = form.cleaned_data["deadline"]

        task.deadline = new_deadline
        default_review_deadline = (
            old_deadline + timedelta(days=3)
            if old_deadline
            else None
        )
        if (
            not old_review_deadline
            or old_review_deadline == default_review_deadline
        ):
            task.peer_review_deadline = new_deadline + timedelta(days=3)
        task.save(update_fields=["deadline", "peer_review_deadline"])

        old_deadline_label = (
            old_deadline.strftime("%d %b %Y, %H:%M")
            if old_deadline
            else "belum ditentukan"
        )
        new_deadline_label = new_deadline.strftime("%d %b %Y, %H:%M")

        for assignment in task.assignments.all():
            ActivityLog.objects.create(
                assignment=assignment,
                description=(
                    "Deadline tugas diubah dari "
                    f"{old_deadline_label} menjadi {new_deadline_label}."
                ),
            )

    return redirect(
        "participation:task_list",
        team_id=task.team_id,
    )


@login_required
@require_POST
def update_self_contribution(request, assignment_id):
    assignment = get_object_or_404(
        TaskAssignment,
        id=assignment_id,
        user=request.user,
    )
    form = SelfContributionForm(request.POST)
    if form.is_valid():
        assignment.contribution_note = form.cleaned_data[
            "contribution_note"
        ].strip()
        assignment.save(update_fields=["contribution_note"])

    return redirect(
        "participation:task_list",
        team_id=assignment.task.team_id,
    )
