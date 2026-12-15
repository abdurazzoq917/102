"""Ilova konfiguratsiyasi (muhit o'zgaruvchilari)."""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Barcha sozlamalar .env yoki muhit o'zgaruvchilaridan olinadi."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    bot_token: str = Field(default="")
    database_url: str = Field(
        default="postgresql+asyncpg://feedback_user:feedback_pass@localhost:5432/feedback_bot"
    )
    admin_ids: str = Field(default="973093490")
    # Hozircha username bo'yicha admin (xavfsizroq variant: ADMIN_IDS ga raqamli ID qo'shing)
    admin_usernames: str = Field(default="abduumalikov_7")
    redis_url: str | None = Field(default=None)
    log_level: str = Field(default="INFO")
    policy_version: str = Field(default="1.0")
    environment: str = Field(default="development")

    # Ish chegaralari
    max_message_length: int = 4000
    max_document_size_mb: int = 20
    throttle_rate: int = 10
    throttle_window_seconds: int = 10
    feedback_page_size: int = 8
    backup_dir: str = "backups"

    @property
    def admin_id_list(self) -> list[int]:
        """ADMIN_IDS ni butun sonlar ro'yxatiga aylantiradi."""
        result: list[int] = []
        for raw in (self.admin_ids or "").split(","):
            raw = raw.strip()
            if not raw:
                continue
            try:
                result.append(int(raw))
            except ValueError:
                continue
        return result

    @property
    def admin_username_list(self) -> list[str]:
        """ADMIN_USERNAMES ni normalized username ro'yxatiga aylantiradi."""
        result: list[str] = []
        for raw in (self.admin_usernames or "").split(","):
            name = raw.strip().lstrip("@").lower()
            if name:
                result.append(name)
        return result

    @property
    def db_safe_url(self) -> str:
        """Loglar uchun parolsiz ulanish manzili."""
        url = self.database_url
        if "@" in url and "//" in url:
            scheme, rest = url.split("://", 1)
            creds, host = rest.rsplit("@", 1)
            user = creds.split(":", 1)[0]
            return f"{scheme}://{user}:***@{host}"
        return url


@lru_cache
def get_settings() -> Settings:
    return Settings()
