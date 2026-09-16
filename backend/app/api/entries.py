"""
Entries API — list and filter the officer-entry universe.
"""
import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models import Entry
from app.schemas import EntryOut

router = APIRouter()


@router.get("/", response_model=list[EntryOut])
async def list_entries(
    force: str | None = Query(None, description="Filter by force abbreviation"),
    applicable_only: bool = Query(True, description="Only show user-applicable entries"),
    db: AsyncSession = Depends(get_db),
) -> list[Entry]:
    stmt = select(Entry).options(selectinload(Entry.force))
    if applicable_only:
        stmt = stmt.where(Entry.user_applicable == True)  # noqa: E712
    if force:
        stmt = stmt.join(Entry.force).where(
            Entry.force.has(abbreviation=force.upper())
        )
    stmt = stmt.order_by(Entry.force_id, Entry.name)
    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.get("/{entry_id}", response_model=EntryOut)
async def get_entry(
    entry_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> Entry:
    result = await db.execute(
        select(Entry)
        .options(selectinload(Entry.force))
        .where(Entry.id == entry_id)
    )
    entry = result.scalar_one_or_none()
    if not entry:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Entry not found")
    return entry
