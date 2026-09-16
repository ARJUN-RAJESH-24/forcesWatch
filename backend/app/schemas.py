"""
Pydantic schemas for API request/response validation.
"""
import uuid
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field

from app.models.entry import CommissionType, EntryType, GenderRestriction
from app.models.notification import NotificationStatus, SourceType
from app.models.source import CrawlPriority, SourceStatus
from app.models.user import GenderEnum


# ─── Force ───────────────────────────────────────────────────
class ForceOut(BaseModel):
    id: uuid.UUID
    name: str
    abbreviation: str
    color: str
    description: str | None

    model_config = {"from_attributes": True}


# ─── Source ──────────────────────────────────────────────────
class SourceOut(BaseModel):
    id: uuid.UUID
    source_id: str
    organisation: str
    url: str
    crawl_priority: CrawlPriority
    last_crawled_at: datetime | None
    content_hash: str | None
    status: SourceStatus
    last_error: str | None
    consecutive_errors: int

    model_config = {"from_attributes": True}


# ─── Entry ───────────────────────────────────────────────────
class EntryOut(BaseModel):
    id: uuid.UUID
    force_id: uuid.UUID
    force: ForceOut
    name: str
    abbreviation: str
    branch_in_service: str | None
    entry_type: EntryType
    commission_type: CommissionType
    written_exam: bool
    exam_name: str | None
    ssb_required: bool
    afsb_required: bool
    ncc_required: bool
    gate_required: bool
    employment_required: bool
    gender_restriction: GenderRestriction
    typical_age_min: int | None
    typical_age_max: int | None
    degree_required: str | None
    accepted_branches: list[str] | None
    minimum_percentage: float | None
    class12_physics_math_required: bool
    final_year_allowed: bool
    official_url: str | None
    expected_frequency: str | None
    is_active: bool
    user_applicable: bool
    notes: str | None

    model_config = {"from_attributes": True}


# ─── EligibilityRule ─────────────────────────────────────────
class EligibilityRuleOut(BaseModel):
    id: uuid.UUID
    min_age: int | None
    max_age: int | None
    dob_start: date | None
    dob_end: date | None
    degree_required: str | None
    accepted_branches: list[str] | None
    minimum_percentage: float | None
    gender: str
    final_year_allowed: bool
    ncc_certificate: str | None
    ncc_wing: str | None
    gate_subjects: list[str] | None
    gate_min_score: float | None
    employment_required: bool
    extra_conditions: dict[str, Any] | None

    model_config = {"from_attributes": True}


# ─── Notification ────────────────────────────────────────────
class NotificationOut(BaseModel):
    id: uuid.UUID
    entry_id: uuid.UUID
    entry: EntryOut
    notification_number: str | None
    published_at: datetime | None
    application_start: date | None
    application_end: date | None
    exam_date: date | None
    ssb_start: date | None
    course_commencement: date | None
    result_date: date | None
    source_type: SourceType
    source_url: str | None
    notification_url: str | None
    application_url: str | None
    content_hash: str | None
    last_checked_at: datetime | None
    status: NotificationStatus
    eligibility_rule: EligibilityRuleOut | None
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── User ────────────────────────────────────────────────────
class UserCreate(BaseModel):
    name: str
    dob: date
    gender: GenderEnum
    degree: str = "B.Tech"
    branch: str
    graduation_year: int | None = None
    is_final_year: bool = False
    percentage: float | None = None
    cgpa: float | None = None
    cgpa_scale: float | None = 10.0
    class12_physics: bool = True
    class12_math: bool = True
    has_ncc: bool = False
    ncc_wing: str | None = None
    ncc_certificate: str | None = None
    has_gate: bool = False
    gate_score: float | None = None
    gate_subject: str | None = None
    gate_year: int | None = None
    is_employed: bool = False
    notify_telegram: bool = False
    notify_desktop: bool = True
    telegram_chat_id: str | None = None


class UserUpdate(UserCreate):
    pass


class UserOut(UserCreate):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ─── Eligibility Check ───────────────────────────────────────
class EligibilityBreakdown(BaseModel):
    age: bool | str          # True / False / "VERIFY"
    degree: bool | str
    branch: bool | str
    percentage: bool | str
    gender: bool | str
    final_year: bool | str
    ncc: bool | str
    gate: bool | str
    employment: bool | str


class EligibilityResult(BaseModel):
    notification_id: uuid.UUID
    eligible: bool
    uncertain: bool
    breakdown: EligibilityBreakdown
