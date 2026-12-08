import logging

from django.utils import timezone

from .models import Reminder
from .services import WhatsAppConfigurationError, WhatsAppDeliveryError, send_reminder


logger = logging.getLogger(__name__)


def process_due_reminders(*, dry_run=False, limit=100):
    """Send reminders that are due, claiming each one before the API call."""
    now = timezone.now()
    due_reminders = list(
        Reminder.objects.filter(
            status=Reminder.PENDING,
            consent=True,
            remind_at__lte=now,
        ).order_by("remind_at")[:limit]
    )

    summary = {"due": len(due_reminders), "sent": 0, "failed": 0, "skipped": 0}
    if dry_run:
        return summary

    for reminder in due_reminders:
        claimed = Reminder.objects.filter(
            pk=reminder.pk,
            status=Reminder.PENDING,
            consent=True,
            remind_at__lte=now,
        ).update(status=Reminder.SENDING, last_error="")
        if not claimed:
            summary["skipped"] += 1
            continue

        try:
            message_id = send_reminder(reminder)
        except (WhatsAppConfigurationError, WhatsAppDeliveryError) as error:
            Reminder.objects.filter(pk=reminder.pk).update(
                status=Reminder.FAILED,
                last_error=str(error)[:500],
            )
            summary["failed"] += 1
        except Exception:
            logger.exception("Unexpected error sending reminder id=%s", reminder.pk)
            Reminder.objects.filter(pk=reminder.pk).update(
                status=Reminder.FAILED,
                last_error="Terjadi kesalahan tak terduga saat mengirim pesan.",
            )
            summary["failed"] += 1
        else:
            Reminder.objects.filter(pk=reminder.pk).update(
                status=Reminder.SENT,
                sent_at=timezone.now(),
                provider_message_id=message_id,
                last_error="",
            )
            summary["sent"] += 1

    return summary
