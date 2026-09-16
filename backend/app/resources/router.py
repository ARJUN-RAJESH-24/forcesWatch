from fastapi import APIRouter, Query
from typing import Optional, List, Dict, Any
from app.resources.service import resources_service

router = APIRouter(prefix="/resources", tags=["Curated Preparation Resources"])

@router.get("/all")
async def get_all_resources():
    """Retrieve all curated books, video channels, playlists, and workout plans."""
    return resources_service.get_all()

@router.get("/books")
async def get_books(exam: Optional[str] = Query(None, description="Filter by exam e.g. CDS, AFCAT, NDA, CAPF")):
    """Get recommended standard reference books by exam."""
    return resources_service.get_books(exam)

@router.get("/playlists")
async def get_playlists(exam: Optional[str] = Query(None, description="Filter by exam e.g. CDS, AFCAT")):
    """Get curated YouTube video playlists (Maths, English, GK, Reasoning)."""
    return resources_service.get_playlists(exam)

@router.get("/channels")
async def get_channels(exam: Optional[str] = Query(None, description="Filter by exam")):
    """Get recommended verified YouTube channels."""
    return resources_service.get_youtube_channels(exam)

@router.get("/combos")
async def get_combos():
    """Get curated textbook combinations for balanced preparation."""
    return resources_service.get_combos()

@router.get("/gk-daily")
async def get_daily_gk():
    """Get today's high-yield GK flashcard / repeated PYQ concept."""
    return resources_service.get_daily_gk_tip()

@router.get("/fitness")
async def get_fitness():
    """Get today's cadet physical readiness drill and academy benchmarks."""
    return resources_service.get_today_workout()
