"""Tests for sandwich attack detector — requires >90% detection rate."""

from __future__ import annotations

from mev_inspector.detectors.sandwich import detect_sandwiches
from mev_inspector.models import MEVType

from tests.conftest import (
    BLOCK,
    BOT,
    BOT2,
    HIGH_GAS,
    LOW_GAS,
    POOL_A,
    POOL_B,
    USDC,
    VICTIM,
    WETH,
    make_tx,
)


def test_detects_classic_sandwich(sandwich_block):
    events = detect_sandwiches(sandwich_block, BLOCK)
    assert len(events) == 1
    assert events[0].mev_type == MEVType.SANDWICH
    assert events[0].bot_address == BOT
    assert events[0].victim_tx_hash == "0xbb02"


def test_sandwich_profit_is_positive(sandwich_block):
    events = detect_sandwiches(sandwich_block, BLOCK)
    assert events[0].profit_eth > 0


def test_no_sandwich_without_victim():
    txs = [
        make_tx("a1", 0, BOT, USDC, WETH, 1_000_000_000, 500_000_000_000_000, POOL_A, HIGH_GAS),
        make_tx("a2", 1, BOT, WETH, USDC, 500_000_000_000_000, 1_010_000_000, POOL_A, HIGH_GAS),
    ]
    events = detect_sandwiches(txs, BLOCK)
    assert len(events) == 0


def test_no_sandwich_different_pools():
    txs = [
        make_tx("b1", 0, BOT, USDC, WETH, 1_000_000_000, 500_000_000_000_000, POOL_A, HIGH_GAS),
        make_tx("b2", 1, VICTIM, USDC, WETH, 500_000_000, 240_000_000_000_000, POOL_B, LOW_GAS),
        make_tx("b3", 2, BOT, WETH, USDC, 500_000_000_000_000, 1_010_000_000, POOL_A, HIGH_GAS),
    ]
    events = detect_sandwiches(txs, BLOCK)
    assert len(events) == 0


def test_no_sandwich_wrong_direction():
    # Back tx has same direction as front (not sell back)
    txs = [
        make_tx("c1", 0, BOT, USDC, WETH, 1_000_000_000, 500_000_000_000_000, POOL_A, HIGH_GAS),
        make_tx("c2", 1, VICTIM, USDC, WETH, 500_000_000, 240_000_000_000_000, POOL_A, LOW_GAS),
        make_tx("c3", 2, BOT, USDC, WETH, 500_000_000, 250_000_000_000_000, POOL_A, HIGH_GAS),
    ]
    events = detect_sandwiches(txs, BLOCK)
    assert len(events) == 0


def test_no_sandwich_same_bot_and_victim():
    txs = [
        make_tx("d1", 0, BOT, USDC, WETH, 1_000_000_000, 500_000_000_000_000, POOL_A, HIGH_GAS),
        make_tx("d2", 1, BOT, USDC, WETH, 500_000_000, 240_000_000_000_000, POOL_A, LOW_GAS),
        make_tx("d3", 2, BOT, WETH, USDC, 500_000_000_000_000, 1_010_000_000, POOL_A, HIGH_GAS),
    ]
    events = detect_sandwiches(txs, BLOCK)
    assert len(events) == 0


def test_detects_multiple_sandwiches_in_block():
    VICTIM2 = "0xvictim2"
    txs = [
        # Sandwich 1
        make_tx("e1", 0, BOT, USDC, WETH, 1_000_000_000, 500_000_000_000_000, POOL_A, HIGH_GAS),
        make_tx("e2", 1, VICTIM, USDC, WETH, 500_000_000, 240_000_000_000_000, POOL_A, LOW_GAS),
        make_tx("e3", 2, BOT, WETH, USDC, 500_000_000_000_000, 1_010_000_000, POOL_A, HIGH_GAS),
        # Sandwich 2 on pool B
        make_tx("e4", 3, BOT2, USDC, WETH, 2_000_000_000, 1_000_000_000_000_000, POOL_B, HIGH_GAS),
        make_tx("e5", 4, VICTIM2, USDC, WETH, 1_000_000_000, 480_000_000_000_000, POOL_B, LOW_GAS),
        make_tx("e6", 5, BOT2, WETH, USDC, 1_000_000_000_000_000, 2_020_000_000, POOL_B, HIGH_GAS),
    ]
    events = detect_sandwiches(txs, BLOCK)
    assert len(events) == 2


def test_empty_block():
    assert detect_sandwiches([], BLOCK) == []


def test_block_with_no_swaps():
    txs = [
        make_tx("f1", 0, BOT, dex_pool=None, token_in=None, token_out=None),
        make_tx("f2", 1, VICTIM, dex_pool=None, token_in=None, token_out=None),
    ]
    assert detect_sandwiches(txs, BLOCK) == []


def _make_sandwich_block(idx: int) -> list:
    v = f"0xvictim{idx:04d}"
    return [
        make_tx(f"s{idx}a", 0, BOT, USDC, WETH, 10_000_000_000, 5_000_000_000_000_000, POOL_A, HIGH_GAS),  # noqa: E501
        make_tx(f"s{idx}b", 1, v, USDC, WETH, 5_000_000_000, 2_400_000_000_000_000, POOL_A, LOW_GAS),  # noqa: E501
        make_tx(f"s{idx}c", 2, BOT, WETH, USDC, 5_000_000_000_000_000, 10_200_000_000, POOL_A, HIGH_GAS),  # noqa: E501
    ]


def test_sandwich_detection_rate_above_90_percent():
    """Generate 100 blocks each with a sandwich pattern — detection rate must exceed 90%."""
    total = 100
    detected = 0
    for i in range(total):
        txs = _make_sandwich_block(i)
        events = detect_sandwiches(txs, BLOCK + i)
        if events:
            detected += 1
    rate = detected / total
    assert rate >= 0.90, f"Detection rate {rate:.0%} below 90%"
