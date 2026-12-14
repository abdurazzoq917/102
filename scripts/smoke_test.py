"""Baza bilan tezkor smoke-test (ma'lumotlarni rollback qiladi).

Ishlatish:
    set PYTHONPATH=%CD%
    .venv\\Scripts\\python.exe scripts\\smoke_test.py
"""

from __future__ import annotations

import asyncio

from app.database.repositories import FeedbackRepository, UserRepository
from app.database.session import async_session_factory, dispose_engine


async def main() -> None:
    async with async_session_factory() as session:
        user = await UserRepository(session).create(
            telegram_id=999999999,
            first_name="Smoke",
            last_name="Test",
            username="smoke_test",
            phone_number="+998900000000",
        )
        feedback = await FeedbackRepository(session).create(
            user_id=user.id,
            category="muammo",
            message="smoke test",
            attachment_file_id=None,
            attachment_type=None,
        )
        print(f"OK: murojaat raqami = {feedback.public_reference}")
        # Hech qanday ma'lumot qoldirmaymiz
        await session.rollback()
    await dispose_engine()


if __name__ == "__main__":
    asyncio.run(main())
