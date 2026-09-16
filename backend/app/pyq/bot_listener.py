"""
Telegram Interactive Bot Listener for @jawaan27bot.
Handles incoming commands (/practice, /trends, /ssb, /stats, /ans) via Telegram getUpdates.
"""
import asyncio
import logging
import sys
from pathlib import Path

# Ensure backend directory is in sys.path
BASE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE_DIR))

import httpx

from app.config import get_settings
from app.database import engine
from app.models.base import Base
from app.notifier.telegram import _send, answer_callback_query
from app.pyq.bot_handlers import (
    handle_answer_submission,
    handle_books_command,
    handle_callback_query,
    handle_entries_info_command,
    handle_files_command,
    handle_gk_tip_command,
    handle_menu_command,
    handle_news_command,
    handle_oir_answer,
    handle_oir_command,
    handle_playlists_command,
    handle_practice_command,
    handle_send_paper_command,
    handle_srt_command,
    handle_ssb_track_command,
    handle_trends_command,
    handle_user_stats_command,
    handle_wat_command,
    handle_workout_command,
)
from app.pyq.seed_data import seed_pyq_data

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("bot_listener")
settings = get_settings()


async def process_message(chat_id: str, text: str) -> None:
    text = text.strip()
    cmd = text.split()[0].lower() if text else ""

    if cmd in ["/menu", "/start", "/help"]:
        await handle_menu_command(chat_id)

    elif cmd in ["/files", "/papers", "/file", "/paper"]:
        parts = text.split()
        exam = parts[1].upper() if len(parts) > 1 else "ALL"
        year = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else None
        await handle_files_command(chat_id, exam_code=exam, year=year)

    elif cmd in ["/get_paper", "/get_pdf", "/download_paper", "/doc"]:
        parts = text.split()
        if len(parts) > 1:
            await handle_send_paper_command(chat_id, parts[1])
        else:
            await _send("Usage: <code>/get_paper &lt;paper_id&gt;</code>\nExample: <code>/get_paper cds_24_1_eng</code>", chat_id=chat_id)

    elif cmd in ["/info", "/entries", "/entry"]:
        await handle_entries_info_command(chat_id)

    elif cmd in ["/books", "/study"]:
        parts = text.split()
        exam = parts[1].upper() if len(parts) > 1 else "ALL"
        await handle_books_command(chat_id, exam_code=exam)

    elif cmd in ["/playlists", "/videos"]:
        parts = text.split()
        exam = parts[1].upper() if len(parts) > 1 else "ALL"
        await handle_playlists_command(chat_id, exam_code=exam)

    elif cmd in ["/refresh_resources", "/sync_resources"]:
        from app.resources.service import resources_service
        data = resources_service.refresh(force=True)
        await _send(
            f"✅ <b>STUDY RESOURCES SYNCHRONIZED!</b>\n\n"
            f"• 📚 Books: <b>{len(data.get('books', []))}</b> (Physics Wallah, Arihant, Disha, Lucent)\n"
            f"• 📺 YouTube Series: <b>{len(data.get('playlists', []))}</b> (Defence Wallah, CDS Journey, etc.)\n"
            f"• 📅 Edition Coverage: <b>2025–2026</b>\n"
            f"• 🕒 Last Updated: <code>{data.get('last_updated', '')}</code>",
            chat_id=chat_id,
        )

    elif cmd in ["/gk", "/tip"]:
        await handle_gk_tip_command(chat_id)

    elif cmd in ["/workout", "/fitness"]:
        await handle_workout_command(chat_id)

    elif cmd == "/practice":
        parts = text.split()
        exam = parts[1].upper() if len(parts) > 1 else "CDS"
        await handle_practice_command(chat_id, exam_code=exam)

    elif cmd in ["/ans", "/answer"]:
        parts = text.split()
        if len(parts) >= 3:
            q_id = parts[1]
            chosen = parts[2]
            await handle_answer_submission(chat_id, q_id, chosen)
        else:
            await _send("Usage: <code>/ans <question_id> <A|B|C|D></code>")

    elif cmd == "/oir":
        parts = text.split()
        count = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 20
        time_lim = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 15
        await handle_oir_command(chat_id, count=count, time_limit=time_lim)

    elif cmd == "/oir_ans":
        parts = text.split()
        if len(parts) >= 4:
            s_id = parts[1]
            q_id = parts[2]
            chosen = parts[3]
            await handle_oir_answer(chat_id, s_id, q_id, chosen)
        else:
            await _send("Usage: <code>/oir_ans <session_id> <question_id> <A|B|C|D></code>")

    elif cmd == "/wat":
        await handle_wat_command(chat_id)

    elif cmd == "/srt":
        await handle_srt_command(chat_id)

    elif cmd == "/news":
        parts = text.split()
        cat = parts[1].upper() if len(parts) > 1 else "ALL"
        await handle_news_command(chat_id, category_filter=cat)

    elif cmd == "/trends":
        parts = text.split()
        exam = parts[1].upper() if len(parts) > 1 else "CDS"
        await handle_trends_command(chat_id, exam_code=exam)

    elif cmd == "/ssb":
        await handle_ssb_track_command(chat_id)

    elif cmd == "/stats":
        await handle_user_stats_command(chat_id)


