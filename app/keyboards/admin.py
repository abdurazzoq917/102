"""Admin klaviaturalari."""

from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.database.models import Feedback, FeedbackStatus


def admin_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📊 Statistika", callback_data="adm:stats"),
                InlineKeyboardButton(text="📥 Barcha murojaatlar", callback_data="adm:all:0"),
            ],
            [
                InlineKeyboardButton(text="🆕 Yangi", callback_data="adm:new:0"),
                InlineKeyboardButton(
                    text="🔄 Ko'rib chiqilayotganlar", callback_data="adm:review:0"
                ),
            ],
            [
                InlineKeyboardButton(text="✅ Ko'rib chiqilganlar", callback_data="adm:done:0"),
                InlineKeyboardButton(text="👥 Foydalanuvchilar", callback_data="adm:users:0"),
            ],
            [
                InlineKeyboardButton(text="🔍 Qidiruv", callback_data="adm:search"),
                InlineKeyboardButton(text="📤 Hisobot (CSV)", callback_data="adm:export"),
            ],
        ]
    )


def back_to_admin_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Admin menyusi", callback_data="adm:menu")]
        ]
    )


def feedback_detail_keyboard(feedback: Feedback) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []

    status = feedback.status
    status_buttons: list[InlineKeyboardButton] = []
    if status != FeedbackStatus.YANGI.value:
        status_buttons.append(
            InlineKeyboardButton(text="🆕 Yangi", callback_data=f"adm:status:{feedback.id}:yangi")
        )
    if status != FeedbackStatus.KO_RIB_CHIQILMOQDA.value:
        status_buttons.append(
            InlineKeyboardButton(
                text="🔄 Ko'rib chiqilmoqda",
                callback_data=f"adm:status:{feedback.id}:ko_rib_chiqilmoqda",
            )
        )
    if status != FeedbackStatus.KO_RIB_CHIQILDI.value:
        status_buttons.append(
            InlineKeyboardButton(
                text="✅ Ko'rib chiqildi",
                callback_data=f"adm:status:{feedback.id}:ko_rib_chiqildi",
            )
        )
    if status_buttons:
        rows.append(status_buttons)

    rows.append(
        [
            InlineKeyboardButton(
                text="👤 Foydalanuvchi profili",
                callback_data=f"adm:profile:{feedback.user_id}",
            )
        ]
    )
    rows.append([InlineKeyboardButton(text="⬅️ Admin menyusi", callback_data="adm:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def feedback_list_keyboard(
    items: list[Feedback],
    *,
    prefix: str,
    page: int,
    total_pages: int,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for item in items:
        ref = item.public_reference or f"#{item.id}"
        emoji = {"muammo": "🚨", "kamchilik": "🔎", "shikoyat": "📢"}.get(item.category, "•")
        rows.append(
            [
                InlineKeyboardButton(
                    text=f"{emoji} {ref}",
                    callback_data=f"adm:view:{item.id}",
                )
            ]
        )

    nav: list[InlineKeyboardButton] = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="⬅️ Oldingi", callback_data=f"{prefix}:{page - 1}"))
    if page < total_pages - 1:
        nav.append(InlineKeyboardButton(text="Keyingi ➡️", callback_data=f"{prefix}:{page + 1}"))
    if nav:
        rows.append(nav)

    rows.append([InlineKeyboardButton(text="⬅️ Admin menyusi", callback_data="adm:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def users_list_keyboard(
    users: list[tuple[int, str]], *, page: int, total_pages: int
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    nav: list[InlineKeyboardButton] = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="⬅️ Oldingi", callback_data=f"adm:users:{page - 1}"))
    if page < total_pages - 1:
        nav.append(InlineKeyboardButton(text="Keyingi ➡️", callback_data=f"adm:users:{page + 1}"))
    if nav:
        rows.append(nav)
    rows.append([InlineKeyboardButton(text="⬅️ Admin menyusi", callback_data="adm:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)
