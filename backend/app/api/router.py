"""
API router — aggregates all sub-routers.
"""
from fastapi import APIRouter

from app.api import entries, news, notifications, pyq, sources, users
from app.resources import router as resources_router

api_router = APIRouter()

api_router.include_router(entries.router, prefix="/entries", tags=["entries"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["notifications"])
api_router.include_router(sources.router, prefix="/sources", tags=["sources"])
api_router.include_router(users.router, prefix="/user", tags=["user"])
api_router.include_router(news.router, prefix="/news", tags=["news"])
api_router.include_router(pyq.router, prefix="/pyq", tags=["pyq"])
api_router.include_router(resources_router.router, tags=["resources"])

