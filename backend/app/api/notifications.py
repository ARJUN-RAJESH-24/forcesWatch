"""
Notifications API — list detected notification cycles, trigger eligibility check.
"""
import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.eligibility.engine import check_eligibility_for_notification
from app.models import Notification, User
from app.schemas import EligibilityResult, NotificationOut

router = APIRouter()


@router.get("/", response_model=list[NotificationOut])
async def list_notifications(
    status: str | None = Query(None),
    entry_id: uuid.UUID | None = Query(None),
    db: AsyncSession = Depends(get_db),
) -> list[Notification]:
    stmt = (
        select(Notification)
        .options(
            selectinload(Notification.entry).selectinload("force"),
            selectinload(Notification.eligibility_rule),
        )
        .order_by(Notification.created_at.desc())
    )
    if status:
        from app.models.notification import NotificationStatus
        stmt = stmt.where(Notification.status == NotificationStatus(status.upper()))
    if entry_id:
        stmt = stmt.where(Notification.entry_id == entry_id)

    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.get("/{notification_id}", response_model=NotificationOut)
async def get_notification(
    notification_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> Notification:
    result = await db.execute(
        select(Notification)
        .options(
            selectinload(Notification.entry).selectinload("force"),
            selectinload(Notification.eligibility_rule),
        )
        .where(Notification.id == notification_id)
    )
    notification = result.scalar_one_or_none()
    if not notification:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Notification not found")
    return notification


@router.get("/{notification_id}/eligibility", response_model=EligibilityResult)
async def check_eligibility(
    notification_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> EligibilityResult:
    """Check current user's eligibility for a specific notification."""
    # Get user (single-user mode: take the first user)
    user_result = await db.execute(select(User).limit(1))
    user = user_result.scalar_one_or_none()
    if not user:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="No user profile configured")

    notif_result = await db.execute(
        select(Notification)
        .options(
            selectinload(Notification.entry),
            selectinload(Notification.eligibility_rule),
        )
        .where(Notification.id == notification_id)
    )
    notification = notif_result.scalar_one_or_none()
    if not notification:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Notification not found")

    return check_eligibility_for_notification(user, notification)
