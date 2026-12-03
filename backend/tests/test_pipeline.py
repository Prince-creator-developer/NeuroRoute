"""
Comprehensive Evaluator Regression Test Suite
Covers API contracts, adversarial inputs, calculator safety, policy modes,
parallel DAG execution, automatic confidence escalation, budget caps,
multimodal fallbacks, RAG corpus APIs, and CSV audit export.

Run:
    cd backend
    .venv/Scripts/pytest.exe tests/ -v
"""
from __future__ import annotations

import os
import pytest
from fastapi.testclient import TestClient

from main import app
from core.complexity_estimator.estimator import ComplexityEstimator, Tier
from core.router.dynamic_router import DynamicRouter, Component
from core.confidence.scorer import ConfidenceScorer
from core.executor.pipeline import PipelineExecutor
from tools.calculator import run as calc_run
from tools.rag_tool import _tfidf_search
from models.audio_processor import run as audio_run


# ── 1. Health, Docs & Telemetry Endpoints ─────────────────────────────────────

def test_health_docs_and_metrics_endpoints():
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/api/health").status_code == 200
        assert client.get("/api/openapi.json").status_code == 200
        assert client.get("/api/docs").status_code == 200
        assert client.get("/api/metrics/prometheus").status_code == 200
        assert client.get("/metrics/prometheus").status_code == 200


# ── 2. Input Validation & Adversarial Guardrails ──────────────────────────────

def test_query_validation_rejects_empty_and_invalid_params():
    with TestClient(app) as client:
        assert client.post("/api/query", json={"query": ""}).status_code == 422
        assert client.post("/api/query", json={"query": "   \n\t  "}).status_code == 422
        assert client.post("/api/query", json={"query": "Hi", "max_budget_usd": -1}).status_code == 422
        assert client.post("/api/query", json={"query": "Hi", "policy_mode": "invalid"}).status_code == 422


# ── 3. Calculator Edge Cases & Security ───────────────────────────────────────

@pytest.mark.asyncio
async def test_calculator_edge_cases_and_safety():
    out_pow, _, _ = await calc_run("What is 2 ^ 3?", {}, {}, "")
    assert "Result: 8" in out_pow

    out_pct, _, _ = await calc_run("Calculate 15% of 24000.", {}, {}, "")
    assert "Result: 3600" in out_pct

    out_div0, _, _ = await calc_run("Compute 10 / 0", {}, {}, "")
    assert "division by zero" in out_div0

    out_big, _, _ = await calc_run("Calculate 9 ^ 99999", {}, {}, "")
    assert "Exponent too large" in out_big

    out_ws, _, _ = await calc_run("   ", {}, {}, "")
    assert "No math expression" in out_ws


# ── 4. Complexity Estimator & Policy Modes ────────────────────────────────────

def test_complexity_tiers_policies_and_modalities():
    est = ComplexityEstimator()

    easy = est.estimate("What is 2 + 2?")
    assert easy.tier == Tier.EASY
    assert easy.flags["needs_calculator"] is True

    critical = est.estimate(
        "Analyze the legal and medical implications of a HIPAA breach involving financial fraud."
    )
    assert critical.tier in (Tier.HARD, Tier.CRITICAL)
    assert critical.flags["needs_verification"] is True

    vision = est.estimate("Describe this chart", has_image=True)
    assert vision.flags["needs_vision"] is True

    audio = est.estimate("Transcribe this call", has_audio=True)
    assert audio.flags["needs_audio"] is True

    cost_saver = est.estimate("Compare Python and Rust.", policy_mode="cost_saver")
    high_assure = est.estimate("Compare Python and Rust.", policy_mode="high_assurance")
    assert high_assure.score > cost_saver.score


# ── 5. Dynamic Router Budget & Policy Enforcement ─────────────────────────────

def test_dynamic_router_budget_and_high_assurance():
    router = DynamicRouter()

    # Tight budget downgrades CRITICAL -> MODERATE
    capped = router.build_route(Tier.CRITICAL, "HIPAA legal fraud breach", max_budget_usd=0.003)
    assert capped.tier == Tier.MODERATE
    assert capped.budget_adjusted is True

    # High-assurance policy attaches VERIFIER on HARD tier when budget allows
    ha_route = router.build_route(
        Tier.HARD,
        "Compare financial risk of bonds",
        max_budget_usd=0.05,
        policy_mode="high_assurance",
    )
    assert Component.VERIFIER in [s.component for s in ha_route.steps]
    assert Component.AGGREGATOR in [s.component for s in ha_route.steps]


# ── 6. Confidence Scorer & UNVERIFIED Escalation ──────────────────────────────

