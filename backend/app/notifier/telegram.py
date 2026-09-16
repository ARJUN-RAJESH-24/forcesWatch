"""
Telegram notifier — sends alerts via python-telegram-bot.
Supports urgency levels: IMMEDIATE, DEADLINE, UPCOMING, NEW_ENTRY.
"""
import logging
from enum import Enum

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class UrgencyLevel(str, Enum):
    IMMEDIATE = "IMMEDIATE"     # 🔴 Registration OPEN + eligible
    DEADLINE = "DEADLINE"       # 🟠 Application closes in ≤ 72h
    UPCOMING = "UPCOMING"       # 🔵 Opens in ≤ 7 days
    NEW_ENTRY = "NEW_ENTRY"     # 🟣 New notification detected


URGENCY_EMOJI = {
    UrgencyLevel.IMMEDIATE: "🔴",
    UrgencyLevel.DEADLINE: "🟠",
    UrgencyLevel.UPCOMING: "🔵",
    UrgencyLevel.NEW_ENTRY: "🟣",
}


async def _send(
    message: str,
    chat_id: str | None = None,
    reply_markup: dict | None = None,
) -> None:
    """Core send function using direct Telegram Bot API."""
    if not settings.telegram_bot_token:
        logger.debug("Telegram not configured — skipping notification")
        return

    target_chat = chat_id or settings.telegram_chat_id
    if not target_chat:
        return

    try:
        import httpx
        url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
        payload = {
            "chat_id": target_chat,
            "text": message,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }
        if reply_markup:
            payload["reply_markup"] = reply_markup

        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(url, json=payload)
            if resp.is_success:
                logger.info(f"📱 Telegram message sent to {target_chat}")
            else:
                logger.error(f"Telegram send failed ({resp.status_code}): {resp.text}")
    except Exception as exc:
        logger.error(f"Telegram send failed: {exc}")


async def answer_callback_query(callback_query_id: str, text: str = "") -> None:
    """Acknowledges an inline keyboard tap."""
    if not settings.telegram_bot_token:
        return
    try:
        import httpx
        url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/answerCallbackQuery"
        async with httpx.AsyncClient(timeout=10.0) as client:
            await client.post(url, json={"callback_query_id": callback_query_id, "text": text})
    except Exception as e:
        logger.debug(f"Failed to answer callback query: {e}")


async def send_telegram_document(
    chat_id: str,
    document: str,
    caption: str = "",
    filename: str | None = None,
) -> bool:
    """Sends a PDF or file document directly into Telegram chat without opening external websites."""
    if not settings.telegram_bot_token:
        return False
    try:
        import os
        import httpx
        url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendDocument"

        if os.path.exists(document):
            fname = filename or os.path.basename(document)
            with open(document, "rb") as f:
                files = {"document": (fname, f, "application/pdf")}
                data = {"chat_id": chat_id, "caption": caption, "parse_mode": "HTML"}
                async with httpx.AsyncClient(timeout=60.0) as client:
                    resp = await client.post(url, data=data, files=files)
                    return resp.is_success
        else:
            # 1. Attempt sending by URL directly (fastest for files < 20MB)
            data = {
                "chat_id": chat_id,
                "document": document,
                "caption": caption,
                "parse_mode": "HTML",
            }
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(url, data=data)
                if resp.is_success:
                    logger.info(f"📄 PDF Document delivered directly to {chat_id}")
                    return True
                logger.warning(f"sendDocument by URL failed ({resp.status_code}), downloading and streaming...")

            # 2. Fallback: Download bytes directly and upload as multipart (supports up to 50MB)
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
            async with httpx.AsyncClient(headers=headers, follow_redirects=True, timeout=60.0) as client:
                download_resp = await client.get(document)
                if download_resp.status_code == 200 and len(download_resp.content) > 0:
                    pdf_bytes = download_resp.content
                    fname = filename or document.split("/")[-1].split("?")[0] or "Question_Paper.pdf"
                    if not fname.endswith(".pdf"):
                        fname += ".pdf"
                    files = {"document": (fname, pdf_bytes, "application/pdf")}
                    data = {"chat_id": chat_id, "caption": caption, "parse_mode": "HTML"}
                    resp = await client.post(url, data=data, files=files, timeout=60.0)
                    if resp.is_success:
                        logger.info(f"📄 PDF Document streamed successfully to {chat_id}")
                        return True
                    else:
                        logger.error(f"sendDocument stream failed ({resp.status_code}): {resp.text}")
    except Exception as exc:
        logger.error(f"Failed to send Telegram document: {exc}")
    return False



async def send_new_notification_alert(
    entry_name: str,
    notification_number: str | None,
    source_url: str,
) -> None:
    """🟣 New official notification detected."""
    num_str = f" ({notification_number})" if notification_number else ""
    message = (
        f"🟣 <b>NEW OFFICIAL NOTIFICATION DETECTED</b>\n\n"
        f"📋 <b>{entry_name}{num_str}</b>\n"
        f"Source: {source_url}\n\n"
        f"<i>Eligibility check running...</i>"
    )
    await _send(message)


async def send_registration_open_alert(
    entry_name: str,
    notification_number: str | None,
    deadline: str,
    application_url: str | None,
    notification_url: str | None,
    eligible: bool,
    breakdown: dict,
) -> None:
    """🔴 Registration is OPEN."""
    num_str = f" {notification_number}" if notification_number else ""
    eligibility_icon = "✅ You appear <b>ELIGIBLE</b>" if eligible else "❌ You may <b>NOT</b> be eligible"
    breakdown_lines = "\n".join(
        f"  {'✓' if v is True else '⚠' if v == 'VERIFY' else '✗' if v is False else '—'} {k.replace('_', ' ').title()}"
        for k, v in breakdown.items()
        if v != "N/A"
    )
    apply_link = f'\n\n<a href="{application_url}">📝 Apply Now</a>' if application_url else ""
    notif_link = f' | <a href="{notification_url}">📄 Notification</a>' if notification_url else ""

    message = (
        f"🔴 <b>REGISTRATION OPEN</b>\n\n"
        f"<b>{entry_name}{num_str}</b>\n"
        f"📅 Apply by: <b>{deadline}</b>\n\n"
        f"{eligibility_icon}\n"
        f"{breakdown_lines}"
        f"{apply_link}{notif_link}"
    )
    await _send(message)


async def send_deadline_alert(
    entry_name: str,
    notification_number: str | None,
    hours_remaining: int,
    application_url: str | None,
) -> None:
    """🟠 Application deadline approaching."""
    num_str = f" {notification_number}" if notification_number else ""
    apply_link = f'\n<a href="{application_url}">📝 Apply Now</a>' if application_url else ""

    message = (
        f"🟠 <b>DEADLINE ALERT</b>\n\n"
        f"<b>{entry_name}{num_str}</b>\n"
        f"⏰ Application closes in <b>{hours_remaining} hours</b>!"
        f"{apply_link}"
    )
    await _send(message)


async def send_upcoming_alert(
    entry_name: str,
    notification_number: str | None,
    days_until_open: int,
    source_url: str,
) -> None:
    """🔵 Registration opening soon."""
    num_str = f" {notification_number}" if notification_number else ""
    message = (
        f"🔵 <b>COMING SOON</b>\n\n"
        f"<b>{entry_name}{num_str}</b>\n"
        f"📅 Registration opens in <b>{days_until_open} day(s)</b>\n"
        f"🔗 {source_url}"
    )
    await _send(message)
