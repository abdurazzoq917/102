"""SQLAlchemy modellari."""

from __future__ import annotations

import enum
from datetime import UTC, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utcnow() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class FeedbackCategory(str, enum.Enum):
    """Ruxsat etilgan faqat uchta kategoriya."""

    MUAMMO = "muammo"
    KAMCHILIK = "kamchilik"
    SHIKOYAT = "shikoyat"


class FeedbackStatus(str, enum.Enum):
    YANGI = "yangi"
    KO_RIB_CHIQILMOQDA = "ko_rib_chiqilmoqda"
    KO_RIB_CHIQILDI = "ko_rib_chiqildi"


CATEGORY_VALUES: tuple[str, ...] = tuple(c.value for c in FeedbackCategory)
STATUS_VALUES: tuple[str, ...] = tuple(s.value for s in FeedbackStatus)

# Foydalanuvchiga ko'rsatiladigan nomlar
CATEGORY_LABELS: dict[str, str] = {
    FeedbackCategory.MUAMMO.value: "🚨 Muammo",
    FeedbackCategory.KAMCHILIK.value: "🔎 Kamchilik",
    FeedbackCategory.SHIKOYAT.value: "📢 Shikoyat",
}

STATUS_LABELS: dict[str, str] = {
    FeedbackStatus.YANGI.value: "🆕 Yangi",
    FeedbackStatus.KO_RIB_CHIQILMOQDA.value: "🔄 Ko\u2018rib chiqilmoqda",
    FeedbackStatus.KO_RIB_CHIQILDI.value: "✅ Ko\u2018rib chiqildi",
}


def category_check_sql() -> str:
    values = ", ".join(f"'{v}'" for v in CATEGORY_VALUES)
    return f"category IN ({values})"


def status_check_sql() -> str:
    values = ", ".join(f"'{v}'" for v in STATUS_VALUES)
    return f"status IN ({values})"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True, nullable=False)
    first_name: Mapped[str] = mapped_column(String(128), nullable=False)
    last_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    username: Mapped[str | None] = mapped_column(String(64), nullable=True)
    phone_number: Mapped[str] = mapped_column(String(32), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    registered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    feedbacks: Mapped[list[Feedback]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    consents: Mapped[list[Consent]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<User telegram_id={self.telegram_id}>"


class Feedback(Base):
    __tablename__ = "feedback"
    __table_args__ = (
        CheckConstraint(category_check_sql(), name="ck_feedback_category"),
        CheckConstraint(status_check_sql(), name="ck_feedback_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    public_reference: Mapped[str | None] = mapped_column(
        String(32), unique=True, index=True, nullable=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    category: Mapped[str] = mapped_column(String(20), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False, default="")
    attachment_file_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    attachment_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    status: Mapped[str] = mapped_column(
        String(30), default=FeedbackStatus.YANGI.value, nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped[User] = relationship(back_populates="feedbacks")

    @property
    def category_label(self) -> str:
        return CATEGORY_LABELS.get(self.category, self.category)

    @property
    def status_label(self) -> str:
        return STATUS_LABELS.get(self.status, self.status)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Feedback {self.public_reference}>"


class Admin(Base):
    __tablename__ = "admins"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True, nullable=False)
    role: Mapped[str] = mapped_column(String(32), default="admin", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class Consent(Base):
    __tablename__ = "consents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    policy_version: Mapped[str] = mapped_column(String(20), nullable=False)
    accepted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    user: Mapped[User] = relationship(back_populates="consents")


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    admin_telegram_id: Mapped[int] = mapped_column(BigInteger, index=True, nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    feedback_id: Mapped[int | None] = mapped_column(
        ForeignKey("feedback.id", ondelete="SET NULL"), index=True, nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False, index=True
    )
