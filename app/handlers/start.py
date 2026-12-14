""" /start buyrug'i va birinchi tanishuv."""

from __future__ import annotations

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.repositories import UserRepository
from app.keyboards.registration import consent_keyboard
from app.keyboards.user import main_menu_keyboard
from app.utils.security import is_admin

router = Router(name="start")

WELCOME_TEXT = (
    "Assalomu alaykum!\n\n"
    "<b>FEEDBACK BOT</b> tizimiga xush kelibsiz.\n\n"
    "Ushbu bot maktabdagi muammolar, kamchiliklar va shikoyatlarni "
    "qabul qilish uchun yaratilgan.\n\n"
    "Ro'yxatdan o'tish orqali siz murojaat yuborishingiz mumkin."
)

PRIVACY_TEXT = (
    "🔒 <b>Maxfiylik va shaxsiy ma'lumotlar</b>\n\n"
    "• <b>Telefon raqami nima uchun kerak?</b> Murojaatni tasdiqlash va "
    "zarur bo'lsa siz bilan bog'lanish uchun.\n"
    "• <b>Kim ko'radi?</b> Shaxsiy ma'lumotlaringizni faqat vakolatli maktab "
    "administratorlari ko'ra oladi.\n"
    "• <b>Qanday qayta ishlanadi?</b> Murojaatlar administratorlarga yuboriladi "
    "va ko'rib chiqiladi.\n"
    "• <b>Boshqalar ko'radimi?</b> Yo'q. Boshqa foydalanuvchilar sizning "
    "shaxsingizni va murojaatlaringizni ko'ra olmaydi.\n"
    "• <b>Saqlash va o'chirish:</b> ma'lumotlar tizimda saqlanadi. O'chirishni "
    "so'rash uchun administratorga murojaat qiling.\n\n"
    "⚠️ Diqqat: bu bot favqulodda (emergency) xizmat emas. Xavfli holatlarda "
    "ishonchli kattalar yoki tegishli idoraga murojaat qiling.\n\n"
    "Davom etish uchun maxfiylik siyosatini qabul qiling."
)


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, session: AsyncSession) -> None:
    await state.clear()
    user = await UserRepository(session).get_by_telegram_id(message.from_user.id)

    if user is not None and user.is_active:
        await message.answer(
            f"Assalomu alaykum, <b>{_safe(message.from_user.first_name)}</b>!\n\n"
            "Bo'limni tanlang:",
            reply_markup=main_menu_keyboard(),
        )
        if is_admin(message.from_user.id, message.from_user.username):
            await message.answer("🛠 Admin panel: /admin")
        return

    await message.answer(WELCOME_TEXT)
    await message.answer(PRIVACY_TEXT, reply_markup=consent_keyboard())


def _safe(value: str | None) -> str:
    from app.utils.security import html

    return html(value)
