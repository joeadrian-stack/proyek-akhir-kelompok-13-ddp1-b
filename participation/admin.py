
from django.contrib import admin
from .models import (
    Team,
    TeamMembership,
    Task,
    TaskAssignment,
    ActivityLog,
    Evidence,
    ProgressHistory,
)


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ("name", "course_name", "created_by", "created_at")
    search_fields = ("name", "course_name")


@admin.register(TeamMembership)
class TeamMembershipAdmin(admin.ModelAdmin):
    list_display = ("team", "user", "joined_at")
    list_filter = ("team",)


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ("title", "team", "deadline", "created_at")
    search_fields = ("title",)
    list_filter = ("team",)


@admin.register(TaskAssignment)
class TaskAssignmentAdmin(admin.ModelAdmin):
    list_display = ("task", "user", "status")
    list_filter = ("status",)


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ("assignment", "created_at")
    search_fields = ("description",)


@admin.register(Evidence)
class EvidenceAdmin(admin.ModelAdmin):
    list_display = ("activity", "description", "uploaded_at")


@admin.register(ProgressHistory)
class ProgressHistoryAdmin(admin.ModelAdmin):
    list_display = ("assignment", "progress", "created_at")
    list_filter = ("progress",)
