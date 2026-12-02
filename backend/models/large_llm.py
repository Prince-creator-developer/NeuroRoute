"""
Large LLM Handler — OpenAI GPT-4o
"""
from __future__ import annotations

from models._client import get_openai_client, compute_cost


async def run(query: str, ctx: dict, params: dict, model_id: str) -> tuple[str, int, float]:
    client = get_openai_client()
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

    resp = await client.chat.completions.create(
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
        max_tokens=1024,
        temperature=0.2,
    )
    text = (resp.choices[0].message.content or "").strip()
    tokens = resp.usage.total_tokens if resp.usage else 0
    return text, tokens, compute_cost(model, tokens)
