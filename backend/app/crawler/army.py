"""
Indian Army Crawler — monitors joinindianarmy.nic.in for SSC Tech, TGC, NCC entries.
"""
import logging
import re

from bs4 import BeautifulSoup

from .base import BaseCrawler, CrawlResult, RawNotification

logger = logging.getLogger(__name__)

ARMY_KEYWORD_MAP = {
    "ssc tech": "SSC_TECH",
    "technical graduate course": "TGC",
    "tgc": "TGC",
    "ncc special entry": "ARMY_NCC",
    "ncc special": "ARMY_NCC",
}


class ArmyCrawler(BaseCrawler):
    source_id = "ARMY"
    url = "https://www.joinindianarmy.nic.in"

    async def extract_notifications(self, result: CrawlResult) -> list[RawNotification]:
        if not result.content:
            return []

        soup = BeautifulSoup(result.content, "lxml")
        notifications: list[RawNotification] = []
        seen: set[str] = set()

        for link in soup.find_all("a", href=True):
            text = link.get_text(strip=True).lower()
            href = link["href"]
            if href.startswith("/"):
                href = f"https://www.joinindianarmy.nic.in{href}"

            for keyword, entry_abbr in ARMY_KEYWORD_MAP.items():
                if keyword in text and entry_abbr not in seen:
                    is_pdf = href.lower().endswith(".pdf")
                    notifications.append(
                        RawNotification(
                            entry_abbreviation=entry_abbr,
                            notification_number=self._extract_course_number(text),
                            source_url=self.url,
                            notification_url=href if is_pdf else None,
                            application_url=href if "apply" in text else None,
                            raw_text=link.get_text(strip=True),
                        )
                    )
                    seen.add(entry_abbr)

        logger.info(f"[ARMY] Found {len(notifications)} potential notifications")
        return notifications

    def _extract_course_number(self, text: str) -> str | None:
        # e.g. "TGC-144", "SSC Tech 64"
        match = re.search(r"(?:tgc|ssc\s*tech|course)[\s\-]*(\d+)", text)
        if match:
            return match.group(0).upper().replace(" ", "")
        return None
