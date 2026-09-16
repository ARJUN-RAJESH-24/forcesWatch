"""
UPSC Crawler — monitors upsc.gov.in for CDS and CAPF AC notifications.

Watches:
  - /examinations section for new exam links
  - Exam calendar for date updates
  - Active exam pages for application window changes
"""
import logging
import re

from bs4 import BeautifulSoup

from .base import BaseCrawler, CrawlResult, RawNotification

logger = logging.getLogger(__name__)

# Maps UPSC exam page keywords → our entry abbreviations
UPSC_EXAM_MAP = {
    "combined defence services": ["CDS_IMA", "CDS_INA", "CDS_AFA"],
    "cds": ["CDS_IMA", "CDS_INA", "CDS_AFA"],
    "central armed police forces": ["CAPF_AC"],
    "capf": ["CAPF_AC"],
}

# PDF link patterns to look for
PDF_PATTERNS = [
    r"notification.*\.pdf",
    r"advt.*\.pdf",
    r"advertisement.*\.pdf",
]


class UPSCCrawler(BaseCrawler):
    source_id = "UPSC"
    url = "https://www.upsc.gov.in"

    async def extract_notifications(self, result: CrawlResult) -> list[RawNotification]:
        if not result.content:
            return []

        soup = BeautifulSoup(result.content, "lxml")
        notifications: list[RawNotification] = []

        # Look for links that mention CDS or CAPF
        for link in soup.find_all("a", href=True):
            text = link.get_text(strip=True).lower()
            href = link["href"]

            # Resolve relative URLs
            if href.startswith("/"):
                href = f"https://www.upsc.gov.in{href}"

            # Check if this looks like an exam notification link
            matched_entries = []
            for keyword, entries in UPSC_EXAM_MAP.items():
                if keyword in text:
                    matched_entries.extend(entries)

            if not matched_entries:
                continue

            # Is it a PDF link?
            is_pdf = any(re.search(p, href.lower()) for p in PDF_PATTERNS)
            notification_url = href if is_pdf else None
            app_url = href if "apply" in href.lower() or "online" in href.lower() else None

            for entry_abbr in matched_entries:
                notifications.append(
                    RawNotification(
                        entry_abbreviation=entry_abbr,
                        notification_number=self._extract_number(text),
                        source_url=self.url,
                        notification_url=notification_url,
                        application_url=app_url,
                        raw_text=link.get_text(strip=True),
                    )
                )

        if notifications:
            logger.info(f"[UPSC] Found {len(notifications)} potential notifications")
        return notifications

    def _extract_number(self, text: str) -> str | None:
        """Try to extract a cycle number like 'I/2027' or '01/2027' from link text."""
        match = re.search(r"(?:i{1,2}|0[12])/20\d{2}", text.lower())
        if match:
            return match.group(0).upper()
        year_match = re.search(r"20\d{2}", text)
        if year_match:
            return year_match.group(0)
        return None
