"""
News API Router — Exposes official government news and defence briefings.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.news import NewsArticle

router = APIRouter()


@router.get("/")
async def list_news(
    category: str = Query("ALL", description="DEFENCE, NATIONAL, INTERNATIONAL, GEOGRAPHY_ENVIRONMENT, ALL"),
    limit: int = Query(25, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(NewsArticle).order_by(NewsArticle.created_at.desc())
    if category.upper() != "ALL":
        stmt = stmt.where(NewsArticle.category == category.upper())
    stmt = stmt.limit(limit)

    res = await db.execute(stmt)
    articles = res.scalars().all()
    return [
        {
            "id": str(a.id),
            "title": a.title,
            "summary": a.summary,
            "category": a.category,
            "source_name": a.source_name,
            "source_url": a.source_url,
            "published_at": a.published_at,
            "is_defence_critical": a.is_defence_critical,
        }
        for a in articles
    ]
