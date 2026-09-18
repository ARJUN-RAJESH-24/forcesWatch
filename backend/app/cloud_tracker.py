"""
ForcesWatch — Cloud Tracker Runner
Designed to run 24/7 in GitHub Actions or any serverless cron runner.

1. Initializes tables (SQLite / Postgres)
2. Seeds entries & sources if first run
3. Crawls all official defence portals (UPSC, Army, Navy, IAF, AFCAT, Coast Guard, TA)
4. Detects new notifications, registration windows, and approaching deadlines
5. Dispatches alerts directly to Telegram (@jawaan27bot)
"""
import asyncio
import json
import logging
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

# Ensure project root / backend is in sys.path
BASE_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(BASE_DIR / "backend"))

from app.config import get_settings
from app.database import AsyncSessionLocal, engine
from app.models.base import Base
from app.models.entry import Entry
from app.models.notification import Notification, NotificationStatus
from app.crawler.manager import CRAWLERS
from app.news.crawler import GovtNewsCrawler
from app.notifier.telegram import _send, send_new_notification_alert
from app.pyq.crawlers.upsc_pyq import UPSCPYQCrawler
from app.pyq.seed_data import seed_pyq_data
from app.seed.loader import load_entries, load_forces, load_sources
from app.ssb.ingest_zip import ingest_ssb_zip

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("cloud_tracker")
settings = get_settings()

STATE_FILE = BASE_DIR / "data" / "tracker_state.json"


def load_state() -> dict:
    if STATE_FILE.exists():
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to read state file: {e}")
    return {"last_run": None, "sources_status": {}, "seen_notifications": []}


def save_state(state: dict) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)
    logger.info(f"Updated tracker state saved to {STATE_FILE}")


async def init_db() -> None:
    """Ensure all tables exist."""
    logger.info("Initializing database tables...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables initialized.")


async def seed_data_if_needed() -> None:
    """Seed forces, sources, and entries if database is empty."""
    async with AsyncSessionLocal() as session:
        async with session.begin():
            force_map = await load_forces(session)
            source_map = await load_sources(session)
            await load_entries(session, force_map, source_map)
    logger.info("Seed data verified.")


async def run_cloud_crawl(state: dict) -> int:
    """Run all registered crawlers and send Telegram alerts for new items."""
    seen = set(state.get("seen_notifications", []))
    new_count = 0

    for source_id, crawler in CRAWLERS.items():
        logger.info(f"▶ Crawling {source_id}...")
        try:
            raw_notifications = await crawler.run()
            if not raw_notifications:
                logger.info(f"  No items returned from {source_id}")
                continue

            for raw in raw_notifications:
                item_key = f"{raw.entry_abbreviation}_{raw.notification_number or raw.source_url or raw.notification_url}"
                if item_key not in seen:
                    logger.info(f"🚨 NEW NOTIFICATION: {raw.entry_abbreviation} ({raw.notification_number})")
                    seen.add(item_key)
                    new_count += 1
                    
                    # Send Telegram alert
                    try:
                        await send_new_notification_alert(
                            entry_name=raw.entry_abbreviation,
                            notification_number=raw.notification_number,
                            source_url=raw.source_url or (raw.notification_url or ""),
                        )
                    except Exception as err:
                        logger.error(f"Failed to send Telegram alert: {err}")
        except Exception as exc:
            logger.error(f"Error crawling {source_id}: {exc}")

    state["seen_notifications"] = sorted(list(seen))
    state["last_run"] = datetime.now(timezone.utc).isoformat()
    return new_count


async def main() -> None:
    logger.info("=" * 60)
    logger.info(f"ForcesWatch 24/7 Cloud Tracker starting at {datetime.now(timezone.utc).isoformat()}")
    logger.info(f"Telegram configured: {bool(settings.telegram_bot_token and settings.telegram_chat_id)}")
    logger.info("=" * 60)

    # 1. Initialize schema & seed
    await init_db()
    await seed_data_if_needed()
    await seed_pyq_data()

    # 2. Load cloud tracker state
    state = load_state()

    # 3. Crawl recruitment portals & dispatch alerts
    new_items = await run_cloud_crawl(state)
    logger.info(f"Recruitment crawl completed. {new_items} new notification(s) detected.")

    # 4. Crawl UPSC official Previous Question Papers & Answer Keys repository
    logger.info("Scanning UPSC Previous Question Papers & Answer Keys...")
    try:
        new_papers = await UPSCPYQCrawler().crawl_and_sync()
        logger.info(f"Indexed {new_papers} new official past question paper(s).")
    except Exception as e:
        logger.error(f"UPSC PYQ crawler error: {e}")

    # 5. Crawl Official Government Current Affairs (NewsOnAir, DD News, PIB)
    logger.info("Crawling official government current affairs (NewsOnAir, DD News, PIB)...")
    try:
        new_news = await GovtNewsCrawler().crawl_and_sync()
        logger.info(f"Indexed {new_news} official government news article(s).")
    except Exception as e:
        logger.error(f"Government news crawler error: {e}")

    # 6. Ingest local SSB.zip if available
    ssb_zip_path = r"C:\Users\ARJUN\Downloads\SSB.zip"
    if os.path.exists(ssb_zip_path):
        logger.info(f"Ingesting SSB materials from {ssb_zip_path}...")
        try:
            new_oir = await ingest_ssb_zip(ssb_zip_path)
            logger.info(f"Ingested {new_oir} OIR question(s) from SSB.zip.")
        except Exception as e:
            logger.error(f"SSB ingestion error: {e}")

    # 7. Dispatch Daily Cadet News, Workout & GK Flashcard (once per day)
    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if state.get("last_daily_briefing") != today_str and settings.telegram_enabled:
        logger.info("Broadcasting daily cadet news briefing, physical workout & GK flashcard...")
        try:
            from app.pyq.bot_handlers import (
                handle_daily_news_briefing,
                handle_gk_tip_command,
                handle_workout_command,
            )
            await handle_daily_news_briefing(settings.telegram_chat_id)
            await handle_gk_tip_command(settings.telegram_chat_id)
            await handle_workout_command(settings.telegram_chat_id)
            state["last_daily_briefing"] = today_str
        except Exception as err:
            logger.warning(f"Failed to dispatch daily briefing: {err}")

    # 8. Synchronize Study Resources (Playlists & Books from Physics Wallah, Arihant, etc.)
    logger.info("Synchronizing study resources and YouTube playlists...")
    try:
        from app.resources.updater import StudyResourcesUpdater
        StudyResourcesUpdater().sync_resources()
    except Exception as e:
        logger.warning(f"Study resources sync error: {e}")

    # 9. Process any pending interactive Telegram user commands
    try:
        from app.pyq.bot_listener import process_pending_updates
        drained = await process_pending_updates()
        if drained > 0:
            logger.info(f"Processed and replied to {drained} pending Telegram user command(s).")
    except Exception as e:
        logger.warning(f"Pending updates processing error: {e}")

    # 10. Save state
    save_state(state)
    logger.info("Cloud Tracker finished successfully.")


if __name__ == "__main__":
    asyncio.run(main())
