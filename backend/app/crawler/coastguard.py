"""
Coast Guard Crawler — monitors indiancoastguard.gov.in for AC recruitment.
"""
import logging

from bs4 import BeautifulSoup

from .base import BaseCrawler, CrawlResult, RawNotification

logger = logging.getLogger(__name__)


class CoastGuardCrawler(BaseCrawler):
    source_id = "ICG"
    url = "https://www.indiancoastguard.gov.in/recruitment"

    async def extract_notifications(self, result: CrawlResult) -> list[RawNotification]:
        if not result.content:
            return []

        soup = BeautifulSoup(result.content, "lxml")
        notifications: list[RawNotification] = []

        for link in soup.find_all("a", href=True):
            text = link.get_text(strip=True).lower()
            href = link["href"]
            if href.startswith("/"):
                href = f"https://www.indiancoastguard.gov.in{href}"

            if "assistant commandant" in text or "ac " in text:
                is_pdf = href.lower().endswith(".pdf")
                # Determine GD vs Technical from link text
                if "technical" in text or "tech" in text:
                    entry_abbr = "ICG_AC_TECH"
                else:
                    entry_abbr = "ICG_AC_GD"

                notifications.append(
                    RawNotification(
                        entry_abbreviation=entry_abbr,
                        notification_number=None,
                        source_url=self.url,
                        notification_url=href if is_pdf else None,
                        application_url=None,
                        raw_text=link.get_text(strip=True),
                    )
                )

        logger.info(f"[ICG] Found {len(notifications)} potential notifications")
        return notifications
