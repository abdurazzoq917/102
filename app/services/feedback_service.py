"""Murojaat yaratish biznes-logikasi."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database.models import Feedback, User
from app.database.repositories import FeedbackRepository
from app.utils.validators import (
    validate_category,
    validate_feedback_message,
)


class FeedbackService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = FeedbackRepository(session)
        self.settings = get_settings()

    async def create_feedback(
        self,
        *,
        user: User,
        category: str,
        text: str | None,
        attachment_file_id: str | None,
        attachment_type: str | None,
    ) -> Feedback:
        category = validate_category(category)
        has_attachment = bool(attachment_file_id)
        message = validate_feedback_message(
            text, has_attachment=has_attachment, max_length=self.settings.max_message_length
        )
        feedback = await self.repo.create(
            user_id=user.id,
            category=category,
            message=message,
            attachment_file_id=attachment_file_id,
            attachment_type=attachment_type,
        )
        return feedback

    async def list_user_feedback(self, user_id: int) -> list[Feedback]:
        return await self.repo.list_by_user(user_id)
