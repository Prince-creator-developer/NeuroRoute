"""
Small LLM Handler
─────────────────
Uses Ollama (Llama 3.2 1B) if available, otherwise falls back to GPT-4o-mini / Gemini / local fallback.
"""
from __future__ import annotations

import os
import httpx
from models._client import call_chat_llm

OLLAMA_BASE = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")


async def run(query: str, ctx: dict, params: dict, model_id: str) -> tuple[str, int, float]:
    if await _ollama_available():
        return await _run_ollama(query, ctx, model_id or "llama3.2:1b")

    calc = ctx.get("calculator", "")
    user_msg = f"[Calculator]\n{calc}\n\nQuestion: {query}" if calc else query
    return await call_chat_llm(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "Answer concisely and accurately."},
            {"role": "user", "content": user_msg},
        ],
        query=query,
        ctx=ctx,
        max_tokens=256,
        temperature=0.2,
    )


async def _ollama_available() -> bool:
    try:
        async with httpx.AsyncClient(timeout=1.5) as c:
            r = await c.get(f"{OLLAMA_BASE}/api/tags")
            return r.status_code == 200
    except Exception:
        return False


async def _run_ollama(query: str, ctx: dict, model: str) -> tuple[str, int, float]:
    calc = ctx.get("calculator", "")
    prompt = f"Answer concisely and accurately.\n{calc}\n\nQuestion: {query}\n\nAnswer:"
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
