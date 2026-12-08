import secrets

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import (
    DisputeForm,
    DisputeResponseForm,
    HandoverConfirmForm,
    HandoverStartForm,
    LostFoundItemForm,
)
from .models import (
    HANDOVER_CODE_TTL,
    MAX_CODE_ATTEMPTS,
    MAX_OPEN_DISPUTES_PER_USER,
    Dispute,
    Handover,
    LostFoundItem,
)

PAGE_SIZE = 9


def _build_list_context(request, queryset, default_status):
    """Terapkan pencarian dan filter dari query string, lalu bagi per halaman."""
    q = request.GET.get("q", "").strip()
    kind = request.GET.get("jenis", "")
    category = request.GET.get("kategori", "")
    status = request.GET.get("status", default_status)

    valid_kinds = {value for value, _ in LostFoundItem.KIND_CHOICES}
    valid_categories = {value for value, _ in LostFoundItem.CATEGORY_CHOICES}
    valid_statuses = {value for value, _ in LostFoundItem.STATUS_CHOICES}

    if q:
        queryset = queryset.filter(
            Q(title__icontains=q)
            | Q(description__icontains=q)
            | Q(location__icontains=q)
        )
    if kind in valid_kinds:
        queryset = queryset.filter(kind=kind)
    else:
        kind = ""
    if category in valid_categories:
        queryset = queryset.filter(category=category)
    else:
        category = ""
    if status == "active":
        # "Belum selesai": aktif, sudah diserahkan (masa sengketa), disengketakan.
        queryset = queryset.exclude(status=LostFoundItem.RESOLVED)
    elif status in valid_statuses:
        queryset = queryset.filter(status=status)
    else:
        status = "all"

    page_obj = Paginator(queryset, PAGE_SIZE).get_page(request.GET.get("page"))

    params = request.GET.copy()
    params.pop("page", None)

    return {
        "page_obj": page_obj,
        "filters": {"q": q, "kind": kind, "category": category, "status": status},
        "kind_choices": [("", "Semua jenis")] + LostFoundItem.KIND_CHOICES,
        "category_choices": [("", "Semua kategori")] + LostFoundItem.CATEGORY_CHOICES,
        "status_choices": [
            ("active", "Belum selesai"),
            (LostFoundItem.RESOLVED, "Selesai"),
            ("all", "Semua status"),
        ],
        "querystring": params.urlencode(),
    }


def item_list(request):
    LostFoundItem.finalize_due_handovers()
    queryset = LostFoundItem.objects.select_related("reporter")
    context = _build_list_context(request, queryset, default_status="active")
    context["mine"] = False
    return render(request, "lost_found/item_list.html", context)


@login_required
def my_items(request):
    LostFoundItem.finalize_due_handovers()
    queryset = LostFoundItem.objects.filter(reporter=request.user)
    context = _build_list_context(request, queryset, default_status="all")
    context["mine"] = True
    return render(request, "lost_found/item_list.html", context)


