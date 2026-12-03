"""
API Routes — Enterprise Inference, Telemetry, Governance & Benchmarking
"""
from __future__ import annotations

import csv
import io
import time
import uuid
from typing import List, Literal, Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from core.complexity_estimator.estimator import ComplexityEstimator
from core.router.dynamic_router import DynamicRouter
from core.executor.pipeline import PipelineExecutor
from tools.rag_tool import add_corpus_document, list_corpus_documents
from api.store import QueryRecord, store

router = APIRouter()

estimator = ComplexityEstimator()
dyn_router = DynamicRouter()
executor = PipelineExecutor()


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=8000)
    max_budget_usd: float = Field(default=0.05, ge=0.0001, le=5.0)
    auto_escalate: bool = True
    policy_mode: Literal["balanced", "cost_saver", "high_assurance"] = "balanced"
    image_base64: Optional[str] = None
    audio_base64: Optional[str] = None


class StepSummary(BaseModel):
    step_id: str
    component: str
    layer: int
    start_offset_ms: float
    latency_ms: float
    tokens: int
    cost_usd: float
    output_preview: str
    error: Optional[str] = None


class QueryResponse(BaseModel):
    request_id: str
    query: str
    answer: str
    tier: str
    initial_tier: str
    policy_mode: str
    escalated: bool
    escalation_history: List[dict]
    confidence_score: float
    confidence_label: str
    confidence_reasoning: str
    verifier_verdict: Optional[str]
    budget_utilization_pct: float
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


class CorpusDocRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=80)
    content: str = Field(..., min_length=10, max_length=20000)


@router.post("/query", response_model=QueryResponse)
async def query_endpoint(req: QueryRequest):
    if not req.query.strip():
        raise HTTPException(status_code=422, detail="Query cannot be empty or whitespace.")

    request_id = f"nr-{uuid.uuid4().hex[:8]}"
    complexity = estimator.estimate(
        req.query,
        has_image=bool(req.image_base64),
        has_audio=bool(req.audio_base64),
        policy_mode=req.policy_mode,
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
            request_id=request_id,
            query=req.query,
            tier=result.tier,
            initial_tier=result.initial_tier,
            policy_mode=req.policy_mode,
            escalated=result.escalated,
            latency_ms=result.total_latency_ms,
            cost_usd=result.total_cost_usd,
            baseline_cost_usd=result.baseline_cost_usd,
            baseline_latency_ms=result.baseline_latency_ms,
            tokens=result.total_tokens,
            confidence=result.confidence.score,
            verifier_verdict=result.verifier_verdict,
            timestamp=time.time(),
        )
    )

    steps_summary = [
        StepSummary(
            step_id=s.step_id,
            component=s.component.value,
            layer=s.layer,
            start_offset_ms=s.start_offset_ms,
            latency_ms=s.latency_ms,
            tokens=s.tokens_used,
            cost_usd=s.cost_usd,
            output_preview=s.output[:240],
            error=s.error,
        )
        for s in result.steps
    ]

    return QueryResponse(
        request_id=request_id,
        query=req.query,
        answer=result.final_answer,
        tier=result.tier,
        initial_tier=result.initial_tier,
        policy_mode=req.policy_mode,
        escalated=result.escalated,
        escalation_history=result.escalation_history,
        confidence_score=result.confidence.score,
        confidence_label=result.confidence.label,
        confidence_reasoning=result.confidence.reasoning,
        verifier_verdict=result.verifier_verdict,
        budget_utilization_pct=result.budget_utilization_pct,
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


@router.delete("/history")
async def clear_history():
    store.clear()
    return {"status": "cleared"}


@router.get("/history/export")
async def export_history_csv():
    records = store.recent(500)
    buf = io.StringIO()
    fieldnames = [
        "request_id", "tier", "initial_tier", "policy_mode", "escalated",
        "latency_ms", "cost_usd", "baseline_cost_usd", "tokens",
        "confidence", "verifier_verdict", "query",
    ]
    writer = csv.DictWriter(buf, fieldnames=fieldnames)
    writer.writeheader()
    for r in records:
        writer.writerow({k: r.get(k, "") for k in fieldnames})
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=neuroroute_audit_log.csv"},
    )


@router.get("/metrics/summary")
async def get_metrics_summary():
    return store.summary()


@router.get("/policy")
async def get_routing_policy():
    return {
        "tiers": [
            {"tier": "EASY",     "score_range": "< 0.28",      "primary_model": "llama3.2:1b / gpt-4o-mini", "sla_ms": 250},
            {"tier": "MODERATE", "score_range": "0.28 - 0.52", "primary_model": "gpt-3.5-turbo + RAG",       "sla_ms": 800},
            {"tier": "HARD",     "score_range": "0.52 - 0.74", "primary_model": "gpt-4o + Tools",            "sla_ms": 2000},
            {"tier": "CRITICAL", "score_range": ">= 0.74",     "primary_model": "gpt-4o + RAG/Search + Verifier", "sla_ms": 3500},
        ],
        "policies": {
            "balanced":       "Default SLA balancing cost efficiency and verification.",
            "cost_saver":     "Aggressive score offset (-0.08) favoring local/small tiers.",
            "high_assurance": "Compliance mode (+0.12 offset) enforcing verifier on HARD & CRITICAL.",
        },
        "component_costs_usd": {c.value: v for c, v in dyn_router.COST_TABLE.items()},
        "component_latency_ms": {c.value: v for c, v in dyn_router.LATENCY_TABLE.items()},
        "escalation_threshold": 0.55,
    }


@router.get("/corpus")
async def list_corpus():
    return {"documents": list_corpus_documents()}


@router.post("/corpus")
async def add_corpus(doc: CorpusDocRequest):
    created = add_corpus_document(doc.title, doc.content)
    return {"status": "indexed", "document": created}


@router.post("/benchmark/simulate")
async def simulate_benchmark(policy_mode: Literal["balanced", "cost_saver", "high_assurance"] = "balanced"):
    sample_queries = [
        "What is 2 + 2?",
        "Capital of Japan?",
        "Explain photosynthesis simply.",
        "Summarize recent research on transformer attention mechanisms.",
        "Calculate 15% of 24000.",
        "Compare Python and Rust for high-throughput microservices.",
        "What are the GDPR breach notification rules for SaaS startups?",
        "Analyze legal and medical implications of a HIPAA breach involving financial fraud.",
    ]

    rows = []
    for q in sample_queries:
        comp = estimator.estimate(q, policy_mode=policy_mode)
        route = dyn_router.build_route(comp.tier, q, flags=comp.flags, policy_mode=policy_mode)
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
        "policy_mode": policy_mode,
        "queries": rows,
        "latency_reduction_pct": round((total_base_ms - total_nr_ms) / total_base_ms * 100, 1),
        "cost_reduction_pct": round((total_base_cost - total_nr_cost) / total_base_cost * 100, 1),
    }
