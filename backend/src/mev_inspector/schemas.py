"""Pydantic v2 response schemas for MEV Inspector API."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class MEVEventSchema(BaseModel):
    id: int | None = None
    tx_hash: str
    block_number: int
    mev_type: str
    bot_address: str
    victim_tx_hash: str | None
    profit_eth: float
    detected_at: str
    metadata: str = "{}"


class BlockSummarySchema(BaseModel):
    block_number: int
    mev_count: int
    profit_eth: float


class TypeBreakdown(BaseModel):
    count: int
    profit_eth: float


class BotSchema(BaseModel):
    bot_address: str
    event_count: int
    total_profit_eth: float


class StatsSchema(BaseModel):
    total_events: int
    total_profit_eth: float
    by_type: dict[str, TypeBreakdown]
    top_bots: list[BotSchema]


class BlockListResponse(BaseModel):
    items: list[BlockSummarySchema]
    total: int


class EventListResponse(BaseModel):
    items: list[MEVEventSchema]
    total: int


class HealthResponse(BaseModel):
    status: str
    db_event_count: int
    checked_at: datetime
