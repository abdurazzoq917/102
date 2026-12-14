"""Admin statistikasi va holat boshqaruvi."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import (
    CATEGORY_VALUES,
    STATUS_VALUES,
    Feedback,
    FeedbackStatus,
)
from app.database.repositories import ActivityLogRepository, FeedbackRepository, UserRepository


class AdminService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.feedback = FeedbackRepository(session)
        self.users = UserRepository(session)
        self.logs = ActivityLogRepository(session)

    async def statistics(self) -> dict:
        by_category = await self.feedback.count_by_category()
        return {
            "total_users": await self.users.count(),
            "total_feedback": await self.feedback.count(),
            "new": await self.feedback.count(status=FeedbackStatus.YANGI.value),
            "in_review": await self.feedback.count(
                status=FeedbackStatus.KO_RIB_CHIQILMOQDA.value
            ),
            "reviewed": await self.feedback.count(
                status=FeedbackStatus.KO_RIB_CHIQILDI.value
            ),
            "categories": {c: by_category.get(c, 0) for c in CATEGORY_VALUES},
            "statuses": {s: 0 for s in STATUS_VALUES},
        }

    async def set_status(self, *, admin_id: int, feedback: Feedback, status: str) -> Feedback:
        if status not in STATUS_VALUES:
            raise ValueError("Noto'g'ri holat.")
        await self.feedback.update_status(feedback, status)
        await self.logs.add(
            admin_telegram_id=admin_id,
            action=f"status_change:{status}",
            feedback_id=feedback.id,
        )
        return feedback
