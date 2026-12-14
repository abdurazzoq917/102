"""Administrator paneli (faqat ADMIN_IDS uchun)."""

from __future__ import annotations

from datetime import datetime
from math import ceil

from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database.repositories import FeedbackRepository, UserRepository
from app.keyboards.admin import (
    admin_menu_keyboard,
    back_to_admin_keyboard,
    feedback_detail_keyboard,
    feedback_list_keyboard,
    users_list_keyboard,
)
from app.services.admin_service import AdminService
from app.services.export_service import build_feedback_csv
from app.services.notification_service import format_feedback_detail
from app.states.admin import AdminStates
from app.utils.security import html, is_admin
from app.utils.timefmt import format_dt

router = Router(name="admin")

_LIST_TITLES = {
    "all": "📥 Barcha murojaatlar",
    "new": "🆕 Yangi murojaatlar",
    "review": "🔄 Ko'rib chiqilayotganlar",
    "done": "✅ Ko'rib chiqilganlar",
}
_STATUS_MAP: dict[str, str | None] = {
    "all": None,
    "new": "yangi",
    "review": "ko_rib_chiqilmoqda",
    "done": "ko_rib_chiqildi",
}


async def _deny(callback: CallbackQuery) -> None:
    await callback.answer("⛔️ Sizda admin huquqi yo'q.", show_alert=True)


@router.message(Command("admin"))
async def admin_panel(message: Message, state: FSMContext) -> None:
    if not is_admin(message.from_user.id, message.from_user.username):
        await message.answer("⛔️ Sizda admin huquqi yo'q.")
        return
    await state.clear()
    await message.answer(
        "🛠 <b>Admin panel</b>\n\nBo'limni tanlang:",
        reply_markup=admin_menu_keyboard(),
    )


