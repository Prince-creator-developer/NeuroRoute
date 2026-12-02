"""
Pipeline Executor
─────────────────
Walks the Route DAG by topological generation (running independent steps
in parallel with asyncio.gather), scores confidence, and supports automatic
escalation to stronger tiers when confidence is below threshold and budget allows.
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import networkx as nx

from core.complexity_estimator.estimator import ComplexityResult, Tier
from core.router.dynamic_router import Component, DynamicRouter, Route, RouterStep, next_tier
from core.confidence.scorer import ConfidenceScorer, ConfidenceResult

# Fixed GPT-4o baseline reference per query (typical production single-model baseline)
FIXED_BASELINE_LATENCY_MS = 1850.0
FIXED_BASELINE_COST_USD   = 0.0085


@dataclass
class StepResult:
    step_id: str
    component: Component
    output: str
    latency_ms: float
    tokens_used: int = 0
    cost_usd: float = 0.0
    error: Optional[str] = None


@dataclass
class ExecutionResult:
    final_answer: str
    confidence: ConfidenceResult
    steps: List[StepResult]
    total_latency_ms: float
    total_cost_usd: float
    total_tokens: int
    tier: str
    initial_tier: str
    escalated: bool
    escalation_history: List[dict]
    route_reasoning: str
    graph_json: dict
    baseline_cost_usd: float = FIXED_BASELINE_COST_USD
    baseline_latency_ms: float = FIXED_BASELINE_LATENCY_MS
    cost_saved_pct: float = 0.0
    latency_saved_pct: float = 0.0


class PipelineExecutor:

    def __init__(self):
        self._confidence_scorer = ConfidenceScorer()
        self._handlers = self._build_handler_map()

    async def execute(
        self,
        query: str,
        route: Route,
        initial_context: Optional[Dict[str, Any]] = None,
    ) -> ExecutionResult:
        t0 = time.perf_counter()
        context: Dict[str, Any] = dict(initial_context or {})
        step_results: List[StepResult] = []
        step_map = {s.id: s for s in route.steps}

        # Execute each topological generation concurrently
        for generation in nx.topological_generations(route.graph):
            coros = []
            gen_steps = [step_map[nid] for nid in generation]
            for step in gen_steps:
                dep_outputs = {dep: context.get(dep, "") for dep in step.depends_on}
                merged_ctx = {**context, "dep_outputs": dep_outputs, "query": query}
                coros.append(self._run_step(step, query, merged_ctx))

            gen_results = await asyncio.gather(*coros)
            for res in gen_results:
                step_results.append(res)
                context[res.step_id] = res.output

        final_output = step_results[-1].output if step_results else ""
        verifier_out = context.get("verifier")
        confidence = self._confidence_scorer.score(final_output, query, verifier_out)

        total_ms = round((time.perf_counter() - t0) * 1000, 2)
        total_cost = round(sum(r.cost_usd for r in step_results), 6)
        total_tok = sum(r.tokens_used for r in step_results)

        cost_saved_pct = round(
            max(0.0, (FIXED_BASELINE_COST_USD - total_cost) / FIXED_BASELINE_COST_USD * 100), 1
        )
        lat_saved_pct = round(
            (FIXED_BASELINE_LATENCY_MS - total_ms) / FIXED_BASELINE_LATENCY_MS * 100, 1
        )

        return ExecutionResult(
            final_answer=final_output,
            confidence=confidence,
            steps=step_results,
            total_latency_ms=total_ms,
            total_cost_usd=total_cost,
            total_tokens=total_tok,
            tier=route.tier.value,
            initial_tier=route.tier.value,
            escalated=False,
            escalation_history=[],
            route_reasoning=route.reasoning,
            graph_json=self._graph_to_json(route),
            cost_saved_pct=cost_saved_pct,
            latency_saved_pct=lat_saved_pct,
        )

    async def execute_with_escalation(
        self,
        query: str,
        complexity: ComplexityResult,
        router: DynamicRouter,
        max_budget_usd: float = 0.05,
        auto_escalate: bool = True,
        initial_context: Optional[Dict[str, Any]] = None,
    ) -> ExecutionResult:
        """
        Execute initial route; if confidence < threshold and budget allows,
        automatically escalate to the next tier until confident or terminated.
        """
        current_tier = complexity.tier
        initial_tier = current_tier
        remaining_budget = max_budget_usd
        all_steps: List[StepResult] = []
        escalation_history: List[dict] = []
        total_latency = 0.0
        total_cost = 0.0
        total_tokens = 0
        last_result: Optional[ExecutionResult] = None

        while True:
            route = router.build_route(
                current_tier,
                query,
                flags=complexity.flags,
                max_budget_usd=remaining_budget,
            )
            res = await self.execute(query, route, initial_context=initial_context)
            last_result = res

            all_steps.extend(res.steps)
            total_latency += res.total_latency_ms
            total_cost += res.total_cost_usd
            total_tokens += res.total_tokens
            remaining_budget = max(0.0, remaining_budget - res.total_cost_usd)

            escalation_history.append({
                "tier": route.tier.value,
                "confidence": res.confidence.score,
                "latency_ms": res.total_latency_ms,
                "cost_usd": res.total_cost_usd,
                "escalate_triggered": False,
            })

            nxt = next_tier(route.tier)
            in_fallback = "[Mode: Local grounded fallback" in res.final_answer
            can_escalate = (
                auto_escalate
                and not in_fallback
                and res.confidence.should_escalate
                and nxt is not None
                and remaining_budget >= 0.001
            )
            if not can_escalate:
                break

            escalation_history[-1]["escalate_triggered"] = True
            current_tier = nxt

        assert last_result is not None
        cost_saved_pct = round(
            max(0.0, (FIXED_BASELINE_COST_USD - total_cost) / FIXED_BASELINE_COST_USD * 100), 1
        )
        lat_saved_pct = round(
            (FIXED_BASELINE_LATENCY_MS - total_latency) / FIXED_BASELINE_LATENCY_MS * 100, 1
        )

        return ExecutionResult(
            final_answer=last_result.final_answer,
            confidence=last_result.confidence,
            steps=all_steps,
            total_latency_ms=round(total_latency, 2),
            total_cost_usd=round(total_cost, 6),
            total_tokens=total_tokens,
            tier=last_result.tier,
            initial_tier=initial_tier.value,
            escalated=len(escalation_history) > 1,
            escalation_history=escalation_history,
            route_reasoning=last_result.route_reasoning,
            graph_json=last_result.graph_json,
            cost_saved_pct=cost_saved_pct,
            latency_saved_pct=lat_saved_pct,
        )

    async def _run_step(self, step: RouterStep, query: str, ctx: dict) -> StepResult:
        t0 = time.perf_counter()
        handler = self._handlers.get(step.component)

        if handler is None:
            return StepResult(
                step_id=step.id,
                component=step.component,
                output=f"[No handler for {step.component}]",
                latency_ms=0.0,
                error="missing_handler",
            )

        error_msg = None
        try:
            output, tokens, cost = await asyncio.wait_for(
                handler(query, ctx, step.params, step.model_id),
                timeout=step.timeout_ms / 1000,
            )
        except asyncio.TimeoutError:
            output, tokens, cost = f"[Timeout: {step.id}]", 0, 0.0
            error_msg = "timeout"
        except Exception as exc:
            output, tokens, cost = f"[Error: {exc}]", 0, 0.0
            error_msg = str(exc)

        return StepResult(
            step_id=step.id,
            component=step.component,
            output=output,
            latency_ms=round((time.perf_counter() - t0) * 1000, 2),
            tokens_used=tokens,
            cost_usd=cost,
            error=error_msg,
        )

    def _build_handler_map(self):
        from models.small_llm import run as small_llm
        from models.medium_llm import run as medium_llm
        from models.large_llm import run as large_llm
        from models.verifier import run as verifier
        from models.aggregator import run as aggregator
        from models.vision_llm import run as vision_llm
        from models.audio_processor import run as audio_processor
        from tools.rag_tool import run as rag
        from tools.web_search import run as web_search
        from tools.calculator import run as calculator

        return {
            Component.SMALL_LLM:  small_llm,
            Component.MEDIUM_LLM: medium_llm,
            Component.LARGE_LLM:  large_llm,
            Component.VERIFIER:   verifier,
            Component.AGGREGATOR: aggregator,
            Component.VISION:     vision_llm,
            Component.AUDIO:      audio_processor,
            Component.RAG:        rag,
            Component.WEB_SEARCH: web_search,
            Component.CALCULATOR: calculator,
        }

    @staticmethod
    def _graph_to_json(route: Route) -> dict:
        # Compute topological layer depth for clean DAG visualization
        depth: Dict[str, int] = {}
        for gen_idx, gen in enumerate(nx.topological_generations(route.graph)):
            for nid in gen:
                depth[nid] = gen_idx

        nodes = [
            {
                "id": nid,
                "component": route.graph.nodes[nid]["step"].component.value,
                "model_id": route.graph.nodes[nid]["step"].model_id,
                "layer": depth.get(nid, 0),
            }
            for nid in route.graph.nodes
        ]
        edges = [{"from": u, "to": v} for u, v in route.graph.edges]
        return {"nodes": nodes, "edges": edges}
