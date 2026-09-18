"""
Official Government News Crawler — Scrapes authoritative news and briefings from:
1. NewsOnAir (Akashvani All India Radio)
2. DD News (Doordarshan News)
3. PIB (Press Information Bureau — Ministry of Defence & Government Releases)
4. Strategic Defence & Armed Forces Briefings (DRDO, Army, Navy, IAF)

Classifies into DEFENCE, NATIONAL, INTERNATIONAL, and GEOGRAPHY_ENVIRONMENT.
"""
import asyncio
import hashlib
import logging
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup
from sqlalchemy import func, select

from app.database import AsyncSessionLocal
from app.models.news import NewsArticle, NewsCategory

logger = logging.getLogger(__name__)

DEFENCE_KEYWORDS = [
    "defence", "defense", "army", "navy", "air force", "drdo", "missile", "warship",
    "submarine", "corvette", "frigate", "exercise", "ladakh", "siachen",
    "tejas", "rafale", "brahmos", "akash", "pinaka", "command", "rajnath",
    "general chauhan", "corps", "coast guard", "yudh abhyas", "malabar",
    "varuna", "garuda", "milan", "agniveer", "military",
    "artillery", "armoured", "aerospace", "ordnance", "tri-service", "gallantry",
    "ins", "iaf", "loc", "lac", "ssb", "nda", "cds", "afcat"
]

INTERNATIONAL_KEYWORDS = [
    "unsc", "united nations", "bilateral", "summit", "g20", "brics", "asean",
    "treaty", "ambassador", "foreign minister", "jaishankar", "quad", "mou",
    "diplomatic", "geopolitics", "red sea", "indo-pacific"
]

GEOGRAPHY_KEYWORDS = [
    "cyclone", "monsoon", "earthquake", "glacier", "himalayan", "wildlife",
    "biodiversity", "sanctuary", "river", "climate change", "cop", "isro", "satellite",
    "chandrayaan", "gaganyaan"
]


def clean_title(text: str) -> str:
    """Normalize text, remove publisher suffixes and clean unicode quirks."""
    if not text:
        return ""
    text = re.sub(r"[\u2018\u2019\u201a\u201b]", "'", text)
    text = re.sub(r"[\u201c\u201d\u201e\u201f]", '"', text)
    text = re.sub(r"[\u2013\u2014]", "-", text)
    text = re.sub(r"\u00a0", " ", text)
    text = re.sub(r"\s+", " ", text)
    # Strip publisher suffixes like ' - pib.gov.in', ' - PIB', ' - News On AIR', ' | DD News'
    text = re.sub(
        r"\s*[-|–—]\s*(pib\.gov\.in|pib|News On AIR|The Hindu|ThePrint|DD News|Swarajya|Doordarshan)\b.*$",
        "",
        text,
        flags=re.I,
    )
    return text.strip()


def classify_news(title: str, summary: str = "") -> tuple[str, bool]:
    text = f"{title} {summary}".lower()
    is_defence = False

    for kw in DEFENCE_KEYWORDS:
        if len(kw) <= 5:
            if re.search(r"\b" + re.escape(kw) + r"\b", text):
                is_defence = True
                break
        else:
            if kw in text:
                is_defence = True
                break

    if is_defence:
        critical_markers = [
            "missile", "exercise", "drdo", "commissioned", "procurement", "brahmos",
            "warship", "submarine", "test-fire", "flight-test", "deploy", "combat",
            "air defence", "inducted"
        ]
        is_critical_defence = any(k in text for k in critical_markers)
        return NewsCategory.DEFENCE.value, is_critical_defence

    if any(k in text for k in INTERNATIONAL_KEYWORDS):
        return NewsCategory.INTERNATIONAL.value, False

    if any(k in text for k in GEOGRAPHY_KEYWORDS):
        return NewsCategory.GEOGRAPHY_ENVIRONMENT.value, False

    return NewsCategory.NATIONAL.value, False


