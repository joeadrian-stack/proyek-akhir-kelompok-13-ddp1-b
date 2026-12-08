import secrets
from datetime import timedelta

from django.conf import settings
from django.db import models, transaction
from django.utils import timezone

# Aturan serah terima. Ubah di sini kalau kebijakannya berubah.
HANDOVER_CODE_TTL = timedelta(minutes=10)  # masa berlaku kode serah terima
DISPUTE_WINDOW = timedelta(days=14)  # masa sengketa setelah serah terima
MAX_CODE_ATTEMPTS = 5  # salah memasukkan kode lebih dari ini -> kode hangus
MAX_OPEN_DISPUTES_PER_USER = 3  # batas sengketa terbuka per pengguna
CODE_LENGTH = 6
# Tanpa huruf/angka yang mirip (O/0, I/1) supaya tidak salah baca.
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def mask_username(username):
    """Samarkan nama untuk publik: 'penerima01' -> 'pe***'."""
    username = username or ""
    if not username:
        return "***"
    return username[:2] + "***" if len(username) > 2 else username[:1] + "***"


class LostFoundItem(models.Model):
    LOST = "lost"
    FOUND = "found"
    KIND_CHOICES = [
        (LOST, "Hilang"),
        (FOUND, "Ditemukan"),
    ]

    OPEN = "open"
    HANDED_OVER = "handover"
    DISPUTED = "disputed"
    RESOLVED = "resolved"
    STATUS_CHOICES = [
        (OPEN, "Aktif"),
        (HANDED_OVER, "Diserahkan"),
        (DISPUTED, "Disengketakan"),
        (RESOLVED, "Selesai"),
    ]

    CATEGORY_CHOICES = [
        ("electronics", "Elektronik"),
        ("documents", "Dokumen & kartu"),
        ("bags", "Tas & dompet"),
        ("keys", "Kunci"),
        ("clothing", "Pakaian & aksesori"),
        ("stationery", "Buku & alat tulis"),
        ("other", "Lainnya"),
    ]

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="lost_found_items",
    )
    kind = models.CharField(max_length=10, choices=KIND_CHOICES)
    title = models.CharField(max_length=120)
    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES,
        default="other",
    )
    description = models.TextField()
    location = models.CharField(max_length=150)
    event_date = models.DateField()
    image = models.ImageField(upload_to="lost_found/", blank=True)
    contact = models.CharField(max_length=100)
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default=OPEN,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "barang lost & found"
        verbose_name_plural = "barang lost & found"

    def __str__(self):
        return f"{self.get_kind_display()}: {self.title}"

    @property
    def is_resolved(self):
        return self.status == self.RESOLVED

    @property
    def current_handover(self):
        """Serah terima yang sudah dikonfirmasi penerima (kalau ada)."""
        return (
            self.handovers.filter(status=Handover.COMPLETED)
            .order_by("-confirmed_at")
            .first()
        )

    @property
    def pending_handover(self):
        """Kode serah terima yang masih berlaku dan belum dipakai."""
        return (
            self.handovers.filter(
                status=Handover.PENDING,
                code_expires_at__gt=timezone.now(),
            )
            .order_by("-created_at")
            .first()
        )

    @classmethod
    def finalize_due_handovers(cls):
        """Tutup laporan yang masa sengketanya habis tanpa sengketa.

        Dipanggil saat halaman dibuka, jadi tidak perlu worker/cron.
        Laporan berstatus 'disengketakan' tidak pernah ditutup otomatis.
        """
        cutoff = timezone.now() - DISPUTE_WINDOW
        due_ids = list(
            cls.objects.filter(
                status=cls.HANDED_OVER,
                handovers__status=Handover.COMPLETED,
                handovers__confirmed_at__lte=cutoff,
            ).values_list("pk", flat=True)
        )
        if due_ids:
            cls.objects.filter(pk__in=due_ids).update(status=cls.RESOLVED)


class Handover(models.Model):
    """Catatan serah terima barang temuan dari penemu ke penerima."""

    PENDING = "pending"
    COMPLETED = "completed"
    VOIDED = "voided"
    STATUS_CHOICES = [
        (PENDING, "Menunggu konfirmasi"),
        (COMPLETED, "Selesai"),
        (VOIDED, "Dibatalkan"),
    ]

    item = models.ForeignKey(
        LostFoundItem,
        on_delete=models.CASCADE,
        related_name="handovers",
    )
    place = models.CharField(max_length=150)
    code = models.CharField(max_length=CODE_LENGTH)
    code_expires_at = models.DateTimeField()
    failed_attempts = models.PositiveSmallIntegerField(default=0)
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default=PENDING,
    )
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="received_handovers",
    )
    # Salinan nama saat serah terima, supaya catatan tetap ada walau akun dihapus.
    recipient_username = models.CharField(max_length=150, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "serah terima"
        verbose_name_plural = "serah terima"

    def __str__(self):
        return f"Serah terima {self.item.title} ({self.get_status_display()})"

    @staticmethod
    def generate_code():
        return "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))

    @property
    def masked_recipient(self):
        return mask_username(self.recipient_username)

    @property
    def dispute_deadline(self):
        if self.confirmed_at is None:
            return None
        return self.confirmed_at + DISPUTE_WINDOW

    @property
    def can_be_disputed(self):
        deadline = self.dispute_deadline
        return (
            self.status == self.COMPLETED
            and deadline is not None
            and timezone.now() < deadline
        )


class Dispute(models.Model):
    """Sengketa: seseorang mengaku pemilik asli barang yang sudah diserahkan."""

    OPEN = "open"
    UPHELD = "upheld"
    OVERTURNED = "overturned"
    STATUS_CHOICES = [
        (OPEN, "Menunggu peninjauan"),
        (UPHELD, "Serah terima dinyatakan sah"),
        (OVERTURNED, "Serah terima dinyatakan tidak sah"),
    ]

    handover = models.ForeignKey(
        Handover,
        on_delete=models.CASCADE,
        related_name="disputes",
    )
    raised_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="lost_found_disputes",
    )
    message = models.TextField()
    contact = models.CharField(max_length=100)
    finder_response = models.TextField(blank=True)
    finder_responded_at = models.DateTimeField(null=True, blank=True)
    admin_note = models.TextField(blank=True)
    status = models.CharField(
        max_length=12,
        choices=STATUS_CHOICES,
        default=OPEN,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "sengketa"
        verbose_name_plural = "sengketa"

    def __str__(self):
        return f"Sengketa {self.handover.item.title} oleh {self.raised_by}"

    @transaction.atomic
    def resolve(self, *, handover_valid):
        """Putuskan sengketa. Mengembalikan False kalau sudah pernah diputuskan.

        handover_valid=True  -> serah terima sah, laporan jadi 'Selesai'.
        handover_valid=False -> serah terima dibatalkan, laporan 'Aktif' lagi.
        Semua sengketa terbuka lain pada serah terima yang sama ikut ditutup.
        """
        self.refresh_from_db()
        if self.status != self.OPEN:
            return False

        now = timezone.now()
        outcome = self.UPHELD if handover_valid else self.OVERTURNED
        handover = self.handover
        item = handover.item

        handover.disputes.filter(status=self.OPEN).update(
            status=outcome,
            resolved_at=now,
        )

        if handover_valid:
            item.status = LostFoundItem.RESOLVED
        else:
            handover.status = Handover.VOIDED
            handover.save(update_fields=["status"])
            item.status = LostFoundItem.OPEN
        item.save(update_fields=["status", "updated_at"])

        self.refresh_from_db()
        return True