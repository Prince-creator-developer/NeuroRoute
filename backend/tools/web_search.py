"""
Web Search Tool — DuckDuckGo (no API key required)
"""
from __future__ import annotations
from duckduckgo_search import ddg


async def run(query: str, ctx: dict, params: dict, model_id: str) -> tuple[str, int, float]:
    max_results = params.get("max_results", 4)
    try:
        results = ddg(query, max_results=max_results) or []
        snippets = [f"• {r['title']}: {r['body']}" for r in results]
        return "\n".join(snippets) or "[No results found]", 0, 0.0
    except Exception as exc:
        return f"[Web search unavailable: {exc}]", 0, 0.0
