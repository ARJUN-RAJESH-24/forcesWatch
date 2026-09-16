"""
Notification model — a specific recruitment cycle detected for an entry.
Transitions through the status pipeline automatically.
"""
import enum
import uuid
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin, UUIDMixin


class NotificationStatus(str, enum.Enum):
    EXPECTED = "EXPECTED"
    NOTIFICATION_RELEASED = "NOTIFICATION_RELEASED"
    REGISTRATION_OPEN = "REGISTRATION_OPEN"
    CLOSING_SOON = "CLOSING_SOON"           # ≤ 72h remaining
    REGISTRATION_CLOSED = "REGISTRATION_CLOSED"
    EXAM = "EXAM"
    SSB = "SSB"
    RESULT = "RESULT"
    CANCELLED = "CANCELLED"


class SourceType(str, enum.Enum):
    OFFICIAL = "OFFICIAL"
    SECONDARY = "SECONDARY"


class Notification(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "notifications"

    entry_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("entries.id"), nullable=False
    )

    notification_number: Mapped[str | None] = mapped_column(String(100))  # "AFCAT 01/2027"
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Key dates
    application_start: Mapped[date | None] = mapped_column(Date)
    application_end: Mapped[date | None] = mapped_column(Date)
    exam_date: Mapped[date | None] = mapped_column(Date)
    ssb_start: Mapped[date | None] = mapped_column(Date)
    course_commencement: Mapped[date | None] = mapped_column(Date)
    result_date: Mapped[date | None] = mapped_column(Date)

    # Source provenance
    source_type: Mapped[SourceType] = mapped_column(
        Enum(SourceType, name="source_type_enum"),
        default=SourceType.OFFICIAL,
    )
    source_url: Mapped[str | None] = mapped_column(String(500))    # Official page
    notification_url: Mapped[str | None] = mapped_column(String(500))  # Direct PDF URL
    application_url: Mapped[str | None] = mapped_column(String(500))

    # Change detection
    content_hash: Mapped[str | None] = mapped_column(String(64))   # SHA-256 of PDF/page
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Status pipeline
    status: Mapped[NotificationStatus] = mapped_column(
        Enum(NotificationStatus, name="notification_status_enum"),
        default=NotificationStatus.EXPECTED,
    )

    # Raw extracted text for audit/re-parsing
    raw_text: Mapped[str | None] = mapped_column(Text)

    # Relationships
    entry: Mapped["Entry"] = relationship("Entry", back_populates="notifications")
    eligibility_rule: Mapped["EligibilityRule | None"] = relationship(
        "EligibilityRule", back_populates="notification", uselist=False
    )
    user_statuses: Mapped[list["UserNotificationStatus"]] = relationship(
        "UserNotificationStatus", back_populates="notification"
    )

    def __repr__(self) -> str:
        return f"<Notification {self.notification_number or self.id} [{self.status}]>"
