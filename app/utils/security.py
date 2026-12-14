"""Xavfsizlik bilan bog'liq yordamchi funksiyalar."""

from __future__ import annotations

from html import escape

from app.config import get_settings


def is_admin(telegram_id: int | None, username: str | None = None) -> bool:
    """Admin huquqini ID yoki username bo'yicha tekshiradi."""
    settings = get_settings()
    if telegram_id is not None and telegram_id in set(settings.admin_id_list):
        return True
    if username:
        normalized = username.lstrip("@").lower()
        return normalized in set(settings.admin_username_list)
    return False


def html(text: str | None) -> str:
    """HTML uchun xavfsiz matn."""
    return escape(text or "", quote=False)


def html_clip(text: str | None, limit: int = 3500) -> str:
    """Matnni HTML-xavfsiz qilib, berilgan uzunlikka sig'diradi.

    Escape qilingan matn uzunligi limitdan oshsa, xom matn qisqartiriladi
    (HTML entity bo'linib ketmasligi uchun).
    """
    raw = text or ""
    escaped = escape(raw, quote=False)
    if len(escaped) <= limit:
        return escaped
    while raw and len(escape(raw, quote=False)) > limit:
        raw = raw[: max(0, int(len(raw) * 0.9))]
    return escape(raw, quote=False) + "…"


def mask_phone(phone: str | None) -> str:
    """Telefon raqamini qisman yashirish (loglar uchun)."""
    if not phone:
        return "-"
    digits = "".join(ch for ch in phone if ch.isdigit())
    if len(digits) < 4:
        return "***"
    return "+" + digits[:3] + "***" + digits[-2:]
