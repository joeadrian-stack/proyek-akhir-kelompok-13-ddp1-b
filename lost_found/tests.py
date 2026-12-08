from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import (
    DISPUTE_WINDOW,
    MAX_CODE_ATTEMPTS,
    Dispute,
    Handover,
    LostFoundItem,
    mask_username,
)

User = get_user_model()


def make_item(reporter, **overrides):
    data = {
        "reporter": reporter,
        "kind": LostFoundItem.LOST,
        "title": "Dompet hitam",
        "category": "bags",
        "description": "Dompet kulit hitam berisi KTM.",
        "location": "Perpustakaan pusat",
        "event_date": timezone.localdate(),
        "contact": "081234567890",
    }
    data.update(overrides)
    return LostFoundItem.objects.create(**data)


class LostFoundTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("andi", password="rahasia-123")
        self.other = User.objects.create_user("budi", password="rahasia-123")
        self.item = make_item(self.owner)

    def form_data(self, **overrides):
        data = {
            "kind": "found",
            "title": "Kunci motor",
            "category": "keys",
            "description": "Kunci dengan gantungan biru.",
            "location": "Parkiran fakultas",
            "event_date": timezone.localdate().isoformat(),
            "contact": "ID Line: budi99",
        }
        data.update(overrides)
        return data

    def test_list_is_public_and_shows_open_items(self):
        resolved = make_item(self.owner, title="Payung merah", status="resolved")
        response = self.client.get(reverse("lost_found:list"))
        self.assertContains(response, "Dompet hitam")
        self.assertNotContains(response, resolved.title)

    def test_list_status_all_includes_resolved(self):
        make_item(self.owner, title="Payung merah", status="resolved")
        response = self.client.get(reverse("lost_found:list"), {"status": "all"})
        self.assertContains(response, "Payung merah")

    def test_search_and_kind_filter(self):
        make_item(self.owner, title="Kunci motor", kind="found", category="keys")
        response = self.client.get(reverse("lost_found:list"), {"q": "kunci"})
        self.assertContains(response, "Kunci motor")
        self.assertNotContains(response, "Dompet hitam")

        response = self.client.get(reverse("lost_found:list"), {"jenis": "lost"})
        self.assertContains(response, "Dompet hitam")
        self.assertNotContains(response, "Kunci motor")

    def test_detail_hides_contact_from_anonymous(self):
        response = self.client.get(reverse("lost_found:detail", args=[self.item.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, self.item.contact)

    def test_detail_shows_contact_to_logged_in_user(self):
        self.client.login(username="budi", password="rahasia-123")
        response = self.client.get(reverse("lost_found:detail", args=[self.item.pk]))
        self.assertContains(response, self.item.contact)

    def test_create_requires_login(self):
        url = reverse("lost_found:create")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])

    def test_create_saves_item_with_current_user_as_reporter(self):
        self.client.login(username="budi", password="rahasia-123")
        response = self.client.post(reverse("lost_found:create"), self.form_data())
        item = LostFoundItem.objects.get(title="Kunci motor")
        self.assertRedirects(response, reverse("lost_found:detail", args=[item.pk]))
        self.assertEqual(item.reporter, self.other)
        self.assertEqual(item.status, LostFoundItem.OPEN)

    def test_create_rejects_future_date(self):
        self.client.login(username="budi", password="rahasia-123")
        tomorrow = (timezone.localdate() + timedelta(days=1)).isoformat()
        response = self.client.post(
            reverse("lost_found:create"), self.form_data(event_date=tomorrow)
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(LostFoundItem.objects.filter(title="Kunci motor").exists())

    def test_only_owner_can_update(self):
        url = reverse("lost_found:update", args=[self.item.pk])
        self.client.login(username="budi", password="rahasia-123")
        self.assertEqual(self.client.get(url).status_code, 404)

        self.client.login(username="andi", password="rahasia-123")
        response = self.client.post(url, self.form_data(title="Dompet cokelat"))
        self.assertRedirects(response, reverse("lost_found:detail", args=[self.item.pk]))
        self.item.refresh_from_db()
        self.assertEqual(self.item.title, "Dompet cokelat")

    def test_toggle_resolved_by_owner(self):
        url = reverse("lost_found:toggle_resolved", args=[self.item.pk])
        self.client.login(username="andi", password="rahasia-123")
        self.client.post(url)
        self.item.refresh_from_db()
        self.assertTrue(self.item.is_resolved)
        self.client.post(url)
        self.item.refresh_from_db()
        self.assertFalse(self.item.is_resolved)

    def test_toggle_resolved_by_other_user_is_404(self):
        self.client.login(username="budi", password="rahasia-123")
        response = self.client.post(
            reverse("lost_found:toggle_resolved", args=[self.item.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_delete_by_owner_removes_item(self):
        self.client.login(username="andi", password="rahasia-123")
        response = self.client.post(reverse("lost_found:delete", args=[self.item.pk]))
        self.assertRedirects(response, reverse("lost_found:mine"))
        self.assertFalse(LostFoundItem.objects.filter(pk=self.item.pk).exists())

    def test_delete_requires_post(self):
        self.client.login(username="andi", password="rahasia-123")
        response = self.client.get(reverse("lost_found:delete", args=[self.item.pk]))
        self.assertEqual(response.status_code, 405)

    def test_my_items_only_lists_own_reports(self):
        make_item(self.other, title="Tumbler hijau")
        self.client.login(username="andi", password="rahasia-123")
        response = self.client.get(reverse("lost_found:mine"))
        self.assertContains(response, "Dompet hitam")
        self.assertNotContains(response, "Tumbler hijau")


def make_completed_handover(item, recipient, confirmed_at=None):
    """Buat serah terima yang sudah selesai tanpa lewat alur kode."""
    confirmed_at = confirmed_at or timezone.now()
    handover = Handover.objects.create(
        item=item,
        place="Pos satpam",
        code="ABC234",
        code_expires_at=confirmed_at + timedelta(minutes=10),
        status=Handover.COMPLETED,
        recipient=recipient,
        recipient_username=recipient.username,
        confirmed_at=confirmed_at,
    )
    LostFoundItem.objects.filter(pk=item.pk).update(status=LostFoundItem.HANDED_OVER)
    item.refresh_from_db()
    return handover


class HandoverTests(TestCase):
    PASSWORD = "rahasia-123"

    def setUp(self):
        self.finder = User.objects.create_user("penemu", password=self.PASSWORD)
        self.receiver = User.objects.create_user("penerima01", password=self.PASSWORD)
        self.claimant = User.objects.create_user("pemilikasli", password=self.PASSWORD)
        self.item = make_item(
            self.finder,
            kind=LostFoundItem.FOUND,
            title="Kunci motor",
            category="keys",
        )

    def login(self, username):
        self.client.login(username=username, password=self.PASSWORD)

    def issue_code(self):
        self.login("penemu")
        self.client.post(
            reverse("lost_found:handover_start", args=[self.item.pk]),
            {"place": "Pos satpam"},
        )
        return Handover.objects.get(item=self.item, status=Handover.PENDING)

    def confirm(self, code, consent=True, username="penerima01"):
        self.login(username)
        data = {"code": code}
        if consent:
            data["consent"] = "on"
        return self.client.post(
            reverse("lost_found:handover_confirm", args=[self.item.pk]), data
        )

    # -- membuat kode -------------------------------------------------------

    def test_finder_can_issue_code(self):
        handover = self.issue_code()
        self.assertEqual(len(handover.code), 6)
        self.assertGreater(handover.code_expires_at, timezone.now())
        self.assertEqual(self.item.pending_handover, handover)

    def test_new_code_voids_previous_one(self):
        first = self.issue_code()
        second = self.issue_code()
        first.refresh_from_db()
        self.assertEqual(first.status, Handover.VOIDED)
        self.assertEqual(second.status, Handover.PENDING)

    def test_lost_items_have_no_handover(self):
        lost = make_item(self.finder, kind=LostFoundItem.LOST, title="Payung")
        self.login("penemu")
        self.client.post(
            reverse("lost_found:handover_start", args=[lost.pk]),
            {"place": "Pos satpam"},
        )
        self.assertFalse(Handover.objects.filter(item=lost).exists())

    def test_only_reporter_can_issue_code(self):
        self.login("pemilikasli")
        response = self.client.post(
            reverse("lost_found:handover_start", args=[self.item.pk]),
            {"place": "Pos satpam"},
        )
        self.assertEqual(response.status_code, 404)

    # -- konfirmasi penerima ------------------------------------------------

    def test_receiver_confirms_with_valid_code(self):
        handover = self.issue_code()
        response = self.confirm(handover.code)
        self.assertRedirects(response, reverse("lost_found:detail", args=[self.item.pk]))
        handover.refresh_from_db()
        self.item.refresh_from_db()
        self.assertEqual(handover.status, Handover.COMPLETED)
        self.assertEqual(handover.recipient, self.receiver)
        self.assertEqual(handover.recipient_username, "penerima01")
        self.assertIsNotNone(handover.confirmed_at)
        self.assertEqual(self.item.status, LostFoundItem.HANDED_OVER)

    def test_code_is_case_and_space_insensitive(self):
        handover = self.issue_code()
        messy = " " + handover.code[:3].lower() + " " + handover.code[3:] + " "
        self.confirm(messy)
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, LostFoundItem.HANDED_OVER)

    def test_consent_is_required(self):
        handover = self.issue_code()
        response = self.confirm(handover.code, consent=False)
        self.assertEqual(response.status_code, 200)
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, LostFoundItem.OPEN)

    def test_wrong_codes_lock_the_handover(self):
        handover = self.issue_code()
        for _ in range(MAX_CODE_ATTEMPTS):
            self.confirm("ZZZZZZ")
        handover.refresh_from_db()
        self.assertEqual(handover.status, Handover.VOIDED)

        # Kode yang benar pun sudah tidak berlaku.
        self.confirm(handover.code)
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, LostFoundItem.OPEN)

    def test_expired_code_is_rejected(self):
        handover = self.issue_code()
        Handover.objects.filter(pk=handover.pk).update(
            code_expires_at=timezone.now() - timedelta(seconds=1)
        )
        self.confirm(handover.code)
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, LostFoundItem.OPEN)

    def test_reporter_cannot_confirm_own_handover(self):
        handover = self.issue_code()
        self.confirm(handover.code, username="penemu")
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, LostFoundItem.OPEN)

    def test_code_cannot_be_used_twice(self):
        handover = self.issue_code()
        self.confirm(handover.code)
        self.confirm(handover.code, username="pemilikasli")
        handover.refresh_from_db()
        self.assertEqual(handover.recipient, self.receiver)

    # -- visibilitas identitas ----------------------------------------------

    def test_public_sees_masked_recipient_but_participants_see_full(self):
        make_completed_handover(self.item, self.receiver)
        url = reverse("lost_found:detail", args=[self.item.pk])

        public = self.client.get(url)
        self.assertContains(public, mask_username("penerima01"))
        self.assertNotContains(public, "penerima01")

        self.login("penemu")
        self.assertContains(self.client.get(url), "penerima01")

        self.login("penerima01")
        self.assertContains(self.client.get(url), "penerima01")

        self.login("pemilikasli")
        response = self.client.get(url)
        self.assertNotContains(response, "penerima01")

    def test_mask_username(self):
        self.assertEqual(mask_username("penerima01"), "pe***")
        self.assertEqual(mask_username("ab"), "a***")
        self.assertEqual(mask_username(""), "***")

    # -- penguncian bukti ---------------------------------------------------

    def test_item_with_handover_cannot_be_edited_or_deleted(self):
        make_completed_handover(self.item, self.receiver)
        self.login("penemu")

        response = self.client.get(reverse("lost_found:update", args=[self.item.pk]))
        self.assertRedirects(response, reverse("lost_found:detail", args=[self.item.pk]))

        self.client.post(reverse("lost_found:delete", args=[self.item.pk]))
        self.assertTrue(LostFoundItem.objects.filter(pk=self.item.pk).exists())

    def test_toggle_is_blocked_during_handover_period(self):
        make_completed_handover(self.item, self.receiver)
        self.login("penemu")
        self.client.post(reverse("lost_found:toggle_resolved", args=[self.item.pk]))
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, LostFoundItem.HANDED_OVER)

    # -- masa sengketa selesai ----------------------------------------------

    def test_item_resolves_after_dispute_window(self):
        old = timezone.now() - DISPUTE_WINDOW - timedelta(hours=1)
        make_completed_handover(self.item, self.receiver, confirmed_at=old)
        self.client.get(reverse("lost_found:list"))
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, LostFoundItem.RESOLVED)

    def test_item_stays_during_dispute_window(self):
        recent = timezone.now() - timedelta(days=3)
        make_completed_handover(self.item, self.receiver, confirmed_at=recent)
        self.client.get(reverse("lost_found:list"))
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, LostFoundItem.HANDED_OVER)

    def test_default_list_keeps_handed_over_items_visible(self):
        make_completed_handover(self.item, self.receiver)
        response = self.client.get(reverse("lost_found:list"))
        self.assertContains(response, "Kunci motor")