def item_detail(request, pk):
    LostFoundItem.finalize_due_handovers()
    item = get_object_or_404(
        LostFoundItem.objects.select_related("reporter"),
        pk=pk,
    )
    user = request.user
    authenticated = user.is_authenticated
    is_owner = authenticated and item.reporter_id == user.id

    handover = item.current_handover
    is_recipient = bool(authenticated and handover and handover.recipient_id == user.id)
    is_staff = bool(authenticated and user.is_staff)

    # Identitas penerima lengkap hanya untuk pihak yang terlibat dan admin.
    can_see_identity = is_owner or is_recipient or is_staff
    recipient_display = None
    if handover:
        recipient_display = (
            handover.recipient_username if can_see_identity else handover.masked_recipient
        )

    # Penemu dan admin melihat semua sengketa; pengaju hanya sengketanya sendiri.
    disputes = []
    if handover and authenticated:
        all_disputes = list(handover.disputes.select_related("raised_by"))
        if is_owner or is_staff:
            disputes = all_disputes
        else:
            disputes = [d for d in all_disputes if d.raised_by_id == user.id]

    has_open_own_dispute = any(
        d.status == Dispute.OPEN and d.raised_by_id == user.id for d in disputes
    ) if authenticated else False

    can_dispute = bool(
        authenticated
        and handover
        and handover.can_be_disputed
        and item.status in (LostFoundItem.HANDED_OVER, LostFoundItem.DISPUTED)
        and not is_owner
        and not is_recipient
        and not has_open_own_dispute
    )
    can_receive = bool(
        authenticated
        and not is_owner
        and item.kind == LostFoundItem.FOUND
        and item.status == LostFoundItem.OPEN
    )

    return render(
        request,
        "lost_found/item_detail.html",
        {
            "item": item,
            "is_owner": is_owner,
            "handover": handover,
            "recipient_display": recipient_display,
            "can_see_identity": can_see_identity,
            "pending_handover": item.pending_handover if is_owner else None,
            "disputes": disputes,
            "can_dispute": can_dispute,
            "can_receive": can_receive,
            # Catatan serah terima dikunci supaya bukti tidak bisa diubah/dihapus.
            "is_locked": handover is not None,
        },
    )


@login_required
def item_create(request):
    if request.method == "POST":
        form = LostFoundItemForm(request.POST, request.FILES)
        if form.is_valid():
            item = form.save(commit=False)
            item.reporter = request.user
            item.save()
            messages.success(request, "Laporan berhasil dipasang.")
            return redirect("lost_found:detail", pk=item.pk)
    else:
        initial_kind = request.GET.get("jenis")
        initial = {}
        if initial_kind in (LostFoundItem.LOST, LostFoundItem.FOUND):
            initial["kind"] = initial_kind
        form = LostFoundItemForm(initial=initial)

    return render(request, "lost_found/item_form.html", {"form": form})


@login_required
def item_update(request, pk):
    item = get_object_or_404(LostFoundItem, pk=pk, reporter=request.user)
    if item.current_handover:
        messages.error(
            request,
            "Laporan ini punya catatan serah terima, jadi tidak bisa diubah.",
        )
        return redirect("lost_found:detail", pk=item.pk)

    old_image_name = item.image.name

    if request.method == "POST":
        form = LostFoundItemForm(request.POST, request.FILES, instance=item)
        if form.is_valid():
            item = form.save()
            # Hapus foto lama dari storage kalau sudah diganti atau dihapus.
            if old_image_name and old_image_name != item.image.name:
                item.image.storage.delete(old_image_name)
            messages.success(request, "Laporan berhasil diperbarui.")
            return redirect("lost_found:detail", pk=item.pk)
    else:
        form = LostFoundItemForm(instance=item)

    return render(
        request,
        "lost_found/item_form.html",
        {"form": form, "item": item},
    )


@login_required
@require_POST
def item_toggle_resolved(request, pk):
    item = get_object_or_404(LostFoundItem, pk=pk, reporter=request.user)

    if item.status in (LostFoundItem.HANDED_OVER, LostFoundItem.DISPUTED):
        messages.error(
            request,
            "Laporan ini sedang dalam masa serah terima atau sengketa.",
        )
    elif item.is_resolved:
        if item.current_handover:
            messages.error(
                request,
                "Laporan ini selesai lewat serah terima, jadi tidak bisa dibuka kembali.",
            )
        else:
            item.status = LostFoundItem.OPEN
            item.save(update_fields=["status", "updated_at"])
            messages.success(request, "Laporan dibuka kembali.")
    else:
        item.status = LostFoundItem.RESOLVED
        item.save(update_fields=["status", "updated_at"])
        messages.success(request, "Laporan ditandai selesai.")
    return redirect("lost_found:detail", pk=item.pk)


