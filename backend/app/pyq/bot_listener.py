"""
Telegram Interactive Bot Listener for @jawaan27bot.
Handles incoming commands (/practice, /trends, /ssb, /stats, /ans) via Telegram getUpdates.
"""
import asyncio
import logging

import httpx

from app.config import get_settings
from app.database import engine
from app.models.base import Base
from app.notifier.telegram import _send
from app.pyq.bot_handlers import (
    handle_answer_submission,
    handle_books_command,
    handle_gk_tip_command,
    handle_news_command,
    handle_oir_answer,
    handle_oir_command,
    handle_playlists_command,
    handle_practice_command,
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

    if cmd in ["/start", "/help"]:
        msg = (
            "🛡️ <b>FORCESWATCH — COMMAND MENU</b>\n\n"
            "<b>Recruitment Alerts:</b>\n"
            "• <i>Continuous 24/7 monitoring of UPSC, Army, Navy, IAF, AFCAT, Coast Guard, TA.</i>\n\n"
            "<b>Written Exam PYQs & Analytics:</b>\n"
            "• <code>/practice [CDS|AFCAT]</code> — Interactive question with instant evaluation\n"
            "• <code>/trends</code> — 10-year official topic weightage report for CDS\n"
            "• <code>/stats</code> — Your practice accuracy and identified weak topics\n\n"
            "<b>SSB & OIR Preparation:</b>\n"
            "• <code>/oir [count] [time]</code> — Timed OIR test tracking speed & accuracy separately\n"
            "• <code>/wat</code> — 15-second Word Association flashcard drill\n"
            "• <code>/srt</code> — Situation Reaction Test practical dilemma\n"
            "• <code>/ssb</code> — Preparation roadmap for direct technical entries\n\n"
            "<b>Curated Study Resources & Military Fitness:</b>\n"
            "• <code>/books [CDS|AFCAT|NDA|CAPF]</code> — Vetted textbooks & study combos\n"
            "• <code>/playlists [CDS|AFCAT]</code> — Verified YouTube full courses & video lectures\n"
            "• <code>/gk</code> — Daily high-yield repeated PYQ flashcard\n"
            "• <code>/workout</code> — Today's cadet physical readiness drill & PFT benchmarks\n\n"
            "<b>Official Government Current Affairs:</b>\n"
            "• <code>/news [DEFENCE|NATIONAL|ALL]</code> — Top briefings from NewsOnAir & DD News\n"
        )
        await _send(msg)

    elif cmd in ["/books", "/study"]:
        parts = text.split()
        exam = parts[1].upper() if len(parts) > 1 else "ALL"
        await handle_books_command(chat_id, exam_code=exam)

    elif cmd in ["/playlists", "/videos"]:
        parts = text.split()
        exam = parts[1].upper() if len(parts) > 1 else "ALL"
        await handle_playlists_command(chat_id, exam_code=exam)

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
                await asyncio.sleep(3)


if __name__ == "__main__":
    asyncio.run(poll_bot())
