"""
Sources API — view source health and trigger manual crawls.
"""
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Source
from app.schemas import SourceOut

router = APIRouter()


@router.get("/", response_model=list[SourceOut])
async def list_sources(db: AsyncSession = Depends(get_db)) -> list[Source]:
    result = await db.execute(select(Source).order_by(Source.source_id))
    return list(result.scalars().all())


@router.post("/{source_id}/crawl")
async def trigger_crawl(
    source_id: str,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Manually trigger a crawl for a specific source."""
    result = await db.execute(
        select(Source).where(Source.source_id == source_id.upper())
    )
    source = result.scalar_one_or_none()
    if not source:
        raise HTTPException(status_code=404, detail=f"Source '{source_id}' not found")

    # Import here to avoid circular imports at module level
    from app.crawler.manager import crawl_source
    await crawl_source(source_id.upper())

    return {"status": "crawl_triggered", "source_id": source_id.upper()}
