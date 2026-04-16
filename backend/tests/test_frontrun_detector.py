"""Tests for frontrun detector."""

from __future__ import annotations

from mev_inspector.detectors.frontrun import detect_frontruns
from mev_inspector.models import MEVType

from tests.conftest import (
    BLOCK,
    BOT,
    HIGH_GAS,
    LOW_GAS,
    POOL_A,
    USDC,
    VICTIM,
    WETH,
    make_tx,
)


def test_detects_frontrun(frontrun_block):
    events = detect_frontruns(frontrun_block, BLOCK)
    assert len(events) == 1
    assert events[0].mev_type == MEVType.FRONTRUN
    assert events[0].bot_address == BOT
    assert events[0].victim_tx_hash == "0xfr02"


def test_no_frontrun_same_gas_price():
    txs = [
        make_tx("g1", 0, BOT, USDC, WETH, 5_000_000_000, 2_500_000_000_000_000, POOL_A, LOW_GAS),
        make_tx("g2", 1, VICTIM, USDC, WETH, 5_000_000_000, 2_400_000_000_000_000, POOL_A, LOW_GAS),
    ]
    events = detect_frontruns(txs, BLOCK)
    assert len(events) == 0


def test_no_frontrun_different_token_pair():
    DAI = "0x6b175474e89094c44da98b954eedeac495271d0f"
    txs = [
        make_tx("h1", 0, BOT, USDC, WETH, 5_000_000_000, 2_500_000_000_000_000, POOL_A, HIGH_GAS),
        make_tx("h2", 1, VICTIM, DAI, WETH, 5_000_000_000, 2_400_000_000_000_000, POOL_A, LOW_GAS),
    ]
    events = detect_frontruns(txs, BLOCK)
    assert len(events) == 0


def test_no_frontrun_bot_after_victim():
    txs = [
        make_tx("i1", 0, VICTIM, USDC, WETH, 5_000_000_000, 2_400_000_000_000_000, POOL_A, LOW_GAS),
        make_tx("i2", 1, BOT, USDC, WETH, 5_000_000_000, 2_500_000_000_000_000, POOL_A, HIGH_GAS),
    ]
    events = detect_frontruns(txs, BLOCK)
    assert len(events) == 0


def test_frontrun_profit_is_non_negative(frontrun_block):
    events = detect_frontruns(frontrun_block, BLOCK)
    assert all(e.profit_eth >= 0 for e in events)


def test_no_frontrun_same_address():
    txs = [
        make_tx("j1", 0, BOT, USDC, WETH, 5_000_000_000, 2_500_000_000_000_000, POOL_A, HIGH_GAS),
        make_tx("j2", 1, BOT, USDC, WETH, 5_000_000_000, 2_400_000_000_000_000, POOL_A, LOW_GAS),
    ]
    events = detect_frontruns(txs, BLOCK)
    assert len(events) == 0


def test_empty_block():
    assert detect_frontruns([], BLOCK) == []
