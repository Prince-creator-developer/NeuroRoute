"""
Shared OpenAI client helper and token pricing utilities.
Reads OPENAI_API_KEY lazily so .env loaded at startup is always respected.
"""
from __future__ import annotations

import os
from functools import lru_cache
from openai import AsyncOpenAI

# Blended approximate USD cost per token (input + output weighted)
MODEL_COST_PER_TOKEN = {
    "gpt-3.5-turbo": 0.000_001_5,
    "gpt-4o-mini":   0.000_000_6,
    "gpt-4o":        0.000_010_0,
}


@lru_cache(maxsize=1)
def get_openai_client() -> AsyncOpenAI:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    return AsyncOpenAI(api_key=api_key or "missing-key")


def compute_cost(model: str, tokens: int) -> float:
    rate = MODEL_COST_PER_TOKEN.get(model, 0.000_002)
    return round(tokens * rate, 6)
