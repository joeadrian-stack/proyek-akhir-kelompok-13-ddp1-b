from django.contrib import admin

from .models import Dispute, Handover, LostFoundItem


@admin.register(LostFoundItem)
class LostFoundItemAdmin(admin.ModelAdmin):
    list_display = ("title", "kind", "category", "location", "status", "reporter", "created_at")
    list_filter = ("kind", "status", "category")
    search_fields = ("title", "description", "location", "reporter__username")
    readonly_fields = ("created_at", "updated_at")


@admin.register(Handover)
class HandoverAdmin(admin.ModelAdmin):
    list_display = ("item", "status", "place", "recipient_username", "confirmed_at", "created_at")
    list_filter = ("status",)
    search_fields = ("item__title", "recipient_username", "place")
    # Catatan serah terima adalah bukti, jadi hanya bisa dibaca.
    readonly_fields = [
        "item",
        "place",
        "code",
        "code_expires_at",
        "failed_attempts",
        "status",
        "recipient",
        "recipient_username",
        "created_at",
        "confirmed_at",
    ]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.action(description="Nyatakan serah terima SAH (tutup sengketa, laporan selesai)")
def uphold_handover(modeladmin, request, queryset):
    closed = 0
    for dispute in queryset.select_related("handover__item"):
        if dispute.resolve(handover_valid=True):
            closed += 1
    modeladmin.message_user(request, f"{closed} sengketa ditutup: serah terima dinyatakan sah.")


@admin.action(description="Nyatakan serah terima TIDAK SAH (batalkan, laporan aktif lagi)")
def overturn_handover(modeladmin, request, queryset):
    closed = 0
    for dispute in queryset.select_related("handover__item"):
        if dispute.resolve(handover_valid=False):
            closed += 1
    modeladmin.message_user(request, f"{closed} sengketa ditutup: serah terima dibatalkan.")


@admin.register(Dispute)
class DisputeAdmin(admin.ModelAdmin):
    list_display = ("handover", "raised_by", "status", "created_at", "finder_responded_at")
    list_filter = ("status",)
    search_fields = ("handover__item__title", "raised_by__username", "message")
    actions = [uphold_handover, overturn_handover]
    # Isi sengketa dan tanggapan penemu tidak boleh diubah; admin hanya menulis catatan.
    readonly_fields = [
        "handover",
        "raised_by",
        "message",
        "contact",
        "finder_response",
        "finder_responded_at",
        "status",
        "created_at",
        "resolved_at",
    ]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False