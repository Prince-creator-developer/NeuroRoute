"""
In-memory query store + Prometheus metrics endpoint
Tracks cost, latency, baseline comparison savings, and escalation stats.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, asdict
from typing import Deque, List

from fastapi import APIRouter
from fastapi.responses import Response
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

metrics_router = APIRouter()

QUERY_COUNTER = Counter("neuroroute_queries_total", "Total queries", ["tier"])
ESCALATION_COUNTER = Counter("neuroroute_escalations_total", "Automatic escalations")
LATENCY_HIST = Histogram(
    "neuroroute_latency_ms",
    "Query latency in ms",
    ["tier"],
    buckets=[50, 100, 250, 500, 1000, 2500, 5000, 10000],
)
COST_HIST = Histogram(
    "neuroroute_cost_usd",
    "Per-query cost in USD",
    ["tier"],
    buckets=[0, 0.001, 0.005, 0.01, 0.05, 0.10],
)


@metrics_router.get("/prometheus")
async def prometheus_metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@dataclass
class QueryRecord:
    query: str
    tier: str
    initial_tier: str
    escalated: bool
    latency_ms: float
    cost_usd: float
    baseline_cost_usd: float
    baseline_latency_ms: float
    tokens: int
    confidence: float
    timestamp: float


class QueryStore:
    def __init__(self, maxlen: int = 1000):
        self._records: Deque[QueryRecord] = deque(maxlen=maxlen)

    def add(self, record: QueryRecord):
        self._records.append(record)
        QUERY_COUNTER.labels(tier=record.tier).inc()
        if record.escalated:
            ESCALATION_COUNTER.inc()
        LATENCY_HIST.labels(tier=record.tier).observe(record.latency_ms)
        COST_HIST.labels(tier=record.tier).observe(record.cost_usd)

    def recent(self, n: int = 50) -> List[dict]:
        records = list(self._records)[-n:]
        return [asdict(r) for r in reversed(records)]

    def summary(self) -> dict:
        records = list(self._records)
        if not records:
            return {
                "total_queries": 0,
                "avg_latency_ms": 0.0,
                "avg_cost_usd": 0.0,
                "total_cost_saved_usd": 0.0,
                "avg_cost_saved_pct": 0.0,
                "avg_latency_saved_pct": 0.0,
                "escalation_count": 0,
                "tier_distribution": {},
            }
        total = len(records)
        avg_lat = sum(r.latency_ms for r in records) / total
        avg_cost = sum(r.cost_usd for r in records) / total
        total_baseline_cost = sum(r.baseline_cost_usd for r in records)
        total_actual_cost = sum(r.cost_usd for r in records)
        total_saved = max(0.0, total_baseline_cost - total_actual_cost)
        avg_cost_saved_pct = (
            (total_saved / total_baseline_cost) * 100 if total_baseline_cost > 0 else 0.0
        )
        avg_baseline_lat = sum(r.baseline_latency_ms for r in records) / total
        avg_lat_saved_pct = (
            ((avg_baseline_lat - avg_lat) / avg_baseline_lat) * 100
            if avg_baseline_lat > 0 else 0.0
        )
        tier_counts = {}
        for r in records:
            tier_counts[r.tier] = tier_counts.get(r.tier, 0) + 1

        return {
            "total_queries": total,
            "avg_latency_ms": round(avg_lat, 2),
            "avg_cost_usd": round(avg_cost, 6),
            "total_cost_saved_usd": round(total_saved, 6),
            "avg_cost_saved_pct": round(avg_cost_saved_pct, 1),
            "avg_latency_saved_pct": round(avg_lat_saved_pct, 1),
            "escalation_count": sum(1 for r in records if r.escalated),
            "tier_distribution": tier_counts,
        }


store = QueryStore()
