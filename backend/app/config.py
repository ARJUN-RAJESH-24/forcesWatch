"""
Application configuration — reads from environment variables / .env file.
"""
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Database
    database_url: str = Field(
        default="sqlite+aiosqlite:///./forceswatch.db",
        description="Async SQLAlchemy database URL (SQLite default, override with PostgreSQL URL in .env)",
    )
    database_url_sync: str = Field(
        default="sqlite:///./forceswatch.db",
        description="Sync SQLAlchemy URL (used by Alembic)",
    )

    # App
    secret_key: str = Field(default="changeme")
    environment: str = Field(default="development")
    log_level: str = Field(default="INFO")
    api_prefix: str = "/api/v1"

    # Telegram
    telegram_bot_token: str = Field(default="")
    telegram_chat_id: str = Field(default="")

    # Optional LLM-assisted parsing
    gemini_api_key: str = Field(default="")

    # Crawler
    crawler_user_agent: str = (
        "ForcesWatch/1.0 (+https://github.com/forceswatch; "
        "defence-recruitment-tracker)"
    )
    crawl_timeout_seconds: int = 30
    crawl_max_retries: int = 3

    @property
    def telegram_enabled(self) -> bool:
        return bool(self.telegram_bot_token and self.telegram_chat_id)

    @property
    def is_development(self) -> bool:
        return self.environment == "development"


@lru_cache
def get_settings() -> Settings:
    return Settings()
