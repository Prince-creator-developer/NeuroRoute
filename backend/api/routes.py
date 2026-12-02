"""
API Routes
──────────
POST /api/query            — dynamic inference with complexity, routing, escalation & savings
GET  /api/history          — recent query records
GET  /api/metrics/summary  — aggregate latency/cost savings & tier distribution
POST /api/benchmark        — runs sample suite (mocked or live) comparing NeuroRoute vs Fixed GPT-4o
"""
from __future__ import annotations

import time
from typing import List, Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

from core.complexity_estimator.estimator import ComplexityEstimator
from core.router.dynamic_router import DynamicRouter
from core.executor.pipeline import PipelineExecutor
from api.store import QueryRecord, store

router = APIRouter()

estimator = ComplexityEstimator()
dyn_router = DynamicRouter()
executor = PipelineExecutor()


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1)
    max_budget_usd: float = Field(default=0.05, ge=0.0001, le=5.0)
    auto_escalate: bool = True
    image_base64: Optional[str] = None
    audio_base64: Optional[str] = None


class StepSummary(BaseModel):
    step_id: str
    component: str
    latency_ms: float
    tokens: int
    cost_usd: float
    output_preview: str
    error: Optional[str] = None


class QueryResponse(BaseModel):
    query: str
    answer: str
    tier: str
    initial_tier: str
    escalated: bool
    escalation_history: List[dict]
    confidence_score: float
    confidence_label: str
    confidence_reasoning: str
    total_latency_ms: float
    total_cost_usd: float
    total_tokens: int
    baseline_cost_usd: float
    baseline_latency_ms: float
    cost_saved_pct: float
    latency_saved_pct: float
    steps: List[StepSummary]
    graph: dict
    complexity: dict
    route_reasoning: str
    should_escalate: bool


@router.post("/query", response_model=QueryResponse)
async def query_endpoint(req: QueryRequest):
    complexity = estimator.estimate(
        req.query,
        has_image=bool(req.image_base64),
        has_audio=bool(req.audio_base64),
    )

    extras = {}
    if req.image_base64:
        extras["image_base64"] = req.image_base64
    if req.audio_base64:
        extras["audio_base64"] = req.audio_base64

    result = await executor.execute_with_escalation(
        query=req.query,
        complexity=complexity,
        router=dyn_router,
        max_budget_usd=req.max_budget_usd,
        auto_escalate=req.auto_escalate,
        initial_context=extras,
    )

    store.add(
        QueryRecord(
            query=req.query,
            tier=result.tier,
            initial_tier=result.initial_tier,
            escalated=result.escalated,
            latency_ms=result.total_latency_ms,
            cost_usd=result.total_cost_usd,
            baseline_cost_usd=result.baseline_cost_usd,
            baseline_latency_ms=result.baseline_latency_ms,
            tokens=result.total_tokens,
            confidence=result.confidence.score,
            timestamp=time.time(),
        )
    )

    steps_summary = [
        StepSummary(
            step_id=s.step_id,
            component=s.component.value,
            latency_ms=s.latency_ms,
            tokens=s.tokens_used,
            cost_usd=s.cost_usd,
            output_preview=s.output[:200],
            error=s.error,
        )
        for s in result.steps
    ]

    return QueryResponse(
        query=req.query,
        answer=result.final_answer,
        tier=result.tier,
        initial_tier=result.initial_tier,
        escalated=result.escalated,
        escalation_history=result.escalation_history,
        confidence_score=result.confidence.score,
        confidence_label=result.confidence.label,
        confidence_reasoning=result.confidence.reasoning,
        total_latency_ms=result.total_latency_ms,
        total_cost_usd=result.total_cost_usd,
        total_tokens=result.total_tokens,
        baseline_cost_usd=result.baseline_cost_usd,
        baseline_latency_ms=result.baseline_latency_ms,
        cost_saved_pct=result.cost_saved_pct,
        latency_saved_pct=result.latency_saved_pct,
        steps=steps_summary,
        graph=result.graph_json,
        complexity={
            "score": complexity.score,
            "semantic": complexity.semantic_complexity,
            "domain": complexity.domain_sensitivity,
            "ambiguity": complexity.ambiguity,
            "flags": complexity.flags,
            "reasoning": complexity.reasoning,
            "estimator_latency_ms": complexity.latency_ms,
        },
        route_reasoning=result.route_reasoning,
        should_escalate=result.confidence.should_escalate,
    )


@router.get("/history")
async def get_history(limit: int = 50):
    return {"records": store.recent(limit)}


@router.get("/metrics/summary")
async def get_metrics_summary():
    return store.summary()


@router.post("/benchmark/simulate")
async def simulate_benchmark():
    """
    Runs ComplexityEstimator + DynamicRouter across 8 representative queries
    to compute expected NeuroRoute DAG vs Fixed GPT-4o cost & latency savings
    without burning live API tokens.
    """
    sample_queries = [
        "What is 2 + 2?",
        "Capital of Japan?",
        "Explain photosynthesis simply.",
        "Summarize recent research on transformer attention mechanisms.",
        "Calculate compound interest on $10,000 at 5% for 10 years.",
        "Compare Python and Rust for high-throughput microservices.",
        "What are the GDPR breach notification rules for SaaS startups?",
        "Analyze legal and medical implications of a HIPAA breach involving financial fraud.",
    ]

    rows = []
    for q in sample_queries:
        comp = estimator.estimate(q)
        route = dyn_router.build_route(comp.tier, q, flags=comp.flags)
        rows.append({
            "query": q,
            "tier": route.tier.value,
            "components": [s.component.value for s in route.steps],
            "neuroroute_est_ms": route.estimated_latency_ms,
            "baseline_est_ms": 1850,
            "neuroroute_est_cost": route.estimated_cost_usd,
            "baseline_est_cost": 0.0085,
        })

    total_nr_ms = sum(r["neuroroute_est_ms"] for r in rows)
    total_base_ms = sum(r["baseline_est_ms"] for r in rows)
    total_nr_cost = sum(r["neuroroute_est_cost"] for r in rows)
    total_base_cost = sum(r["baseline_est_cost"] for r in rows)

    return {
        "queries": rows,
        "latency_reduction_pct": round((total_base_ms - total_nr_ms) / total_base_ms * 100, 1),
        "cost_reduction_pct": round((total_base_cost - total_nr_cost) / total_base_cost * 100, 1),
    }
