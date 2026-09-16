"""
Crawler manager — registry of all crawlers + persistence of extracted notifications.
"""
import logging

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.crawler.airforce import AFCATPortalCrawler, AirForceCrawler
from app.crawler.army import ArmyCrawler
from app.crawler.base import RawNotification
from app.crawler.coastguard import CoastGuardCrawler
from app.crawler.navy import NavyCrawler
from app.crawler.territorialarmy import TerritorialArmyCrawler
from app.crawler.upsc import UPSCCrawler
from app.database import AsyncSessionLocal
from app.models import Entry, Notification
from app.models.notification import NotificationStatus, SourceType
from app.notifier.telegram import send_new_notification_alert

logger = logging.getLogger(__name__)

# Registry: source_id → crawler instance
CRAWLERS = {
    "UPSC": UPSCCrawler(),
    "ARMY": ArmyCrawler(),
    "NAVY": NavyCrawler(),
    "IAF": AirForceCrawler(),
    "AFCAT": AFCATPortalCrawler(),
    "ICG": CoastGuardCrawler(),
    "TA": TerritorialArmyCrawler(),
}


async def crawl_source(source_id: str) -> None:
    """Run a single crawler and persist any new notifications found."""
    crawler = CRAWLERS.get(source_id)
    if not crawler:
        logger.warning(f"No crawler registered for source_id={source_id}")
        return

    logger.info(f"▶ Crawling {source_id}...")
    raw_notifications = await crawler.run()

    if not raw_notifications:
        return

    for raw in raw_notifications:
        await _persist_notification(raw)


async def crawl_all() -> None:
    """Run all crawlers sequentially."""
    for source_id in CRAWLERS:
        try:
            await crawl_source(source_id)
        except Exception as exc:
            logger.error(f"Error crawling {source_id}: {exc}")


async def _persist_notification(raw: RawNotification) -> None:
    """
    Upsert a notification from a raw crawl result.
    - Look up the entry by abbreviation
    - Check if a notification with this content_hash already exists
    - If new → create + trigger eligibility check + notify
    """
    async with AsyncSessionLocal() as session:
        async with session.begin():
            # Find the entry
            entry_result = await session.execute(
                select(Entry).where(Entry.abbreviation == raw.entry_abbreviation)
            )
            entry = entry_result.scalar_one_or_none()
            if not entry:
                logger.warning(f"Unknown entry abbreviation: {raw.entry_abbreviation}")
                return

            # Check for existing notification with same notification_number
            if raw.notification_number:
                existing_result = await session.execute(
                    select(Notification).where(
                        Notification.entry_id == entry.id,
                        Notification.notification_number == raw.notification_number,
                    )
                )
                existing = existing_result.scalar_one_or_none()
                if existing:
                    # Update URLs if we have new ones
                    if raw.notification_url and not existing.notification_url:
                        existing.notification_url = raw.notification_url
                    if raw.application_url and not existing.application_url:
                        existing.application_url = raw.application_url
                    logger.debug(f"Notification already exists: {raw.notification_number}")
                    return

            # Create new notification
            notification = Notification(
                entry_id=entry.id,
                notification_number=raw.notification_number,
                source_type=SourceType.OFFICIAL,
                source_url=raw.source_url,
                notification_url=raw.notification_url,
                application_url=raw.application_url,
                raw_text=raw.raw_text,
                status=NotificationStatus.NOTIFICATION_RELEASED,
            )
            session.add(notification)
            await session.flush()

            logger.info(
                f"🆕 New notification: {entry.abbreviation} "
                f"({raw.notification_number or 'unnumbered'})"
            )

    # Send Telegram alert (outside transaction)
    try:
        await send_new_notification_alert(entry.name, raw.notification_number, raw.source_url)
    except Exception as exc:
        logger.error(f"Telegram alert failed: {exc}")