async def poll_bot() -> None:
    """Polls Telegram for incoming user commands."""
    if not settings.telegram_bot_token:
        logger.error("No Telegram token configured.")
        return

    # Ensure tables and seed data
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await seed_pyq_data()

    logger.info("🤖 ForcesWatch Telegram Bot Listener started. Listening for commands...")
    offset = 0

    async with httpx.AsyncClient(timeout=30.0) as client:
        while True:
            try:
                url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/getUpdates"
                resp = await client.get(url, params={"offset": offset, "timeout": 20})
                if resp.status_code == 200:
                    data = resp.json()
                    for update in data.get("result", []):
                        offset = update["update_id"] + 1

                        # 1. Handle inline keyboard button taps (callback_query)
                        cb_query = update.get("callback_query")
                        if cb_query:
                            cq_id = cb_query.get("id")
                            cb_data = cb_query.get("data", "")
                            from_user = cb_query.get("from", {})
                            chat_id = str(from_user.get("id", ""))
                            if chat_id and cb_data:
                                logger.info(f"Received inline tap '{cb_data}' from chat {chat_id}")
                                if cq_id:
                                    await answer_callback_query(cq_id)
                                await handle_callback_query(chat_id, cb_data)
                            continue

                        # 2. Handle standard text commands (message)
                        msg = update.get("message", {})
                        chat = msg.get("chat", {})
                        chat_id = str(chat.get("id", ""))
                        text = msg.get("text", "")
                        if text and chat_id:
                            logger.info(f"Received command '{text}' from chat {chat_id}")
                            await process_message(chat_id, text)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Polling error: {e}")
async def process_pending_updates() -> int:
    """Processes all currently pending Telegram messages in queue and returns count."""
    if not settings.telegram_bot_token:
        return 0

    processed_count = 0
    async with httpx.AsyncClient(timeout=15.0) as client:
        try:
            url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/getUpdates"
            resp = await client.get(url)
            if resp.status_code == 200:
                data = resp.json()
                for update in data.get("result", []):
                    u_id = update["update_id"]
                    cb_query = update.get("callback_query")
                    if cb_query:
                        cq_id = cb_query.get("id")
                        cb_data = cb_query.get("data", "")
                        from_user = cb_query.get("from", {})
                        chat_id = str(from_user.get("id", ""))
                        if chat_id and cb_data:
                            if cq_id:
                                await answer_callback_query(cq_id)
                            await handle_callback_query(chat_id, cb_data)
                            processed_count += 1

                    msg = update.get("message", {})
                    chat = msg.get("chat", {})
                    chat_id = str(chat.get("id", ""))
                    text = msg.get("text", "")
                    if text and chat_id:
                        await process_message(chat_id, text)
                        processed_count += 1

                    await client.get(url, params={"offset": u_id + 1})
        except Exception as err:
            logger.error(f"Error processing pending updates: {err}")

    return processed_count


if __name__ == "__main__":
    asyncio.run(poll_bot())
