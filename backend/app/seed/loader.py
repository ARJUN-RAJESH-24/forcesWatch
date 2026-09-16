"""
Seed loader — populates the database with initial forces, sources, and entries.
Idempotent: skips records that already exist (matched by abbreviation/source_id).
Run via: python -m app.seed.loader
"""
import asyncio
import json
import logging
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal
from app.models import Entry, Force, Source

logger = logging.getLogger(__name__)
SEED_DIR = Path(__file__).parent


async def load_forces(session: AsyncSession) -> dict[str, Force]:
    """Load forces.json into the forces table. Returns a map of abbreviation → Force."""
    with open(SEED_DIR / "forces.json") as f:
        data = json.load(f)

    force_map: dict[str, Force] = {}
    for item in data:
        result = await session.execute(
            select(Force).where(Force.abbreviation == item["abbreviation"])
        )
        existing = result.scalar_one_or_none()
        if existing:
            force_map[item["abbreviation"]] = existing
            logger.info(f"  Force already exists: {item['abbreviation']}")
        else:
            force = Force(**item)
            session.add(force)
            await session.flush()
            force_map[item["abbreviation"]] = force
            logger.info(f"  Created force: {item['abbreviation']}")

    return force_map


async def load_sources(session: AsyncSession) -> dict[str, Source]:
    """Load sources.json into the sources table. Returns a map of source_id → Source."""
    with open(SEED_DIR / "sources.json") as f:
        data = json.load(f)

    source_map: dict[str, Source] = {}
    for item in data:
        result = await session.execute(
            select(Source).where(Source.source_id == item["source_id"])
        )
        existing = result.scalar_one_or_none()
        if existing:
            source_map[item["source_id"]] = existing
            logger.info(f"  Source already exists: {item['source_id']}")
        else:
            source = Source(**item)
            session.add(source)
            await session.flush()
            source_map[item["source_id"]] = source
            logger.info(f"  Created source: {item['source_id']}")

    return source_map


async def load_entries(
    session: AsyncSession,
    force_map: dict[str, Force],
    source_map: dict[str, Source],
) -> None:
    """Load entries.json into the entries table."""
    with open(SEED_DIR / "entries.json") as f:
        data = json.load(f)

    for item in data:
        result = await session.execute(
            select(Entry).where(Entry.abbreviation == item["abbreviation"])
        )
        existing = result.scalar_one_or_none()
        if existing:
            logger.info(f"  Entry already exists: {item['abbreviation']}")
            continue

        force_abbr = item.pop("force")
        source_id = item.pop("source")

        force = force_map.get(force_abbr)
        source = source_map.get(source_id)

        if not force:
            logger.error(f"  Unknown force '{force_abbr}' for entry {item['abbreviation']}")
            continue

        entry = Entry(
            **item,
            force_id=force.id,
            source_id=source.id if source else None,
        )
        session.add(entry)
        logger.info(f"  Created entry: {item['abbreviation']}")


async def run() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logger.info("🌱 Starting seed loader...")

    async with AsyncSessionLocal() as session:
        async with session.begin():
            logger.info("\n📌 Loading forces...")
            force_map = await load_forces(session)

            logger.info("\n🌐 Loading sources...")
            source_map = await load_sources(session)

            logger.info("\n📋 Loading entries...")
            await load_entries(session, force_map, source_map)

    logger.info("\n✅ Seed complete.")


if __name__ == "__main__":
    asyncio.run(run())
