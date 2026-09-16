"""
Air Force Crawler — monitors careerairforce.gov.in and afcat.edcil.co.in.
"""
import logging
import re

from bs4 import BeautifulSoup

from .base import BaseCrawler, CrawlResult, RawNotification

logger = logging.getLogger(__name__)

IAF_KEYWORD_MAP = {
    "afcat": ["AFCAT_FLY", "AFCAT_GDT_AEL", "AFCAT_GD_WPN", "AFCAT_GD_ADMIN",
              "AFCAT_GD_LOG", "AFCAT_GD_ACCTS", "AFCAT_GD_EDU", "AFCAT_GD_MET"],
    "gate": ["IAF_GATE_AEL"],
    "ncc special": ["IAF_NCC"],
    "flying": ["AFCAT_FLY"],
    "ground duty technical": ["AFCAT_GDT_AEL"],
}

AFCAT_NUMBER_RE = re.compile(r"afcat[\s\-]*0?([12])/20(\d{2})", re.IGNORECASE)


class AirForceCrawler(BaseCrawler):
    source_id = "IAF"
    url = "https://careerairforce.gov.in"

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
                href = f"https://careerairforce.gov.in{href}"

            for keyword, entry_abbrs in IAF_KEYWORD_MAP.items():
                if keyword in text:
                    is_pdf = href.lower().endswith(".pdf")
                    notif_num = self._extract_afcat_number(text)
                    for entry_abbr in entry_abbrs:
                        key = f"{entry_abbr}:{notif_num}"
                        if key not in seen:
                            notifications.append(
                                RawNotification(
                                    entry_abbreviation=entry_abbr,
                                    notification_number=notif_num,
                                    source_url=self.url,
                                    notification_url=href if is_pdf else None,
                                    application_url=None,
                                    raw_text=link.get_text(strip=True),
                                )
                            )
                            seen.add(key)

        logger.info(f"[IAF] Found {len(notifications)} potential notifications")
        return notifications

    def _extract_afcat_number(self, text: str) -> str | None:
        m = AFCAT_NUMBER_RE.search(text)
        if m:
            return f"AFCAT {m.group(1).zfill(2)}/20{m.group(2)}"
        return None


class AFCATPortalCrawler(BaseCrawler):
    """Monitors the AFCAT application portal for registration windows."""
    source_id = "AFCAT"
    url = "https://afcat.edcil.co.in"

    async def extract_notifications(self, result: CrawlResult) -> list[RawNotification]:
        if not result.content:
            return []
        soup = BeautifulSoup(result.content, "lxml")
        notifications: list[RawNotification] = []

        # The AFCAT portal shows "Apply Online" when registration is open
        for link in soup.find_all("a", href=True):
            text = link.get_text(strip=True).lower()
            href = link["href"]
            if "apply" in text or "register" in text or "application" in text:
                for entry_abbr in ["AFCAT_FLY", "AFCAT_GDT_AEL", "AFCAT_GD_ADMIN"]:
                    notifications.append(
                        RawNotification(
                            entry_abbreviation=entry_abbr,
                            notification_number=None,
                            source_url=self.url,
                            notification_url=None,
                            application_url=href,
                            raw_text=link.get_text(strip=True),
                        )
                    )
                break  # One registration link is enough

        return notifications
