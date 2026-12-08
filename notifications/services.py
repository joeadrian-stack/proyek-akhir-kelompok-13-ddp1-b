import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.conf import settings
from django.utils import timezone
from dotenv import load_dotenv


class WhatsAppConfigurationError(Exception):
    """Raised when the local WhatsApp Cloud API settings are incomplete."""


class WhatsAppDeliveryError(Exception):
    """Raised when Meta does not accept a WhatsApp message."""


def send_reminder(reminder):
    """Send one approved WhatsApp template for a reminder."""
    load_dotenv(settings.BASE_DIR / ".env")

    access_token = os.getenv("WHATSAPP_ACCESS_TOKEN", "").strip()
    phone_number_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "").strip()
    api_version = os.getenv("WHATSAPP_API_VERSION", "").strip()
    template_name = os.getenv("WHATSAPP_TEMPLATE_NAME", "").strip()
    template_language = os.getenv("WHATSAPP_TEMPLATE_LANGUAGE", "").strip()

    missing = [
        name
        for name, value in (
            ("WHATSAPP_ACCESS_TOKEN", access_token),
            ("WHATSAPP_PHONE_NUMBER_ID", phone_number_id),
            ("WHATSAPP_API_VERSION", api_version),
            ("WHATSAPP_TEMPLATE_NAME", template_name),
            ("WHATSAPP_TEMPLATE_LANGUAGE", template_language),
        )
        if not value
    ]
    if missing:
        raise WhatsAppConfigurationError(
            "Pengaturan WhatsApp belum lengkap: " + ", ".join(missing)
        )
    if not re.fullmatch(r"v\d+\.\d+", api_version):
        raise WhatsAppConfigurationError(
            "WHATSAPP_API_VERSION harus berformat seperti vXX.X sesuai versi Meta yang dipakai."
        )

    recipient = re.sub(r"\D", "", reminder.phone_number)
    if not recipient:
        raise WhatsAppDeliveryError("Nomor tujuan tidak valid.")

    scheduled_time = timezone.localtime(reminder.remind_at).strftime("%d-%m-%Y %H:%M")
    payload = {
        "messaging_product": "whatsapp",
        "to": recipient,
        "type": "template",
        "template": {
            "name": template_name,
            "language": {"code": template_language},
            "components": [
                {
                    "type": "body",
                    "parameters": [
                        {"type": "text", "text": reminder.title},
                        {"type": "text", "text": scheduled_time},
                    ],
                }
            ],
        },
    }

    url = (
        f"https://graph.facebook.com/{api_version}/"
        f"{phone_number_id}/messages"
    )
    request = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=20) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        raise WhatsAppDeliveryError(
            f"WhatsApp menolak pesan (HTTP {error.code}). Periksa nomor, izin, dan template."
        ) from None
    except URLError:
        raise WhatsAppDeliveryError(
            "Tidak bisa terhubung ke WhatsApp. Periksa jaringan lalu coba lagi."
        ) from None
    except (TimeoutError, json.JSONDecodeError):
        raise WhatsAppDeliveryError(
            "WhatsApp tidak memberikan jawaban yang bisa dibaca. Periksa status pesan sebelum mencoba lagi."
        ) from None

    message_items = result.get("messages", [])
    if not message_items or not message_items[0].get("id"):
        raise WhatsAppDeliveryError(
            "WhatsApp tidak mengembalikan ID pesan. Periksa pengaturan template."
        )

    return message_items[0]["id"]
