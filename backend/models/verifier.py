"""
Verifier Handler — Cross-checks the primary answer for factual errors and gaps.
"""
from __future__ import annotations

from models._client import call_chat_llm


async def run(query: str, ctx: dict, params: dict, model_id: str) -> tuple[str, int, float]:
    model = model_id or "gpt-4o-mini"
    primary_ans = ctx.get("llm_large") or ctx.get("llm_medium") or ctx.get("llm_small") or ""

    return await call_chat_llm(
        model=model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an independent verification model. Inspect the candidate answer for "
                    "factual accuracy, edge cases, and unsupported claims. Start your response with "
                    "'VERIFIED:' or 'UNVERIFIED:' followed by a concise 1-2 sentence audit."
                ),
            },
            {
                "role": "user",
                "content": f"Question: {query}\n\nCandidate Answer:\n{primary_ans}",
            },
        ],
        query=query,
        ctx=ctx,
        max_tokens=256,
        temperature=0.0,
        role="verifier",
    )
