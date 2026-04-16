"""API tests using httpx TestClient."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from mev_inspector import storage
from mev_inspector.api import create_app
from mev_inspector.models import MEVEvent, MEVType

TEST_DB = Path("/tmp/mev_inspector_test.db")

BOT = "0xbot0000000000000000000000000000000000001"
VICTIM = "0xvictim00000000000000000000000000000000001"


async def _seed_events(count: int = 5) -> None:
    await storage.init_db(TEST_DB)
    events = [
        MEVEvent(
            tx_hash=f"0x{i:064x}",
            block_number=20_000_000 + i,
            mev_type=MEVType.SANDWICH if i % 2 == 0 else MEVType.FRONTRUN,
            bot_address=BOT,
            victim_tx_hash=f"0xvictim{i:060x}",
            profit_eth=0.01 * (i + 1),
            detected_at=datetime.utcnow(),
            metadata={"pool": "0xpool"},
        )
        for i in range(count)
    ]
    await storage.save_events(events, TEST_DB)


@pytest.fixture
async def seeded_db():
    """Init and seed test DB; patch DEFAULT_DB_PATH in storage and api."""
    await storage.init_db(TEST_DB)
    await _seed_events(5)
    yield
    # Cleanup
    if TEST_DB.exists():
        TEST_DB.unlink()


@pytest.fixture
def client(seeded_db):
    app = create_app()
    with patch("mev_inspector.api._DB_PATH", TEST_DB):
        with TestClient(app, raise_server_exceptions=True) as c:
            yield c


# ---------------------------------------------------------------------------
# /api/health
# ---------------------------------------------------------------------------


def test_health_returns_ok(client):
    with patch("mev_inspector.api._DB_PATH", TEST_DB):
        resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "db_event_count" in data
    assert "checked_at" in data


# ---------------------------------------------------------------------------
# /api/blocks
# ---------------------------------------------------------------------------


def test_blocks_returns_list(client):
    with patch("mev_inspector.api._DB_PATH", TEST_DB):
        resp = client.get("/api/blocks")
    assert resp.status_code == 200
    data = resp.json()
    assert "items" in data
    assert "total" in data


def test_blocks_limit_param(client):
    with patch("mev_inspector.api._DB_PATH", TEST_DB):
        resp = client.get("/api/blocks?limit=2")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["items"]) <= 2


def test_blocks_schema_fields(client):
    with patch("mev_inspector.api._DB_PATH", TEST_DB):
        resp = client.get("/api/blocks")
    data = resp.json()
    if data["items"]:
        item = data["items"][0]
        assert "block_number" in item
        assert "mev_count" in item
        assert "profit_eth" in item


# ---------------------------------------------------------------------------
# /api/events
# ---------------------------------------------------------------------------


def test_events_returns_list(client):
    with patch("mev_inspector.api._DB_PATH", TEST_DB):
        resp = client.get("/api/events")
    assert resp.status_code == 200
    data = resp.json()
    assert "items" in data
    assert data["total"] == 5


def test_events_type_filter(client):
    with patch("mev_inspector.api._DB_PATH", TEST_DB):
        resp = client.get("/api/events?type=SANDWICH")
    assert resp.status_code == 200
    data = resp.json()
    for item in data["items"]:
        assert item["mev_type"] == "SANDWICH"


def test_events_limit_param(client):
    with patch("mev_inspector.api._DB_PATH", TEST_DB):
        resp = client.get("/api/events?limit=2")
    assert resp.status_code == 200
    assert len(resp.json()["items"]) <= 2


def test_events_schema_fields(client):
    with patch("mev_inspector.api._DB_PATH", TEST_DB):
        resp = client.get("/api/events")
    data = resp.json()
    if data["items"]:
        item = data["items"][0]
        assert "tx_hash" in item
        assert "block_number" in item
        assert "mev_type" in item
        assert "bot_address" in item
        assert "profit_eth" in item


# ---------------------------------------------------------------------------
# /api/events/{tx_hash}
# ---------------------------------------------------------------------------


def test_event_detail_found(client):
    with patch("mev_inspector.api._DB_PATH", TEST_DB):
        tx_hash = f"0x{'0':064}"
        resp = client.get(f"/api/events/{tx_hash}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["tx_hash"] == tx_hash
    assert data["bot_address"] == BOT


def test_event_detail_not_found(client):
    with patch("mev_inspector.api._DB_PATH", TEST_DB):
        resp = client.get("/api/events/0xdeadbeef")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# /api/stats
# ---------------------------------------------------------------------------


def test_stats_returns_data(client):
    with patch("mev_inspector.api._DB_PATH", TEST_DB):
        resp = client.get("/api/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_events"] == 5
    assert data["total_profit_eth"] > 0
    assert "by_type" in data
    assert "top_bots" in data


def test_stats_by_type_structure(client):
    with patch("mev_inspector.api._DB_PATH", TEST_DB):
        resp = client.get("/api/stats")
    data = resp.json()
    for _type, breakdown in data["by_type"].items():
        assert "count" in breakdown
        assert "profit_eth" in breakdown


def test_stats_top_bots_structure(client):
    with patch("mev_inspector.api._DB_PATH", TEST_DB):
        resp = client.get("/api/stats")
    data = resp.json()
    if data["top_bots"]:
        bot = data["top_bots"][0]
        assert "bot_address" in bot
        assert "event_count" in bot
        assert "total_profit_eth" in bot