class DisputeTests(TestCase):
    PASSWORD = "rahasia-123"
    MESSAGE = "Kunci ini punya gantungan biru dan stiker kampus di sisi dalam."

    def setUp(self):
        self.finder = User.objects.create_user("penemu", password=self.PASSWORD)
        self.receiver = User.objects.create_user("penerima01", password=self.PASSWORD)
        self.claimant = User.objects.create_user("pemilikasli", password=self.PASSWORD)
        self.item = make_item(
            self.finder,
            kind=LostFoundItem.FOUND,
            title="Kunci motor",
            category="keys",
        )
        self.handover = make_completed_handover(self.item, self.receiver)
        self.url = reverse("lost_found:dispute_create", args=[self.item.pk])

    def login(self, username):
        self.client.login(username=username, password=self.PASSWORD)

    def raise_dispute(self, username="pemilikasli", message=None):
        self.login(username)
        return self.client.post(
            self.url,
            {"message": message or self.MESSAGE, "contact": "081200000000"},
        )

    def test_claimant_can_raise_dispute(self):
        response = self.raise_dispute()
        self.assertRedirects(response, reverse("lost_found:detail", args=[self.item.pk]))
        dispute = Dispute.objects.get()
        self.assertEqual(dispute.raised_by, self.claimant)
        self.assertEqual(dispute.status, Dispute.OPEN)
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, LostFoundItem.DISPUTED)

    def test_short_message_is_rejected(self):
        response = self.raise_dispute(message="itu punyaku")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Dispute.objects.exists())

    def test_finder_and_recipient_cannot_raise_dispute(self):
        self.raise_dispute(username="penemu")
        self.raise_dispute(username="penerima01")
        self.assertFalse(Dispute.objects.exists())

    def test_same_user_cannot_raise_duplicate_dispute(self):
        self.raise_dispute()
        self.raise_dispute()
        self.assertEqual(Dispute.objects.count(), 1)

    def test_dispute_requires_login(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])

    def test_dispute_after_window_is_rejected(self):
        old = timezone.now() - DISPUTE_WINDOW - timedelta(hours=1)
        Handover.objects.filter(pk=self.handover.pk).update(confirmed_at=old)
        self.raise_dispute()
        self.assertFalse(Dispute.objects.exists())
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, LostFoundItem.RESOLVED)

    def test_disputed_item_is_not_auto_resolved(self):
        self.raise_dispute()
        old = timezone.now() - DISPUTE_WINDOW - timedelta(days=1)
        Handover.objects.filter(pk=self.handover.pk).update(confirmed_at=old)
        self.client.get(reverse("lost_found:list"))
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, LostFoundItem.DISPUTED)

    def test_finder_can_respond_once(self):
        self.raise_dispute()
        dispute = Dispute.objects.get()
        respond = reverse("lost_found:dispute_respond", args=[dispute.pk])

        self.login("penemu")
        self.client.post(respond, {"response": "Dia membawa kuncinya dan tahu ciri-cirinya."})
        dispute.refresh_from_db()
        self.assertIn("kuncinya", dispute.finder_response)
        self.assertIsNotNone(dispute.finder_responded_at)

        self.client.post(respond, {"response": "Ubah jawaban."})
        dispute.refresh_from_db()
        self.assertIn("kuncinya", dispute.finder_response)

    def test_only_finder_can_respond(self):
        self.raise_dispute()
        dispute = Dispute.objects.get()
        self.login("penerima01")
        response = self.client.post(
            reverse("lost_found:dispute_respond", args=[dispute.pk]),
            {"response": "Saya yang berhak."},
        )
        self.assertEqual(response.status_code, 404)

    def test_claimant_cannot_see_recipient_identity(self):
        self.raise_dispute()
        response = self.client.get(reverse("lost_found:detail", args=[self.item.pk]))
        self.assertNotContains(response, "penerima01")

    def test_other_users_do_not_see_dispute_details(self):
        self.raise_dispute()
        stranger = User.objects.create_user("orangasing", password=self.PASSWORD)
        self.login("orangasing")
        response = self.client.get(reverse("lost_found:detail", args=[self.item.pk]))
        self.assertNotContains(response, "gantungan biru")
        self.assertNotContains(response, "081200000000")

    # -- keputusan admin ----------------------------------------------------

    def test_resolve_upheld_closes_item(self):
        self.raise_dispute()
        dispute = Dispute.objects.get()
        self.assertTrue(dispute.resolve(handover_valid=True))
        dispute.refresh_from_db()
        self.item.refresh_from_db()
        self.handover.refresh_from_db()
        self.assertEqual(dispute.status, Dispute.UPHELD)
        self.assertEqual(self.item.status, LostFoundItem.RESOLVED)
        self.assertEqual(self.handover.status, Handover.COMPLETED)

    def test_resolve_overturned_reopens_item(self):
        self.raise_dispute()
        dispute = Dispute.objects.get()
        self.assertTrue(dispute.resolve(handover_valid=False))
        dispute.refresh_from_db()
        self.item.refresh_from_db()
        self.handover.refresh_from_db()
        self.assertEqual(dispute.status, Dispute.OVERTURNED)
        self.assertEqual(self.item.status, LostFoundItem.OPEN)
        self.assertEqual(self.handover.status, Handover.VOIDED)
        # Laporan terbuka lagi dan bisa diubah, bukan terkunci.
        self.assertIsNone(self.item.current_handover)

    def test_resolve_closes_all_open_disputes_on_same_handover(self):
        self.raise_dispute()
        User.objects.create_user("klaimlain", password=self.PASSWORD)
        self.raise_dispute(username="klaimlain")
        first, second = Dispute.objects.order_by("pk")
        self.assertTrue(first.resolve(handover_valid=False))
        self.assertFalse(second.resolve(handover_valid=True))
        second.refresh_from_db()
        self.assertEqual(second.status, Dispute.OVERTURNED)
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, LostFoundItem.OPEN)