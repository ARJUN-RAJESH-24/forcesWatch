"""
Source model — official recruitment website we monitor.
"""
import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin, UUIDMixin


class CrawlPriority(str, enum.Enum):
    HIGH = "HIGH"       # every 1 hour
    MEDIUM = "MEDIUM"   # every 2-3 hours
    LOW = "LOW"         # every 6-12 hours


class SourceStatus(str, enum.Enum):
    OK = "OK"
    ERROR = "ERROR"
    CHANGED = "CHANGED"
    UNREACHABLE = "UNREACHABLE"


class Source(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "sources"

    source_id: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    organisation: Mapped[str] = mapped_column(String(100), nullable=False)
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    crawl_priority: Mapped[CrawlPriority] = mapped_column(
        Enum(CrawlPriority, name="crawl_priority_enum"),
        default=CrawlPriority.HIGH,
    )
    last_crawled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_etag: Mapped[str | None] = mapped_column(String(200))
    last_modified: Mapped[str | None] = mapped_column(String(100))
    content_hash: Mapped[str | None] = mapped_column(String(64))  # SHA-256 hex
    status: Mapped[SourceStatus] = mapped_column(
        Enum(SourceStatus, name="source_status_enum"),
        default=SourceStatus.OK,
    )
    last_error: Mapped[str | None] = mapped_column(String(500))
    consecutive_errors: Mapped[int] = mapped_column(default=0)

    # Relationships
    entries: Mapped[list["Entry"]] = relationship("Entry", back_populates="source")

    def __repr__(self) -> str:
        return f"<Source {self.source_id} [{self.status}]>"
