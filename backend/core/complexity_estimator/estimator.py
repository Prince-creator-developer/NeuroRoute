"""
Complexity Estimator
─────────────────────
Scores an incoming query on three axes:
  • semantic_complexity  (0-1) → embedding norm + lexical complexity
  • domain_sensitivity   (0-1) → high-stakes domain keyword matching
  • ambiguity            (0-1) → underspecification / pronoun / context signals

Also detects dynamic capability flags:
  • needs_retrieval, needs_web_search, needs_calculator,
    needs_vision, needs_audio, needs_verification
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class Tier(str, Enum):
    EASY     = "EASY"       # small model only
    MODERATE = "MODERATE"   # RAG / tool + medium model
    HARD     = "HARD"       # tools + large model
    CRITICAL = "CRITICAL"   # multi-tool + large model + verifier


@dataclass
class ComplexityResult:
    tier: Tier
    score: float
    semantic_complexity: float
    domain_sensitivity: float
    ambiguity: float
    reasoning: str
    latency_ms: float
    flags: dict = field(default_factory=dict)
    metadata: dict = field(default_factory=dict)


SENSITIVE_KEYWORDS = {
    "legal", "lawsuit", "medical", "diagnosis", "invest", "financial",
    "fraud", "breach", "compliance", "hipaa", "gdpr", "prescription",
    "drug", "security", "vulnerability", "exploit", "risk", "contract",
}

HARD_TASK_SIGNALS = {
    "compare", "analyze", "summarize", "translate", "code", "debug",
    "explain", "research", "calculate", "compute", "predict", "evaluate",
    "review", "architecture", "optimize", "implications", "strategy",
}

WEB_SEARCH_SIGNALS = {
    "latest", "recent", "today", "current", "news", "2025", "2026",
    "price", "weather", "stock", "market", "emerging", "fed", "rate",
}

RAG_SIGNALS = {
    "research", "paper", "attention", "transformer", "hipaa", "gdpr",
    "neuroroute", "architecture", "compliance", "summarize", "mechanism",
    "document", "policy",
}


class ComplexityEstimator:
    """
    Fast pre-inference estimator (~5-25 ms on CPU).
    Falls back cleanly to lexical scoring if embedding model cannot load offline.
    """

    EMBED_MODEL = "all-MiniLM-L6-v2"
    _model = None
    _embed_failed = False

    @classmethod
    def _get_model(cls):
        import os
        if os.getenv("VERCEL"):
            cls._embed_failed = True
        if cls._model is None and not cls._embed_failed:
            try:
                from sentence_transformers import SentenceTransformer
                cls._model = SentenceTransformer(cls.EMBED_MODEL)
            except Exception:
                cls._embed_failed = True
        return cls._model

    def estimate(
        self,
        query: str,
        has_image: bool = False,
        has_audio: bool = False,
    ) -> ComplexityResult:
        t0 = time.perf_counter()

        sem = self._semantic_score(query)
        dom = self._domain_sensitivity(query)
        ambig = self._ambiguity_score(query)
        flags = self._detect_flags(query, has_image=has_image, has_audio=has_audio)

        # Modality attachments boost baseline complexity
        modality_boost = (0.18 if has_image else 0.0) + (0.15 if has_audio else 0.0)
        combined = min(round(0.45 * sem + 0.35 * dom + 0.20 * ambig + modality_boost, 4), 1.0)
        tier = self._to_tier(combined, flags)
        reason = self._build_reasoning(sem, dom, ambig, tier, flags)
        latency = (time.perf_counter() - t0) * 1000

        return ComplexityResult(
            tier=tier,
            score=combined,
            semantic_complexity=sem,
            domain_sensitivity=dom,
            ambiguity=ambig,
            reasoning=reason,
            latency_ms=round(latency, 2),
            flags=flags,
        )

    def _semantic_score(self, query: str) -> float:
        words = query.split()
        word_score = min(len(words) / 45.0, 1.0)

        model = self._get_model()
        if model is not None:
            import numpy as np
            vec = model.encode(query, normalize_embeddings=False)
            norm = float(np.linalg.norm(vec))
            norm_score = min(norm / 18.0, 1.0)
        else:
            unique_ratio = len(set(w.lower() for w in words)) / max(len(words), 1)
            norm_score = min(word_score * 0.7 + unique_ratio * 0.3, 1.0)

        q_lower = query.lower()
        task_hits = sum(1 for sig in HARD_TASK_SIGNALS if sig in q_lower)
        bonus = min(task_hits * 0.12, 0.30)

        return min(round((norm_score * 0.50 + word_score * 0.50) + bonus, 4), 1.0)

    @staticmethod
    def _domain_sensitivity(query: str) -> float:
        q_lower = query.lower()
        hits = sum(1 for kw in SENSITIVE_KEYWORDS if kw in q_lower)
        return min(round(hits / 2.5, 4), 1.0)

    @staticmethod
    def _ambiguity_score(query: str) -> float:
        words = len(query.split())
        has_q = "?" in query
        has_ctx = ":" in query or '"' in query or len(query) > 120
        has_pronoun = bool(re.search(r"\b(it|they|that|this|he|she)\b", query, re.I))

        score = 0.0
        if words < 4:
            score += 0.25
        if not has_q:
            score += 0.15
        if has_pronoun:
            score += 0.25
        if not has_ctx:
            score += 0.10
        return min(round(score, 4), 1.0)

    @staticmethod
    def _detect_flags(query: str, has_image: bool, has_audio: bool) -> dict:
        q_lower = query.lower()
        has_math = bool(re.search(r"(\d+\s*[\+\-\*\/\^]\s*\d+|calculate|compute|compound interest|percent|%)", q_lower))
        needs_search = any(sig in q_lower for sig in WEB_SEARCH_SIGNALS)
        needs_rag = any(sig in q_lower for sig in RAG_SIGNALS)
        high_risk = sum(1 for kw in SENSITIVE_KEYWORDS if kw in q_lower) >= 2

        return {
            "needs_calculator": has_math,
            "needs_web_search": needs_search,
            "needs_retrieval": needs_rag,
            "needs_vision": has_image,
            "needs_audio": has_audio,
            "needs_verification": high_risk,
        }

    @staticmethod
    def _to_tier(score: float, flags: dict) -> Tier:
        if flags.get("needs_verification") and score >= 0.55:
            return Tier.CRITICAL
        if score < 0.28:
            return Tier.EASY
        if score < 0.52:
            return Tier.MODERATE
        if score < 0.74:
            return Tier.HARD
        return Tier.CRITICAL

    @staticmethod
    def _build_reasoning(sem: float, dom: float, ambig: float, tier: Tier, flags: dict) -> str:
        active = [k.replace("needs_", "") for k, v in flags.items() if v]
        tools_str = ", ".join(active) if active else "none"
        return (
            f"Semantic: {sem:.2f} | Domain: {dom:.2f} | Ambiguity: {ambig:.2f} "
            f"| Signals: [{tools_str}] → Tier: {tier.value}"
        )
