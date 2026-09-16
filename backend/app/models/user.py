"""
User model — the single profile used for eligibility checking.
Single-user mode for v1 (no auth). Extended for multi-user later.
"""
import enum
from datetime import date

from sqlalchemy import Boolean, Date, Enum, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin, UUIDMixin


class GenderEnum(str, enum.Enum):
    MALE = "MALE"
    FEMALE = "FEMALE"


class User(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "users"

    name: Mapped[str] = mapped_column(String(100), nullable=False)

    # Core eligibility fields
    dob: Mapped[date] = mapped_column(Date, nullable=False)
    gender: Mapped[GenderEnum] = mapped_column(
        Enum(GenderEnum, name="user_gender_enum"), nullable=False
    )

    # Education
    degree: Mapped[str] = mapped_column(String(50), default="B.Tech")
    branch: Mapped[str] = mapped_column(String(50), nullable=False)    # e.g. CSE
    graduation_year: Mapped[int | None] = mapped_column(Integer)
    is_final_year: Mapped[bool] = mapped_column(Boolean, default=False)
    percentage: Mapped[float | None] = mapped_column(Float)
    cgpa: Mapped[float | None] = mapped_column(Float)
    cgpa_scale: Mapped[float | None] = mapped_column(Float, default=10.0)

    # Class XII subjects (for IAF/CDS PCM requirement)
    class12_physics: Mapped[bool] = mapped_column(Boolean, default=True)
    class12_math: Mapped[bool] = mapped_column(Boolean, default=True)

    # NCC
    has_ncc: Mapped[bool] = mapped_column(Boolean, default=False)
    ncc_wing: Mapped[str | None] = mapped_column(String(30))       # Army, Navy, Air
    ncc_certificate: Mapped[str | None] = mapped_column(String(5)) # C, B, A

    # GATE
    has_gate: Mapped[bool] = mapped_column(Boolean, default=False)
    gate_score: Mapped[float | None] = mapped_column(Float)
    gate_subject: Mapped[str | None] = mapped_column(String(50))   # CS, ECE
    gate_year: Mapped[int | None] = mapped_column(Integer)

    # Employment (Territorial Army requirement)
    is_employed: Mapped[bool] = mapped_column(Boolean, default=False)

    # Notification preferences
    notify_telegram: Mapped[bool] = mapped_column(Boolean, default=False)
    notify_desktop: Mapped[bool] = mapped_column(Boolean, default=True)
    telegram_chat_id: Mapped[str | None] = mapped_column(String(50))

    # Relationships
    notification_statuses: Mapped[list["UserNotificationStatus"]] = relationship(
        "UserNotificationStatus", back_populates="user"
    )

    def __repr__(self) -> str:
        return f"<User {self.name} [{self.branch}]>"
