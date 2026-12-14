"""Ma'lumotlar bazasi bilan ishlash uchun repozitoriylar."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database.models import (
    ActivityLog,
    Admin,
    Consent,
    Feedback,
    FeedbackStatus,
    User,
    utcnow,
)


def format_reference(feedback_id: int) -> str:
    """FB-000001 ko'rinishidagi unikal raqam."""
    return f"FB-{feedback_id:06d}"


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_telegram_id(self, telegram_id: int) -> User | None:
        result = await self.session.execute(select(User).where(User.telegram_id == telegram_id))
        return result.scalar_one_or_none()

    async def get_by_id(self, user_id: int) -> User | None:
        return await self.session.get(User, user_id)

    async def create(
        self,
        *,
        telegram_id: int,
        first_name: str,
        last_name: str | None,
        username: str | None,
        phone_number: str,
    ) -> User:
        user = User(
            telegram_id=telegram_id,
            first_name=first_name,
            last_name=last_name,
            username=username,
            phone_number=phone_number,
            is_active=True,
        )
        self.session.add(user)
        await self.session.flush()
        return user

    async def update_profile(
        self,
        user: User,
        *,
        first_name: str | None = None,
        last_name: str | None = None,
        username: str | None = None,
    ) -> User:
        if first_name is not None:
            user.first_name = first_name
        if last_name is not None:
            user.last_name = last_name
        if username is not None:
            user.username = username
        user.updated_at = utcnow()
        await self.session.flush()
        return user

    async def count(self) -> int:
        result = await self.session.execute(select(func.count(User.id)))
        return int(result.scalar_one())

    async def list_paginated(self, offset: int, limit: int) -> list[User]:
        result = await self.session.execute(
            select(User).order_by(User.registered_at.desc()).offset(offset).limit(limit)
        )
        return list(result.scalars().all())


class ConsentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, *, user_id: int, policy_version: str) -> Consent:
        consent = Consent(user_id=user_id, policy_version=policy_version, accepted_at=utcnow())
        self.session.add(consent)
        await self.session.flush()
        return consent

    async def has_consent(self, user_id: int, policy_version: str) -> bool:
        result = await self.session.execute(
            select(func.count(Consent.id)).where(
                Consent.user_id == user_id, Consent.policy_version == policy_version
            )
        )
        return int(result.scalar_one()) > 0


class FeedbackRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        *,
        user_id: int,
        category: str,
        message: str,
        attachment_file_id: str | None,
        attachment_type: str | None,
    ) -> Feedback:
        feedback = Feedback(
            user_id=user_id,
            category=category,
            message=message,
            attachment_file_id=attachment_file_id,
            attachment_type=attachment_type,
            status=FeedbackStatus.YANGI.value,
        )
        self.session.add(feedback)
        # ID olish uchun flush, so'ng unikal raqamni yozamiz
        await self.session.flush()
        feedback.public_reference = format_reference(feedback.id)
        await self.session.flush()
        return feedback

    async def get_by_id(self, feedback_id: int) -> Feedback | None:
        result = await self.session.execute(
            select(Feedback)
            .options(selectinload(Feedback.user))
            .where(Feedback.id == feedback_id)
        )
        return result.scalar_one_or_none()

    async def get_by_reference(self, reference: str) -> Feedback | None:
        result = await self.session.execute(
            select(Feedback)
            .options(selectinload(Feedback.user))
            .where(func.upper(Feedback.public_reference) == reference.upper())
        )
        return result.scalar_one_or_none()

    async def list_by_user(self, user_id: int) -> list[Feedback]:
        result = await self.session.execute(
            select(Feedback)
            .where(Feedback.user_id == user_id)
            .order_by(Feedback.created_at.desc())
        )
        return list(result.scalars().all())

    async def list_paginated(
        self,
        *,
        offset: int,
        limit: int,
        status: str | None = None,
        category: str | None = None,
    ) -> list[Feedback]:
        stmt = select(Feedback).options(selectinload(Feedback.user))
        if status:
            stmt = stmt.where(Feedback.status == status)
        if category:
            stmt = stmt.where(Feedback.category == category)
        stmt = stmt.order_by(Feedback.created_at.desc()).offset(offset).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def count(
        self, *, status: str | None = None, category: str | None = None
    ) -> int:
        stmt = select(func.count(Feedback.id))
        if status:
            stmt = stmt.where(Feedback.status == status)
        if category:
            stmt = stmt.where(Feedback.category == category)
        result = await self.session.execute(stmt)
        return int(result.scalar_one())

    async def count_by_category(self) -> dict[str, int]:
        result = await self.session.execute(
            select(Feedback.category, func.count(Feedback.id)).group_by(Feedback.category)
        )
        return {row[0]: int(row[1]) for row in result.all()}

    async def search(self, query: str, limit: int = 20) -> list[Feedback]:
        q = query.strip()
        if not q:
            return []
        pattern = f"%{q}%"
        stmt = (
            select(Feedback)
            .options(selectinload(Feedback.user))
            .join(User, Feedback.user_id == User.id)
            .where(
                or_(
                    Feedback.public_reference.ilike(pattern),
                    Feedback.message.ilike(pattern),
                    User.phone_number.ilike(pattern),
                    User.first_name.ilike(pattern),
                    User.last_name.ilike(pattern),
                )
            )
            .order_by(Feedback.created_at.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_for_export(self) -> list[Feedback]:
        result = await self.session.execute(
            select(Feedback)
            .options(selectinload(Feedback.user))
            .order_by(Feedback.created_at.asc())
        )
        return list(result.scalars().all())

    async def update_status(self, feedback: Feedback, status: str) -> Feedback:
        feedback.status = status
        feedback.updated_at = utcnow()
        if status == FeedbackStatus.KO_RIB_CHIQILDI.value:
            feedback.reviewed_at = datetime.now(UTC)
        else:
            feedback.reviewed_at = None
        await self.session.flush()
        return feedback


class ActivityLogRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(
        self,
        *,
        admin_telegram_id: int,
        action: str,
        feedback_id: int | None = None,
    ) -> ActivityLog:
        log = ActivityLog(
            admin_telegram_id=admin_telegram_id,
            action=action,
            feedback_id=feedback_id,
        )
        self.session.add(log)
        await self.session.flush()
        return log


class AdminRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def ensure_admins(self, telegram_ids: list[int]) -> None:
        """ADMIN_IDS dagi adminlarni bazaga qo'shadi (mavjudlarini tegmaydi)."""
        if not telegram_ids:
            return
        result = await self.session.execute(
            select(Admin.telegram_id).where(Admin.telegram_id.in_(telegram_ids))
        )
        existing = {row[0] for row in result.all()}
        for telegram_id in telegram_ids:
            if telegram_id not in existing:
                self.session.add(Admin(telegram_id=telegram_id, role="admin"))
        await self.session.flush()
