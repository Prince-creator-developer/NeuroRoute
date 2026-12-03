"""
Audio Processor Handler — Transcribes attached base64 audio via OpenAI Whisper
with graceful fallback on API quota or malformed audio payloads.
"""
from __future__ import annotations

import base64
import io
import os
from models._client import get_openai_client


async def run(query: str, ctx: dict, params: dict, model_id: str) -> tuple[str, int, float]:
    audio_b64 = ctx.get("audio_base64")
    if not audio_b64:
        return "[Audio step skipped: no audio attachment provided]", 0, 0.0

    try:
        raw_b64 = audio_b64.split(",", 1)[-1]
        audio_bytes = base64.b64decode(raw_b64, validate=True)
    except Exception as exc:
        return f"[Audio error: invalid base64 payload ({exc})]", 0, 0.0

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key or api_key.startswith("sk-..."):
        return f"[Audio fallback: received {len(audio_bytes)} audio bytes, no active Whisper API key]", 0, 0.0

    buf = io.BytesIO(audio_bytes)
    buf.name = "input.wav"
    try:
        client = get_openai_client()
        transcript = await client.audio.transcriptions.create(model="whisper-1", file=buf)
        text = getattr(transcript, "text", str(transcript)).strip()
        return f"Audio Transcript: {text}", 0, 0.002
    except Exception as exc:
        return f"[Audio fallback: received {len(audio_bytes)} audio bytes — {type(exc).__name__}]", 0, 0.0