@router.callback_query(F.data == "adm:menu")
async def admin_menu(callback: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(callback.from_user.id, callback.from_user.username):
        await _deny(callback)
        return
    await state.clear()
    await callback.answer()
    await callback.message.edit_text(
        "🛠 <b>Admin panel</b>\n\nBo'limni tanlang:",
        reply_markup=admin_menu_keyboard(),
    )


@router.callback_query(F.data == "adm:stats")
async def admin_stats(callback: CallbackQuery, session: AsyncSession) -> None:
    if not is_admin(callback.from_user.id, callback.from_user.username):
        await _deny(callback)
        return
    stats = await AdminService(session).statistics()
    cats = stats["categories"]
    text = (
        "<b>📊 Statistika</b>\n\n"
        f"👥 Foydalanuvchilar: <b>{stats['total_users']}</b>\n"
        f"📨 Jami murojaatlar: <b>{stats['total_feedback']}</b>\n\n"
        "<b>Holat bo'yicha:</b>\n"
        f"🆕 Yangi: {stats['new']}\n"
        f"🔄 Ko'rib chiqilayotgan: {stats['in_review']}\n"
        f"✅ Ko'rib chiqilgan: {stats['reviewed']}\n\n"
        "<b>Kategoriya bo'yicha:</b>\n"
        f"🚨 Muammo: {cats.get('muammo', 0)}\n"
        f"🔎 Kamchilik: {cats.get('kamchilik', 0)}\n"
        f"📢 Shikoyat: {cats.get('shikoyat', 0)}"
    )
    await callback.answer()
    await callback.message.edit_text(text, reply_markup=back_to_admin_keyboard())


@router.callback_query(
    F.data.startswith("adm:all:")
    | F.data.startswith("adm:new:")
    | F.data.startswith("adm:review:")
    | F.data.startswith("adm:done:")
)
async def admin_feedback_list(callback: CallbackQuery, session: AsyncSession) -> None:
    if not is_admin(callback.from_user.id, callback.from_user.username):
        await _deny(callback)
        return

    parts = callback.data.split(":")
    kind = parts[1]
    try:
        page = max(0, int(parts[2]))
    except (IndexError, ValueError):
        page = 0

    status = _STATUS_MAP.get(kind)
    repo = FeedbackRepository(session)
    page_size = get_settings().feedback_page_size
    total = await repo.count(status=status)
    pages = max(1, ceil(total / page_size))
    page = min(page, pages - 1)

    items = await repo.list_paginated(
        offset=page * page_size, limit=page_size, status=status
    )

    title = _LIST_TITLES.get(kind, "Murojaatlar")
    text = f"<b>{title}</b>\nJami: {total} ta\nSahifa: {page + 1}/{pages}"
    if not items:
        text += "\n\n<i>Hozircha bo'sh.</i>"

    await callback.answer()
    await callback.message.edit_text(
        text,
        reply_markup=feedback_list_keyboard(
            items, prefix=f"adm:{kind}", page=page, total_pages=pages
        ),
    )


@router.callback_query(F.data.startswith("adm:view:"))
async def admin_view_feedback(callback: CallbackQuery, session: AsyncSession) -> None:
    if not is_admin(callback.from_user.id, callback.from_user.username):
        await _deny(callback)
        return
    try:
        feedback_id = int(callback.data.split(":")[2])
    except (IndexError, ValueError):
        await callback.answer("Noto'g'ri so'rov.", show_alert=True)
        return

    feedback = await FeedbackRepository(session).get_by_id(feedback_id)
    if feedback is None:
        await callback.answer("Murojaat topilmadi.", show_alert=True)
        return

    await callback.answer()
    await callback.message.edit_text(
        format_feedback_detail(feedback, feedback.user),
        reply_markup=feedback_detail_keyboard(feedback),
    )

    # Ilovani alohida yuboramiz
    if feedback.attachment_file_id:
        try:
            if feedback.attachment_type == "photo":
                await callback.bot.send_photo(
                    callback.message.chat.id, feedback.attachment_file_id
                )
            elif feedback.attachment_type == "document":
                await callback.bot.send_document(
                    callback.message.chat.id, feedback.attachment_file_id
                )
        except Exception:  # pragma: no cover
            pass


@router.callback_query(F.data.startswith("adm:status:"))
async def admin_change_status(callback: CallbackQuery, session: AsyncSession) -> None:
    if not is_admin(callback.from_user.id, callback.from_user.username):
        await _deny(callback)
        return
    try:
        _, _, raw_id, status = callback.data.split(":")
        feedback_id = int(raw_id)
    except (IndexError, ValueError):
        await callback.answer("Noto'g'ri so'rov.", show_alert=True)
        return

    feedback = await FeedbackRepository(session).get_by_id(feedback_id)
    if feedback is None:
        await callback.answer("Murojaat topilmadi.", show_alert=True)
        return

    try:
        await AdminService(session).set_status(
            admin_id=callback.from_user.id, feedback=feedback, status=status
        )
    except ValueError as exc:
        await callback.answer(str(exc), show_alert=True)
        return

    await callback.answer("Holat yangilandi ✅")
    await callback.message.edit_text(
        format_feedback_detail(feedback, feedback.user),
        reply_markup=feedback_detail_keyboard(feedback),
    )


@router.callback_query(F.data.startswith("adm:profile:"))
async def admin_user_profile(callback: CallbackQuery, session: AsyncSession) -> None:
    if not is_admin(callback.from_user.id, callback.from_user.username):
        await _deny(callback)
        return
    try:
        user_id = int(callback.data.split(":")[2])
    except (IndexError, ValueError):
        await callback.answer("Noto'g'ri so'rov.", show_alert=True)
        return

    user = await UserRepository(session).get_by_id(user_id)
    if user is None:
        await callback.answer("Foydalanuvchi topilmadi.", show_alert=True)
        return

    count = len(await FeedbackRepository(session).list_by_user(user.id))
    full_name = f"{user.first_name} {user.last_name or ''}".strip()
    username = f"@{html(user.username)}" if user.username else "—"
    active_label = "Ha" if user.is_active else "Yo'q"
    text = (
        "👤 <b>Foydalanuvchi profili</b>\n\n"
        f"F.I.Sh: <b>{html(full_name)}</b>\n"
        f"Username: {username}\n"
        f"Telegram ID: <code>{user.telegram_id}</code>\n"
        f"Telefon: {html(user.phone_number)}\n"
        f"Ro'yxatdan o'tgan: {format_dt(user.registered_at)}\n"
        f"Faol: {active_label}\n"
        f"Murojaatlar soni: {count}"
    )
    await callback.answer()
    await callback.message.edit_text(text, reply_markup=back_to_admin_keyboard())


@router.callback_query(F.data.startswith("adm:users:"))
async def admin_users_list(callback: CallbackQuery, session: AsyncSession) -> None:
    if not is_admin(callback.from_user.id, callback.from_user.username):
        await _deny(callback)
        return
    try:
        page = max(0, int(callback.data.split(":")[2]))
    except (IndexError, ValueError):
        page = 0

    repo = UserRepository(session)
    page_size = get_settings().feedback_page_size
    total = await repo.count()
    pages = max(1, ceil(total / page_size))
    page = min(page, pages - 1)
    users = await repo.list_paginated(offset=page * page_size, limit=page_size)

    lines = [f"👥 <b>Foydalanuvchilar</b> — {total} ta", f"Sahifa: {page + 1}/{pages}", ""]
    if not users:
        lines.append("<i>Hozircha foydalanuvchi yo'q.</i>")
    for user in users:
        full_name = f"{user.first_name} {user.last_name or ''}".strip()
        username = f" (@{user.username})" if user.username else ""
        lines.append(f"• {html(full_name)}{html(username)} — <code>{user.telegram_id}</code>")

    await callback.answer()
    await callback.message.edit_text(
        "\n".join(lines),
        reply_markup=users_list_keyboard(
            [(u.id, u.first_name) for u in users], page=page, total_pages=pages
        ),
    )


@router.callback_query(F.data == "adm:search")
async def admin_search_start(callback: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(callback.from_user.id, callback.from_user.username):
        await _deny(callback)
        return
    await state.set_state(AdminStates.waiting_search)
    await callback.answer()
    await callback.message.edit_text(
        "🔍 <b>Qidiruv</b>\n\n"
        "Murojaat raqami (masalan, FB-000001), telefon raqami yoki ism bo'yicha "
        "qidiruv matnini yuboring.\n\n"
        "Bekor qilish uchun /admin buyrug'ini yuboring.",
        reply_markup=back_to_admin_keyboard(),
    )


@router.message(StateFilter(AdminStates.waiting_search), F.text)
async def admin_search_execute(message: Message, state: FSMContext, session: AsyncSession) -> None:
    if not is_admin(message.from_user.id, message.from_user.username):
        await state.clear()
        await message.answer("⛔️ Sizda admin huquqi yo'q.")
        return

    query = (message.text or "").strip()
    await state.clear()
    results = await FeedbackRepository(session).search(query)

    if not results:
        await message.answer(
            "🔍 <b>Natija topilmadi.</b>\n\nBoshqa so'z bilan urinib ko'ring.",
            reply_markup=back_to_admin_keyboard(),
        )
        return

    await message.answer(
        f"🔍 <b>Qidiruv natijalari</b>: {len(results)} ta",
        reply_markup=feedback_list_keyboard(
            results[:20], prefix="adm:searchres", page=0, total_pages=1
        ),
    )


@router.callback_query(F.data == "adm:export")
async def admin_export(callback: CallbackQuery, session: AsyncSession) -> None:
    if not is_admin(callback.from_user.id, callback.from_user.username):
        await _deny(callback)
        return

    await callback.answer("Hisobot tayyorlanmoqda…")
    feedbacks = await FeedbackRepository(session).list_for_export()
    data = build_feedback_csv(feedbacks)
    filename = f"feedback_report_{datetime.now():%Y%m%d_%H%M}.csv"

    await callback.bot.send_document(
        chat_id=callback.message.chat.id,
        document=BufferedInputFile(data, filename=filename),
        caption=f"📤 Hisobot: {len(feedbacks)} ta murojaat",
    )
