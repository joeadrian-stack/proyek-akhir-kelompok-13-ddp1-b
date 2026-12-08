from django.conf import settings
from django.db import models


class Reminder(models.Model):
    PENDING = "pending"
    SENDING = "sending"
    SENT = "sent"
    FAILED = "failed"
    CANCELLED = "cancelled"

    STATUS_CHOICES = [
        (PENDING, "Menunggu"),
        (SENDING, "Sedang dikirim"),
        (SENT, "Terkirim"),
        (FAILED, "Gagal"),
        (CANCELLED, "Dibatalkan"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reminders",
    )
    title = models.CharField(max_length=120)
    phone_number = models.CharField(max_length=20)
    remind_at = models.DateTimeField()
    consent = models.BooleanField(default=False)
    status = models.CharField(
        max_length=12,
        choices=STATUS_CHOICES,
        default=PENDING,
    )
    sent_at = models.DateTimeField(null=True, blank=True)
    provider_message_id = models.CharField(max_length=120, blank=True)
    last_error = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["remind_at"]
        indexes = [models.Index(fields=["status", "remind_at"])]

    def __str__(self):
        return f"{self.title} ({self.get_status_display()})"
