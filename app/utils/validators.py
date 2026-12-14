"""Kirish ma'lumotlarini tekshirish (validatsiya)."""

from __future__ import annotations

import re

from app.database.models import CATEGORY_VALUES

_PHONE_ALLOWED = re.compile(r"^\+?\d[\d\s\-()]*$")


class ValidationError(ValueError):
    """Foydalanuvchiga ko'rsatiladigan validatsiya xatosi."""


def normalize_phone(raw: str) -> str:
    """Telefon raqamini normallashtiradi: faqat raqamlar, oldiga + qo'yiladi."""
    if not raw or not raw.strip():
        raise ValidationError("Telefon raqami bo'sh.")

    if not _PHONE_ALLOWED.match(raw.strip()):
        raise ValidationError("Telefon raqami formati noto'g'ri.")

    cleaned = re.sub(r"[^\d]", "", raw)
    if not cleaned.isdigit():
        raise ValidationError("Telefon raqamida faqat raqamlar bo'lishi kerak.")
    if len(cleaned) < 9 or len(cleaned) > 15:
        raise ValidationError("Telefon raqami uzunligi noto'g'ri.")

    # O'zbekiston raqamlarini standartlashtirish (998XXXXXXXXX)
    if len(cleaned) == 9:
        cleaned = "998" + cleaned

    return f"+{cleaned}"


def is_valid_phone(raw: str) -> bool:
    try:
        normalize_phone(raw)
        return True
    except ValidationError:
        return False


def validate_category(category: str) -> str:
    if category not in CATEGORY_VALUES:
        raise ValidationError("Kategoriya noto'g'ri.")
    return category


def validate_feedback_message(
    text: str | None, *, has_attachment: bool, max_length: int
) -> str:
    """Murojaat matnini tekshiradi. Bo'sh matn faqat ilova bo'lsa ruxsat etiladi."""
    text = (text or "").strip()

    if not text and not has_attachment:
        raise ValidationError(
            "Murojaat matni bo'sh bo'lmasligi kerak. Iltimos, holatni tavsiflab yozing."
        )
    if len(text) > max_length:
        raise ValidationError(
            f"Murojaat juda uzun. Iltimos, {max_length} belgidan oshirmang."
        )
    return text


def validate_document_size(size: int | None, max_mb: int) -> None:
    if size is not None and size > max_mb * 1024 * 1024:
        raise ValidationError(
            f"Fayl hajmi juda katta. Iltimos, {max_mb} MB dan kichik fayl yuboring."
        )


def truncate(text: str, limit: int = 120) -> str:
    text = (text or "").strip().replace("\n", " ")
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"
