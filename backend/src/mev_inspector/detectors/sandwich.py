"""Sandwich attack detector.

Pattern: buy(A→B) by bot → victim(A→B) → sell(B→A) by same bot, same pool, same block.
"""

from __future__ import annotations

import logging
from datetime import datetime

from mev_inspector.models import MEVEvent, MEVType, Transaction

logger = logging.getLogger(__name__)


def detect_sandwiches(txs: list[Transaction], block_number: int) -> list[MEVEvent]:
    """Return MEVEvents for all sandwich patterns found in *txs* (ordered by tx_index)."""
    events: list[MEVEvent] = []
    swap_txs = [t for t in txs if t.dex_pool and t.token_in and t.token_out]
    if len(swap_txs) < 3:
        return events

    # Group by pool to limit search space
    by_pool: dict[str, list[Transaction]] = {}
    for tx in swap_txs:
        by_pool.setdefault(tx.dex_pool, []).append(tx)  # type: ignore[index]

    for pool, pool_txs in by_pool.items():
        n = len(pool_txs)
        for i in range(n):
            for j in range(i + 1, n):
                for k in range(j + 1, n):
                    front = pool_txs[i]
                    victim = pool_txs[j]
                    back = pool_txs[k]

                    if not _is_sandwich(front, victim, back):
                        continue

                    profit = _sandwich_profit(front, back)
                    events.append(
                        MEVEvent(
                            tx_hash=front.hash,
                            block_number=block_number,
                            mev_type=MEVType.SANDWICH,
                            bot_address=front.from_address,
                            victim_tx_hash=victim.hash,
                            profit_eth=profit,
                            detected_at=datetime.utcnow(),
                            metadata={
                                "pool": pool,
                                "front_tx": front.hash,
                                "victim_tx": victim.hash,
                                "back_tx": back.hash,
                                "token_in": front.token_in,
                                "token_out": front.token_out,
                            },
                        )
                    )
    return events


def _is_sandwich(front: Transaction, victim: Transaction, back: Transaction) -> bool:
    # Same bot on front and back
    if front.from_address != back.from_address:
        return False
    # Bot is not victim
    if front.from_address == victim.from_address:
        return False
    # Front and victim buy same token pair (A→B)
    if front.token_in != victim.token_in or front.token_out != victim.token_out:
        return False
    # Back sells the acquired token (B→A)
    if back.token_in != front.token_out or back.token_out != front.token_in:
        return False
    return True


def _sandwich_profit(front: Transaction, back: Transaction) -> float:
    """Estimate profit in ETH: tokens received in back sell minus tokens spent in front buy."""
    # amount_out of back (token_in of front) minus amount_in of front (same token)
    received = back.amount_out
    spent = front.amount_in
    if spent == 0:
        return 0.0
    return max(0.0, (received - spent) / 1e18)
