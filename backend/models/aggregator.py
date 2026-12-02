"""
Aggregator Handler — Merges primary LLM output with verification feedback.
"""
from __future__ import annotations


async def run(query: str, ctx: dict, params: dict, model_id: str) -> tuple[str, int, float]:
    primary = ctx.get("llm_large") or ctx.get("llm_medium") or ctx.get("llm_small") or ""
    verified = ctx.get("verifier", "")

    if not verified:
        return primary, 0, 0.0

    if "UNVERIFIED" in verified.upper():
        note = f"\n\n⚠️ Verification Audit: {verified}"
    else:
        note = f"\n\n✅ Verification Audit: {verified}"

    return primary + note, 0, 0.0
