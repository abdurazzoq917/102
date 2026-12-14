"""«Mening murojaatlarim» bo'limi."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.repositories import FeedbackRepository
from app.keyboards.user import BTN_MY_FEEDBACK, main_menu_keyboard
from app.utils.timefmt import format_dt

router = Router(name="history")

MAX_ITEMS = 50


@router.message(F.text == BTN_MY_FEEDBACK)
async def my_feedback(message: Message, session: AsyncSession) -> None:
    user = await _get_user(message, session)
    if user is None:
        return

    items = await FeedbackRepository(session).list_by_user(user.id)
    if not items:
        await message.answer(
            "📭 Sizda hali murojaat yo'q.\n\n"
            "Murojaat yuborish uchun menyudan bo'lim tanlang.",
            reply_markup=main_menu_keyboard(),
        )
        return

    lines = ["📋 <b>Mening murojaatlarim</b>\n"]
    for fb in items[:MAX_ITEMS]:
        lines.append(
            f"<b>{fb.public_reference}</b> — {fb.category_label}\n"
            f"🕒 {format_dt(fb.created_at)}\n"
            f"📌 {fb.status_label}\n"
        )
    if len(items) > MAX_ITEMS:
        lines.append(f"… va yana {len(items) - MAX_ITEMS} ta murojaat.")

    await message.answer("\n".join(lines), reply_markup=main_menu_keyboard())


async def _get_user(message: Message, session: AsyncSession):
    from app.database.repositories import UserRepository

    if message.from_user is None:  # pragma: no cover
        return None
    return await UserRepository(session).get_by_telegram_id(message.from_user.id)
