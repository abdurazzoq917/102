"""CSV hisobot eksporti."""

from __future__ import annotations

import csv
import io

from app.database.models import Feedback
from app.utils.timefmt import format_dt

CSV_HEADERS = [
    "Murojaat raqami",
    "Kategoriya",
    "Holat",
    "Sana",
    "F.I.Sh",
    "Username",
    "Telegram ID",
    "Telefon",
    "Matn",
    "Ilova turi",
    "Ilova file_id",
]


def build_feedback_csv(feedbacks: list[Feedback]) -> bytes:
    """Murojaatlarni Excel bilan mos CSV (UTF-8 BOM) ko'rinishida qaytaradi."""
    buffer = io.StringIO()
    buffer.write("\ufeff")  # Excel uchun BOM
    writer = csv.writer(buffer, delimiter=";", quoting=csv.QUOTE_MINIMAL)
    writer.writerow(CSV_HEADERS)

    for fb in feedbacks:
        user = fb.user
        writer.writerow(
            [
                fb.public_reference or "",
                fb.category,
                fb.status,
                format_dt(fb.created_at),
                f"{user.first_name} {user.last_name or ''}".strip() if user else "",
                (user.username or "") if user else "",
                user.telegram_id if user else "",
                user.phone_number if user else "",
                (fb.message or "").replace("\r\n", " ").replace("\n", " "),
                fb.attachment_type or "",
                fb.attachment_file_id or "",
            ]
        )

    return buffer.getvalue().encode("utf-8")
