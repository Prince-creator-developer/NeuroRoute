"""
Verifier Handler — Cross-checks the primary answer for factual errors,
hallucinations, and logical gaps.
"""
from __future__ import annotations

from models._client import get_openai_client, compute_cost


async def run(query: str, ctx: dict, params: dict, model_id: str) -> tuple[str, int, float]:
    client = get_openai_client()
    model = model_id or "gpt-4o-mini"
    primary_ans = ctx.get("llm_large") or ctx.get("llm_medium") or ctx.get("llm_small") or ""

    resp = await client.chat.completions.create(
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
        max_tokens=256,
        temperature=0.0,
    )
    text = (resp.choices[0].message.content or "").strip()
    tokens = resp.usage.total_tokens if resp.usage else 0
    return text, tokens, compute_cost(model, tokens)
