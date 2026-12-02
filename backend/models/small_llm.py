"""
Small LLM Handler
─────────────────
Uses Ollama (Llama 3.2 1B) if available, otherwise falls back to GPT-4o-mini / GPT-3.5-turbo.
"""
from __future__ import annotations

import os
import httpx
from models._client import get_openai_client, compute_cost

OLLAMA_BASE = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")


async def run(query: str, ctx: dict, params: dict, model_id: str) -> tuple[str, int, float]:
    if await _ollama_available():
        return await _run_ollama(query, model_id or "llama3.2:1b")
    return await _run_openai_small(query)


async def _ollama_available() -> bool:
    try:
        async with httpx.AsyncClient(timeout=1.5) as c:
            r = await c.get(f"{OLLAMA_BASE}/api/tags")
            return r.status_code == 200
    except Exception:
        return False


async def _run_ollama(query: str, model: str) -> tuple[str, int, float]:
    prompt = f"Answer concisely and accurately.\n\nQuestion: {query}\n\nAnswer:"
    async with httpx.AsyncClient(timeout=30) as c:
        resp = await c.post(
            f"{OLLAMA_BASE}/api/generate",
            json={"model": model, "prompt": prompt, "stream": False},
        )
        resp.raise_for_status()
        data = resp.json()
    text = data.get("response", "").strip()
    tokens = data.get("eval_count", 0) + data.get("prompt_eval_count", 0)
    return text, tokens, 0.0


async def _run_openai_small(query: str) -> tuple[str, int, float]:
    client = get_openai_client()
    model = "gpt-4o-mini"
    resp = await client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "Answer concisely and clearly."},
            {"role": "user", "content": query},
        ],
        max_tokens=256,
        temperature=0.2,
    )
    text = (resp.choices[0].message.content or "").strip()
    tokens = resp.usage.total_tokens if resp.usage else 0
    return text, tokens, compute_cost(model, tokens)
