"""Murojaat yuborish (FSM) jarayoni."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database.models import CATEGORY_LABELS
from app.database.repositories import UserRepository
from app.keyboards.user import (
    BTN_CANCEL,
    CATEGORY_BUTTONS,
    cancel_keyboard,
    feedback_confirm_keyboard,
    main_menu_keyboard,
)
from app.services.feedback_service import FeedbackService
from app.services.notification_service import send_feedback_to_admins
from app.states.feedback import FeedbackStates
from app.utils.security import html_clip
from app.utils.validators import (
    ValidationError,
    validate_document_size,
    validate_feedback_message,
)

router = Router(name="feedback")

_ATTACHMENT_LABELS = {"photo": "🖼 Rasm", "document": "📄 Hujjat"}


def _preview_text(category: str, text: str, attachment_type: str | None) -> str:
    attachment = _ATTACHMENT_LABELS.get(attachment_type or "", "—")
    body = html_clip(text, 3200) if text else "<i>(matn kiritilmagan)</i>"
    return (
        "📝 <b>Murojaat ko'rinishi</b>\n\n"
        f"📂 <b>Kategoriya:</b> {CATEGORY_LABELS.get(category, category)}\n"
        f"📎 <b>Ilova:</b> {attachment}\n\n"
        f"📄 <b>Matn:</b>\n{body}\n\n"
        "Yuborishni tasdiqlaysizmi?"
    )


@router.message(F.text.in_(list(CATEGORY_BUTTONS.keys())))
async def choose_category(message: Message, state: FSMContext) -> None:
    category = CATEGORY_BUTTONS[message.text]
    await state.clear()
    await state.set_state(FeedbackStates.waiting_description)
    await state.update_data(
        category=category,
        message_text="",
        attachment_file_id=None,
        attachment_type=None,
        submitted=False,
    )

    label = CATEGORY_LABELS.get(category, category)
    await message.answer(
        f"Siz <b>{label}</b> bo'limini tanladingiz.\n\n"
        "Holatni iloji boricha batafsil tushuntirib yozing.\n"
        "Siz <b>matn</b>, <b>rasm</b> yoki <b>hujjat</b> yuborishingiz mumkin.\n\n"
        "Bekor qilish uchun pastdagi «❌ Bekor qilish» tugmasini bosing.",
        reply_markup=cancel_keyboard(),
    )


@router.message(StateFilter(FeedbackStates.waiting_description))
async def handle_description(
    message: Message, state: FSMContext, session: AsyncSession
) -> None:
    if message.text == BTN_CANCEL:
        await state.clear()
        await message.answer(
            "Murojaat bekor qilindi.", reply_markup=main_menu_keyboard()
        )
        return

    data = await state.get_data()
    category = data.get("category")
    if not category:
        await state.clear()
        await message.answer(
            "Murojaat jarayoni to'g'ri boshlanmagan. Iltimos, menyudan qaytadan tanlang.",
            reply_markup=main_menu_keyboard(),
        )
        return

    settings = get_settings()
    text = message.text or message.caption or ""
    attachment_file_id: str | None = None
    attachment_type: str | None = None

    if message.photo:
        attachment_file_id = message.photo[-1].file_id
        attachment_type = "photo"
    elif message.document:
        try:
            validate_document_size(message.document.file_size, settings.max_document_size_mb)
        except ValidationError as exc:
            await message.answer(str(exc), reply_markup=cancel_keyboard())
            return
        attachment_file_id = message.document.file_id
        attachment_type = "document"
    elif any(
        [
            message.voice,
            message.video,
            message.audio,
            message.video_note,
            message.sticker,
            message.animation,
        ]
    ):
        await message.answer(
            "Iltimos, faqat <b>matn</b>, <b>rasm</b> yoki <b>hujjat</b> yuboring.",
            reply_markup=cancel_keyboard(),
        )
        return
    elif message.text is None and message.caption is None:
        await message.answer(
            "Iltimos, murojaatni <b>matn</b>, <b>rasm</b> yoki <b>hujjat</b> "
            "ko'rinishida yuboring.",
            reply_markup=cancel_keyboard(),
        )
        return

    try:
        validated = validate_feedback_message(
            text,
            has_attachment=attachment_file_id is not None,
            max_length=settings.max_message_length,
        )
    except ValidationError as exc:
        await message.answer(str(exc), reply_markup=cancel_keyboard())
        return

    await state.update_data(
        message_text=validated,
        attachment_file_id=attachment_file_id,
        attachment_type=attachment_type,
    )
    await state.set_state(FeedbackStates.waiting_confirmation)

    await message.answer(
        _preview_text(category, validated, attachment_type),
        reply_markup=feedback_confirm_keyboard(),
    )


@router.callback_query(StateFilter(FeedbackStates.waiting_confirmation), F.data == "fb:confirm")
async def confirm_feedback(
    callback: CallbackQuery, state: FSMContext, session: AsyncSession
) -> None:
    data = await state.get_data()

    if data.get("submitted"):
        await callback.answer("Bu murojaat allaqachon yuborilgan.")
        return
    await state.update_data(submitted=True)

    category = data.get("category")
    text = data.get("message_text") or ""
    attachment_file_id = data.get("attachment_file_id")
    attachment_type = data.get("attachment_type")

    user = await UserRepository(session).get_by_telegram_id(callback.from_user.id)
    if user is None:
        await state.clear()
        await callback.answer()
        await callback.message.answer(
            "Xatolik: foydalanuvchi topilmadi. Iltimos, /start orqali qayta ro'yxatdan o'ting."
        )
        return

    try:
        feedback = await FeedbackService(session).create_feedback(
            user=user,
            category=category,
            text=text,
            attachment_file_id=attachment_file_id,
            attachment_type=attachment_type,
        )
        # Adminlarga xabar yuborishdan oldin bazaga saqlaymiz
        await session.commit()
    except ValidationError as exc:
        await state.set_state(FeedbackStates.waiting_description)
        await callback.answer()
        await callback.message.answer(
            f"❌ {exc}\n\nIltimos, murojaatni qaytadan yozing.",
            reply_markup=cancel_keyboard(),
        )
        return
    except Exception:  # pragma: no cover - DB xatolari
        await callback.answer()
        await callback.message.answer(
            "❌ Murojaatni saqlashda xatolik yuz berdi. Iltimos, birozdan so'ng "
            "qaytadan urinib ko'ring.",
            reply_markup=main_menu_keyboard(),
        )
        raise

    await state.clear()
    await callback.answer("Murojaat yuborildi ✅")
    try:
        await callback.message.edit_text(
            "✅ <b>Murojaatingiz muvaffaqiyatli qabul qilindi!</b>\n\n"
            f"Murojaat raqami: <b>{feedback.public_reference}</b>\n\n"
            "Murojaatingiz uchun rahmat. Uni faqat vakolatli administratorlar "
            "ko'rib chiqadi."
        )
    except Exception:  # pragma: no cover
        pass

    await callback.message.answer("Bo'limni tanlang:", reply_markup=main_menu_keyboard())

    # Adminlarga bildirishnoma (xatolik murojaatni yo'qotmaydi)
    await send_feedback_to_admins(
        callback.bot, feedback, user, get_settings().admin_id_list
    )


@router.callback_query(StateFilter(FeedbackStates.waiting_confirmation), F.data == "fb:edit")
async def edit_feedback(callback: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    category = data.get("category", "")
    await state.update_data(
        message_text="", attachment_file_id=None, attachment_type=None, submitted=False
    )
    await state.set_state(FeedbackStates.waiting_description)
    await callback.answer()
    label = CATEGORY_LABELS.get(category, category)
    try:
        await callback.message.edit_text(
            f"✏️ <b>{label}</b> uchun murojaatni qaytadan yozing.\n\n"
            "Matn, rasm yoki hujjat yuboring."
        )
    except Exception:  # pragma: no cover
        pass
    await callback.message.answer(
        "Murojaatni qaytadan yozing:", reply_markup=cancel_keyboard()
    )


@router.callback_query(StateFilter(FeedbackStates.waiting_confirmation), F.data == "fb:cancel")
async def cancel_feedback(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.answer("Bekor qilindi")
    try:
        await callback.message.edit_text("❌ Murojaat bekor qilindi.")
    except Exception:  # pragma: no cover
        pass
    await callback.message.answer("Bo'limni tanlang:", reply_markup=main_menu_keyboard())
