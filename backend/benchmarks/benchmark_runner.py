"""
Benchmark runner
Runs the fixed pipeline (always GPT-4o) vs NeuroRoute dynamic pipeline
across a sample query set and prints a comparison table.

Usage:
    cd backend
    python -m benchmarks.benchmark_runner
"""
from __future__ import annotations

import asyncio
import json
import os
import time
from pathlib import Path

import httpx

SAMPLE_QUERIES = [
    # (query, expected_tier)
    ("What is 2 + 2?",                                  "EASY"),
    ("Hi",                                               "EASY"),
    ("Explain photosynthesis in simple terms.",           "EASY"),
    ("Summarize the latest research on LLM hallucinations.", "MODERATE"),
    ("Compare Python and Rust for systems programming.", "MODERATE"),
    ("What are the legal implications of GDPR for small businesses?", "HARD"),
    ("Analyze the financial risk of investing in emerging market bonds during a Fed rate hike cycle.", "CRITICAL"),
    ("Debug this Python code: def fib(n): return fib(n-1)+fib(n-2)", "MODERATE"),
    ("What is the capital of France?",                   "EASY"),
    ("Calculate the compound interest on $10,000 at 5% for 10 years.", "HARD"),
]

API_URL = os.getenv("NEUROROUTE_API_URL", "http://localhost:8000/api/query")


async def run_neuroroute(query: str, client: httpx.AsyncClient) -> dict:
    t0 = time.perf_counter()
    r  = await client.post(API_URL, json={"query": query}, timeout=60)
    ms = (time.perf_counter() - t0) * 1000
    data = r.json()
    return {
        "query":      query,
        "tier":       data.get("tier"),
        "latency_ms": data.get("total_latency_ms", ms),
        "cost_usd":   data.get("total_cost_usd"),
        "tokens":     data.get("total_tokens"),
        "confidence": data.get("confidence_score"),
    }


async def run_fixed_pipeline(query: str, client: httpx.AsyncClient) -> dict:
    """Simulates always calling GPT-4o (worst-case fixed pipeline)."""
    import os
    from openai import AsyncOpenAI
    oai = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    t0  = time.perf_counter()
    resp = await oai.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": query}],
        max_tokens=512,
    )
    ms     = (time.perf_counter() - t0) * 1000
    tokens = resp.usage.total_tokens
    cost   = tokens * 0.000_015
    return {
        "query":      query,
        "tier":       "FIXED_GPT4O",
        "latency_ms": round(ms, 2),
        "cost_usd":   round(cost, 6),
        "tokens":     tokens,
        "confidence": None,
    }


async def main():
    print("\n📊  NeuroRoute vs Fixed GPT-4o Benchmark\n" + "=" * 70)
    async with httpx.AsyncClient() as client:
        for query, expected in SAMPLE_QUERIES:
            nr  = await run_neuroroute(query, client)
            fix = await run_fixed_pipeline(query, client)

            lat_saved  = fix["latency_ms"] - nr["latency_ms"]
            cost_saved = fix["cost_usd"]   - nr["cost_usd"]
            print(f"\nQuery : {query[:55]}...")
            print(f"  Expected tier : {expected}  |  Actual: {nr['tier']}")
            print(f"  NeuroRoute    : {nr['latency_ms']:>8.0f} ms  ${nr['cost_usd']:.6f}")
            print(f"  Fixed GPT-4o  : {fix['latency_ms']:>8.0f} ms  ${fix['cost_usd']:.6f}")
            print(f"  Savings       : {lat_saved:>+8.0f} ms  ${cost_saved:+.6f}")

    print("\n" + "=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
