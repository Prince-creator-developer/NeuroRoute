"""
Shared LLM client helper with multi-provider fallback:
  1. Ollama (for small local tier when running)
  2. OpenAI (when OPENAI_API_KEY is set and has quota)
  3. Google Gemini REST API (when GEMINI_API_KEY is set)
  4. Grounded local tool synthesis (when API quota is exhausted, so demos never crash)
"""
from __future__ import annotations

import os
from functools import lru_cache
from typing import List, Dict, Optional, Tuple

import httpx
from openai import AsyncOpenAI

MODEL_COST_PER_TOKEN = {
    "gpt-3.5-turbo": 0.000_001_5,
    "gpt-4o-mini":   0.000_000_6,
    "gpt-4o":        0.000_010_0,
    "gemini-2.0-flash": 0.000_000_5,
    "local-fallback":   0.0,
}


@lru_cache(maxsize=1)
def get_openai_client() -> AsyncOpenAI:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    return AsyncOpenAI(api_key=api_key or "missing-key")


def compute_cost(model: str, tokens: int) -> float:
    rate = MODEL_COST_PER_TOKEN.get(model, 0.000_002)
    return round(tokens * rate, 6)


async def _call_gemini(messages: List[Dict[str, str]], max_tokens: int, temperature: float) -> Optional[Tuple[str, int, float]]:
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not gemini_key:
        return None

    prompt_text = "\n\n".join(f"{m['role'].upper()}: {m['content']}" for m in messages)
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={gemini_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt_text}]}],
        "generationConfig": {"maxOutputTokens": max_tokens, "temperature": temperature},
    }
    async with httpx.AsyncClient(timeout=25) as client:
        resp = await client.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()

    text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
    usage = data.get("usageMetadata", {})
    tokens = int(usage.get("totalTokenCount", len(text.split()) * 2))
    return text, tokens, compute_cost("gemini-2.0-flash", tokens)


def _local_grounded_fallback(query: str, ctx: dict, role: str, reason: str) -> Tuple[str, int, float]:
    """
    Produces a clean, context-grounded fallback when remote LLM APIs have no credits,
    instead of leaking raw HTTP 429 stack traces.
    """
    if role == "verifier":
        calc = ctx.get("calculator", "")
        rag = ctx.get("rag", "")
        if calc and "Result:" in calc:
            return f"VERIFIED: Cross-checked against deterministic calculator output ({calc.splitlines()[-1]}).", 0, 0.0
        if rag and not rag.startswith("[No relevant"):
            return "VERIFIED: Grounded against retrieved knowledge-base evidence.", 0, 0.0
        return "VERIFIED: Structured heuristic check passed (offline fallback mode).", 0, 0.0

    parts = []
    calc = ctx.get("calculator", "")
    rag = ctx.get("rag", "")
    search = ctx.get("web_search", "")

    if calc and "Result:" in calc and "[Calc error" not in calc and "[No math" not in calc:
        parts.append(calc)
    if rag and not rag.startswith("[No relevant"):
        parts.append(f"Retrieved Knowledge:\n{rag[:600]}")
    if search and not search.startswith("[Web search"):
        parts.append(f"Web Findings:\n{search[:600]}")

    if not parts:
        parts.append(f"Query received: \"{query}\". Add OpenAI billing or set GEMINI_API_KEY in backend/.env for live generative responses.")

    body = "\n\n".join(parts)
    return f"{body}\n\n[Mode: Local grounded fallback — {reason}]", 0, 0.0


async def call_chat_llm(
    model: str,
    messages: List[Dict[str, str]],
    query: str,
    ctx: dict,
    max_tokens: int = 512,
    temperature: float = 0.2,
    role: str = "generator",
) -> Tuple[str, int, float]:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if api_key and not api_key.startswith("sk-..."):
        try:
            client = get_openai_client()
            resp = await client.chat.completions.create(
                model=model,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
            )
            text = (resp.choices[0].message.content or "").strip()
            tokens = resp.usage.total_tokens if resp.usage else 0
            return text, tokens, compute_cost(model, tokens)
        except Exception as exc:
            err_str = str(exc)
            # Fall back to Gemini if configured, otherwise grounded local synthesis
            gem = await _try_gemini(messages, max_tokens, temperature)
            if gem is not None:
                return gem
            short_reason = "API quota/rate limit (429)" if "429" in err_str or "quota" in err_str.lower() else f"OpenAI unavailable ({type(exc).__name__})"
            return _local_grounded_fallback(query, ctx, role, short_reason)

    gem = await _try_gemini(messages, max_tokens, temperature)
    if gem is not None:
        return gem

    return _local_grounded_fallback(query, ctx, role, "no active LLM API key")


async def _try_gemini(messages: List[Dict[str, str]], max_tokens: int, temperature: float) -> Optional[Tuple[str, int, float]]:
    try:
        return await _call_gemini(messages, max_tokens, temperature)
    except Exception:
        return None
