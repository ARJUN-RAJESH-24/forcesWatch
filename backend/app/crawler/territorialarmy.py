"""
Territorial Army Crawler — monitors territorialarmy.in for TA commission openings.
"""
import logging

from bs4 import BeautifulSoup

from .base import BaseCrawler, CrawlResult, RawNotification

logger = logging.getLogger(__name__)


class TerritorialArmyCrawler(BaseCrawler):
    source_id = "TA"
    url = "https://www.territorialarmy.in"

    async def extract_notifications(self, result: CrawlResult) -> list[RawNotification]:
        if not result.content:
            return []

        soup = BeautifulSoup(result.content, "lxml")
        notifications: list[RawNotification] = []

        keywords = ["recruitment", "commission", "apply", "notification", "cbt", "entrance"]
        for link in soup.find_all("a", href=True):
            text = link.get_text(strip=True).lower()
            href = link["href"]
            if href.startswith("/"):
                href = f"https://www.territorialarmy.in{href}"

            if any(kw in text for kw in keywords):
                is_pdf = href.lower().endswith(".pdf")
                notifications.append(
                    RawNotification(
                        entry_abbreviation="TA_COMM",
                        notification_number=None,
                        source_url=self.url,
                        notification_url=href if is_pdf else None,
                        application_url=href if "apply" in text else None,
                        raw_text=link.get_text(strip=True),
                    )
                )
                break  # One signal is enough

        return notifications
