import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="LostFoundItem",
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
                (
                    "kind",
                    models.CharField(
                        choices=[("lost", "Hilang"), ("found", "Ditemukan")],
                        max_length=10,
                    ),
                ),
                ("title", models.CharField(max_length=120)),
                (
                    "category",
                    models.CharField(
                        choices=[
                            ("electronics", "Elektronik"),
                            ("documents", "Dokumen & kartu"),
                            ("bags", "Tas & dompet"),
                            ("keys", "Kunci"),
                            ("clothing", "Pakaian & aksesori"),
                            ("stationery", "Buku & alat tulis"),
                            ("other", "Lainnya"),
                        ],
                        default="other",
                        max_length=20,
                    ),
                ),
                ("description", models.TextField()),
                ("location", models.CharField(max_length=150)),
                ("event_date", models.DateField()),
                (
                    "image",
                    models.ImageField(blank=True, upload_to="lost_found/"),
                ),
                ("contact", models.CharField(max_length=100)),
                (
                    "status",
                    models.CharField(
                        choices=[("open", "Aktif"), ("resolved", "Selesai")],
                        default="open",
                        max_length=10,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "reporter",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="lost_found_items",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "verbose_name": "barang lost & found",
                "verbose_name_plural": "barang lost & found",
                "ordering": ["-created_at"],
            },
        ),
    ]