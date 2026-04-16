"""Tests for profit calculator."""

from __future__ import annotations

from datetime import datetime

import pytest
from mev_inspector.models import MEVEvent, MEVType
from mev_inspector.profit_calculator import (
    calculate_profit_by_type,
    calculate_total_profit,
    estimate_sandwich_profit,
    top_bots_by_profit,
)

BOT_A = "0xbotA"
BOT_B = "0xbotB"


def _event(mev_type: MEVType, bot: str, profit: float) -> MEVEvent:
    return MEVEvent(
        tx_hash=f"0x{hash((mev_type, bot, profit)) & 0xFFFFFFFF:08x}",
        block_number=1,
        mev_type=mev_type,
        bot_address=bot,
        victim_tx_hash=None,
        profit_eth=profit,
        detected_at=datetime.utcnow(),
    )


@pytest.fixture
def sample_events() -> list[MEVEvent]:
    return [
        _event(MEVType.SANDWICH, BOT_A, 0.05),
        _event(MEVType.SANDWICH, BOT_A, 0.03),
        _event(MEVType.FRONTRUN, BOT_B, 0.01),
        _event(MEVType.ARBITRAGE, BOT_A, 0.10),
        _event(MEVType.BACKRUN, BOT_B, 0.02),
    ]


def test_total_profit(sample_events):
    total = calculate_total_profit(sample_events)
    assert abs(total - 0.21) < 1e-9


def test_total_profit_empty():
    assert calculate_total_profit([]) == 0.0


def test_profit_by_type(sample_events):
    by_type = calculate_profit_by_type(sample_events)
    assert abs(by_type["SANDWICH"] - 0.08) < 1e-9
    assert abs(by_type["FRONTRUN"] - 0.01) < 1e-9
    assert abs(by_type["ARBITRAGE"] - 0.10) < 1e-9
    assert abs(by_type["BACKRUN"] - 0.02) < 1e-9


def test_profit_by_type_all_keys_present():
    by_type = calculate_profit_by_type([])
    for t in MEVType:
        assert t.value in by_type


def test_top_bots(sample_events):
    bots = top_bots_by_profit(sample_events, limit=2)
    assert bots[0]["bot_address"] == BOT_A
    assert bots[0]["total_profit_eth"] == pytest.approx(0.18)
    assert bots[0]["event_count"] == 3
    assert bots[1]["bot_address"] == BOT_B


def test_top_bots_limit(sample_events):
    bots = top_bots_by_profit(sample_events, limit=1)
    assert len(bots) == 1


def test_estimate_sandwich_profit_positive():
    # Use ETH-scale amounts (wei) so gross profit exceeds default gas cost
    profit = estimate_sandwich_profit(
        front_amount_in=10 * 10**18,
        back_amount_out=10_200_000_000_000_000_000,  # 10.2 ETH
        gas_used=0,
        gas_price=0,
    )
    assert profit > 0


def test_estimate_sandwich_profit_net_of_gas():
    # With tiny difference and high gas, profit should be 0 or very small
    profit = estimate_sandwich_profit(
        front_amount_in=10_000_000_000,
        back_amount_out=10_000_001_000,  # nearly no gross profit
        gas_used=500_000,
        gas_price=50_000_000_000,
    )
    assert profit == 0.0  # gas cost exceeds gross profit


def test_estimate_sandwich_no_negative():
    profit = estimate_sandwich_profit(
        front_amount_in=10_000_000_000,
        back_amount_out=9_000_000_000,  # loss
    )
    assert profit == 0.0
