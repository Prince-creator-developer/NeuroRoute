"""
Confidence Scorer
─────────────────
Evaluates candidate responses across multiple uncertainty signals:
  • self_reported  : explicit confidence expressions
  • hedge_ratio    : density of uncertainty/hedging language
  • length_signal  : under-detailed answers to complex queries
  • error_signal   : upstream tool/model failure markers
  • consistency    : verifier agreement (VERIFIED vs UNVERIFIED)
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional


HEDGE_WORDS = {
    "maybe", "perhaps", "possibly", "probably", "might", "could",
    "uncertain", "unsure", "approximately", "roughly", "i think",
    "i believe", "i'm not sure", "not entirely", "it depends",
    "generally", "typically", "in most cases", "cannot confirm",
    "i don't know", "not enough information",
}


@dataclass
class ConfidenceResult:
    score: float
    label: str
    self_reported: Optional[float]
    hedge_ratio: float
    reasoning: str
    should_escalate: bool


class ConfidenceScorer:

    ESCALATION_THRESHOLD = 0.55

    def score(
        self,
        response: str,
        query: Optional[str] = None,
        verifier_output: Optional[str] = None,
    ) -> ConfidenceResult:
        if not response or response.startswith("[Error:") or response.startswith("[Timeout:"):
            return ConfidenceResult(
                score=0.15,
                label="VERY_LOW",
                self_reported=None,
                hedge_ratio=1.0,
                reasoning="Primary step failed or timed out → escalation triggered",
                should_escalate=True,
            )

        self_rep = self._extract_self_reported(response)
        hedge = self._hedge_ratio(response)
        length_p = self._length_penalty(response, query)
        verdict_mult, unverified = self._verifier_multiplier(verifier_output)

        base = self_rep if self_rep is not None else max(0.25, 0.92 - hedge * 2.2)
        final = round(min(max(base * (1.0 - 0.25 * length_p) * verdict_mult, 0.0), 1.0), 4)

        # An explicit UNVERIFIED audit always forces confidence below escalation threshold
        if unverified:
            final = min(final, 0.45)

        label = self._label(final)
        reason = (
            f"hedge_ratio={hedge:.2f} | length_penalty={length_p:.2f} | "
            f"verifier_mult={verdict_mult:.2f} → confidence={final:.2f} ({label})"
        )

        return ConfidenceResult(
            score=final,
            label=label,
            self_reported=self_rep,
            hedge_ratio=round(hedge, 4),
            reasoning=reason,
            should_escalate=unverified or (final < self.ESCALATION_THRESHOLD),
        )

    @staticmethod
    def _extract_self_reported(text: str) -> Optional[float]:
        patterns = [
            r"(\d{1,3})\s*%\s*confiden",
            r"confidence[:\s]+(\d+\.?\d*)",
        ]
        for pat in patterns:
            m = re.search(pat, text, re.IGNORECASE)
            if m:
                val = float(m.group(1))
                return min(val / 100.0 if val > 1 else val, 1.0)
        return None

    @staticmethod
    def _hedge_ratio(text: str) -> float:
        lower = text.lower()
        words = lower.split()
        if not words:
            return 1.0
        hits = sum(1 for phrase in HEDGE_WORDS if phrase in lower)
        return min(hits / max(len(words) / 5.0, 1.0), 1.0)

    @staticmethod
    def _length_penalty(response: str, query: Optional[str]) -> float:
        if not query:
            return 0.0
        q_len = len(query.split())
        r_len = len(response.split())
        if q_len > 15 and r_len < 20:
            return 0.6
        if q_len > 8 and r_len < 8:
            return 0.4
        return 0.0

    @staticmethod
    def _verifier_multiplier(verifier_output: Optional[str]) -> tuple[float, bool]:
        if not verifier_output:
            return 1.0, False
        upper = verifier_output.upper()
        if "UNVERIFIED" in upper:
            return 0.50, True
        if "VERIFIED" in upper:
            return 1.05, False
        return 0.95, False

    @staticmethod
    def _label(score: float) -> str:
        if score >= 0.78:
            return "HIGH"
        if score >= 0.55:
            return "MEDIUM"
        if score >= 0.35:
            return "LOW"
        return "VERY_LOW"
