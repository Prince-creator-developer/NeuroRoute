"""
Unit & API tests — run with:
    cd backend
    .venv/Scripts/pytest tests/ -v
"""
import pytest
from fastapi.testclient import TestClient

from main import app
from core.complexity_estimator.estimator import ComplexityEstimator, Tier
from core.router.dynamic_router import DynamicRouter, Component
from core.confidence.scorer import ConfidenceScorer
from core.executor.pipeline import PipelineExecutor


def test_health_endpoint():
    with TestClient(app) as client:
        r = client.get("/health")
        r_api = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r_api.status_code == 200
    assert r_api.json()["status"] == "ok"


def test_complexity_tiers_and_flags():
    est = ComplexityEstimator()

    easy = est.estimate("What is 2 + 2?")
    assert easy.tier == Tier.EASY
    assert easy.flags["needs_calculator"] is True

    critical = est.estimate(
        "Analyze the legal and medical implications of a HIPAA breach involving financial fraud."
    )
    assert critical.tier in (Tier.HARD, Tier.CRITICAL)
    assert critical.flags["needs_verification"] is True

    vision = est.estimate("What is in this chart?", has_image=True)
    assert vision.flags["needs_vision"] is True


def test_dynamic_router_budget_enforcement():
    router = DynamicRouter()
    # Tight budget downgrades CRITICAL -> MODERATE
    route = router.build_route(Tier.CRITICAL, "HIPAA legal fraud breach", max_budget_usd=0.003)
    assert route.tier == Tier.MODERATE
    assert route.budget_adjusted is True

    # Normal budget keeps CRITICAL with verifier & aggregator
    full_route = router.build_route(
        Tier.CRITICAL,
        "HIPAA legal fraud breach",
        flags={"needs_retrieval": True, "needs_web_search": True, "needs_verification": True},
        max_budget_usd=0.05,
    )
    comps = [s.component for s in full_route.steps]
    assert Component.VERIFIER in comps
    assert Component.AGGREGATOR in comps


def test_confidence_scorer_escalation():
    scorer = ConfidenceScorer()
    low = scorer.score("Maybe perhaps I'm not sure, it depends and might possibly vary.")
    assert low.should_escalate is True

    high = scorer.score("Paris is the capital of France.", verifier_output="VERIFIED: Accurate.")
    assert high.should_escalate is False
    assert high.score >= 0.78


@pytest.mark.asyncio
async def test_executor_with_mocked_handlers():
    executor = PipelineExecutor()

    async def fake_small(query, ctx, params, model_id):
        return "4", 12, 0.0

    executor._handlers[Component.SMALL_LLM] = fake_small

    est = ComplexityEstimator()
    comp = est.estimate("What is 2 + 2?")
    router = DynamicRouter()

    res = await executor.execute_with_escalation(
        query="What is 2 + 2?",
        complexity=comp,
        router=router,
        auto_escalate=False,
    )
    assert res.final_answer == "4"
    assert res.tier == "EASY"
    assert res.cost_saved_pct > 90.0


def test_benchmark_simulate_endpoint():
    with TestClient(app) as client:
        r = client.post("/api/benchmark/simulate")
    assert r.status_code == 200
    data = r.json()
    assert data["cost_reduction_pct"] > 0
    assert data["latency_reduction_pct"] > 0
    assert len(data["queries"]) == 8
