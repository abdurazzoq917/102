"""Bot tokenini tekshirish: getMe."""

from __future__ import annotations

import asyncio

from aiogram import Bot

from app.config import get_settings


async def main() -> None:
    bot = Bot(token=get_settings().bot_token)
    try:
        me = await bot.get_me()
        print(f"BOT_OK id={me.id} username=@{me.username} name={me.first_name}")
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
