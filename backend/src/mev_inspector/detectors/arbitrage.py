"""Cross-DEX arbitrage detector.

Pattern: same token appears as start and end of a circular trade path across different DEXes.
"""

from __future__ import annotations

import logging
from datetime import datetime

from mev_inspector.models import MEVEvent, MEVType, Transaction

logger = logging.getLogger(__name__)


def detect_arbitrage(txs: list[Transaction], block_number: int) -> list[MEVEvent]:
    """Return MEVEvents for cross-DEX arbitrage patterns in *txs*."""
    events: list[MEVEvent] = []
    swap_txs = [t for t in txs if t.token_in and t.token_out and t.dex_pool]
    if len(swap_txs) < 2:
        return events

    # Group by bot address — arb bots execute multi-hop trades in one block
    by_bot: dict[str, list[Transaction]] = {}
    for tx in swap_txs:
        by_bot.setdefault(tx.from_address, []).append(tx)

    for bot, bot_txs in by_bot.items():
        if len(bot_txs) < 2:
            continue

        arb_paths = _find_circular_paths(bot_txs)
        for path in arb_paths:
            profit = _arb_profit(path)
            events.append(
                MEVEvent(
                    tx_hash=path[0].hash,
                    block_number=block_number,
                    mev_type=MEVType.ARBITRAGE,
                    bot_address=bot,
                    victim_tx_hash=None,
                    profit_eth=profit,
                    detected_at=datetime.utcnow(),
                    metadata={
                        "path_hashes": [t.hash for t in path],
                        "pools": list({t.dex_pool for t in path}),
                        "start_token": path[0].token_in,
                        "hops": len(path),
                    },
                )
            )
    return events


def _find_circular_paths(txs: list[Transaction]) -> list[list[Transaction]]:
    """Find all circular trading paths (same start/end token, different pools)."""
    paths: list[list[Transaction]] = []
    n = len(txs)

    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            tx_a = txs[i]
            tx_b = txs[j]
            # Two-hop arb: A→B on pool1, B→A on pool2
            if (
                tx_a.token_out == tx_b.token_in
                and tx_a.token_in == tx_b.token_out
                and tx_a.dex_pool != tx_b.dex_pool
            ):
                paths.append([tx_a, tx_b])

    return paths


def _arb_profit(path: list[Transaction]) -> float:
    """Estimate arb profit: final amount_out minus initial amount_in."""
    if not path or path[0].amount_in == 0:
        return 0.0
    start_amount = path[0].amount_in
    end_amount = path[-1].amount_out
    return max(0.0, (end_amount - start_amount) / 1e18)
