"""Shared pytest fixtures for MEV Inspector tests."""

from __future__ import annotations

import pytest
from mev_inspector.models import Transaction

BOT = "0xbot0000000000000000000000000000000000001"
BOT2 = "0xbot0000000000000000000000000000000000002"
VICTIM = "0xvictim00000000000000000000000000000000001"
POOL_A = "0xpool000000000000000000000000000000000001"
POOL_B = "0xpool000000000000000000000000000000000002"
USDC = "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"
WETH = "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"
DAI = "0x6b175474e89094c44da98b954eedeac495271d0f"

BLOCK = 20_000_000
HIGH_GAS = 50_000_000_000
LOW_GAS = 20_000_000_000


def make_tx(
    hash_suffix: str,
    tx_index: int,
    from_addr: str,
    token_in: str | None = None,
    token_out: str | None = None,
    amount_in: int = 1_000_000_000,
    amount_out: int = 500_000_000_000_000,
    dex_pool: str | None = POOL_A,
    gas_price: int = LOW_GAS,
    block_number: int = BLOCK,
    dex_name: str | None = "uniswap_v3",
) -> Transaction:
    return Transaction(
        hash=f"0x{hash_suffix}",
        block_number=block_number,
        tx_index=tx_index,
        from_address=from_addr,
        to_address=dex_pool or "0x0",
        gas_price=gas_price,
        value=0,
        token_in=token_in,
        token_out=token_out,
        amount_in=amount_in,
        amount_out=amount_out,
        dex_pool=dex_pool,
        dex_name=dex_name,
    )


@pytest.fixture
def sandwich_block() -> list[Transaction]:
    """Three-tx sandwich: bot buy → victim buy → bot sell, same pool."""
    return [
        make_tx("aa01", 0, BOT, USDC, WETH, 10_000_000_000, 5_000_000_000_000_000, POOL_A, HIGH_GAS),  # noqa: E501
        make_tx("bb02", 1, VICTIM, USDC, WETH, 5_000_000_000, 2_400_000_000_000_000, POOL_A, LOW_GAS),  # noqa: E501
        make_tx("cc03", 2, BOT, WETH, USDC, 5_000_000_000_000_000, 10_200_000_000, POOL_A, HIGH_GAS),  # noqa: E501
    ]


@pytest.fixture
def frontrun_block() -> list[Transaction]:
    """Bot tx with higher gas price before victim, same token pair."""
    return [
        make_tx("fr01", 0, BOT, USDC, WETH, 5_000_000_000, 2_500_000_000_000_000, POOL_A, HIGH_GAS),  # noqa: E501
        make_tx("fr02", 1, VICTIM, USDC, WETH, 5_000_000_000, 2_400_000_000_000_000, POOL_A, LOW_GAS),  # noqa: E501
    ]


@pytest.fixture
def backrun_block() -> list[Transaction]:
    """Large victim trade followed immediately by a bot backrun."""
    return [
        # Large trade
        make_tx("br01", 0, VICTIM, USDC, WETH, 50_000_000_000, 25_000_000_000_000_000, POOL_A, LOW_GAS),  # noqa: E501
        # Backrun: reverse direction (WETH→USDC) on same pool
        make_tx("br02", 1, BOT, WETH, USDC, 25_000_000_000_000_000, 51_000_000_000, POOL_A, HIGH_GAS),  # noqa: E501
    ]


@pytest.fixture
def arb_block() -> list[Transaction]:
    """Bot executes USDC→WETH on pool A then WETH→USDC on pool B (circular)."""
    return [
        make_tx("arb01", 0, BOT, USDC, WETH, 10_000_000_000, 5_100_000_000_000_000, POOL_A, HIGH_GAS),  # noqa: E501
        make_tx("arb02", 1, BOT, WETH, USDC, 5_100_000_000_000_000, 10_300_000_000, POOL_B, HIGH_GAS),  # noqa: E501
    ]
