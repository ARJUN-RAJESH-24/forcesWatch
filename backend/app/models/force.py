"""
Force model — represents a branch of Indian Armed Forces or para-military.
"""
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin, UUIDMixin


class Force(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "forces"

    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    abbreviation: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    color: Mapped[str] = mapped_column(String(7), nullable=False, default="#3B82F6")
    description: Mapped[str | None] = mapped_column(String(500))

    # Relationships
    entries: Mapped[list["Entry"]] = relationship("Entry", back_populates="force")

    def __repr__(self) -> str:
        return f"<Force {self.abbreviation}>"