def test_confidence_scorer_and_unverified_override():
    scorer = ConfidenceScorer()

    low = scorer.score("Maybe perhaps I'm not sure, it depends and might possibly vary.")
    assert low.should_escalate is True

    unverified = scorer.score(
        "Definitive clear answer with zero hedging words.",
        verifier_output="UNVERIFIED: Claim lacks citation.",
    )
    assert unverified.score <= 0.45
    assert unverified.should_escalate is True

    verified = scorer.score("Paris is the capital of France.", verifier_output="VERIFIED: Accurate.")
    assert verified.should_escalate is False
    assert verified.score >= 0.78


# ── 7. Parallel DAG Layers & Automatic Escalation Loop ────────────────────────

@pytest.mark.asyncio
async def test_automatic_escalation_and_budget_stop():
    executor = PipelineExecutor()

    async def uncertain_small(query, ctx, params, model_id):
        return "Maybe perhaps I'm not sure, it might possibly depend.", 10, 0.0002

    async def confident_medium(query, ctx, params, model_id):
        return "The transformer attention complexity is quadratic in sequence length.", 45, 0.0010

    async def fake_rag(query, ctx, params, model_id):
        return "FlashAttention reduces HBM traffic.", 0, 0.0

    executor._handlers[Component.SMALL_LLM] = uncertain_small
    executor._handlers[Component.MEDIUM_LLM] = confident_medium
    executor._handlers[Component.RAG] = fake_rag

    est = ComplexityEstimator()
    comp = est.estimate("Hello?")
    assert comp.tier == Tier.EASY
    router = DynamicRouter()

    res = await executor.execute_with_escalation(
        query="Hello?",
        complexity=comp,
        router=router,
        max_budget_usd=0.05,
        auto_escalate=True,
    )
    assert res.escalated is True
    assert res.initial_tier == "EASY"
    assert res.tier == "MODERATE"
    assert len(res.escalation_history) == 2
    assert res.escalation_history[0]["escalate_triggered"] is True
    assert res.escalation_history[1]["escalate_triggered"] is False

    # Tight budget prevents escalation pass
    tight = await executor.execute_with_escalation(
        query="Hello?",
        complexity=comp,
        router=router,
        max_budget_usd=0.0005,
        auto_escalate=True,
    )
    assert tight.escalated is False
    assert len(tight.escalation_history) == 1


@pytest.mark.asyncio
async def test_parallel_dag_layer_offsets():
    executor = PipelineExecutor()

    async def slow_tool(query, ctx, params, model_id):
        return "tool output", 0, 0.0

    async def fake_large(query, ctx, params, model_id):
        return "Final synthesis.", 80, 0.0055

    executor._handlers[Component.RAG] = slow_tool
    executor._handlers[Component.WEB_SEARCH] = slow_tool
    executor._handlers[Component.CALCULATOR] = slow_tool
    executor._handlers[Component.LARGE_LLM] = fake_large

    router = DynamicRouter()
    route = router.build_route(
        Tier.HARD,
        "Calculate 10 + 5 and search recent news",
        flags={"needs_retrieval": True, "needs_web_search": True, "needs_calculator": True},
        max_budget_usd=0.05,
    )
    res = await executor.execute("Calculate 10 + 5 and search recent news", route)
    layer0 = [s for s in res.steps if s.layer == 0]
    layer1 = [s for s in res.steps if s.layer == 1]
    assert len(layer0) == 3
    assert len(layer1) == 1
    assert layer1[0].component == Component.LARGE_LLM


# ── 8. Multimodal Audio Invalid Base64 & TF-IDF RAG ───────────────────────────

@pytest.mark.asyncio
async def test_audio_invalid_base64_and_tfidf_rag():
    out, _, cost = await audio_run("transcribe", {"audio_base64": "!!!not_base64!!!"}, {}, "")
    assert "invalid base64" in out
    assert cost == 0.0

    rag_out = _tfidf_search("HIPAA 60 days notification", k=2)
    assert "HIPAA" in rag_out


# ── 9. Governance, Policy, Corpus, Benchmark & Audit Export APIs ──────────────

def test_governance_corpus_benchmark_and_audit_export(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    with TestClient(app) as client:
        assert client.delete("/api/history").status_code == 200

        pol = client.get("/api/policy")
        assert pol.status_code == 200
        assert len(pol.json()["tiers"]) == 4

        corp_list = client.get("/api/corpus")
        assert corp_list.status_code == 200
        assert len(corp_list.json()["documents"]) >= 3

        added = client.post(
            "/api/corpus",
            json={"title": "soc2_policy", "content": "SOC2 Type II requires continuous access logging."},
        )
        assert added.status_code == 200
        assert added.json()["status"] == "indexed"

        for mode in ("balanced", "cost_saver", "high_assurance"):
            b = client.post(f"/api/benchmark/simulate?policy_mode={mode}")
            assert b.status_code == 200
            assert b.json()["cost_reduction_pct"] > 0

        summary = client.get("/api/metrics/summary")
        assert summary.status_code == 200
        assert "avg_confidence" in summary.json()

        csv_resp = client.get("/api/history/export")
        assert csv_resp.status_code == 200
        assert "request_id,tier" in csv_resp.text
