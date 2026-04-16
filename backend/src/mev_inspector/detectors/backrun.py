"""Backrun detector.

Pattern: arbitrage tx immediately after a large trade in the same pool.
"""

from __future__ import annotations

import logging
from datetime import datetime

from mev_inspector.models import MEVEvent, MEVType, Transaction

logger = logging.getLogger(__name__)

# Minimum trade size (in token units) to consider a trade "large" and worth backrunning
LARGE_TRADE_THRESHOLD = 1_000_000_000  # 1e9 units (e.g. 1000 USDC with 6 decimals)

# Maximum tx_index gap between the large trade and the backrun
MAX_INDEX_GAP = 3


def detect_backruns(txs: list[Transaction], block_number: int) -> list[MEVEvent]:
    """Return MEVEvents for backrun patterns in *txs*."""
    events: list[MEVEvent] = []
    swap_txs = [t for t in txs if t.dex_pool and t.token_in and t.token_out]
    if len(swap_txs) < 2:
        return events

    for i, large_tx in enumerate(swap_txs):
        if large_tx.amount_in < LARGE_TRADE_THRESHOLD:
            continue

        for j in range(i + 1, len(swap_txs)):
            backrun_tx = swap_txs[j]
            if backrun_tx.tx_index - large_tx.tx_index > MAX_INDEX_GAP:
                break
            if not _is_backrun(large_tx, backrun_tx):
                continue

            profit = _backrun_profit(backrun_tx)
            events.append(
                MEVEvent(
                    tx_hash=backrun_tx.hash,
                    block_number=block_number,
                    mev_type=MEVType.BACKRUN,
                    bot_address=backrun_tx.from_address,
                    victim_tx_hash=large_tx.hash,
                    profit_eth=profit,
                    detected_at=datetime.utcnow(),
                    metadata={
                        "large_tx": large_tx.hash,
                        "backrun_tx": backrun_tx.hash,
                        "pool": large_tx.dex_pool,
                        "large_trade_amount": large_tx.amount_in,
                    },
                )
            )
    return events


def _is_backrun(large_tx: Transaction, candidate: Transaction) -> bool:
    if large_tx.from_address == candidate.from_address:
        return False
    # Backrun trades the opposite direction in the same pool (capturing the price impact)
    if large_tx.dex_pool != candidate.dex_pool:
        return False
    # Reverse direction: candidate token_in == large_tx token_out
    if candidate.token_in != large_tx.token_out:
        return False
    return True


def _backrun_profit(tx: Transaction) -> float:
    if tx.amount_in == 0 or tx.amount_out == 0:
        return 0.0
    return max(0.0, (tx.amount_out - tx.amount_in) / 1e18)
