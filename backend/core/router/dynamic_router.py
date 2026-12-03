"""
Dynamic Router
──────────────
Dynamically composes a DAG (Directed Acyclic Graph) of RouterSteps
per query based on:
  • Complexity Tier (EASY | MODERATE | HARD | CRITICAL)
  • Detected modality & tool flags (RAG, Web Search, Calculator, Vision, Audio)
  • Corporate Policy Mode (balanced | cost_saver | high_assurance)
  • Computational budget constraint (max_budget_usd)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional

import networkx as nx

from core.complexity_estimator.estimator import Tier


class Component(str, Enum):
    SMALL_LLM  = "small_llm"
    MEDIUM_LLM = "medium_llm"
    LARGE_LLM  = "large_llm"
    RAG        = "rag"
    WEB_SEARCH = "web_search"
    CALCULATOR = "calculator"
    VISION     = "vision"
    AUDIO      = "audio"
    VERIFIER   = "verifier"
    AGGREGATOR = "aggregator"


@dataclass
class RouterStep:
    id: str
    component: Component
    model_id: Optional[str] = None
    depends_on: List[str] = field(default_factory=list)
    params: dict = field(default_factory=dict)
    cost_weight: float = 1.0
    timeout_ms: int = 10_000


@dataclass
class Route:
    tier: Tier
    steps: List[RouterStep]
    graph: nx.DiGraph
    estimated_cost_usd: float
    estimated_latency_ms: int
    reasoning: str
    budget_adjusted: bool = False
    budget_utilization_pct: float = 0.0


TIER_ORDER = [Tier.EASY, Tier.MODERATE, Tier.HARD, Tier.CRITICAL]


def next_tier(tier: Tier) -> Optional[Tier]:
    idx = TIER_ORDER.index(tier)
    return TIER_ORDER[idx + 1] if idx + 1 < len(TIER_ORDER) else None


class DynamicRouter:
    """
    Dynamically builds a minimal, budget-aware computational DAG for each input.
    """

    COST_TABLE: Dict[Component, float] = {
        Component.SMALL_LLM:  0.0002,
        Component.MEDIUM_LLM: 0.0010,
        Component.LARGE_LLM:  0.0055,
        Component.RAG:        0.0000,
        Component.WEB_SEARCH: 0.0000,
        Component.CALCULATOR: 0.0000,
        Component.VISION:     0.0020,
        Component.AUDIO:      0.0020,
        Component.VERIFIER:   0.0015,
        Component.AGGREGATOR: 0.0000,
    }

    LATENCY_TABLE: Dict[Component, int] = {
        Component.SMALL_LLM:  150,
        Component.MEDIUM_LLM: 600,
        Component.LARGE_LLM:  1500,
        Component.RAG:        80,
        Component.WEB_SEARCH: 350,
        Component.CALCULATOR: 30,
        Component.VISION:     700,
        Component.AUDIO:      600,
        Component.VERIFIER:   500,
        Component.AGGREGATOR: 20,
    }

    def build_route(
        self,
        tier: Tier,
        query: str,
        flags: Optional[dict] = None,
        max_budget_usd: float = 0.05,
        policy_mode: str = "balanced",
    ) -> Route:
        flags = flags or {}
        effective_tier = tier
        budget_adjusted = False
        notes: List[str] = []

        # Account for mandatory modality costs when checking budget headroom
        modality_cost = (
            (self.COST_TABLE[Component.VISION] if flags.get("needs_vision") else 0.0)
            + (self.COST_TABLE[Component.AUDIO] if flags.get("needs_audio") else 0.0)
        )
        llm_budget = max(0.0, max_budget_usd - modality_cost)

        if llm_budget < 0.0055 and effective_tier in (Tier.HARD, Tier.CRITICAL):
            effective_tier = Tier.MODERATE
            budget_adjusted = True
            notes.append(f"budget-capped ${max_budget_usd:.4f} → MODERATE")
        if llm_budget < 0.0010 and effective_tier == Tier.MODERATE:
            effective_tier = Tier.EASY
            budget_adjusted = True
            notes.append(f"budget-capped ${max_budget_usd:.4f} → EASY")

        steps = self._compose_steps(effective_tier, flags, max_budget_usd, policy_mode)
        graph = self._build_graph(steps)
        cost = round(sum(self.COST_TABLE[s.component] for s in steps), 6)
        lat = self._critical_path_latency(graph, steps)
        util = round(min((cost / max_budget_usd) * 100, 100.0), 1) if max_budget_usd > 0 else 100.0
        note_str = f" ({'; '.join(notes)})" if notes else ""
        reason = self._explain(effective_tier, steps) + note_str

        return Route(
            tier=effective_tier,
            steps=steps,
            graph=graph,
            estimated_cost_usd=cost,
            estimated_latency_ms=lat,
            reasoning=reason,
            budget_adjusted=budget_adjusted,
            budget_utilization_pct=util,
        )

    def _compose_steps(
        self,
        tier: Tier,
        flags: dict,
        max_budget_usd: float,
        policy_mode: str,
    ) -> List[RouterStep]:
        steps: List[RouterStep] = []
        pre_deps: List[str] = []

        if flags.get("needs_vision"):
            steps.append(RouterStep(id="vision", component=Component.VISION, model_id="gpt-4o-mini", timeout_ms=15_000))
            pre_deps.append("vision")

        if flags.get("needs_audio"):
            steps.append(RouterStep(id="audio", component=Component.AUDIO, model_id="whisper-1", timeout_ms=15_000))
            pre_deps.append("audio")

        if flags.get("needs_calculator"):
            steps.append(RouterStep(id="calculator", component=Component.CALCULATOR, cost_weight=0.0, timeout_ms=2_000))
            pre_deps.append("calculator")

        if (flags.get("needs_retrieval") or tier in (Tier.MODERATE, Tier.CRITICAL)) and tier != Tier.EASY:
            steps.append(RouterStep(id="rag", component=Component.RAG, cost_weight=0.0, timeout_ms=3_000))
            pre_deps.append("rag")

        if (
            tier in (Tier.HARD, Tier.CRITICAL)
            or (tier == Tier.MODERATE and flags.get("needs_web_search"))
        ):
            if policy_mode != "cost_saver" or flags.get("needs_web_search"):
                steps.append(RouterStep(id="web_search", component=Component.WEB_SEARCH, cost_weight=0.0, timeout_ms=6_000))
                pre_deps.append("web_search")

        if tier == Tier.EASY:
            llm_id = "llm_small"
            steps.append(
                RouterStep(
                    id=llm_id,
                    component=Component.SMALL_LLM,
                    model_id="llama3.2:1b",
                    depends_on=pre_deps,
                    cost_weight=0.1,
                    timeout_ms=10_000,
                )
            )
        elif tier == Tier.MODERATE:
            llm_id = "llm_medium"
            steps.append(
                RouterStep(
                    id=llm_id,
                    component=Component.MEDIUM_LLM,
                    model_id="gpt-3.5-turbo",
                    depends_on=pre_deps,
                    cost_weight=1.0,
                    timeout_ms=12_000,
                )
            )
        else:
            llm_id = "llm_large"
            steps.append(
                RouterStep(
                    id=llm_id,
                    component=Component.LARGE_LLM,
                    model_id="gpt-4o",
                    depends_on=pre_deps,
                    cost_weight=5.0,
                    timeout_ms=25_000,
                )
            )

        current_cost = sum(self.COST_TABLE[s.component] for s in steps)
        wants_verify = (
            tier == Tier.CRITICAL
            or flags.get("needs_verification")
            or (policy_mode == "high_assurance" and tier in (Tier.HARD, Tier.CRITICAL))
        )
        if wants_verify and (current_cost + self.COST_TABLE[Component.VERIFIER] <= max_budget_usd):
            steps.append(
                RouterStep(
                    id="verifier",
                    component=Component.VERIFIER,
                    model_id="gpt-4o-mini",
                    depends_on=[llm_id],
                    cost_weight=1.0,
                    timeout_ms=12_000,
                )
            )
            steps.append(
                RouterStep(
                    id="aggregator",
                    component=Component.AGGREGATOR,
                    depends_on=["verifier"],
                    cost_weight=0.0,
                    timeout_ms=1_000,
                )
            )

        return steps

    @staticmethod
    def _build_graph(steps: List[RouterStep]) -> nx.DiGraph:
        G = nx.DiGraph()
        for step in steps:
            G.add_node(step.id, step=step)
        for step in steps:
            for dep in step.depends_on:
                G.add_edge(dep, step.id)
        return G

    def _critical_path_latency(self, graph: nx.DiGraph, steps: List[RouterStep]) -> int:
        step_map = {s.id: s for s in steps}
        memo: dict[str, int] = {}

        def dp(node_id: str) -> int:
            if node_id in memo:
                return memo[node_id]
            preds = list(graph.predecessors(node_id))
            base = max((dp(p) for p in preds), default=0)
            result = base + self.LATENCY_TABLE[step_map[node_id].component]
            memo[node_id] = result
            return result

        return max((dp(n) for n in graph.nodes), default=0)

    @staticmethod
    def _explain(tier: Tier, steps: List[RouterStep]) -> str:
        names = [s.component.value for s in steps]
        return f"Tier {tier.value}: {' → '.join(names)}"
