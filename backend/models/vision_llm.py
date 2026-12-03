"""
Vision LLM Handler — Analyzes attached images (base64 data URI) using GPT-4o-mini / GPT-4o
with safe fallback when API credits are exhausted or invalid image data is supplied.
"""
from __future__ import annotations

import os
from models._client import get_openai_client, compute_cost


async def run(query: str, ctx: dict, params: dict, model_id: str) -> tuple[str, int, float]:
    image_b64 = ctx.get("image_base64")
    if not image_b64:
        return "[Vision step skipped: no image attachment provided]", 0, 0.0

    data_url = image_b64 if image_b64.startswith("data:") else f"data:image/png;base64,{image_b64}"
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key or api_key.startswith("sk-..."):
        return f"[Vision fallback: image received ({len(data_url)} chars), no active OpenAI Vision key]", 0, 0.0

    client = get_openai_client()
    model = model_id or "gpt-4o-mini"

    try:
        resp = await client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": f"Extract all relevant visual facts, text, and details needed to answer: {query}"},
                        {"type": "image_url", "image_url": {"url": data_url}},
                    ],
                }
            ],
            max_tokens=512,
        )
        text = (resp.choices[0].message.content or "").strip()
        tokens = resp.usage.total_tokens if resp.usage else 0
        return text, tokens, compute_cost(model, tokens)
    except Exception as exc:
        return f"[Vision fallback: image attached ({len(data_url)} chars) — {type(exc).__name__}]", 0, 0.0
