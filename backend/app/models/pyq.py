"""
PYQ Models — Database models for previous year question papers, questions,
topic taxonomy, and user practice attempts.
"""
from enum import Enum
import uuid

from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin, UUIDMixin


class ProvenanceType(str, Enum):
    OFFICIAL = "OFFICIAL"                       # Direct from UPSC / IAF portals
    OFFICIAL_MIRROR = "OFFICIAL_MIRROR"         # National archives / NIC mirrors
    REPUTABLE_EDUCATIONAL = "REPUTABLE_EDUCATIONAL"  # Verified academic institutions
    MEMORY_BASED = "MEMORY_BASED"               # Aspirant recall (explicitly labeled)


class Exam(Base, UUIDMixin, TimestampMixin):
    """Supported defence examinations."""
    __tablename__ = "pyq_exams"

    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False) # e.g. CDS, CAPF, AFCAT, NDA
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    conducting_body: Mapped[str] = mapped_column(String(50), nullable=False)    # UPSC, IAF, etc.
    has_written_exam: Mapped[bool] = mapped_column(Boolean, default=True)
    ssb_track_only: Mapped[bool] = mapped_column(Boolean, default=False)       # For SSC Tech, TGC

    papers: Mapped[list["QuestionPaper"]] = relationship("QuestionPaper", back_populates="exam", cascade="all, delete-orphan")


class QuestionPaper(Base, UUIDMixin, TimestampMixin):
    """An official past examination paper."""
    __tablename__ = "pyq_question_papers"

    exam_code: Mapped[str] = mapped_column(String(30), ForeignKey("pyq_exams.code"), nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    session: Mapped[str] = mapped_column(String(20), nullable=False)            # e.g. "I", "II", "01/2026"
    subject: Mapped[str] = mapped_column(String(100), nullable=False)           # GK, Mathematics, English
    paper_code: Mapped[str | None] = mapped_column(String(50))
    source_type: Mapped[str] = mapped_column(String(30), default=ProvenanceType.OFFICIAL.value)
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    pdf_url: Mapped[str | None] = mapped_column(String(500))
    file_hash: Mapped[str | None] = mapped_column(String(64))                   # SHA-256 of PDF
    total_questions: Mapped[int] = mapped_column(Integer, default=0)
    is_processed: Mapped[bool] = mapped_column(Boolean, default=False)

    exam: Mapped["Exam"] = relationship("Exam", back_populates="papers")
    questions: Mapped[list["Question"]] = relationship("Question", back_populates="paper", cascade="all, delete-orphan")


class Question(Base, UUIDMixin, TimestampMixin):
    """An extracted individual question."""
    __tablename__ = "pyq_questions"

    paper_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("pyq_question_papers.id"), nullable=False)
    question_number: Mapped[int] = mapped_column(Integer, nullable=False)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    option_a: Mapped[str] = mapped_column(Text, nullable=False)
    option_b: Mapped[str] = mapped_column(Text, nullable=False)
    option_c: Mapped[str] = mapped_column(Text, nullable=False)
    option_d: Mapped[str] = mapped_column(Text, nullable=False)
    correct_answer: Mapped[str | None] = mapped_column(String(5))               # "A", "B", "C", "D" or None
    answer_status: Mapped[str] = mapped_column(String(30), default="PENDING_OFFICIAL_KEY") # OFFICIAL_KEY, PENDING_OFFICIAL_KEY
    explanation: Mapped[str | None] = mapped_column(Text)
    provenance: Mapped[str] = mapped_column(String(30), default=ProvenanceType.OFFICIAL.value)
    difficulty: Mapped[str] = mapped_column(String(20), default="MEDIUM")       # EASY, MEDIUM, HARD
    topic_name: Mapped[str | None] = mapped_column(String(100))
    subtopic_name: Mapped[str | None] = mapped_column(String(100))
    concept_cluster: Mapped[str | None] = mapped_column(String(100))

    paper: Mapped["QuestionPaper"] = relationship("QuestionPaper", back_populates="questions")
    attempts: Mapped[list["UserAttempt"]] = relationship("UserAttempt", back_populates="question", cascade="all, delete-orphan")


class Topic(Base, UUIDMixin, TimestampMixin):
    """Syllabus and topic taxonomy tree."""
    __tablename__ = "pyq_topics"

    exam_code: Mapped[str] = mapped_column(String(30), nullable=False)
    subject: Mapped[str] = mapped_column(String(100), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    parent_name: Mapped[str | None] = mapped_column(String(100))
    historical_weightage_percent: Mapped[float] = mapped_column(Float, default=0.0)


class UserAttempt(Base, UUIDMixin, TimestampMixin):
    """Tracks practice questions answered by the user."""
    __tablename__ = "pyq_user_attempts"

    telegram_chat_id: Mapped[str] = mapped_column(String(50), nullable=False)
    question_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("pyq_questions.id"), nullable=False)
    selected_option: Mapped[str] = mapped_column(String(5), nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    time_taken_seconds: Mapped[int | None] = mapped_column(Integer)

    question: Mapped["Question"] = relationship("Question", back_populates="attempts")
