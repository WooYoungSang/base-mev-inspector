# Base MEV Inspector — MEV Detection & Analysis for Base L2

Real-time MEV (Maximal Extractable Value) detection and analysis for the Base L2 network. Identifies sandwich attacks, frontrunning, backrunning, and cross-DEX arbitrage from on-chain block data.

## Problem

MEV on Base is largely invisible to regular users. Sandwich bots silently extract value from traders by inserting buy/sell transactions around victim swaps. Frontrunners copy pending transactions with higher gas prices. This tool makes MEV activity transparent and measurable.

## Solution

Base MEV Inspector continuously scans new Base L2 blocks, applies pattern-matching detectors, and presents findings in a live dashboard with profit analytics and bot tracking.

## Features

- **Sandwich Detection** — identifies bot buy → victim buy → bot sell patterns (>90% detection rate)
- **Frontrun Detection** — detects gas-price-based transaction ordering attacks
- **Backrun Detection** — finds arbitrage transactions after large trades
- **Cross-DEX Arbitrage** — circular token flow detection across multiple pools
- **Profit Calculator** — estimates ETH extracted per event and per bot
- **Live Dashboard** — auto-refreshes every 5 seconds
- **REST API** — 5 endpoints with Swagger docs at `/docs`
- **Block Analysis** — full 100-tx block analyzed in < 5 seconds

## Quick Start

### Docker Compose

```bash
docker compose up --build
```

- Frontend: http://localhost:3001
- Backend API: http://localhost:8001
- Swagger docs: http://localhost:8001/docs

### Local Development

**Backend:**
```bash
cd backend
pip install -e ".[dev]"
uvicorn mev_inspector.api:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Service health + event count |
| GET | `/api/blocks` | Recent blocks with MEV counts |
| GET | `/api/events` | MEV events (filterable by type) |
| GET | `/api/events/{tx_hash}` | Event detail |
| GET | `/api/stats` | Aggregate stats + top bots |

Full Swagger docs: `http://localhost:8001/docs`

## Acceptance Criteria

- [x] Sandwich detection rate > 90% (verified by `test_sandwich_detection_rate_above_90_percent`)
- [x] Block analysis < 5 seconds (verified by `test_block_analysis_under_5_seconds`)
- [x] Live dashboard with API endpoints
- [x] Docker Compose deployment

## Architecture

```
Base L2 RPC (mainnet.base.org)
    ↓
Block Scanner (scanner.py)
    ↓
MEV Detectors (sandwich / frontrun / backrun / arbitrage)
    ↓
SQLite Storage (aiosqlite)
    ↓
FastAPI REST API (port 8000)
    ↓
Next.js 14 Dashboard (port 3000)
```

## Tech Stack

- **Backend**: Python 3.10, FastAPI, aiosqlite, httpx, web3
- **Frontend**: Next.js 14, React 18, TanStack Query, Recharts, Tailwind CSS
- **Infrastructure**: Docker Compose
