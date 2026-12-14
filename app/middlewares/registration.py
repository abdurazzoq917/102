"""Ro'yxatdan o'tganlikni tekshirish middleware'i."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

from app.database.repositories import UserRepository
from app.utils.security import is_admin

_NOT_REGISTERED_TEXT = (
    "Iltimos, avval /start buyrug'i orqali ro'yxatdan o'ting."
)


class RegistrationMiddleware(BaseMiddleware):
    """Ro'yxatdan o'tmagan foydalanuvchilarni asosiy funksiyalardan to'sadi."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tg_user = data.get("event_from_user")
        if tg_user is None:
            return await handler(event, data)

        # Admin paneliga faqat adminlar kira oladi (ro'yxatdan o'tmasa ham)
        if is_admin(tg_user.id, getattr(tg_user, "username", None)) and self._is_admin_event(event):
            return await handler(event, data)

        # Ro'yxatdan o'tish bosqichidagi harakatlarga ruxsat
        if self._is_registration_event(event, data):
            return await handler(event, data)

        session = data.get("session")
        existing = None
        if session is not None:
            existing = await UserRepository(session).get_by_telegram_id(tg_user.id)

        if existing is not None and existing.is_active:
            data["db_user"] = existing
            return await handler(event, data)

        # Ro'yxatdan o'tmagan — rad etish
        if isinstance(event, Message):
            await event.answer(_NOT_REGISTERED_TEXT)
        elif isinstance(event, CallbackQuery):
            await event.answer(_NOT_REGISTERED_TEXT, show_alert=True)
        return None

    @staticmethod
    def _is_admin_event(event: TelegramObject) -> bool:
        if isinstance(event, Message) and event.text:
            return event.text.startswith("/admin")
        if isinstance(event, CallbackQuery) and event.data:
            return event.data.startswith("adm:")
        return False

    @staticmethod
    def _is_registration_event(event: TelegramObject, data: dict[str, Any]) -> bool:
        if isinstance(event, Message):
            if event.text and event.text.startswith("/start"):
                return True
            if event.text and event.text.startswith("/admin"):
                # Handler o'zi admin huquqini tekshiradi
                return True
            if event.contact is not None:
                return True
        if isinstance(event, CallbackQuery) and event.data:
            if event.data.startswith("consent:"):
                return True
        raw_state = data.get("raw_state") or ""
        return raw_state.startswith("RegistrationStates")
