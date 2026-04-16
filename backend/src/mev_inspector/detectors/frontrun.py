"""Frontrun detector.

Pattern: bot tx with higher gas price appears before victim tx for the same token pair.
"""

from __future__ import annotations

import logging
from datetime import datetime

from mev_inspector.models import MEVEvent, MEVType, Transaction

logger = logging.getLogger(__name__)

# Minimum gas price premium ratio to flag as frontrun (bot must pay at least 10% more)
MIN_GAS_PREMIUM_RATIO = 1.10


def detect_frontruns(txs: list[Transaction], block_number: int) -> list[MEVEvent]:
    """Return MEVEvents for frontrun patterns in *txs* (ordered by tx_index)."""
    events: list[MEVEvent] = []
    swap_txs = [t for t in txs if t.token_in and t.token_out and t.gas_price > 0]
    if len(swap_txs) < 2:
        return events

    n = len(swap_txs)
    seen_pairs: set[tuple[str, str, str]] = set()

    for i in range(n):
        for j in range(i + 1, n):
            front = swap_txs[i]
            victim = swap_txs[j]

            if not _is_frontrun(front, victim):
                continue

            pair_key = (front.from_address, front.token_in or "", front.token_out or "")
            if pair_key in seen_pairs:
                continue
            seen_pairs.add(pair_key)

            profit = _frontrun_profit(front, victim)
            events.append(
                MEVEvent(
                    tx_hash=front.hash,
                    block_number=block_number,
                    mev_type=MEVType.FRONTRUN,
                    bot_address=front.from_address,
                    victim_tx_hash=victim.hash,
                    profit_eth=profit,
                    detected_at=datetime.utcnow(),
                    metadata={
                        "front_tx": front.hash,
                        "victim_tx": victim.hash,
                        "bot_gas_price": front.gas_price,
                        "victim_gas_price": victim.gas_price,
                        "token_in": front.token_in,
                        "token_out": front.token_out,
                    },
                )
            )
    return events


def _is_frontrun(front: Transaction, victim: Transaction) -> bool:
    # Different addresses
    if front.from_address == victim.from_address:
        return False
    # Same token pair
    if front.token_in != victim.token_in or front.token_out != victim.token_out:
        return False
    # Bot has meaningfully higher gas price
    if victim.gas_price == 0:
        return False
    if front.gas_price < victim.gas_price * MIN_GAS_PREMIUM_RATIO:
        return False
    # Front tx comes before victim tx
    if front.tx_index >= victim.tx_index:
        return False
    return True


def _frontrun_profit(front: Transaction, victim: Transaction) -> float:
    """Estimate profit: slippage cost imposed on victim (simplified)."""
    if front.amount_in == 0 or victim.amount_in == 0:
        return 0.0
    # Approximate: profit ≈ 0.3% of victim trade size (typical AMM fee tier impact)
    return (victim.amount_in * 0.003) / 1e18
