"""SQLite storage for MEV events using aiosqlite."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import aiosqlite

from mev_inspector.models import MEVEvent

logger = logging.getLogger(__name__)

DEFAULT_DB_PATH = Path("/tmp/mev_inspector.db")

CREATE_EVENTS_TABLE = """
CREATE TABLE IF NOT EXISTS mev_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tx_hash TEXT NOT NULL,
    block_number INTEGER NOT NULL,
    mev_type TEXT NOT NULL,
    bot_address TEXT NOT NULL,
    victim_tx_hash TEXT,
    profit_eth REAL NOT NULL,
    detected_at TEXT NOT NULL,
    metadata TEXT NOT NULL DEFAULT '{}'
)
"""

CREATE_INDEX = "CREATE INDEX IF NOT EXISTS idx_block ON mev_events (block_number)"


async def init_db(db_path: Path = DEFAULT_DB_PATH) -> None:
    """Create tables if they don't exist."""
    async with aiosqlite.connect(db_path) as db:
        await db.execute(CREATE_EVENTS_TABLE)
        await db.execute(CREATE_INDEX)
        await db.commit()


async def save_events(events: list[MEVEvent], db_path: Path = DEFAULT_DB_PATH) -> None:
    """Persist MEV events to SQLite."""
    if not events:
        return
    rows = [
        (
            e.tx_hash,
            e.block_number,
            e.mev_type.value,
            e.bot_address,
            e.victim_tx_hash,
            e.profit_eth,
            e.detected_at.isoformat(),
            json.dumps(e.metadata),
        )
        for e in events
    ]
    async with aiosqlite.connect(db_path) as db:
        await db.executemany(
            "INSERT INTO mev_events "
            "(tx_hash, block_number, mev_type, bot_address, "
            "victim_tx_hash, profit_eth, detected_at, metadata) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            rows,
        )
        await db.commit()


async def get_recent_events(
    limit: int = 50,
    mev_type: str | None = None,
    db_path: Path = DEFAULT_DB_PATH,
) -> list[dict]:
    """Return recent MEV events, optionally filtered by type."""
    query = "SELECT * FROM mev_events"
    params: list = []
    if mev_type:
        query += " WHERE mev_type = ?"
        params.append(mev_type.upper())
    query += " ORDER BY block_number DESC, id DESC LIMIT ?"
    params.append(limit)

    async with aiosqlite.connect(db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(query, params) as cursor:
            rows = await cursor.fetchall()
    return [dict(r) for r in rows]


async def get_event_by_tx(tx_hash: str, db_path: Path = DEFAULT_DB_PATH) -> dict | None:
    """Return a single event by tx_hash."""
    async with aiosqlite.connect(db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM mev_events WHERE tx_hash = ?", (tx_hash,)) as cur:
            row = await cur.fetchone()
    return dict(row) if row else None


async def get_stats(db_path: Path = DEFAULT_DB_PATH) -> dict:
    """Return aggregate stats."""
    async with aiosqlite.connect(db_path) as db:
        async with db.execute(
            "SELECT COUNT(*), COALESCE(SUM(profit_eth), 0) FROM mev_events"
        ) as cur:
            total_count, total_profit = await cur.fetchone()

        by_type: dict[str, dict] = {}
        async with db.execute(
            "SELECT mev_type, COUNT(*), COALESCE(SUM(profit_eth), 0) "
            "FROM mev_events GROUP BY mev_type"
        ) as cur:
            async for row in cur:
                by_type[row[0]] = {"count": row[1], "profit_eth": row[2]}

        async with db.execute(
            "SELECT bot_address, COUNT(*), COALESCE(SUM(profit_eth), 0) "
            "FROM mev_events GROUP BY bot_address ORDER BY SUM(profit_eth) DESC LIMIT 10"
        ) as cur:
            top_bots = [
                {"bot_address": r[0], "event_count": r[1], "total_profit_eth": r[2]}
                async for r in cur
            ]

    return {
        "total_events": total_count,
        "total_profit_eth": total_profit,
        "by_type": by_type,
        "top_bots": top_bots,
    }


async def get_recent_blocks(limit: int = 10, db_path: Path = DEFAULT_DB_PATH) -> list[dict]:
    """Return recent blocks with MEV event counts."""
    async with aiosqlite.connect(db_path) as db:
        async with db.execute(
            "SELECT block_number, COUNT(*) as mev_count, "
            "COALESCE(SUM(profit_eth), 0) as profit_eth "
            "FROM mev_events GROUP BY block_number ORDER BY block_number DESC LIMIT ?",
            (limit,),
        ) as cur:
            rows = await cur.fetchall()
    return [{"block_number": r[0], "mev_count": r[1], "profit_eth": r[2]} for r in rows]
