"""Sana/vaqtni foydalanuvchiga qulay ko'rinishda formatlash."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone

# O'zbekiston vaqti (UTC+5)
LOCAL_TZ = timezone(timedelta(hours=5))


def to_local(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(LOCAL_TZ)


def format_dt(dt: datetime | None) -> str:
    local = to_local(dt)
    if local is None:
        return "-"
    return local.strftime("%d.%m.%Y %H:%M")
