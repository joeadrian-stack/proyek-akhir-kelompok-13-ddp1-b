from django import forms
from django.utils import timezone

from .models import Reminder


class ReminderForm(forms.ModelForm):
    remind_at = forms.DateTimeField(
        label="Tanggal dan waktu pengingat",
        input_formats=["%Y-%m-%dT%H:%M"],
        widget=forms.DateTimeInput(
            format="%Y-%m-%dT%H:%M",
            attrs={"type": "datetime-local"},
        ),
    )

    class Meta:
        model = Reminder
        fields = ["title", "phone_number", "remind_at", "consent"]
        labels = {
            "title": "Isi pesan pengingat",
            "phone_number": "Nomor WhatsApp",
            "consent": "Saya setuju menerima pengingat ini melalui WhatsApp",
        }
        help_texts = {
            "title": "Pesan ini akan masuk ke template WhatsApp. Periksa dan edit draf AI sebelum menyimpan.",
            "phone_number": "Pakai format internasional, misalnya +6281234567890.",
        }

    def clean_title(self):
        title = self.cleaned_data["title"].strip()
        if not title:
            raise forms.ValidationError("Isi pesan pengingat tidak boleh kosong.")
        return title

    def clean_phone_number(self):
        phone_number = self.cleaned_data["phone_number"].strip()
        phone_number = phone_number.replace(" ", "").replace("-", "")
        phone_number = phone_number.replace("(", "").replace(")", "")

        if not phone_number.startswith("+") or not phone_number[1:].isdigit():
            raise forms.ValidationError(
                "Gunakan format internasional, misalnya +6281234567890."
            )
        if not 8 <= len(phone_number[1:]) <= 15 or phone_number[1] == "0":
            raise forms.ValidationError("Nomor WhatsApp tidak valid.")

        return phone_number

    def clean_remind_at(self):
        remind_at = self.cleaned_data["remind_at"]
        if remind_at <= timezone.now():
            raise forms.ValidationError("Pilih waktu yang masih akan datang.")
        return remind_at

    def clean_consent(self):
        consent = self.cleaned_data.get("consent")

        if not consent:
            raise forms.ValidationError(
                "Persetujuan diperlukan sebelum pengingat bisa dibuat."
            )

        return consent
