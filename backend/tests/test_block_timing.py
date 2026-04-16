"""Performance test: 100-tx mock block must be fully analyzed in < 5 seconds."""

from __future__ import annotations

import time

from mev_inspector.detectors.arbitrage import detect_arbitrage
from mev_inspector.detectors.backrun import detect_backruns
from mev_inspector.detectors.frontrun import detect_frontruns
from mev_inspector.detectors.sandwich import detect_sandwiches
from mev_inspector.models import Transaction

from tests.conftest import (
    BLOCK,
    BOT,
    HIGH_GAS,
    LOW_GAS,
    POOL_A,
    POOL_B,
    USDC,
    WETH,
    make_tx,
)

MAX_SECONDS = 5.0


def _build_100tx_block() -> list[Transaction]:
    """Build a realistic 100-transaction block with embedded MEV patterns."""
    txs: list[Transaction] = []

    # 10 sandwich groups (3 txs each = 30 txs)
    for i in range(10):
        base = i * 3
        v = f"0xvictim{i:04d}"
        pool = POOL_A if i % 2 == 0 else POOL_B
        txs += [
            make_tx(f"sw{i}a", base, BOT, USDC, WETH, 10_000_000_000, 5_000_000_000_000_000, pool, HIGH_GAS),  # noqa: E501
            make_tx(f"sw{i}b", base + 1, v, USDC, WETH, 5_000_000_000, 2_400_000_000_000_000, pool, LOW_GAS),  # noqa: E501
            make_tx(f"sw{i}c", base + 2, BOT, WETH, USDC, 5_000_000_000_000_000, 10_200_000_000, pool, HIGH_GAS),  # noqa: E501
        ]

    # 10 arb pairs (2 txs each = 20 txs)
    for i in range(10):
        base = 30 + i * 2
        bot = f"0xarb{i:04d}"
        txs += [
            make_tx(f"ar{i}a", base, bot, USDC, WETH, 5_000_000_000, 2_600_000_000_000_000, POOL_A, HIGH_GAS),  # noqa: E501
            make_tx(f"ar{i}b", base + 1, bot, WETH, USDC, 2_600_000_000_000_000, 5_100_000_000, POOL_B, HIGH_GAS),  # noqa: E501
        ]

    # 10 frontrun pairs (2 txs each = 20 txs)
    for i in range(10):
        base = 50 + i * 2
        bot = f"0xfr{i:04d}"
        v = f"0xfrv{i:04d}"
        txs += [
            make_tx(f"fr{i}a", base, bot, USDC, WETH, 3_000_000_000, 1_500_000_000_000_000, POOL_A, HIGH_GAS),  # noqa: E501
            make_tx(f"fr{i}b", base + 1, v, USDC, WETH, 3_000_000_000, 1_400_000_000_000_000, POOL_A, LOW_GAS),  # noqa: E501
        ]

    # 30 unrelated transfers to reach 100 txs
    for i in range(30):
        txs.append(
            make_tx(
                f"ut{i:04d}", 70 + i, f"0xuser{i:04d}",
                dex_pool=None, token_in=None, token_out=None,
            )
        )

    return txs[:100]


def test_block_analysis_under_5_seconds():
    """Full MEV analysis of a 100-tx block must complete in < 5 seconds."""
    txs = _build_100tx_block()
    assert len(txs) == 100

    start = time.perf_counter()

    sandwiches = detect_sandwiches(txs, BLOCK)
    _frontruns = detect_frontruns(txs, BLOCK)
    _backruns = detect_backruns(txs, BLOCK)
    arbs = detect_arbitrage(txs, BLOCK)

    elapsed = time.perf_counter() - start

    assert elapsed < MAX_SECONDS, f"Analysis took {elapsed:.2f}s, exceeds {MAX_SECONDS}s limit"
    # Sanity: patterns should be detected
    assert len(sandwiches) > 0
    assert len(arbs) > 0


def test_detectors_run_correctly_on_100tx_block():
    """Verify detectors produce correct results on the full 100-tx block."""
    txs = _build_100tx_block()
    sandwiches = detect_sandwiches(txs, BLOCK)
    arbs = detect_arbitrage(txs, BLOCK)
    frontruns = detect_frontruns(txs, BLOCK)

    assert len(sandwiches) >= 10  # at least 10 sandwich groups detected
    assert len(arbs) >= 10        # at least 10 arb bots
    assert len(frontruns) >= 10   # at least 10 frontrun pairs


def test_all_events_have_valid_block_number():
    txs = _build_100tx_block()
    all_events = (
        detect_sandwiches(txs, BLOCK)
        + detect_frontruns(txs, BLOCK)
        + detect_backruns(txs, BLOCK)
        + detect_arbitrage(txs, BLOCK)
    )
    for event in all_events:
        assert event.block_number == BLOCK
