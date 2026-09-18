"""
APScheduler configuration — crawl schedules for each source.

Priorities:
  HIGH   → every 1 hour   (UPSC, Army, Navy, IAF, AFCAT)
  MEDIUM → every 2 hours  (Coast Guard)
  LOW    → every 6 hours  (Territorial Army)
"""
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.crawler.manager import crawl_all, crawl_source

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler(timezone="Asia/Kolkata")


def start_scheduler() -> None:
    # HIGH priority — every 1 hour
    for source_id in ["UPSC", "ARMY", "NAVY", "IAF", "AFCAT"]:
        scheduler.add_job(
            crawl_source,
            trigger=IntervalTrigger(hours=1),
            args=[source_id],
            id=f"crawl_{source_id.lower()}",
            name=f"Crawl {source_id}",
            replace_existing=True,
            misfire_grace_time=300,
        )

    # MEDIUM priority — every 2 hours
    for source_id in ["ICG"]:
        scheduler.add_job(
            crawl_source,
            trigger=IntervalTrigger(hours=2),
            args=[source_id],
            id=f"crawl_{source_id.lower()}",
            name=f"Crawl {source_id}",
            replace_existing=True,
            misfire_grace_time=300,
        )

    # LOW priority — every 6 hours
    for source_id in ["TA"]:
        scheduler.add_job(
            crawl_source,
            trigger=IntervalTrigger(hours=6),
            args=[source_id],
            id=f"crawl_{source_id.lower()}",
            name=f"Crawl {source_id}",
            replace_existing=True,
            misfire_grace_time=600,
        )

    # Deadline checker — runs every 30 minutes
    scheduler.add_job(
        _check_deadlines,
        trigger=IntervalTrigger(minutes=30),
        id="deadline_checker",
        name="Deadline Checker",
        replace_existing=True,
    )

    # Official government news crawler — runs every 3 hours
    from app.news.crawler import GovtNewsCrawler
    scheduler.add_job(
        GovtNewsCrawler().crawl_and_sync,
        trigger=IntervalTrigger(hours=3),
        id="crawl_news",
        name="Crawl Official News",
        replace_existing=True,
        misfire_grace_time=300,
    )

    # Run all crawlers once immediately on startup
    scheduler.add_job(
        crawl_all,
        id="startup_crawl",
        name="Startup crawl",
        replace_existing=True,
    )

    scheduler.start()
    logger.info("⏰ Scheduler started with %d jobs", len(scheduler.get_jobs()))


def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("⏰ Scheduler stopped")


async def _check_deadlines() -> None:
    """
    Check all open notifications for approaching deadlines.
    Sends 🟠 alert if application_end is within 72 hours.
    """
    from datetime import datetime, timedelta, timezone

    from sqlalchemy import select

    from app.database import AsyncSessionLocal
    from app.models import Notification
    from app.models.notification import NotificationStatus
    from app.notifier.telegram import send_deadline_alert

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Notification).where(
                Notification.status == NotificationStatus.REGISTRATION_OPEN,
                Notification.application_end.isnot(None),
            )
        )
        notifications = result.scalars().all()

    now = datetime.now(timezone.utc)
    for notif in notifications:
        if notif.application_end:
            deadline_dt = datetime.combine(
                notif.application_end,
                datetime.min.time(),
            ).replace(tzinfo=timezone.utc)
            hours_left = (deadline_dt - now).total_seconds() / 3600
            if 0 < hours_left <= 72:
                from sqlalchemy.orm import selectinload
                async with AsyncSessionLocal() as session:
                    full = await session.get(
                        Notification,
                        notif.id,
                        options=[selectinload(Notification.entry)],
                    )
                    if full:
                        await send_deadline_alert(
                            entry_name=full.entry.name,
                            notification_number=full.notification_number,
                            hours_remaining=int(hours_left),
                            application_url=full.application_url,
                        )
