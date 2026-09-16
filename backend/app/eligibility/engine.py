"""
Eligibility Engine — checks a user profile against a notification's eligibility rules.

Returns a per-field breakdown with values:
  True    → requirement met
  False   → requirement NOT met (ineligible)
  "VERIFY" → ambiguous, needs manual verification
  "N/A"   → requirement not applicable to this entry
"""
import uuid
from datetime import date, datetime, timezone

from app.models import Notification, User
from app.models.eligibility_rule import EligibilityRule
from app.schemas import EligibilityBreakdown, EligibilityResult

# How close to the age limit before we flag as VERIFY (within X months)
AGE_VERIFY_THRESHOLD_DAYS = 30


def _branch_matches(user_branch: str, accepted: list[str]) -> bool | str:
    """Check if user's engineering branch is in the accepted list."""
    if not accepted:
        return "VERIFY"
    if "ANY" in [b.upper() for b in accepted]:
        return True
    user_branch_upper = user_branch.upper().replace(" ", "").replace("&", "").replace("AND", "")
    for b in accepted:
        norm = b.upper().replace(" ", "").replace("&", "").replace("AND", "")
        if user_branch_upper in norm or norm in user_branch_upper:
            return True
    return False


def _check_age(
    dob: date,
    dob_start: date | None,
    dob_end: date | None,
    min_age: int | None,
    max_age: int | None,
    reference_date: date | None = None,
) -> bool | str:
    """
    Check age eligibility.
    Prefers dob_start/dob_end window over min/max age if available.
    Returns VERIFY if within threshold of limits.
    """
    today = reference_date or datetime.now(timezone.utc).date()

    if dob_start and dob_end:
        if dob_start <= dob <= dob_end:
            # Check if near boundary
            days_from_start = (dob - dob_start).days
            days_from_end = (dob_end - dob).days
            if days_from_start < AGE_VERIFY_THRESHOLD_DAYS or days_from_end < AGE_VERIFY_THRESHOLD_DAYS:
                return "VERIFY"
            return True
        return False

    if min_age and max_age:
        # Compute age at reference date
        age_years = (
            today.year - dob.year
            - ((today.month, today.day) < (dob.month, dob.day))
        )
        if age_years < min_age:
            return False
        if age_years > max_age:
            return False
        # Near limit?
        if age_years == max_age:
            return "VERIFY"
        return True

    return "VERIFY"  # No age data in rules — cannot determine


def _check_degree(user_degree: str, required: str | None) -> bool | str:
    if not required:
        return True  # No restriction
    user_deg = user_degree.upper()
    req = required.upper()
    if req in ("GRADUATION", "GRADUATE", "ANY"):
        return True
    if req == "ENGINEERING":
        # B.Tech, B.E., B.Engg all count
        if any(x in user_deg for x in ("B.TECH", "BTECH", "B.E", "BENG", "ENGG")):
            return True
        return False
    # Exact match fallback
    if req in user_deg:
        return True
    return "VERIFY"


def _check_percentage(
    user_pct: float | None, user_cgpa: float | None, cgpa_scale: float | None,
    required_pct: float | None
) -> bool | str:
    if not required_pct:
        return True  # No minimum set
    if user_pct:
        return user_pct >= required_pct
    if user_cgpa and cgpa_scale:
        # Convert CGPA to percentage (approximate: multiply by 10 for 10-point scale)
        approx_pct = (user_cgpa / cgpa_scale) * 100
        if approx_pct >= required_pct:
            return True
        if approx_pct >= required_pct - 5:  # Within 5% — flag for verification
            return "VERIFY"
        return False
    return "VERIFY"  # No marks data at all


def _check_gender(user_gender: str, rule_gender: str) -> bool:
    if rule_gender == "ALL":
        return True
    return user_gender.upper() == rule_gender.upper()


def _check_ncc(user: User, rule: EligibilityRule | None, entry_ncc_required: bool) -> bool | str:
    if not entry_ncc_required:
        return "N/A"
    if not rule or not rule.ncc_certificate:
        return "N/A"
    if not user.has_ncc:
        return False
    # Check certificate level
    cert_order = {"A": 1, "B": 2, "C": 3}
    required_level = cert_order.get(rule.ncc_certificate.upper(), 0)
    user_level = cert_order.get((user.ncc_certificate or "").upper(), 0)
    if user_level < required_level:
        return False
    # Check wing if specified
    if rule.ncc_wing and user.ncc_wing:
        if rule.ncc_wing.upper() != user.ncc_wing.upper():
            return False
    return True


