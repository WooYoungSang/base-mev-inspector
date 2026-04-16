"""MEV profit calculator — aggregates and estimates profit in ETH."""

from __future__ import annotations

from mev_inspector.models import MEVEvent, MEVType


def calculate_total_profit(events: list[MEVEvent]) -> float:
    """Sum profit_eth across all events."""
    return sum(e.profit_eth for e in events)


def calculate_profit_by_type(events: list[MEVEvent]) -> dict[str, float]:
    """Return profit in ETH keyed by MEVType string."""
    result: dict[str, float] = {t.value: 0.0 for t in MEVType}
    for event in events:
        result[event.mev_type.value] += event.profit_eth
    return result


def top_bots_by_profit(events: list[MEVEvent], limit: int = 10) -> list[dict]:
    """Return top *limit* bots ranked by total extracted profit."""
    totals: dict[str, float] = {}
    counts: dict[str, int] = {}
    for event in events:
        totals[event.bot_address] = totals.get(event.bot_address, 0.0) + event.profit_eth
        counts[event.bot_address] = counts.get(event.bot_address, 0) + 1

    ranked = sorted(totals.items(), key=lambda x: x[1], reverse=True)
    return [
        {"bot_address": addr, "total_profit_eth": profit, "event_count": counts[addr]}
        for addr, profit in ranked[:limit]
    ]


def estimate_sandwich_profit(
    front_amount_in: int,
    back_amount_out: int,
    gas_used: int = 200_000,
    gas_price: int = 30_000_000_000,
) -> float:
    """Calculate sandwich profit net of gas costs."""
    gross = max(0.0, (back_amount_out - front_amount_in) / 1e18)
    gas_cost = (gas_used * gas_price) / 1e18
    return max(0.0, gross - gas_cost)
