import time

from django.core.management.base import BaseCommand, CommandError

from notifications.dispatcher import process_due_reminders


class Command(BaseCommand):
    help = "Kirim pengingat WhatsApp yang sudah waktunya."

    def add_arguments(self, parser):
        parser.add_argument(
            "--watch",
            action="store_true",
            help="Terus periksa jadwal secara berkala sampai proses dihentikan.",
        )
        parser.add_argument(
            "--interval",
            type=int,
            default=30,
            help="Jarak pemeriksaan dalam detik saat memakai --watch (default: 30).",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Hanya menghitung pengingat jatuh tempo; tidak mengirim atau mengubah status.",
        )

    def handle(self, *args, **options):
        interval = options["interval"]
        if interval < 5:
            raise CommandError("--interval minimal 5 detik.")

        while True:
            summary = process_due_reminders(dry_run=options["dry_run"])
            if options["dry_run"]:
                self.stdout.write(
                    f"Dry run: {summary['due']} pengingat sudah jatuh tempo; tidak ada pesan dikirim."
                )
            else:
                self.stdout.write(
                    "Pemeriksaan selesai: "
                    f"{summary['sent']} terkirim, {summary['failed']} gagal, "
                    f"{summary['skipped']} dilewati."
                )

            if not options["watch"]:
                break

            time.sleep(interval)