@login_required
@require_POST
def item_delete(request, pk):
    item = get_object_or_404(LostFoundItem, pk=pk, reporter=request.user)
    if item.current_handover:
        messages.error(
            request,
            "Laporan ini punya catatan serah terima, jadi tidak bisa dihapus.",
        )
        return redirect("lost_found:detail", pk=item.pk)
    if item.image:
        item.image.delete(save=False)
    item.delete()
    messages.success(request, "Laporan dihapus.")
    return redirect("lost_found:mine")


# ---------------------------------------------------------------------------
# Serah terima
# ---------------------------------------------------------------------------


@login_required
def handover_start(request, pk):
    """Penemu membuat kode sekali pakai untuk diberikan ke penerima."""
    item = get_object_or_404(LostFoundItem, pk=pk, reporter=request.user)
    if item.kind != LostFoundItem.FOUND or item.status != LostFoundItem.OPEN:
        messages.error(
            request,
            "Serah terima hanya untuk laporan 'Ditemukan' yang masih aktif.",
        )
        return redirect("lost_found:detail", pk=item.pk)

    if request.method == "POST":
        form = HandoverStartForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                # Kode lama hangus; hanya satu kode berlaku pada satu waktu.
                item.handovers.filter(status=Handover.PENDING).update(
                    status=Handover.VOIDED
                )
                Handover.objects.create(
                    item=item,
                    place=form.cleaned_data["place"],
                    code=Handover.generate_code(),
                    code_expires_at=timezone.now() + HANDOVER_CODE_TTL,
                )
            messages.success(
                request,
                "Kode serah terima dibuat. Berikan langsung ke penerima, "
                "setelah kamu yakin dia pemilik aslinya.",
            )
            return redirect("lost_found:detail", pk=item.pk)
    else:
        form = HandoverStartForm()

    return render(
        request,
        "lost_found/handover_start.html",
        {"form": form, "item": item},
    )


@login_required
@require_POST
def handover_cancel(request, pk):
    item = get_object_or_404(LostFoundItem, pk=pk, reporter=request.user)
    item.handovers.filter(status=Handover.PENDING).update(status=Handover.VOIDED)
    messages.success(request, "Kode serah terima dibatalkan.")
    return redirect("lost_found:detail", pk=item.pk)


@login_required
def handover_confirm(request, pk):
    """Penerima memasukkan kode dari akunnya sendiri. Ini yang mencatat identitasnya."""
    item = get_object_or_404(LostFoundItem, pk=pk)
    if item.reporter_id == request.user.id:
        messages.error(request, "Kamu pelapor barang ini, bukan penerimanya.")
        return redirect("lost_found:detail", pk=item.pk)
    if item.kind != LostFoundItem.FOUND or item.status != LostFoundItem.OPEN:
        messages.error(request, "Barang ini tidak sedang menunggu serah terima.")
        return redirect("lost_found:detail", pk=item.pk)

    if request.method == "POST":
        form = HandoverConfirmForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data["code"]
            failure = None
            with transaction.atomic():
                locked = LostFoundItem.objects.select_for_update().get(pk=item.pk)
                handover = (
                    locked.handovers.filter(status=Handover.PENDING)
                    .order_by("-created_at")
                    .first()
                )
                if (
                    locked.status != LostFoundItem.OPEN
                    or handover is None
                    or timezone.now() >= handover.code_expires_at
                ):
                    failure = "Kode tidak valid atau sudah kedaluwarsa. Minta penemu membuat kode baru."
                elif not secrets.compare_digest(
                    handover.code.encode(), code.encode()
                ):
                    handover.failed_attempts += 1
                    if handover.failed_attempts >= MAX_CODE_ATTEMPTS:
                        handover.status = Handover.VOIDED
                        failure = "Terlalu banyak kode yang salah. Minta penemu membuat kode baru."
                    else:
                        failure = "Kode salah. Periksa lagi kode dari penemu."
                    handover.save(update_fields=["failed_attempts", "status"])
                else:
                    handover.recipient = request.user
                    handover.recipient_username = request.user.username
                    handover.status = Handover.COMPLETED
                    handover.confirmed_at = timezone.now()
                    handover.save()
                    locked.status = LostFoundItem.HANDED_OVER
                    locked.save(update_fields=["status", "updated_at"])

            if failure is None:
                messages.success(
                    request,
                    "Serah terima tercatat. Namamu tersimpan sebagai penerima barang ini.",
                )
                return redirect("lost_found:detail", pk=item.pk)
            messages.error(request, failure)
            return redirect("lost_found:handover_confirm", pk=item.pk)
    else:
        form = HandoverConfirmForm()

    return render(
        request,
        "lost_found/handover_confirm.html",
        {"form": form, "item": item},
    )


