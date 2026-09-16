"""
Government Current Affairs Models — Tracks official news from NewsOnAir, DD News,
and PIB New India Samachar across Defence, National, International, and Geography.
"""
from enum import Enum

from sqlalchemy import Boolean, DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, TimestampMixin, UUIDMixin


class NewsCategory(str, Enum):
    DEFENCE = "DEFENCE"
    NATIONAL = "NATIONAL"
    INTERNATIONAL = "INTERNATIONAL"
    GEOGRAPHY_ENVIRONMENT = "GEOGRAPHY_ENVIRONMENT"


class NewsArticle(Base, UUIDMixin, TimestampMixin):
    """An official government news briefing."""
    __tablename__ = "news_articles"

    title: Mapped[str] = mapped_column(String(300), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(40), default=NewsCategory.NATIONAL.value)
    source_name: Mapped[str] = mapped_column(String(50), nullable=False) # NewsOnAir, DD News, PIB
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    published_at: Mapped[str | None] = mapped_column(String(50))
    content_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    is_defence_critical: Mapped[bool] = mapped_column(Boolean, default=False)
