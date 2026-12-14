"""Botni ishga tushirish nuqtasi."""

from __future__ import annotations

import asyncio

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import ErrorEvent

from app.config import Settings, get_settings
from app.database.repositories import AdminRepository
from app.database.session import async_session_factory, dispose_engine
from app.handlers import register_handlers
from app.middlewares.database import DatabaseMiddleware
from app.middlewares.registration import RegistrationMiddleware
from app.middlewares.throttling import ThrottlingMiddleware
from app.utils.logger import get_logger, setup_logging

logger = get_logger(__name__)


def build_storage(settings: Settings):  # noqa: ANN201
    if settings.redis_url:
        try:
            from aiogram.fsm.storage.redis import RedisStorage

            logger.info("Redis FSM storage ishlatilmoqda.")
            return RedisStorage.from_url(settings.redis_url)
        except Exception as exc:  # pragma: no cover - ixtiyoriy
            logger.warning("Redis ishlamadi (%s). Xotira storage ishlatiladi.", exc)
    return MemoryStorage()


def create_dispatcher(settings: Settings) -> Dispatcher:
    dp = Dispatcher(storage=build_storage(settings))

    # Har bir update uchun DB sessiyasi
    dp.update.outer_middleware(DatabaseMiddleware())

    # Ro'yxatdan o'tishni tekshirish
    dp.message.middleware(RegistrationMiddleware())
    dp.callback_query.middleware(RegistrationMiddleware())

    # Anti-spam
    dp.message.middleware(
        ThrottlingMiddleware(settings.throttle_rate, settings.throttle_window_seconds)
    )
    dp.callback_query.middleware(
        ThrottlingMiddleware(settings.throttle_rate, settings.throttle_window_seconds)
    )

    register_handlers(dp)

    @dp.errors()
    async def on_error(event: ErrorEvent) -> bool:
        logger.error(
            "Update'ni qayta ishlashda xatolik: %s", event.exception, exc_info=event.exception
        )
        return True

    return dp


async def ensure_admins(settings: Settings) -> None:
    admin_ids = settings.admin_id_list
    if not admin_ids:
        logger.warning(
            "ADMIN_IDS bo'sh — admin panelga hech kim kira olmaydi. .env faylga qo'shing."
        )
        return
    try:
        async with async_session_factory() as session:
            await AdminRepository(session).ensure_admins(admin_ids)
            await session.commit()
        logger.info("Adminlar sinxronlashtirildi: %s", admin_ids)
    except Exception as exc:  # pragma: no cover - migratsiya qilinmagan bo'lishi mumkin
        logger.error("Adminlarni sinxronlashtirishda xatolik: %s", exc)


async def main() -> None:
    setup_logging()
    settings = get_settings()

    if not settings.bot_token:
        logger.error(
            "BOT_TOKEN bo'sh. Iltimos, .env fayliga Telegram bot tokenini kiriting "
            "(BotFather'dan olinadi)."
        )
        raise SystemExit(1)

    logger.info("Ma'lumotlar bazasi: %s", settings.db_safe_url)
    await ensure_admins(settings)

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = create_dispatcher(settings)

    logger.info("FEEDBACK BOT ishga tushmoqda (polling)…")
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()
        await dispose_engine()
        logger.info("Bot to'xtatildi.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass
