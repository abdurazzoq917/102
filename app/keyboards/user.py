"""Foydalanuvchi klaviaturalari."""

from __future__ import annotations

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from app.database.models import FeedbackCategory

# Tugma matnlari (handlerlarda ham ishlatiladi)
BTN_MUAMMO = "🚨 Muammo bildirish"
BTN_KAMCHILIK = "🔎 Kamchilik bildirish"
BTN_SHIKOYAT = "📢 Shikoyat yuborish"
BTN_MY_FEEDBACK = "📋 Mening murojaatlarim"
BTN_HELP = "ℹ️ Yordam"
BTN_CANCEL = "❌ Bekor qilish"

CATEGORY_BUTTONS: dict[str, str] = {
    BTN_MUAMMO: FeedbackCategory.MUAMMO.value,
    BTN_KAMCHILIK: FeedbackCategory.KAMCHILIK.value,
    BTN_SHIKOYAT: FeedbackCategory.SHIKOYAT.value,
}


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_MUAMMO), KeyboardButton(text=BTN_KAMCHILIK)],
            [KeyboardButton(text=BTN_SHIKOYAT), KeyboardButton(text=BTN_MY_FEEDBACK)],
            [KeyboardButton(text=BTN_HELP)],
        ],
        resize_keyboard=True,
        input_field_placeholder="Bo'limni tanlang…",
    )


def cancel_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=BTN_CANCEL)]],
        resize_keyboard=True,
        input_field_placeholder="Murojaatni yozing yoki bekor qiling…",
    )


def feedback_confirm_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Yuborish", callback_data="fb:confirm")],
            [
                InlineKeyboardButton(text="✏️ Tahrirlash", callback_data="fb:edit"),
                InlineKeyboardButton(text="❌ Bekor qilish", callback_data="fb:cancel"),
            ],
        ]
    )
