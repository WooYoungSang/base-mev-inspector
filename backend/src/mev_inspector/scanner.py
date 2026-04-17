"""Base L2 block scanner — polls https://mainnet.base.org for latest blocks."""

from __future__ import annotations

import logging
import os
import time

import httpx

from mev_inspector.models import Block, Transaction

logger = logging.getLogger(__name__)

BASE_RPC = os.environ.get("BASE_HTTP_URL", "https://base.llamarpc.com")

# Known DEX router/pool addresses on Base (used for swap detection heuristic)
KNOWN_DEX_ROUTERS: set[str] = {
    "0x2626664c2603336e57b271c5c0b26f421741e481",  # Uniswap V3 SwapRouter02
    "0x198ef1ec325a96cc354c7266a038be8b5c558f67",  # Aerodrome Router
    "0xcf77a3ba9a5ca399b7c97c74d54e5b1beb874e43",  # BaseSwap Router
}

_MOCK_BLOCK_NUMBER = 20_000_000


def _make_tx(
    hash_suffix: str,
    block_number: int,
    tx_index: int,
    from_addr: str,
    to_addr: str,
    gas_price: int,
    token_in: str | None = None,
    token_out: str | None = None,
    amount_in: int = 0,
    amount_out: int = 0,
    dex_pool: str | None = None,
    dex_name: str | None = None,
) -> Transaction:
    return Transaction(
        hash=f"0x{hash_suffix}",
        block_number=block_number,
        tx_index=tx_index,
        from_address=from_addr,
        to_address=to_addr,
        gas_price=gas_price,
        value=0,
        token_in=token_in,
        token_out=token_out,
        amount_in=amount_in,
        amount_out=amount_out,
        dex_pool=dex_pool,
        dex_name=dex_name,
    )


def _mock_block(block_number: int) -> Block:
    """Return a mock block with realistic MEV patterns for demo/fallback."""
    BOT = "0xbot0000000000000000000000000000000000001"
    VICTIM = "0xvictim00000000000000000000000000000000001"
    POOL = "0xpool000000000000000000000000000000000001"
    USDC = "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"
    WETH = "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"

    txs = [
        # Sandwich: bot buy
        _make_tx(
            "aa01", block_number, 0, BOT, POOL, 50_000_000_000,
            USDC, WETH, 10_000_000_000, 5_000_000_000_000_000, POOL, "uniswap_v3",
        ),
        # Sandwich: victim buy
        _make_tx(
            "bb02", block_number, 1, VICTIM, POOL, 30_000_000_000,
            USDC, WETH, 5_000_000_000, 2_400_000_000_000_000, POOL, "uniswap_v3",
        ),
        # Sandwich: bot sell
        _make_tx(
            "cc03", block_number, 2, BOT, POOL, 50_000_000_000,
            WETH, USDC, 5_000_000_000_000_000, 10_200_000_000, POOL, "uniswap_v3",
        ),
        # Unrelated transfer
        _make_tx("dd04", block_number, 3, "0xuser1", "0xuser2", 20_000_000_000),
    ]
    return Block(number=block_number, timestamp=int(time.time()), transactions=txs)


def _parse_transaction(raw: dict, block_number: int, tx_index: int) -> Transaction:
    to_addr = (raw.get("to") or "").lower()
    is_dex = to_addr in KNOWN_DEX_ROUTERS
    return Transaction(
        hash=raw.get("hash", ""),
        block_number=block_number,
        tx_index=tx_index,
        from_address=(raw.get("from") or "").lower(),
        to_address=to_addr,
        gas_price=int(raw.get("gasPrice", "0x0"), 16),
        value=int(raw.get("value", "0x0"), 16),
        # Swap fields left None for real txs — full ABI decoding is out of MVP scope
        token_in=None,
        token_out=None,
        amount_in=0,
        amount_out=0,
        dex_pool=to_addr if is_dex else None,
        dex_name="unknown_dex" if is_dex else None,
    )


async def fetch_latest_block(http_client: httpx.AsyncClient | None = None) -> Block:
    """Fetch the latest block from Base L2. Falls back to mock data on error."""
    own_client = http_client is None
    client = http_client or httpx.AsyncClient()
    try:
        resp = await client.post(
            BASE_RPC,
            json={
                "jsonrpc": "2.0", "id": 1,
                "method": "eth_getBlockByNumber", "params": ["latest", True],
            },
            timeout=10.0,
        )
        resp.raise_for_status()
        result = resp.json().get("result") or {}
        block_number = int(result.get("number", "0x0"), 16)
        timestamp = int(result.get("timestamp", "0x0"), 16)
        raw_txs = result.get("transactions", [])
        txs = [_parse_transaction(tx, block_number, i) for i, tx in enumerate(raw_txs)]
        return Block(number=block_number, timestamp=timestamp, transactions=txs)
    except Exception as exc:
        logger.warning("Base RPC fetch failed (%s) — using mock block", exc)
        return _mock_block(_MOCK_BLOCK_NUMBER)
    finally:
        if own_client:
            await client.aclose()


async def fetch_block_by_number(
    block_number: int, http_client: httpx.AsyncClient | None = None
) -> Block:
    """Fetch a specific block by number. Falls back to mock on error."""
    own_client = http_client is None
    client = http_client or httpx.AsyncClient()
    try:
        hex_num = hex(block_number)
        resp = await client.post(
            BASE_RPC,
            json={
                "jsonrpc": "2.0", "id": 1,
                "method": "eth_getBlockByNumber", "params": [hex_num, True],
            },
            timeout=10.0,
        )
        resp.raise_for_status()
        result = resp.json().get("result") or {}
        bn = int(result.get("number", hex(block_number)), 16)
        timestamp = int(result.get("timestamp", "0x0"), 16)
        raw_txs = result.get("transactions", [])
        txs = [_parse_transaction(tx, bn, i) for i, tx in enumerate(raw_txs)]
        return Block(number=bn, timestamp=timestamp, transactions=txs)
    except Exception as exc:
        logger.warning("Base RPC fetch failed (%s) — using mock block %d", exc, block_number)
        return _mock_block(block_number)
    finally:
        if own_client:
            await client.aclose()
