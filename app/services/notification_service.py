"""Adminlarga bildirishnoma yuborish va murojaatni formatlash."""

from __future__ import annotations

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError

from app.database.models import Feedback, User
from app.utils.logger import get_logger
from app.utils.security import html, html_clip
from app.utils.timefmt import format_dt

logger = get_logger(__name__)

_ATTACHMENT_LABELS = {"photo": "🖼 Rasm", "document": "📄 Hujjat"}


def format_feedback_detail(feedback: Feedback, user: User) -> str:
    username = f"@{html(user.username)}" if user.username else "—"
    attachment = "—"
    if feedback.attachment_type:
        attachment = _ATTACHMENT_LABELS.get(feedback.attachment_type, feedback.attachment_type)

    return (
        f"<b>📨 Murojaat: {html(feedback.public_reference)}</b>\n\n"
        f"👤 <b>F.I.Sh:</b> {html(user.first_name)} {html(user.last_name or '')}\n"
        f"🔗 <b>Username:</b> {username}\n"
        f"🆔 <b>Telegram ID:</b> <code>{user.telegram_id}</code>\n"
        f"📞 <b>Telefon:</b> {html(user.phone_number)}\n\n"
        f"📂 <b>Kategoriya:</b> {feedback.category_label}\n"
        f"🕒 <b>Sana:</b> {format_dt(feedback.created_at)}\n"
        f"📌 <b>Holat:</b> {feedback.status_label}\n"
        f"📎 <b>Ilova:</b> {attachment}\n\n"
        f"📝 <b>Matn:</b>\n"
        f"{html_clip(feedback.message, 3000) or '<i>(matn kiritilmagan)</i>'}"
    )


async def _send_attachment(bot: Bot, chat_id: int, feedback: Feedback) -> None:
    if not feedback.attachment_file_id:
        return
    try:
        if feedback.attachment_type == "photo":
            await bot.send_photo(chat_id=chat_id, photo=feedback.attachment_file_id)
        elif feedback.attachment_type == "document":
            await bot.send_document(chat_id=chat_id, document=feedback.attachment_file_id)
    except TelegramAPIError as exc:  # pragma: no cover - tashqi API
        logger.warning("Ilovani yuborishda xatolik: %s", exc)


async def send_feedback_to_admins(
    bot: Bot, feedback: Feedback, user: User, admin_ids: list[int]
) -> None:
    """Yangi murojaatni barcha adminlarga yuboradi.

    Bitta admin uchun xatolik butun jarayonni to'xtatmaydi.
    """
    if not admin_ids:
        logger.warning("ADMIN_IDS bo'sh — murojaat hech kimga yuborilmadi (ref=%s)", feedback.public_reference)
        return

    text = format_feedback_detail(feedback, user)
    for admin_id in admin_ids:
        try:
            await bot.send_message(chat_id=admin_id, text=text)
            await _send_attachment(bot, admin_id, feedback)
        except TelegramAPIError as exc:  # pragma: no cover - tashqi API
            logger.error("Adminga (%s) yuborishda xatolik: %s", admin_id, exc)
        except Exception as exc:  # pragma: no cover - himoya
            logger.exception("Kutilmagan xatolik (admin=%s): %s", admin_id, exc)
