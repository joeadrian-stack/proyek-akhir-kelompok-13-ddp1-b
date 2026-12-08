from django import forms
from django.core.files.uploadedfile import UploadedFile
from django.utils import timezone

from .models import CODE_LENGTH, LostFoundItem

MAX_IMAGE_SIZE = 3 * 1024 * 1024  # 3 MB


class LostFoundItemForm(forms.ModelForm):
    event_date = forms.DateField(
        label="Tanggal kejadian",
        input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(
            format="%Y-%m-%d",
            attrs={"type": "date"},
        ),
    )

    class Meta:
        model = LostFoundItem
        fields = [
            "kind",
            "title",
            "category",
            "description",
            "location",
            "event_date",
            "image",
            "contact",
        ]
        labels = {
            "kind": "Jenis laporan",
            "title": "Nama barang",
            "category": "Kategori",
            "description": "Ciri-ciri barang",
            "location": "Lokasi hilang / ditemukan",
            "image": "Foto barang (opsional)",
            "contact": "Kontak yang bisa dihubungi",
        }
        help_texts = {
            "description": "Tulis warna, merek, ciri khusus, atau isi barang. "
            "Jangan cantumkan data yang terlalu pribadi.",
            "image": "Format JPG atau PNG, maksimal 3 MB.",
            "contact": "Misalnya nomor WhatsApp atau ID Line. "
            "Hanya terlihat oleh pengguna yang sudah masuk.",
        }
        widgets = {
            "description": forms.Textarea(attrs={"rows": 5}),
        }

    def clean_title(self):
        title = self.cleaned_data["title"].strip()
        if not title:
            raise forms.ValidationError("Nama barang tidak boleh kosong.")
        return title

    def clean_location(self):
        location = self.cleaned_data["location"].strip()
        if not location:
            raise forms.ValidationError("Lokasi tidak boleh kosong.")
        return location

    def clean_contact(self):
        contact = self.cleaned_data["contact"].strip()
        if not contact:
            raise forms.ValidationError("Kontak tidak boleh kosong.")
        return contact

    def clean_event_date(self):
        event_date = self.cleaned_data["event_date"]
        if event_date > timezone.localdate():
            raise forms.ValidationError("Tanggal kejadian tidak boleh di masa depan.")
        return event_date

    def clean_image(self):
        image = self.cleaned_data.get("image")
        # Hanya periksa file yang baru diunggah, bukan file lama di storage.
        if isinstance(image, UploadedFile) and image.size > MAX_IMAGE_SIZE:
            raise forms.ValidationError("Ukuran foto maksimal 3 MB.")
        return image


class HandoverStartForm(forms.Form):
    place = forms.CharField(
        label="Tempat serah terima",
        max_length=150,
        help_text="Sebutkan tempat bertemu. Disarankan tempat ramai atau titik "
        "penitipan resmi, misalnya pos satpam.",
    )

    def clean_place(self):
        place = self.cleaned_data["place"].strip()
        if not place:
            raise forms.ValidationError("Tempat serah terima tidak boleh kosong.")
        return place


class HandoverConfirmForm(forms.Form):
    code = forms.CharField(
        label="Kode serah terima",
        max_length=CODE_LENGTH + 2,
        help_text="Kode 6 karakter dari penemu. Berlaku 10 menit.",
    )
    consent = forms.BooleanField(
        label="Saya setuju nama akun saya dicatat sebagai penerima barang ini.",
        error_messages={
            "required": "Kamu harus menyetujui pencatatan nama akunmu.",
        },
    )

    def clean_code(self):
        # Abaikan spasi dan huruf besar/kecil.
        return "".join(self.cleaned_data["code"].split()).upper()


class DisputeForm(forms.Form):
    message = forms.CharField(
        label="Kenapa barang ini milikmu?",
        widget=forms.Textarea(attrs={"rows": 5}),
        help_text="Jelaskan ciri barang yang hanya pemilik asli yang tahu "
        "(isi, goresan, wallpaper, nomor seri, dan sebagainya).",
    )
    contact = forms.CharField(
        label="Kontak yang bisa dihubungi",
        max_length=100,
        help_text="Hanya terlihat oleh penemu dan admin.",
    )

    def clean_message(self):
        message = self.cleaned_data["message"].strip()
        if len(message) < 20:
            raise forms.ValidationError(
                "Jelaskan lebih rinci (minimal 20 karakter) supaya bisa ditinjau."
            )
        return message

    def clean_contact(self):
        contact = self.cleaned_data["contact"].strip()
        if not contact:
            raise forms.ValidationError("Kontak tidak boleh kosong.")
        return contact


class DisputeResponseForm(forms.Form):
    response = forms.CharField(
        label="Tanggapan penemu",
        widget=forms.Textarea(attrs={"rows": 4}),
    )

    def clean_response(self):
        response = self.cleaned_data["response"].strip()
        if not response:
            raise forms.ValidationError("Tanggapan tidak boleh kosong.")
        return response