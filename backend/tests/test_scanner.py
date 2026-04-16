"""Tests for Base L2 block scanner with mock RPC responses."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest
from mev_inspector.scanner import fetch_block_by_number, fetch_latest_block


def _mock_rpc_response(block_number: int = 20_000_000) -> dict:
    hex_num = hex(block_number)
    return {
        "jsonrpc": "2.0",
        "id": 1,
        "result": {
            "number": hex_num,
            "timestamp": "0x6600aabb",
            "transactions": [
                {
                    "hash": "0xabc001",
                    "from": "0xuser1",
                    "to": "0x2626664c2603336e57b271c5c0b26f421741e481",
                    "gasPrice": "0x77359400",  # 2 gwei
                    "value": "0x0",
                },
                {
                    "hash": "0xabc002",
                    "from": "0xuser2",
                    "to": "0xdeadbeef",
                    "gasPrice": "0x3b9aca00",  # 1 gwei
                    "value": "0xde0b6b3a7640000",  # 1 ETH
                },
            ],
        },
    }


@pytest.fixture
def mock_httpx_client():
    response = MagicMock(spec=httpx.Response)
    response.raise_for_status = MagicMock()
    response.json.return_value = _mock_rpc_response()

    client = AsyncMock(spec=httpx.AsyncClient)
    client.post = AsyncMock(return_value=response)
    client.aclose = AsyncMock()
    return client


async def test_fetch_latest_block_parses_transactions(mock_httpx_client):
    block = await fetch_latest_block(http_client=mock_httpx_client)
    assert block.number == 20_000_000
    assert len(block.transactions) == 2
    assert block.transactions[0].hash == "0xabc001"
    assert block.transactions[1].hash == "0xabc002"


async def test_fetch_latest_block_gas_price_parsed(mock_httpx_client):
    block = await fetch_latest_block(http_client=mock_httpx_client)
    assert block.transactions[0].gas_price == 0x77359400
    assert block.transactions[1].gas_price == 0x3B9ACA00


async def test_fetch_latest_block_dex_detected(mock_httpx_client):
    block = await fetch_latest_block(http_client=mock_httpx_client)
    # First tx goes to known Uniswap V3 router — should be marked as DEX
    assert block.transactions[0].dex_pool is not None
    # Second tx goes to unknown address
    assert block.transactions[1].dex_pool is None


async def test_fetch_latest_block_fallback_on_rpc_error():
    client = AsyncMock(spec=httpx.AsyncClient)
    client.post = AsyncMock(side_effect=httpx.ConnectError("connection refused"))
    client.aclose = AsyncMock()

    block = await fetch_latest_block(http_client=client)
    # Should return mock block, not raise
    assert block.number > 0
    assert len(block.transactions) > 0


async def test_fetch_block_by_number(mock_httpx_client):
    block = await fetch_block_by_number(20_000_000, http_client=mock_httpx_client)
    assert block.number == 20_000_000


async def test_fetch_block_by_number_fallback():
    client = AsyncMock(spec=httpx.AsyncClient)
    client.post = AsyncMock(side_effect=Exception("timeout"))
    client.aclose = AsyncMock()

    block = await fetch_block_by_number(99999, http_client=client)
    assert block.number == 99999
    assert len(block.transactions) > 0


async def test_mock_block_has_sandwich_pattern():
    client = AsyncMock(spec=httpx.AsyncClient)
    client.post = AsyncMock(side_effect=Exception("offline"))
    client.aclose = AsyncMock()

    block = await fetch_latest_block(http_client=client)
    # Mock block should contain at least 3 swap transactions for sandwich demo
    swap_txs = [t for t in block.transactions if t.dex_pool and t.token_in]
    assert len(swap_txs) >= 3


async def test_block_timestamp_parsed(mock_httpx_client):
    block = await fetch_latest_block(http_client=mock_httpx_client)
    assert block.timestamp == 0x6600AABB


async def test_empty_transactions_block():
    response = MagicMock(spec=httpx.Response)
    response.raise_for_status = MagicMock()
    response.json.return_value = {
        "jsonrpc": "2.0",
        "id": 1,
        "result": {
            "number": "0x1",
            "timestamp": "0x1",
            "transactions": [],
        },
    }
    client = AsyncMock(spec=httpx.AsyncClient)
    client.post = AsyncMock(return_value=response)
    client.aclose = AsyncMock()

    block = await fetch_latest_block(http_client=client)
    assert block.transactions == []
