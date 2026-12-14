"""Validatsiya testlari."""

from __future__ import annotations

import pytest

from app.utils.validators import (
    ValidationError,
    normalize_phone,
    validate_category,
    validate_document_size,
    validate_feedback_message,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("+998 90 123 45 67", "+998901234567"),
        ("998901234567", "+998901234567"),
        ("901234567", "+998901234567"),
        ("+998(90)123-45-67", "+998901234567"),
    ],
)
def test_normalize_phone(raw: str, expected: str) -> None:
    assert normalize_phone(raw) == expected


@pytest.mark.parametrize("raw", ["", "abc", "12", "+998 90 12 34 56 78 99 00"])
def test_normalize_phone_invalid(raw: str) -> None:
    with pytest.raises(ValidationError):
        normalize_phone(raw)


def test_validate_category() -> None:
    assert validate_category("muammo") == "muammo"
    with pytest.raises(ValidationError):
        validate_category("taklif")


def test_feedback_message_requires_content() -> None:
    with pytest.raises(ValidationError):
        validate_feedback_message("", has_attachment=False, max_length=100)


def test_feedback_message_allows_attachment_without_text() -> None:
    assert validate_feedback_message("", has_attachment=True, max_length=100) == ""


def test_feedback_message_too_long() -> None:
    with pytest.raises(ValidationError):
        validate_feedback_message("x" * 101, has_attachment=False, max_length=100)


def test_document_size() -> None:
    validate_document_size(1024, max_mb=1)
    with pytest.raises(ValidationError):
        validate_document_size(2 * 1024 * 1024, max_mb=1)
