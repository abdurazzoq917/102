"""Umumiy menyu, yordam va zahira (fallback) handler."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import Message

from app.keyboards.user import BTN_HELP, main_menu_keyboard

router = Router(name="user_menu")

HELP_TEXT = (
    "ℹ️ <b>Yordam</b>\n\n"
    "Bu bot orqali siz maktabga oid quyidagi murojaatlarni yuborishingiz mumkin:\n"
    "🚨 <b>Muammo</b> — maktabda yuz berayotgan muammolar.\n"
    "🔎 <b>Kamchilik</b> — ta'lim jarayoni, sharoit yoki xizmatlardagi kamchiliklar.\n"
    "📢 <b>Shikoyat</b> — aniq vaziyat yoki hodisa bo'yicha shikoyat.\n\n"
    "📋 <b>Mening murojaatlarim</b> bo'limida o'z murojaatlaringiz holatini "
    "ko'rishingiz mumkin.\n\n"
    "Murojaatni matn, rasm yoki hujjat ko'rinishida yuborishingiz mumkin. "
    "Har bir murojaatga unikal raqam (masalan, FB-000001) beriladi.\n\n"
    "⚠️ Bu bot favqulodda xizmat emas."
)


@router.message(Command("menu"))
async def menu_command(message: Message) -> None:
    await message.answer("Bo'limni tanlang:", reply_markup=main_menu_keyboard())


@router.message(Command("help"))
@router.message(F.text == BTN_HELP)
async def help_handler(message: Message) -> None:
    await message.answer(HELP_TEXT, reply_markup=main_menu_keyboard())


@router.message(Command("id"))
async def id_handler(message: Message) -> None:
    if message.from_user is None:  # pragma: no cover
        return
    await message.answer(
        f"🆔 Sizning Telegram ID: <code>{message.from_user.id}</code>\n"
        "Bu raqam administratorlarga kerak bo'lishi mumkin."
    )


@router.message()
async def fallback(message: Message) -> None:
    await message.answer(
        "Iltimos, menyudan bo'lim tanlang yoki /help buyrug'ini yuboring.",
        reply_markup=main_menu_keyboard(),
    )
