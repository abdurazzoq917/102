"""Model va kategoriya/status cheklovlari."""

from __future__ import annotations

from app.database.models import (
    CATEGORY_VALUES,
    STATUS_VALUES,
    FeedbackCategory,
    FeedbackStatus,
)


def test_exactly_three_categories() -> None:
    assert set(CATEGORY_VALUES) == {"muammo", "kamchilik", "shikoyat"}
    assert len(CATEGORY_VALUES) == 3
    assert [c.value for c in FeedbackCategory] == ["muammo", "kamchilik", "shikoyat"]


def test_statuses() -> None:
    assert set(STATUS_VALUES) == {"yangi", "ko_rib_chiqilmoqda", "ko_rib_chiqildi"}
    assert FeedbackStatus.YANGI.value == "yangi"
