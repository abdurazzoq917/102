"""Servis va repozitoriy testlari."""

from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.repositories import (
    FeedbackRepository,
    UserRepository,
    format_reference,
)
from app.services.admin_service import AdminService
from app.services.export_service import build_feedback_csv
from app.services.feedback_service import FeedbackService
from app.services.registration_service import RegistrationService
from app.utils.validators import ValidationError


async def _make_user(session: AsyncSession):
    service = RegistrationService(session)
    return await service.register(
        telegram_id=111,
        first_name="Ali",
        last_name="Valiyev",
        username="ali",
        phone_number="+998901234567",
    )


def test_format_reference() -> None:
    assert format_reference(1) == "FB-000001"
    assert format_reference(42) == "FB-000042"


async def test_registration_creates_user_and_consent(session: AsyncSession) -> None:
    user = await _make_user(session)
    assert user.id is not None
    assert user.phone_number == "+998901234567"

    # Qayta chaqirilsa, yangi foydalanuvchi yaratilmaydi
    again = await RegistrationService(session).register(
        telegram_id=111,
        first_name="Ali",
        last_name="Valiyev",
        username="ali_new",
        phone_number="+998901234567",
    )
    assert again.id == user.id
    assert again.username == "ali_new"


async def test_feedback_reference_sequence(session: AsyncSession) -> None:
    user = await _make_user(session)
    service = FeedbackService(session)

    first = await service.create_feedback(
        user=user,
        category="muammo",
        text="Birinchi murojaat",
        attachment_file_id=None,
        attachment_type=None,
    )
    second = await service.create_feedback(
        user=user,
        category="shikoyat",
        text="Ikkinchi murojaat",
        attachment_file_id=None,
        attachment_type=None,
    )
    assert first.public_reference == "FB-000001"
    assert second.public_reference == "FB-000002"


async def test_feedback_rejects_empty(session: AsyncSession) -> None:
    user = await _make_user(session)
    with pytest.raises(ValidationError):
        await FeedbackService(session).create_feedback(
            user=user,
            category="muammo",
            text="",
            attachment_file_id=None,
            attachment_type=None,
        )


async def test_feedback_rejects_invalid_category(session: AsyncSession) -> None:
    user = await _make_user(session)
    with pytest.raises(ValidationError):
        await FeedbackService(session).create_feedback(
            user=user,
            category="taklif",
            text="Salom",
            attachment_file_id=None,
            attachment_type=None,
        )


async def test_user_sees_only_own_feedback(session: AsyncSession) -> None:
    user_a = await _make_user(session)
    user_b = await RegistrationService(session).register(
        telegram_id=222,
        first_name="Vali",
        last_name=None,
        username=None,
        phone_number="+998907654321",
    )
    repo = FeedbackRepository(session)
    await repo.create(
        user_id=user_a.id,
        category="muammo",
        message="A",
        attachment_file_id=None,
        attachment_type=None,
    )
    await repo.create(
        user_id=user_b.id,
        category="kamchilik",
        message="B",
        attachment_file_id=None,
        attachment_type=None,
    )
    items = await repo.list_by_user(user_a.id)
    assert len(items) == 1
    assert items[0].message == "A"


async def test_statistics_and_status_change(session: AsyncSession) -> None:
    user = await _make_user(session)
    feedback = await FeedbackService(session).create_feedback(
        user=user,
        category="muammo",
        text="Muammo",
        attachment_file_id=None,
        attachment_type=None,
    )
    admin_service = AdminService(session)
    stats = await admin_service.statistics()
    assert stats["total_users"] == 1
    assert stats["total_feedback"] == 1
    assert stats["new"] == 1

    await admin_service.set_status(admin_id=999, feedback=feedback, status="ko_rib_chiqildi")
    assert feedback.status == "ko_rib_chiqildi"
    assert feedback.reviewed_at is not None

    stats2 = await admin_service.statistics()
    assert stats2["reviewed"] == 1


async def test_csv_export(session: AsyncSession) -> None:
    user = await _make_user(session)
    await FeedbackService(session).create_feedback(
        user=user,
        category="shikoyat",
        text="Shikoyat matni",
        attachment_file_id=None,
        attachment_type=None,
    )
    feedbacks = await FeedbackRepository(session).list_for_export()
    data = build_feedback_csv(feedbacks)
    text = data.decode("utf-8-sig")
    assert "Murojaat raqami" in text
    assert "FB-000001" in text
    assert "Shikoyat matni" in text


async def test_search_by_reference(session: AsyncSession) -> None:
    user = await _make_user(session)
    feedback = await FeedbackService(session).create_feedback(
        user=user,
        category="muammo",
        text="Qidiruv uchun matn",
        attachment_file_id=None,
        attachment_type=None,
    )
    repo = FeedbackRepository(session)
    found = await repo.search(feedback.public_reference)
    assert len(found) == 1
    assert found[0].public_reference == feedback.public_reference


async def test_user_repository_lists(session: AsyncSession) -> None:
    await _make_user(session)
    repo = UserRepository(session)
    assert await repo.count() == 1
    users = await repo.list_paginated(0, 10)
    assert len(users) == 1
