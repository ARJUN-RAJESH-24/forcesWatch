"""
BaseCrawler — abstract base for all source crawlers.
Handles:
  - HTTP fetching with ETag / Last-Modified conditional requests
  - SHA-256 content hashing for change detection
  - Retry logic with exponential backoff
  - Source status updates in the database
"""
import hashlib
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

import httpx
from sqlalchemy import select
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import get_settings
from app.database import AsyncSessionLocal
from app.models import Source
from app.models.source import SourceStatus

logger = logging.getLogger(__name__)
settings = get_settings()


@dataclass
class CrawlResult:
    """Result of a single crawl attempt."""
    source_id: str
    url: str
    changed: bool
    content: str | None = None
    content_hash: str | None = None
    status_code: int | None = None
    new_etag: str | None = None
    new_last_modified: str | None = None
    new_links: list[str] = field(default_factory=list)
    new_pdf_urls: list[str] = field(default_factory=list)
    error: str | None = None


@dataclass
class RawNotification:
    """Structured data extracted from a crawled page/PDF."""
    entry_abbreviation: str           # Matches Entry.abbreviation
    notification_number: str | None
    source_url: str
    notification_url: str | None      # PDF link
    application_url: str | None
    raw_text: str | None
    # Additional extracted metadata (dates, etc.) added by parser
    metadata: dict[str, Any] = field(default_factory=dict)


class BaseCrawler(ABC):
    source_id: str
    url: str

    def __init__(self) -> None:
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                headers={"User-Agent": settings.crawler_user_agent},
                follow_redirects=True,
                timeout=settings.crawl_timeout_seconds,
                verify=False,  # Accommodate NIC/Govt custom root CA certificates
            )
        return self._client

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        reraise=True,
    )
    async def _fetch(
        self,
        url: str,
        etag: str | None = None,
        last_modified: str | None = None,
    ) -> httpx.Response:
        client = await self._get_client()
        headers: dict[str, str] = {}
        if etag:
            headers["If-None-Match"] = etag
        if last_modified:
            headers["If-Modified-Since"] = last_modified
        return await client.get(url, headers=headers)

    @staticmethod
    def _hash(content: str | bytes) -> str:
        if isinstance(content, str):
            content = content.encode("utf-8")
        return hashlib.sha256(content).hexdigest()

    async def crawl(self) -> CrawlResult:
        """
        Main crawl entry point.
        1. Load stored ETag/hash from DB
        2. Fetch with conditional headers
        3. Detect changes
        4. Update source record
        5. Return CrawlResult
        """
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(Source).where(Source.source_id == self.source_id)
            )
            source = result.scalar_one_or_none()
            stored_etag = source.last_etag if source else None
            stored_modified = source.last_modified if source else None
            stored_hash = source.content_hash if source else None

        try:
            response = await self._fetch(self.url, stored_etag, stored_modified)

            # 304 Not Modified — guaranteed no change
            if response.status_code == 304:
                logger.debug(f"[{self.source_id}] 304 Not Modified")
                await self._update_source(status=SourceStatus.OK, error=None)
                return CrawlResult(
                    source_id=self.source_id,
                    url=self.url,
                    changed=False,
                    status_code=304,
                )

            response.raise_for_status()
            content = response.text
            new_hash = self._hash(content)
            new_etag = response.headers.get("ETag")
            new_last_modified = response.headers.get("Last-Modified")
            changed = new_hash != stored_hash

            await self._update_source(
                status=SourceStatus.CHANGED if changed else SourceStatus.OK,
                content_hash=new_hash,
                etag=new_etag,
                last_modified=new_last_modified,
                error=None,
            )

            if changed:
                logger.info(f"[{self.source_id}] ✅ Content changed — processing")
            else:
                logger.debug(f"[{self.source_id}] No change detected")

            return CrawlResult(
                source_id=self.source_id,
                url=self.url,
                changed=changed,
                content=content if changed else None,
                content_hash=new_hash,
                status_code=response.status_code,
                new_etag=new_etag,
                new_last_modified=new_last_modified,
            )

        except Exception as exc:
            err_str = str(exc)
            logger.error(f"[{self.source_id}] Crawl error: {err_str}")
            await self._update_source(status=SourceStatus.ERROR, error=err_str)
            return CrawlResult(
                source_id=self.source_id,
                url=self.url,
                changed=False,
                error=err_str,
            )

    async def _update_source(
        self,
        status: SourceStatus,
        content_hash: str | None = None,
        etag: str | None = None,
        last_modified: str | None = None,
        error: str | None = None,
    ) -> None:
        async with AsyncSessionLocal() as session:
            async with session.begin():
                result = await session.execute(
                    select(Source).where(Source.source_id == self.source_id)
                )
                source = result.scalar_one_or_none()
                if not source:
                    return
                source.status = status
                source.last_crawled_at = datetime.now(timezone.utc)
                if content_hash:
                    source.content_hash = content_hash
                if etag:
                    source.last_etag = etag
                if last_modified:
                    source.last_modified = last_modified
                if error:
                    source.last_error = error
                    source.consecutive_errors += 1
                else:
                    source.last_error = None
                    source.consecutive_errors = 0

    @abstractmethod
    async def extract_notifications(self, result: CrawlResult) -> list[RawNotification]:
        """
        Called only when changed=True.
        Parse the page content and return any new/updated notifications found.
        """
        ...

    async def run(self) -> list[RawNotification]:
        """Full crawl + extract cycle."""
        result = await self.crawl()
        if not result.changed or result.error:
            return []
        return await self.extract_notifications(result)
