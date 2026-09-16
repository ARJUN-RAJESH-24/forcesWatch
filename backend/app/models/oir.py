"""
OIR & SSB Models — Officer Intelligence Rating question bank,
timed test sessions, speed/accuracy tracking, and psychological prompts.
"""
from enum import Enum
import uuid

from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin, UUIDMixin


class OIRType(str, Enum):
    VERBAL = "VERBAL"
    NON_VERBAL = "NON_VERBAL"


class OIRDifficulty(str, Enum):
    LEVEL_1_BASIC = "LEVEL_1_BASIC"
    LEVEL_2_MODERATE = "LEVEL_2_MODERATE"
    LEVEL_3_HARD = "LEVEL_3_HARD"


class OIRQuestion(Base, UUIDMixin, TimestampMixin):
    """An OIR practice question with source provenance."""
    __tablename__ = "oir_questions"

    oir_type: Mapped[str] = mapped_column(String(20), default=OIRType.VERBAL.value) # VERBAL, NON_VERBAL
    topic: Mapped[str] = mapped_column(String(100), nullable=False)                 # Analogy, Series, Blood Relations, Coding-Decoding, Spatial
    subtopic: Mapped[str | None] = mapped_column(String(100))
    difficulty: Mapped[str] = mapped_column(String(20), default=OIRDifficulty.LEVEL_2_MODERATE.value)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    option_a: Mapped[str] = mapped_column(Text, nullable=False)
    option_b: Mapped[str] = mapped_column(Text, nullable=False)
    option_c: Mapped[str] = mapped_column(Text, nullable=False)
    option_d: Mapped[str] = mapped_column(Text, nullable=False)
    correct_answer: Mapped[str] = mapped_column(String(5), nullable=False)          # A, B, C, D
    explanation: Mapped[str | None] = mapped_column(Text)
    source_type: Mapped[str] = mapped_column(String(30), default="USER_PROVIDED")    # USER_PROVIDED, OFFICIAL, CANDIDATE_REPORTED
    source_file: Mapped[str] = mapped_column(String(200), nullable=False)           # e.g. mock_17000_1634886804428.pdf
    source_page: Mapped[int] = mapped_column(Integer, default=1)

    attempts: Mapped[list["OIRAttempt"]] = relationship("OIRAttempt", back_populates="question", cascade="all, delete-orphan")


class OIRTestSession(Base, UUIDMixin, TimestampMixin):
    """A timed OIR practice test session tracking speed and accuracy separately."""
    __tablename__ = "oir_test_sessions"

    telegram_chat_id: Mapped[str] = mapped_column(String(50), nullable=False)
    total_questions: Mapped[int] = mapped_column(Integer, default=20)
    time_limit_minutes: Mapped[int] = mapped_column(Integer, default=15)
    verbal_count: Mapped[int] = mapped_column(Integer, default=0)
    non_verbal_count: Mapped[int] = mapped_column(Integer, default=0)
    current_question_index: Mapped[int] = mapped_column(Integer, default=0)
    score: Mapped[int] = mapped_column(Integer, default=0)
    accuracy_percent: Mapped[float] = mapped_column(Float, default=0.0)
    total_time_seconds: Mapped[int] = mapped_column(Integer, default=0)
    avg_time_per_question: Mapped[float] = mapped_column(Float, default=0.0)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False)

    attempts: Mapped[list["OIRAttempt"]] = relationship("OIRAttempt", back_populates="session", cascade="all, delete-orphan")


class OIRAttempt(Base, UUIDMixin, TimestampMixin):
    """An individual question attempt within a timed session."""
    __tablename__ = "oir_attempts"

    session_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("oir_test_sessions.id"), nullable=False)
    question_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("oir_questions.id"), nullable=False)
    selected_option: Mapped[str] = mapped_column(String(5), nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    time_taken_seconds: Mapped[float] = mapped_column(Float, default=0.0)

    session: Mapped["OIRTestSession"] = relationship("OIRTestSession", back_populates="attempts")
    question: Mapped["OIRQuestion"] = relationship("OIRQuestion", back_populates="attempts")


class SSBPsychPrompt(Base, UUIDMixin, TimestampMixin):
    """Stimulus prompts for WAT, SRT, TAT, PPDT, and Interview."""
    __tablename__ = "ssb_psych_prompts"

    module: Mapped[str] = mapped_column(String(20), nullable=False)                 # WAT, SRT, TAT, PPDT, INTERVIEW
    prompt_text: Mapped[str] = mapped_column(Text, nullable=False)                  # Word or situation description
    category: Mapped[str | None] = mapped_column(String(50))                        # Leadership, Courage, Teamwork, Technical
    guidance: Mapped[str | None] = mapped_column(Text)                              # OLQ evaluation guidance
    source_file: Mapped[str] = mapped_column(String(200), default="SSB_Curated")
