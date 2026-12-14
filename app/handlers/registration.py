"""Ro'yxatdan o'tish: rozilik va telefon raqamni tasdiqlash."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove
from sqlalchemy.ext.asyncio import AsyncSession

from app.keyboards.registration import contact_keyboard
from app.keyboards.user import BTN_CANCEL, main_menu_keyboard
from app.services.registration_service import RegistrationService
from app.states.registration import RegistrationStates
from app.utils.security import is_admin
from app.utils.validators import ValidationError, normalize_phone

router = Router(name="registration")


@router.callback_query(F.data == "consent:accept")
async def consent_accept(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except Exception:  # pragma: no cover - xabar o'zgargan bo'lishi mumkin
        pass

    await state.set_state(RegistrationStates.waiting_contact)
    await callback.message.answer(
        "Rahmat! Endi telefon raqamingizni ulashing.\n\n"
        "Pastdagi <b>«📱 Telefon raqamni ulashish»</b> tugmasini bosing. "
        "Bu sizning Telegram hisobingizga bog'langan raqamni tasdiqlaydi.",
        reply_markup=contact_keyboard(),
    )


@router.callback_query(F.data == "consent:reject")
async def consent_reject(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.answer()
    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except Exception:  # pragma: no cover
        pass
    await callback.message.answer(
        "Rozilik berilmadi. Afsuski, roziliksiz ro'yxatdan o'tish va murojaat "
        "yuborish mumkin emas.\n\nQaytadan boshlash uchun /start buyrug'ini yuboring.",
        reply_markup=ReplyKeyboardRemove(),
    )


@router.message(StateFilter(RegistrationStates.waiting_contact), F.contact)
async def handle_contact(
    message: Message, state: FSMContext, session: AsyncSession
) -> None:
    contact = message.contact
    if contact is None:  # pragma: no cover
        return

    # Kontakt aynan shu foydalanuvchiga tegishli ekanini tekshirish
    if contact.user_id is None or contact.user_id != message.from_user.id:
        await message.answer(
            "❌ Bu kontakt sizning Telegram hisobingizga tegishli emas.\n\n"
            "Iltimos, pastdagi tugma orqali <b>o'zingizning</b> raqamingizni ulashing.",
            reply_markup=contact_keyboard(),
        )
        return

    try:
        phone = normalize_phone(contact.phone_number)
    except ValidationError as exc:
        await message.answer(
            f"❌ {exc}\n\nIltimos, telefon raqamni qaytadan ulashing.",
            reply_markup=contact_keyboard(),
        )
        return

    tg_user = message.from_user
    service = RegistrationService(session)
    await service.register(
        telegram_id=tg_user.id,
        first_name=tg_user.first_name or "Foydalanuvchi",
        last_name=tg_user.last_name,
        username=tg_user.username,
        phone_number=phone,
    )

    await state.clear()
    await message.answer(
        "✅ <b>Ro'yxatdan o'tish muvaffaqiyatli yakunlandi!</b>\n\n"
        "Endi murojaat yuborishingiz mumkin. Bo'limni tanlang:",
        reply_markup=main_menu_keyboard(),
    )
    if is_admin(tg_user.id, tg_user.username):
        await message.answer("🛠 Admin panel: /admin")


@router.message(StateFilter(RegistrationStates.waiting_contact))
async def handle_wrong_contact(message: Message, state: FSMContext) -> None:
    if message.text == BTN_CANCEL:
        await state.clear()
        await message.answer(
            "Ro'yxatdan o'tish bekor qilindi. Qaytadan boshlash uchun /start yuboring.",
            reply_markup=ReplyKeyboardRemove(),
        )
        return

    await message.answer(
        "Iltimos, telefon raqamingizni pastdagi <b>«📱 Telefon raqamni ulashish»</b> "
        "tugmasi orqali ulashing.\n\n"
        "Qo'lda yozilgan raqamlar tasdiqlangan hisoblanmaydi.",
        reply_markup=contact_keyboard(),
    )
