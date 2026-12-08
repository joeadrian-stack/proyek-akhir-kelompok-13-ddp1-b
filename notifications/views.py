import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .ai import (
    AIConfigurationError,
    ReminderTextGenerationError,
    generate_reminder_text as create_reminder_text,
)
from .forms import ReminderForm
from .models import Reminder


@login_required
def reminder_list(request):
    reminders = Reminder.objects.filter(
        user=request.user
    ).order_by("remind_at")

    return render(
        request,
        "notifications/reminder_list.html",
        {"reminders": reminders},
    )


@login_required
def reminder_create(request):
    if request.method == "POST":
        form = ReminderForm(request.POST)

        if form.is_valid():
            reminder = form.save(commit=False)
            reminder.user = request.user
            reminder.save()
            messages.success(request, "Pengingat berhasil disimpan.")

            return redirect("notifications:list")
    else:
        form = ReminderForm()

    return render(
        request,
        "notifications/reminder_form.html",
        {"form": form},
    )


@login_required
def reminder_update(request, pk):
    reminder = get_object_or_404(
        Reminder,
        pk=pk,
        user=request.user,
        status=Reminder.PENDING,
    )

    if request.method == "POST":
        form = ReminderForm(request.POST, instance=reminder)
        if form.is_valid():
            form.save()
            messages.success(request, "Pengingat berhasil diperbarui.")
            return redirect("notifications:list")
    else:
        form = ReminderForm(instance=reminder)

    return render(
        request,
        "notifications/reminder_form.html",
        {"form": form, "reminder": reminder},
    )


@login_required
@require_POST
def generate_reminder_text(request):
    try:
        payload = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "Isi permintaan tidak valid."}, status=400)

    if not isinstance(payload, dict):
        return JsonResponse({"error": "Isi permintaan tidak valid."}, status=400)

    topic = payload.get("topic")
    if not isinstance(topic, str) or not topic.strip():
        return JsonResponse(
            {"error": "Tulis dulu topik pengingat yang ingin dibuat."},
            status=400,
        )
    if len(topic.strip()) > 500:
        return JsonResponse(
            {"error": "Topik pengingat maksimal 500 karakter."},
            status=400,
        )

    try:
        generated_text = create_reminder_text(topic)
    except AIConfigurationError as error:
        return JsonResponse({"error": str(error)}, status=503)
    except ReminderTextGenerationError as error:
        return JsonResponse({"error": str(error)}, status=502)

    return JsonResponse({"text": generated_text})


@login_required
@require_POST
def reminder_cancel(request, pk):
    reminder = get_object_or_404(
        Reminder,
        pk=pk,
        user=request.user,
        status=Reminder.PENDING,
    )
    reminder.status = Reminder.CANCELLED
    reminder.save(update_fields=["status"])
    messages.success(request, "Pengingat dibatalkan.")
    return redirect("notifications:list")


@login_required
@require_POST
def reminder_retry(request, pk):
    reminder = get_object_or_404(
        Reminder,
        pk=pk,
        user=request.user,
        status=Reminder.FAILED,
    )
    reminder.status = Reminder.PENDING
    reminder.last_error = ""
    reminder.save(update_fields=["status", "last_error"])
    messages.success(request, "Pengingat dimasukkan kembali ke antrean.")
    return redirect("notifications:list")
