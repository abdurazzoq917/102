"""Ro'yxatdan o'tish biznes-logikasi."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database.models import User
from app.database.repositories import ConsentRepository, UserRepository


class RegistrationService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)
        self.consents = ConsentRepository(session)
        self.policy_version = get_settings().policy_version

    async def get_user(self, telegram_id: int) -> User | None:
        return await self.users.get_by_telegram_id(telegram_id)

    async def register(
        self,
        *,
        telegram_id: int,
        first_name: str,
        last_name: str | None,
        username: str | None,
        phone_number: str,
    ) -> User:
        """Foydalanuvchini ro'yxatdan o'tkazadi (yoki profilni yangilaydi)."""
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            user = await self.users.create(
                telegram_id=telegram_id,
                first_name=first_name,
                last_name=last_name,
                username=username,
                phone_number=phone_number,
            )
        else:
            await self.users.update_profile(
                user, first_name=first_name, last_name=last_name, username=username
            )

        if not await self.consents.has_consent(user.id, self.policy_version):
            await self.consents.create(user_id=user.id, policy_version=self.policy_version)

        await self.session.flush()
        return user
