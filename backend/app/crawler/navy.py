"""
Navy Crawler — monitors joinindiannavy.gov.in for all SSC entries.
"""
import logging

from bs4 import BeautifulSoup

from .base import BaseCrawler, CrawlResult, RawNotification

logger = logging.getLogger(__name__)

NAVY_KEYWORD_MAP = {
    "ssc it": "NAVY_SSC_IT",
    "information technology": "NAVY_SSC_IT",
    "ssc gs": "NAVY_SSC_GSX",
    "gs(x)": "NAVY_SSC_GSX",
    "hydro": "NAVY_SSC_GSX",
    "naic": "NAVY_SSC_NAIC",
    "armament": "NAVY_SSC_NAIC",
    "atc": "NAVY_SSC_ATC",
    "air traffic": "NAVY_SSC_ATC",
    "logistics": "NAVY_SSC_LOG",
    "ncc special": "NAVY_NCC",
}


class NavyCrawler(BaseCrawler):
    source_id = "NAVY"
    url = "https://www.joinindiannavy.gov.in"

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
                href = f"https://www.joinindiannavy.gov.in{href}"

            for keyword, entry_abbr in NAVY_KEYWORD_MAP.items():
                if keyword in text and entry_abbr not in seen:
                    is_pdf = href.lower().endswith(".pdf")
                    notifications.append(
                        RawNotification(
                            entry_abbreviation=entry_abbr,
                            notification_number=None,
                            source_url=self.url,
                            notification_url=href if is_pdf else None,
                            application_url=href if "apply" in href.lower() else None,
                            raw_text=link.get_text(strip=True),
                        )
                    )
                    seen.add(entry_abbr)

        logger.info(f"[NAVY] Found {len(notifications)} potential notifications")
        return notifications
