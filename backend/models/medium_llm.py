"""
Medium LLM Handler — OpenAI GPT-3.5-turbo (with Gemini / local fallback)
"""
from __future__ import annotations

from models._client import call_chat_llm


async def run(query: str, ctx: dict, params: dict, model_id: str) -> tuple[str, int, float]:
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
    return await call_chat_llm(
        model=model,
        messages=[
            {"role": "system", "content": "You are a helpful AI assistant. Ground your answer in any provided context."},
            {"role": "user", "content": user_msg},
        ],
        query=query,
        ctx=ctx,
        max_tokens=512,
        temperature=0.3,
    )
