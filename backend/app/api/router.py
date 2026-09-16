"""
API router — aggregates all sub-routers.
"""
from fastapi import APIRouter

from app.api import entries, notifications, sources, users

api_router = APIRouter()

api_router.include_router(entries.router, prefix="/entries", tags=["entries"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["notifications"])
api_router.include_router(sources.router, prefix="/sources", tags=["sources"])
api_router.include_router(users.router, prefix="/user", tags=["user"])
