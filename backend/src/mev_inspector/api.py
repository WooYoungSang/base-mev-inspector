"""FastAPI application — MEV Inspector REST API."""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from mev_inspector import storage
from mev_inspector.detectors.arbitrage import detect_arbitrage
from mev_inspector.detectors.backrun import detect_backruns
from mev_inspector.detectors.frontrun import detect_frontruns
from mev_inspector.detectors.sandwich import detect_sandwiches
from mev_inspector.scanner import fetch_latest_block
from mev_inspector.schemas import (
    BlockListResponse,
    BlockSummarySchema,
    BotSchema,
    EventListResponse,
    HealthResponse,
    MEVEventSchema,
    StatsSchema,
    TypeBreakdown,
)

logger = logging.getLogger(__name__)

_DB_PATH = Path("/tmp/mev_inspector.db")
_SCAN_INTERVAL = 12.0  # seconds (Base L2 block time)


def _run_detectors(block) -> list:
    events = []
    events += detect_sandwiches(block.transactions, block.number)
    events += detect_frontruns(block.transactions, block.number)
    events += detect_backruns(block.transactions, block.number)
    events += detect_arbitrage(block.transactions, block.number)
    return events


async def _scan_loop() -> None:
    seen_blocks: set[int] = set()
    while True:
        try:
            block = await fetch_latest_block()
            if block.number not in seen_blocks:
                seen_blocks.add(block.number)
                # Limit seen_blocks memory
                if len(seen_blocks) > 1000:
                    seen_blocks = set(list(seen_blocks)[-500:])
                events = _run_detectors(block)
                if events:
                    await storage.save_events(events, _DB_PATH)
                    logger.info("Block %d: %d MEV events saved", block.number, len(events))
        except Exception as exc:
            logger.warning("Scan loop error: %s", exc)
        await asyncio.sleep(_SCAN_INTERVAL)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await storage.init_db(_DB_PATH)
    task = asyncio.create_task(_scan_loop())
    yield
    task.cancel()


def create_app() -> FastAPI:
    app = FastAPI(
        title="Base MEV Inspector",
        description="MEV detection and analysis for Base L2.",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["GET"],
        allow_headers=["*"],
    )

    @app.get("/api/health", response_model=HealthResponse, tags=["meta"])
    async def health() -> HealthResponse:
        stats = await storage.get_stats(_DB_PATH)
        return HealthResponse(
            status="ok",
            db_event_count=stats["total_events"],
            checked_at=datetime.now(timezone.utc),
        )

    @app.get("/api/blocks", response_model=BlockListResponse, tags=["blocks"])
    async def list_blocks(
        limit: Annotated[int, Query(ge=1, le=100)] = 20,
    ) -> BlockListResponse:
        rows = await storage.get_recent_blocks(limit=limit, db_path=_DB_PATH)
        items = [
            BlockSummarySchema(
                block_number=r["block_number"],
                mev_count=r["mev_count"],
                profit_eth=r["profit_eth"],
            )
            for r in rows
        ]
        return BlockListResponse(items=items, total=len(items))

    @app.get("/api/events", response_model=EventListResponse, tags=["events"])
    async def list_events(
        type: Annotated[str | None, Query(description="MEV type filter")] = None,
        limit: Annotated[int, Query(ge=1, le=200)] = 50,
    ) -> EventListResponse:
        rows = await storage.get_recent_events(limit=limit, mev_type=type, db_path=_DB_PATH)
        items = [MEVEventSchema(**r) for r in rows]
        return EventListResponse(items=items, total=len(items))

    @app.get("/api/events/{tx_hash}", response_model=MEVEventSchema, tags=["events"])
    async def event_detail(tx_hash: str) -> MEVEventSchema:
        row = await storage.get_event_by_tx(tx_hash, db_path=_DB_PATH)
        if row is None:
            raise HTTPException(status_code=404, detail=f"Event '{tx_hash}' not found.")
        return MEVEventSchema(**row)

    @app.get("/api/stats", response_model=StatsSchema, tags=["stats"])
    async def stats() -> StatsSchema:
        data = await storage.get_stats(_DB_PATH)
        by_type = {
            k: TypeBreakdown(count=v["count"], profit_eth=v["profit_eth"])
            for k, v in data["by_type"].items()
        }
        top_bots = [
            BotSchema(
                bot_address=b["bot_address"],
                event_count=b["event_count"],
                total_profit_eth=b["total_profit_eth"],
            )
            for b in data["top_bots"]
        ]
        return StatsSchema(
            total_events=data["total_events"],
            total_profit_eth=data["total_profit_eth"],
            by_type=by_type,
            top_bots=top_bots,
        )

    return app


app = create_app()
