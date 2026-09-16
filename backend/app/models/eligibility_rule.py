"""
EligibilityRule model — per-notification eligibility conditions extracted from
the official notification PDF/page. Stored as structured fields + a JSONB
extra_conditions for nuanced/ambiguous requirements.
"""
import enum
import uuid
from datetime import date

from sqlalchemy import Boolean, Date, Enum, Float, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin, UUIDMixin


class GenderEnum(str, enum.Enum):
    MALE = "MALE"
    FEMALE = "FEMALE"
    ALL = "ALL"


class EligibilityRule(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "eligibility_rules"

    notification_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("notifications.id"),
        nullable=False,
        unique=True,  # One rule set per notification
    )

    # Age constraints
    min_age: Mapped[int | None] = mapped_column(Integer)
    max_age: Mapped[int | None] = mapped_column(Integer)
    # Exact DOB window (derived from notification text or computed)
    dob_start: Mapped[date | None] = mapped_column(Date)
    dob_end: Mapped[date | None] = mapped_column(Date)

    # Educational requirements
    degree_required: Mapped[str | None] = mapped_column(String(100))
    # Override of entry-level accepted_branches for this specific cycle
    # ["CSE","IT","ECE"] or ["ANY"] or null (inherit from entry)
    accepted_branches: Mapped[list | None] = mapped_column(JSONB)
    minimum_percentage: Mapped[float | None] = mapped_column(Float)

    # Gender
    gender: Mapped[GenderEnum] = mapped_column(
        Enum(GenderEnum, name="eligibility_gender_enum"),
        default=GenderEnum.ALL,
    )

    # Special requirements
    final_year_allowed: Mapped[bool] = mapped_column(Boolean, default=False)
    ncc_certificate: Mapped[str | None] = mapped_column(String(5))   # "C", "B"
    ncc_wing: Mapped[str | None] = mapped_column(String(30))          # "Army", "Navy", "Air"
    gate_subjects: Mapped[list | None] = mapped_column(JSONB)         # ["CS","ECE","EE"]
    gate_min_score: Mapped[float | None] = mapped_column(Float)
    employment_required: Mapped[bool] = mapped_column(Boolean, default=False)

    # Auditable breakdown storage for extra/nuanced conditions
    # e.g. {"class12_physics": true, "math_required": true, "english_percentage": 55}
    extra_conditions: Mapped[dict | None] = mapped_column(JSONB)

    # Relationships
    notification: Mapped["Notification"] = relationship(
        "Notification", back_populates="eligibility_rule"
    )

    def __repr__(self) -> str:
        return f"<EligibilityRule for notification {self.notification_id}>"
