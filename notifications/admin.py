from django.contrib import admin

from .models import Reminder


@admin.register(Reminder)
class ReminderAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "phone_number", "remind_at", "status")
    list_filter = ("status", "consent")
    search_fields = ("title", "phone_number", "user__username")
    readonly_fields = ("created_at", "sent_at", "provider_message_id", "last_error")