# ---------------------------------------------------------------------------
# Sengketa
# ---------------------------------------------------------------------------


@login_required
def dispute_create(request, pk):
    """Orang yang merasa pemilik asli mengajukan sengketa atas serah terima."""
    LostFoundItem.finalize_due_handovers()
    item = get_object_or_404(LostFoundItem, pk=pk)
    handover = item.current_handover
    user = request.user

    reason = None
    if handover is None or item.status not in (
        LostFoundItem.HANDED_OVER,
        LostFoundItem.DISPUTED,
    ):
        reason = "Barang ini tidak sedang dalam masa sengketa."
    elif not handover.can_be_disputed:
        reason = "Masa sengketa untuk barang ini sudah berakhir."
    elif item.reporter_id == user.id or handover.recipient_id == user.id:
        reason = "Kamu terlibat langsung dalam serah terima ini, jadi tidak bisa mengajukan sengketa."
    elif handover.disputes.filter(raised_by=user, status=Dispute.OPEN).exists():
        reason = "Kamu sudah mengajukan sengketa untuk barang ini."
    elif (
        Dispute.objects.filter(raised_by=user, status=Dispute.OPEN).count()
        >= MAX_OPEN_DISPUTES_PER_USER
    ):
        reason = "Kamu masih punya terlalu banyak sengketa yang belum ditinjau."

    if reason:
        messages.error(request, reason)
        return redirect("lost_found:detail", pk=item.pk)

    if request.method == "POST":
        form = DisputeForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                Dispute.objects.create(
                    handover=handover,
                    raised_by=user,
                    message=form.cleaned_data["message"],
                    contact=form.cleaned_data["contact"],
                )
                item.status = LostFoundItem.DISPUTED
                item.save(update_fields=["status", "updated_at"])
            messages.success(
                request,
                "Sengketa diajukan. Penemu dan admin akan meninjaunya.",
            )
            return redirect("lost_found:detail", pk=item.pk)
    else:
        form = DisputeForm()

    return render(
        request,
        "lost_found/dispute_form.html",
        {"form": form, "item": item, "handover": handover},
    )


@login_required
@require_POST
def dispute_respond(request, dispute_pk):
    """Penemu menanggapi sengketa pada laporannya."""
    dispute = get_object_or_404(
        Dispute.objects.select_related("handover__item"),
        pk=dispute_pk,
        handover__item__reporter=request.user,
    )
    item = dispute.handover.item

    if dispute.status != Dispute.OPEN or dispute.finder_response:
        messages.error(request, "Sengketa ini sudah ditanggapi atau sudah ditutup.")
        return redirect("lost_found:detail", pk=item.pk)

    form = DisputeResponseForm(request.POST)
    if form.is_valid():
        dispute.finder_response = form.cleaned_data["response"]
        dispute.finder_responded_at = timezone.now()
        dispute.save(update_fields=["finder_response", "finder_responded_at"])
        messages.success(request, "Tanggapanmu tersimpan dan akan dilihat admin.")
    else:
        messages.error(request, "Tanggapan tidak boleh kosong.")
    return redirect("lost_found:detail", pk=item.pk)