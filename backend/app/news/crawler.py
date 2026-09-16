"""
Official Government News Crawler — Scrapes authoritative news and briefings from:
1. NewsOnAir (Akashvani All India Radio)
2. DD News (Doordarshan News)
3. PIB New India Samachar
Classifies into DEFENCE, NATIONAL, INTERNATIONAL, and GEOGRAPHY_ENVIRONMENT.
"""
import hashlib
import logging
import re
from datetime import datetime, timezone
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup
from sqlalchemy import select

from app.database import AsyncSessionLocal
from app.models.news import NewsArticle, NewsCategory
from app.notifier.telegram import _send

logger = logging.getLogger(__name__)

DEFENCE_KEYWORDS = [
    "defence", "army", "navy", "air force", "iaf", "drdo", "missile", "warship",
    "submarine", "corvette", "frigate", "exercise", "ssb", "border", "ladakh",
    "siachen", "loc", "lac", "ins ", "tejas", "rafale", "brahmos", "akash",
    "pinaka", "command", "rajnath", "cds ", "general chauhan", "corps", "coast guard"
]

INTERNATIONAL_KEYWORDS = [
    "unsc", "united nations", "bilateral", "summit", "g20", "brics", "asean",
    "treaty", "ambassador", "foreign minister", "jaishankar", "quad", "mou"
]

GEOGRAPHY_KEYWORDS = [
    "cyclone", "monsoon", "earthquake", "glacier", "himalayan", "wildlife",
    "biodiversity", "sanctuary", "river", "climate change", "cop", "isro", "satellite"
]


def classify_news(title: str, summary: str) -> tuple[str, bool]:
    text = f"{title} {summary}".lower()
    is_critical_defence = False

    if any(k in text for k in DEFENCE_KEYWORDS):
        if any(k in text for k in ["missile", "exercise", "drdo", "commissioned", "procurement", "brahmos", "warship"]):
            is_critical_defence = True
        return NewsCategory.DEFENCE.value, is_critical_defence

    if any(k in text for k in INTERNATIONAL_KEYWORDS):
        return NewsCategory.INTERNATIONAL.value, False

    if any(k in text for k in GEOGRAPHY_KEYWORDS):
        return NewsCategory.GEOGRAPHY_ENVIRONMENT.value, False

    return NewsCategory.NATIONAL.value, False


class GovtNewsCrawler:
    def __init__(self) -> None:
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        }

    async def crawl_newsonair(self) -> list[dict]:
        """Scrape NewsOnAir (Akashvani) latest national and defence news."""
        url = "https://newsonair.gov.in/"
        articles = []
        try:
            async with httpx.AsyncClient(headers=self.headers, verify=False, timeout=20.0, follow_redirects=True) as client:
                resp = await client.get(url)
                if resp.status_code == 200:
                    soup = BeautifulSoup(resp.text, "html.parser")
                    items = soup.find_all(["h2", "h3", "h4", "a"], class_=re.compile(r"title|news|headline", re.I))
                    for it in items[:25]:
                        title = it.get_text(strip=True)
                        if len(title) < 20 or len(title) > 250:
                            continue
                        link = it.get("href") or url
                        link = urljoin(url, link)
                        category, is_def = classify_news(title, "")
                        articles.append({
                            "title": title,
                            "summary": title,
                            "category": category,
                            "source_name": "NewsOnAir (Akashvani)",
                            "source_url": link,
                            "published_at": datetime.now(timezone.utc).strftime("%d %b %Y"),
                            "is_defence_critical": is_def,
                        })
        except Exception as e:
            logger.warning(f"NewsOnAir crawl error: {e}")
        return articles

    async def crawl_ddnews(self) -> list[dict]:
        """Scrape DD News latest headlines."""
        url = "https://ddnews.gov.in/en/"
        articles = []
        try:
            async with httpx.AsyncClient(headers=self.headers, verify=False, timeout=20.0, follow_redirects=True) as client:
                resp = await client.get(url)
                if resp.status_code == 200:
                    soup = BeautifulSoup(resp.text, "html.parser")
                    links = soup.find_all("a", href=True)
                    for a in links:
                        title = a.get_text(strip=True)
                        if len(title) < 25 or len(title) > 250:
                            continue
                        href = a["href"]
                        if "/national/" in href or "/international/" in href or "/defence/" in href or "/story/" in href:
                            link = urljoin(url, href)
                            category, is_def = classify_news(title, "")
                            articles.append({
                                "title": title,
                                "summary": title,
                                "category": category,
                                "source_name": "DD News",
                                "source_url": link,
                                "published_at": datetime.now(timezone.utc).strftime("%d %b %Y"),
                                "is_defence_critical": is_def,
                            })
        except Exception as e:
            logger.warning(f"DD News crawl error: {e}")
        return articles

    async def crawl_and_sync(self) -> int:
        """Fetch all official government news feeds and save new items into DB."""
        all_news = await self.crawl_newsonair() + await self.crawl_ddnews()
        logger.info(f"Fetched {len(all_news)} headline(s) from official government sources.")

        new_count = 0
        async with AsyncSessionLocal() as session:
            async with session.begin():
                for item in all_news:
                    content_hash = hashlib.sha256(item["title"].strip().encode("utf-8")).hexdigest()
                    res = await session.execute(
                        select(NewsArticle).where(NewsArticle.content_hash == content_hash)
                    )
                    if not res.scalar_one_or_none():
                        article = NewsArticle(
                            title=item["title"],
                            summary=item["summary"],
                            category=item["category"],
                            source_name=item["source_name"],
                            source_url=item["source_url"],
                            published_at=item["published_at"],
                            content_hash=content_hash,
                            is_defence_critical=item["is_defence_critical"],
                        )
                        session.add(article)
                        new_count += 1

        logger.info(f"Saved {new_count} new government news article(s).")
        return new_count
