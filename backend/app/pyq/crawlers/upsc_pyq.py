"""
UPSC PYQ Crawler — Discovers and indexes official previous question papers
and official answer keys directly from upsc.gov.in with Tier-1 OFFICIAL provenance.
"""
import hashlib
import logging
import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup
from sqlalchemy import select

from app.database import AsyncSessionLocal
from app.models.pyq import Exam, ProvenanceType, QuestionPaper

logger = logging.getLogger(__name__)

UPSC_BASE_URL = "https://www.upsc.gov.in"
UPSC_PYQ_URL = "https://www.upsc.gov.in/examinations/previous-question-papers"
UPSC_ANSWER_KEYS_URL = "https://www.upsc.gov.in/examinations/answer-keys"

TARGET_EXAMS = {
    "CDS": ["Combined Defence Services", "CDS"],
    "CAPF": ["Central Armed Police Forces", "CAPF"],
    "NDA": ["National Defence Academy", "NDA"],
}


@dataclass
class DiscoveredPaper:
    exam_code: str
    year: int
    session: str
    subject: str
    pdf_url: str
    source_url: str
    paper_code: str | None = None


class UPSCPYQCrawler:
    def __init__(self) -> None:
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/pdf,*/*;q=0.8",
        }

    async def fetch_page(self, url: str) -> str | None:
        """Fetch HTML page from UPSC."""
        try:
            async with httpx.AsyncClient(headers=self.headers, follow_redirects=True, timeout=25.0) as client:
                resp = await client.get(url)
                if resp.status_code == 200:
                    return resp.text
                logger.warning(f"UPSC PYQ fetch returned {resp.status_code} for {url}")
        except Exception as e:
            logger.error(f"Failed to fetch {url}: {e}")
        return None

    def parse_pyq_table(self, html: str, source_url: str) -> list[DiscoveredPaper]:
        """Parse HTML tables containing examination question paper links."""
        soup = BeautifulSoup(html, "html.parser")
        discovered: list[DiscoveredPaper] = []

        # Find all table rows
        rows = soup.find_all("tr")
        for row in rows:
            text = row.get_text(" ", strip=True)
            if not text:
                continue

            matched_exam = None
            for code, patterns in TARGET_EXAMS.items():
                if any(re.search(rf"\b{p}\b", text, re.IGNORECASE) for p in patterns):
                    matched_exam = code
                    break

            if not matched_exam:
                continue

            # Detect year (e.g. 2023, 2024, 2025, 2026)
            year_match = re.search(r"\b(201[5-9]|202[0-9])\b", text)
            year = int(year_match.group(1)) if year_match else 2026

            # Detect session (I or II)
            session = "I"
            if re.search(r"\b(II|Exam II|Examination \(II\))\b", text, re.IGNORECASE):
                session = "II"

            # Look for PDF links in this row
            links = row.find_all("a", href=True)
            for a in links:
                href = a["href"]
                if href.lower().endswith(".pdf") or "pdf" in href.lower():
                    pdf_url = urljoin(UPSC_BASE_URL, href)
                    link_text = a.get_text(" ", strip=True)

                    # Determine subject
                    subject = "General Knowledge"
                    if re.search(r"Math|Elementary Mathematics", link_text + " " + text, re.IGNORECASE):
                        subject = "Elementary Mathematics"
                    elif re.search(r"English", link_text + " " + text, re.IGNORECASE):
                        subject = "English"
                    elif re.search(r"General Ability|General Studies", link_text + " " + text, re.IGNORECASE):
                        subject = "General Ability & Intelligence"

                    paper = DiscoveredPaper(
                        exam_code=matched_exam,
                        year=year,
                        session=session,
                        subject=subject,
                        pdf_url=pdf_url,
                        source_url=source_url,
                        paper_code=f"{matched_exam}_{year}_{session}_{subject[:3].upper()}",
                    )
                    discovered.append(paper)

        return discovered

    async def crawl_and_sync(self) -> int:
        """Scrape UPSC repository and insert discovered papers into database."""
        logger.info("Scanning UPSC Previous Question Papers repository...")
        html = await self.fetch_page(UPSC_PYQ_URL)
        if not html:
            logger.warning("Could not load UPSC PYQ page.")
            return 0

        papers = self.parse_pyq_table(html, UPSC_PYQ_URL)
        logger.info(f"Discovered {len(papers)} candidate paper link(s) on UPSC.")

        count = 0
        async with AsyncSessionLocal() as session:
            async with session.begin():
                for p in papers:
                    # Check if paper already indexed
                    stmt = select(QuestionPaper).where(
                        QuestionPaper.exam_code == p.exam_code,
                        QuestionPaper.year == p.year,
                        QuestionPaper.session == p.session,
                        QuestionPaper.subject == p.subject,
                    )
                    res = await session.execute(stmt)
                    existing = res.scalar_one_or_none()
                    if not existing:
                        new_paper = QuestionPaper(
                            exam_code=p.exam_code,
                            year=p.year,
                            session=p.session,
                            subject=p.subject,
                            paper_code=p.paper_code,
                            source_type=ProvenanceType.OFFICIAL.value,
                            source_url=p.source_url,
                            pdf_url=p.pdf_url,
                            total_questions=120 if p.subject == "General Knowledge" else 100,
                            is_processed=False,
                        )
                        session.add(new_paper)
                        count += 1
                        logger.info(f"Indexed official paper: {p.exam_code} {p.year} ({p.session}) - {p.subject}")

        return count
