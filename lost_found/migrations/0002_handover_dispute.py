import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("lost_found", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AlterField(
            model_name="lostfounditem",
            name="status",
            field=models.CharField(
                choices=[
                    ("open", "Aktif"),
                    ("handover", "Diserahkan"),
                    ("disputed", "Disengketakan"),
                    ("resolved", "Selesai"),
                ],
                default="open",
                max_length=10,
            ),
        ),
        migrations.CreateModel(
            name="Handover",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("place", models.CharField(max_length=150)),
                ("code", models.CharField(max_length=6)),
                ("code_expires_at", models.DateTimeField()),
                (
                    "failed_attempts",
                    models.PositiveSmallIntegerField(default=0),
                ),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("pending", "Menunggu konfirmasi"),
                            ("completed", "Selesai"),
                            ("voided", "Dibatalkan"),
                        ],
                        default="pending",
                        max_length=10,
                    ),
                ),
                (
                    "recipient_username",
                    models.CharField(blank=True, max_length=150),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "confirmed_at",
                    models.DateTimeField(blank=True, null=True),
                ),
                (
                    "item",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="handovers",
                        to="lost_found.lostfounditem",
                    ),
                ),
                (
                    "recipient",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="received_handovers",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "verbose_name": "serah terima",
                "verbose_name_plural": "serah terima",
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="Dispute",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("message", models.TextField()),
                ("contact", models.CharField(max_length=100)),
                ("finder_response", models.TextField(blank=True)),
                (
                    "finder_responded_at",
                    models.DateTimeField(blank=True, null=True),
                ),
                ("admin_note", models.TextField(blank=True)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("open", "Menunggu peninjauan"),
                            ("upheld", "Serah terima dinyatakan sah"),
                            ("overturned", "Serah terima dinyatakan tidak sah"),
                        ],
                        default="open",
                        max_length=12,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "resolved_at",
                    models.DateTimeField(blank=True, null=True),
                ),
                (
                    "handover",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="disputes",
                        to="lost_found.handover",
                    ),
                ),
                (
                    "raised_by",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="lost_found_disputes",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "verbose_name": "sengketa",
                "verbose_name_plural": "sengketa",
                "ordering": ["-created_at"],
            },
        ),
    ]