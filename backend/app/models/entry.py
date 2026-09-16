"""
Entry model — a specific officer-entry route (e.g. SSC Tech, AFCAT GDT, TGC).
"""
import enum
import uuid

from sqlalchemy import Boolean, Enum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin, UUIDMixin


class EntryType(str, enum.Enum):
    DIRECT_SSB = "DIRECT_SSB"           # No written exam, shortlisted for SSB
    WRITTEN_EXAM = "WRITTEN_EXAM"       # CDS, AFCAT, CAPF AC, etc.
    GATE_SCORE = "GATE_SCORE"           # IAF GATE entry — no AFCAT
    CBT = "CBT"                         # Territorial Army computer-based test


class CommissionType(str, enum.Enum):
    PC = "PC"       # Permanent Commission
    SSC = "SSC"     # Short Service Commission


class GenderRestriction(str, enum.Enum):
    MALE = "MALE"
    FEMALE = "FEMALE"
    ALL = "ALL"


class Entry(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "entries"

    force_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("forces.id"), nullable=False
    )
    source_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sources.id")
    )

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    abbreviation: Mapped[str] = mapped_column(String(50), nullable=False)
    # Branch within the service (e.g. AE(L), Infantry, GS(X))
    branch_in_service: Mapped[str | None] = mapped_column(String(100))

    entry_type: Mapped[EntryType] = mapped_column(
        Enum(EntryType, name="entry_type_enum"), nullable=False
    )
    commission_type: Mapped[CommissionType] = mapped_column(
        Enum(CommissionType, name="commission_type_enum"), nullable=False
    )

    # Selection process flags
    written_exam: Mapped[bool] = mapped_column(Boolean, default=False)
    exam_name: Mapped[str | None] = mapped_column(String(50))   # CDS, AFCAT, CAPF AC
    ssb_required: Mapped[bool] = mapped_column(Boolean, default=True)
    afsb_required: Mapped[bool] = mapped_column(Boolean, default=False)
    ncc_required: Mapped[bool] = mapped_column(Boolean, default=False)
    gate_required: Mapped[bool] = mapped_column(Boolean, default=False)
    employment_required: Mapped[bool] = mapped_column(Boolean, default=False)

    # Gender
    gender_restriction: Mapped[GenderRestriction] = mapped_column(
        Enum(GenderRestriction, name="gender_restriction_enum"),
        default=GenderRestriction.ALL,
    )

    # Typical age limits (notification overrides these per cycle)
    typical_age_min: Mapped[int | None] = mapped_column(Integer)
    typical_age_max: Mapped[int | None] = mapped_column(Integer)

    # Educational requirements
    degree_required: Mapped[str | None] = mapped_column(String(100))  # "Engineering", "Graduation"
    # JSONB list: ["CSE","IT","ECE"] or ["ANY"]
    accepted_branches: Mapped[list | None] = mapped_column(JSONB)
    minimum_percentage: Mapped[float | None] = mapped_column(Float)
    class12_physics_math_required: Mapped[bool] = mapped_column(Boolean, default=False)
    final_year_allowed: Mapped[bool] = mapped_column(Boolean, default=False)

    # URLs
    official_url: Mapped[str | None] = mapped_column(String(500))

    # Meta
    expected_frequency: Mapped[str | None] = mapped_column(String(50))  # "2x/year", "annual"
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    # Entries like CISF LDCE that exist but aren't relevant for this profile
    user_applicable: Mapped[bool] = mapped_column(Boolean, default=True)
    notes: Mapped[str | None] = mapped_column(Text)

    # Relationships
    force: Mapped["Force"] = relationship("Force", back_populates="entries")
    source: Mapped["Source | None"] = relationship("Source", back_populates="entries")
    notifications: Mapped[list["Notification"]] = relationship(
        "Notification", back_populates="entry"
    )

    def __repr__(self) -> str:
        return f"<Entry {self.abbreviation}>"
