"""
Web Search Tool — DuckDuckGo (non-blocking async wrapper, no API key required)
"""
from __future__ import annotations

import asyncio
from duckduckgo_search import DDGS


def _sync_search(query: str, max_results: int) -> list:
    with DDGS() as ddgs:
        return list(ddgs.text(query, max_results=max_results))


async def run(query: str, ctx: dict, params: dict, model_id: str) -> tuple[str, int, float]:
    max_results = params.get("max_results", 4)
    try:
        results = await asyncio.wait_for(
            asyncio.to_thread(_sync_search, query, max_results),
            timeout=5.0,
        )
        snippets = [
            f"• {r.get('title', 'Result')}: {r.get('body', '')}"
            for r in (results or [])
        ]
        return "\n".join(snippets) or "[No results found]", 0, 0.0
    except Exception as exc:
        return f"[Web search unavailable: {exc}]", 0, 0.0