def _check_gate(user: User, rule: EligibilityRule | None, entry_gate_required: bool) -> bool | str:
    if not entry_gate_required:
        return "N/A"
    if not rule or not rule.gate_subjects:
        return "N/A"
    if not user.has_gate or not user.gate_subject:
        return False
    # Check subject
    user_subj = user.gate_subject.upper().replace(" ", "")
    for subj in rule.gate_subjects:
        norm = subj.upper().replace(" ", "")
        if user_subj in norm or norm in user_subj:
            # Check minimum score if specified
            if rule.gate_min_score and user.gate_score:
                if user.gate_score < rule.gate_min_score:
                    return False
            return True
    return False


def _check_employment(user: User, entry_requires: bool, rule: EligibilityRule | None) -> bool | str:
    requires = (rule.employment_required if rule else None) or entry_requires
    if not requires:
        return "N/A"
    return user.is_employed


def _check_final_year(user: User, rule_allows: bool | None, entry_allows: bool) -> bool | str:
    # If user is not final year, this check is N/A
    if not user.is_final_year:
        return True  # Already graduated — no issue
    allows = rule_allows if rule_allows is not None else entry_allows
    if allows:
        return "VERIFY"  # Final year allowed but need to verify exact cutoff date
    return False


def check_eligibility_for_notification(
    user: User,
    notification: Notification,
) -> EligibilityResult:
    """
    Core eligibility check. Returns EligibilityResult with per-field breakdown.
    Uses notification's EligibilityRule if present; falls back to entry defaults.
    """
    entry = notification.entry
    rule: EligibilityRule | None = notification.eligibility_rule

    # Age — prefer rule's dob window, else entry's typical age
    age_result = _check_age(
        dob=user.dob,
        dob_start=rule.dob_start if rule else None,
        dob_end=rule.dob_end if rule else None,
        min_age=rule.min_age if rule else entry.typical_age_min,
        max_age=rule.max_age if rule else entry.typical_age_max,
        reference_date=notification.course_commencement,  # Age reckoned at commencement
    )

    # Degree
    required_degree = (rule.degree_required if rule else None) or entry.degree_required
    degree_result = _check_degree(user.degree, required_degree)

    # Branch
    accepted_branches = (rule.accepted_branches if rule else None) or entry.accepted_branches or []
    branch_result = _branch_matches(user.branch, accepted_branches)

    # Percentage
    min_pct = (rule.minimum_percentage if rule else None) or entry.minimum_percentage
    pct_result = _check_percentage(user.percentage, user.cgpa, user.cgpa_scale, min_pct)

    # Gender
    rule_gender = (rule.gender if rule else None) or entry.gender_restriction
    gender_result = _check_gender(user.gender, str(rule_gender))

    # Final year
    rule_final_year = rule.final_year_allowed if rule else None
    final_year_result = _check_final_year(user, rule_final_year, entry.final_year_allowed)

    # NCC
    ncc_result = _check_ncc(user, rule, entry.ncc_required)

    # GATE
    gate_result = _check_gate(user, rule, entry.gate_required)

    # Employment
    employment_result = _check_employment(user, entry.employment_required, rule)

    breakdown = EligibilityBreakdown(
        age=age_result,
        degree=degree_result,
        branch=branch_result,
        percentage=pct_result,
        gender=gender_result,
        final_year=final_year_result,
        ncc=ncc_result,
        gate=gate_result,
        employment=employment_result,
    )

    # Eligible = no field is False
    field_values = [
        age_result, degree_result, branch_result, pct_result,
        gender_result, final_year_result, ncc_result, gate_result, employment_result,
    ]
    eligible = all(v is not False for v in field_values)
    uncertain = eligible and any(v == "VERIFY" for v in field_values)

    return EligibilityResult(
        notification_id=notification.id,
        eligible=eligible,
        uncertain=uncertain,
        breakdown=breakdown,
    )
