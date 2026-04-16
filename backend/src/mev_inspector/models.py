"""Shared dataclasses for MEV Inspector."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class MEVType(str, Enum):
    SANDWICH = "SANDWICH"
    FRONTRUN = "FRONTRUN"
    BACKRUN = "BACKRUN"
    ARBITRAGE = "ARBITRAGE"


@dataclass
class Transaction:
    hash: str
    block_number: int
    tx_index: int
    from_address: str
    to_address: str
    gas_price: int  # wei
    value: int  # wei
    # Decoded swap fields — populated when transaction is a DEX swap
    token_in: str | None = None
    token_out: str | None = None
    amount_in: int = 0
    amount_out: int = 0
    dex_pool: str | None = None
    dex_name: str | None = None


@dataclass
class MEVEvent:
    tx_hash: str
    block_number: int
    mev_type: MEVType
    bot_address: str
    victim_tx_hash: str | None
    profit_eth: float
    detected_at: datetime = field(default_factory=datetime.utcnow)
    metadata: dict = field(default_factory=dict)


@dataclass
class Block:
    number: int
    timestamp: int
    transactions: list[Transaction]
    mev_events: list[MEVEvent] = field(default_factory=list)
