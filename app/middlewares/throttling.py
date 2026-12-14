"""Oddiy anti-spam (rate limiting) middleware'i."""

from __future__ import annotations

import time
from collections import defaultdict, deque
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

from app.utils.security import is_admin

_TOO_MANY = "Juda ko'p so'rov yubordiniz. Iltimos, biroz kutib turing."


class ThrottlingMiddleware(BaseMiddleware):
    def __init__(self, rate: int = 10, window: int = 10) -> None:
        self.rate = max(1, rate)
        self.window = max(1, window)
        self._hits: dict[int, deque[float]] = defaultdict(deque)

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tg_user = data.get("event_from_user")
        if tg_user is not None and not is_admin(tg_user.id, getattr(tg_user, "username", None)):
            if self._is_limited(tg_user.id):
                if isinstance(event, Message):
                    await event.answer(_TOO_MANY)
                elif isinstance(event, CallbackQuery):
                    await event.answer(_TOO_MANY, show_alert=True)
                return None
        return await handler(event, data)

    def _is_limited(self, user_id: int) -> bool:
        now = time.monotonic()
        bucket = self._hits[user_id]
        while bucket and now - bucket[0] > self.window:
            bucket.popleft()
        if len(bucket) >= self.rate:
            return True
        bucket.append(now)
        return False
