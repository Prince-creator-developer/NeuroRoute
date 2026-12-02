"""
Medium LLM Handler — OpenAI GPT-3.5-turbo / GPT-4o-mini with RAG & tool context
"""
from __future__ import annotations

from models._client import get_openai_client, compute_cost


async def run(query: str, ctx: dict, params: dict, model_id: str) -> tuple[str, int, float]:
    client = get_openai_client()
    model = model_id or "gpt-3.5-turbo"

    context_blocks = []
    for key, label in [
        ("rag", "Retrieval Context"),
        ("calculator", "Calculator Output"),
        ("web_search", "Web Search"),
        ("vision", "Visual Analysis"),
        ("audio", "Audio Transcript"),
    ]:
        val = ctx.get(key)
        if val:
            context_blocks.append(f"[{label}]\n{val}")

    user_msg = "\n\n".join(context_blocks + [f"Question: {query}"]) if context_blocks else query

    resp = await client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "You are a helpful AI assistant. Ground your answer in any provided context."},
            {"role": "user", "content": user_msg},
        ],
        max_tokens=512,
        temperature=0.3,
    )
    text = (resp.choices[0].message.content or "").strip()
    tokens = resp.usage.total_tokens if resp.usage else 0
    return text, tokens, compute_cost(model, tokens)