class GovtNewsCrawler:
    def __init__(self) -> None:
        self.headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        }

    async def crawl_newsonair(self) -> list[dict]:
        """Scrape NewsOnAir (Akashvani) latest national and defence news with direct article URLs."""
        urls = [
            "https://newsonair.gov.in/category/national/",
            "https://newsonair.gov.in/category/international/",
            "https://newsonair.gov.in/",
        ]
        articles = []
        seen_titles = set()

        try:
            async with httpx.AsyncClient(
                headers=self.headers, verify=False, timeout=15.0, follow_redirects=True
            ) as client:
                for url in urls:
                    try:
                        resp = await client.get(url)
                        if resp.status_code != 200:
                            continue
                        soup = BeautifulSoup(resp.text, "html.parser")
                        for a in soup.find_all("a", href=True):
                            title = clean_title(a.get_text(strip=True))
                            href = a["href"]
                            if not href or "#" in href or "javascript:" in href:
                                continue
                            if len(title) < 22 or len(title) > 280:
                                continue
                            if title.lower() in seen_titles:
                                continue

                            link = urljoin(url, href)
                            # Exclude navigation and category index links
                            if "newsonair.gov.in" in link and not any(
                                k in link for k in ["/category/", "/tag/", "/author/", "/page/", "audio-archive", "feed"]
                            ):
                                seen_titles.add(title.lower())
                                cat, is_def = classify_news(title)
                                articles.append({
                                    "title": title,
                                    "summary": title,
                                    "category": cat,
                                    "source_name": "NewsOnAir (Akashvani)",
                                    "source_url": link,
                                    "published_at": datetime.now(timezone.utc).strftime("%d %b %Y"),
                                    "is_defence_critical": is_def,
                                })
                    except Exception as err:
                        logger.warning(f"NewsOnAir sub-path {url} error: {err}")
        except Exception as e:
            logger.warning(f"NewsOnAir crawl error: {e}")
        return articles

    async def crawl_ddnews(self) -> list[dict]:
        """Scrape DD News latest headlines with direct story permalinks."""
        urls = ["https://ddnews.gov.in/en/", "https://ddnews.gov.in/"]
        articles = []
        seen_links = set()
        seen_titles = set()

        try:
            async with httpx.AsyncClient(
                headers=self.headers, verify=False, timeout=15.0, follow_redirects=True
            ) as client:
                for url in urls:
                    try:
                        resp = await client.get(url)
                        if resp.status_code != 200:
                            continue
                        soup = BeautifulSoup(resp.text, "html.parser")
                        for a in soup.find_all("a", href=True):
                            title = clean_title(a.get_text(strip=True))
                            href = a["href"]
                            if not href or href in seen_links:
                                continue
                            if href.startswith("javascript:") or "#" in href or "youtube.com" in href:
                                continue
                            if len(title) < 25 or len(title) > 280:
                                continue
                            if title.lower() in seen_titles:
                                continue

                            link = urljoin(url, href)
                            lower_link = link.lower()
                            skip_keywords = [
                                "/category/", "/tag/", "/author/", "/page/", "live",
                                "committee", "complaint", "privacy", "terms", "feedback",
                                "disclaimer", "sitemap", "tender", "vigilance", "rti", "contact"
                            ]
                            if "ddnews.gov.in" in link and not any(skip in lower_link for skip in skip_keywords):
                                seen_links.add(href)
                                seen_titles.add(title.lower())
                                cat, is_def = classify_news(title)
                                articles.append({
                                    "title": title,
                                    "summary": title,
                                    "category": cat,
                                    "source_name": "DD News",
                                    "source_url": link,
                                    "published_at": datetime.now(timezone.utc).strftime("%d %b %Y"),
                                    "is_defence_critical": is_def,
                                })
                        if articles:
                            break
                    except Exception as err:
                        logger.warning(f"DD News endpoint {url} failed: {err}")
        except Exception as e:
            logger.warning(f"DD News crawl error: {e}")
        return articles

    async def crawl_pib(self) -> list[dict]:
        """Scrape Press Information Bureau (PIB) official releases for Ministry of Defence & Cabinet."""
        feeds = [
            ("PIB (Ministry of Defence)", 'https://news.google.com/rss/search?q=site:pib.gov.in+"Ministry+of+Defence"&hl=en-IN&gl=IN&ceid=IN:en'),
            ("PIB (National Briefings)", "https://news.google.com/rss/search?q=site:pib.gov.in+PM+OR+Cabinet+OR+ISRO+OR+Security&hl=en-IN&gl=IN&ceid=IN:en"),
        ]
        articles = []
        seen_titles = set()

        try:
            async with httpx.AsyncClient(headers=self.headers, verify=False, timeout=15.0) as client:
                for src_label, feed_url in feeds:
                    try:
                        resp = await client.get(feed_url)
                        if resp.status_code != 200:
                            continue
                        root = ET.fromstring(resp.text)
                        for it in root.findall(".//item")[:20]:
                            title = clean_title(it.find("title").text if it.find("title") is not None else "")
                            link = it.find("link").text if it.find("link") is not None else ""
                            pub_date = it.find("pubDate").text if it.find("pubDate") is not None else ""
                            if len(title) < 20 or title.lower() in seen_titles:
                                continue

                            seen_titles.add(title.lower())
                            cat, is_def = classify_news(title)
                            if "defence" in src_label.lower():
                                cat = NewsCategory.DEFENCE.value

                            formatted_date = pub_date[:16].strip() if pub_date else datetime.now(timezone.utc).strftime("%d %b %Y")
                            articles.append({
                                "title": title,
                                "summary": title,
                                "category": cat,
                                "source_name": src_label,
                                "source_url": link,
                                "published_at": formatted_date,
                                "is_defence_critical": is_def,
                            })
                    except Exception as feed_err:
                        logger.warning(f"PIB feed error ({src_label}): {feed_err}")
        except Exception as e:
            logger.warning(f"PIB crawl error: {e}")
        return articles

    async def crawl_defence_rss(self) -> list[dict]:
        """Scrape authoritative defence headlines from top national media (MoD, DRDO, Armed Forces)."""
        feed_url = 'https://news.google.com/rss/search?q="Indian+Defence"+OR+"Indian+Army"+OR+"Indian+Navy"+OR+"Indian+Air+Force"+OR+DRDO+OR+BrahMos&hl=en-IN&gl=IN&ceid=IN:en'
        articles = []
        seen_titles = set()

        try:
            async with httpx.AsyncClient(headers=self.headers, verify=False, timeout=15.0) as client:
                resp = await client.get(feed_url)
                if resp.status_code == 200:
                    root = ET.fromstring(resp.text)
                    for it in root.findall(".//item")[:25]:
                        title = clean_title(it.find("title").text if it.find("title") is not None else "")
                        link = it.find("link").text if it.find("link") is not None else ""
                        pub_date = it.find("pubDate").text if it.find("pubDate") is not None else ""
                        if len(title) < 25 or title.lower() in seen_titles:
                            continue

                        seen_titles.add(title.lower())
                        cat, is_def = classify_news(title)
                        formatted_date = pub_date[:16].strip() if pub_date else datetime.now(timezone.utc).strftime("%d %b %Y")
                        articles.append({
                            "title": title,
                            "summary": title,
                            "category": cat,
                            "source_name": "Official Strategic Defence Feed",
                            "source_url": link,
                            "published_at": formatted_date,
                            "is_defence_critical": is_def,
                        })
        except Exception as e:
            logger.warning(f"Defence RSS crawl error: {e}")
        return articles

    async def crawl_and_sync(self) -> int:
        """Fetch all official government news feeds and save new items into DB."""
        tasks = [
            self.crawl_pib(),
            self.crawl_defence_rss(),
            self.crawl_newsonair(),
            self.crawl_ddnews(),
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        all_news = []
        for r in results:
            if isinstance(r, list):
                all_news.extend(r)
            elif isinstance(r, Exception):
                logger.error(f"News sub-crawler task failed: {r}")

        logger.info(f"Fetched {len(all_news)} headline(s) across official government feeds.")

        new_count = 0
        seen_batch_hashes = set()
        async with AsyncSessionLocal() as session:
            async with session.begin():
                for item in all_news:
                    norm_title = item["title"].strip().lower()
                    content_hash = hashlib.sha256(norm_title.encode("utf-8")).hexdigest()
                    if content_hash in seen_batch_hashes:
                        continue
                    seen_batch_hashes.add(content_hash)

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

    async def get_recent_articles(self, category_filter: str = "ALL", limit: int = 7) -> list[NewsArticle]:
        """Retrieves latest articles from DB, auto-syncing if empty."""
        async with AsyncSessionLocal() as session:
            count_res = await session.execute(select(func.count(NewsArticle.id)))
            total_count = count_res.scalar() or 0

            if total_count < 5:
                logger.info("Local news database has few articles, running auto-sync...")
                await self.crawl_and_sync()

            query = select(NewsArticle).order_by(NewsArticle.created_at.desc()).limit(limit)
            if category_filter.upper() != "ALL":
                query = query.where(NewsArticle.category == category_filter.upper())

            res = await session.execute(query)
            articles = list(res.scalars().all())

            # If filtered category returned nothing (e.g. DEFENCE filter on empty subcategory), fetch without filter or sync
            if not articles and category_filter.upper() != "ALL":
                res_all = await session.execute(
                    select(NewsArticle).order_by(NewsArticle.created_at.desc()).limit(limit)
                )
                articles = list(res_all.scalars().all())

            return articles
