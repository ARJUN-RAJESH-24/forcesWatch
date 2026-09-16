"""
UserNotificationStatus — tracks eligibility per user per notification cycle.
Stores WHY eligible, not just eligible=true/false.
"""
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin


class UserNotificationStatus(Base, TimestampMixin):
    __tablename__ = "user_notification_status"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), primary_key=True
    )
    notification_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("notifications.id"), primary_key=True
    )

    # Eligibility result
    eligible: Mapped[bool | None] = mapped_column(Boolean)
    uncertain: Mapped[bool] = mapped_column(Boolean, default=False)

    # Per-field breakdown — the core "why" store
    # Example:
    # {
    #   "age": true,
    #   "degree": true,
    #   "branch": true,
    #   "percentage": true,
    #   "gender": true,
    #   "final_year": "VERIFY",
    #   "ncc": "N/A",
    #   "gate": "N/A",
    #   "employment": "N/A"
    # }
    eligibility_breakdown: Mapped[dict | None] = mapped_column(JSONB)

    # Notification tracking
    notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # ["telegram", "desktop"]
    notified_via: Mapped[list | None] = mapped_column(JSONB)
    dismissed: Mapped[bool] = mapped_column(Boolean, default=False)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="notification_statuses")
    notification: Mapped["Notification"] = relationship(
        "Notification", back_populates="user_statuses"
    )

    def __repr__(self) -> str:
        return (
            f"<UserNotificationStatus user={self.user_id} "
            f"notif={self.notification_id} eligible={self.eligible}>"
        )
