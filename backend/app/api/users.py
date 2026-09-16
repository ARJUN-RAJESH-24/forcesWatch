"""
User API — manage the single user profile and view eligibility summary.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Notification, User
from app.schemas import EligibilityResult, UserCreate, UserOut, UserUpdate

router = APIRouter()


@router.get("/profile", response_model=UserOut)
async def get_profile(db: AsyncSession = Depends(get_db)) -> User:
    result = await db.execute(select(User).limit(1))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="No profile configured yet")
    return user


@router.post("/profile", response_model=UserOut)
async def create_profile(data: UserCreate, db: AsyncSession = Depends(get_db)) -> User:
    result = await db.execute(select(User).limit(1))
    existing = result.scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=400,
            detail="Profile already exists. Use PUT to update.",
        )
    user = User(**data.model_dump())
    db.add(user)
    await db.flush()
    return user


@router.put("/profile", response_model=UserOut)
async def update_profile(data: UserUpdate, db: AsyncSession = Depends(get_db)) -> User:
    result = await db.execute(select(User).limit(1))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="No profile configured yet")
    for key, value in data.model_dump().items():
        setattr(user, key, value)
    return user


@router.get("/eligibility", response_model=list[EligibilityResult])
async def get_all_eligibility(db: AsyncSession = Depends(get_db)) -> list[EligibilityResult]:
    """Return eligibility breakdown for ALL active notifications."""
    from sqlalchemy.orm import selectinload

    from app.eligibility.engine import check_eligibility_for_notification

    user_result = await db.execute(select(User).limit(1))
    user = user_result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="No user profile configured")

    notif_result = await db.execute(
        select(Notification)
        .options(
            selectinload(Notification.entry),
            selectinload(Notification.eligibility_rule),
        )
    )
    notifications = list(notif_result.scalars().all())

    return [check_eligibility_for_notification(user, n) for n in notifications]
