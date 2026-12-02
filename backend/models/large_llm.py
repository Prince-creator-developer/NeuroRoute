"""
Large LLM Handler — OpenAI GPT-4o (with Gemini / local fallback)
"""
from __future__ import annotations

from models._client import call_chat_llm


async def run(query: str, ctx: dict, params: dict, model_id: str) -> tuple[str, int, float]:
    model = model_id or "gpt-4o"

    context_blocks = []
    for key, label in [
        ("rag", "Retrieval Context"),
        ("web_search", "Web Search Results"),
        ("calculator", "Calculations"),
        ("vision", "Image / Visual Analysis"),
        ("audio", "Audio Transcript"),
    ]:
        val = ctx.get(key)
        if val:
            context_blocks.append(f"[{label}]\n{val}")

    user_content = "\n\n".join(context_blocks + [f"Question: {query}"])
    return await call_chat_llm(
        model=model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an expert AI reasoning engine. Synthesize retrieval, search, "
                    "calculations, and multimodal signals into a precise, well-structured answer."
                ),
            },
            {"role": "user", "content": user_content},
        ],
        query=query,
        ctx=ctx,
        max_tokens=1024,
        temperature=0.2,
    )
