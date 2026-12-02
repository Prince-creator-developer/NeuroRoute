"""
Audio Processor Handler — Transcribes attached base64 audio via OpenAI Whisper
or returns a graceful status when no audio buffer is attached.
"""
from __future__ import annotations

import base64
import io
from models._client import get_openai_client


async def run(query: str, ctx: dict, params: dict, model_id: str) -> tuple[str, int, float]:
    audio_b64 = ctx.get("audio_base64")
    if not audio_b64:
        return "[Audio step skipped: no audio attachment provided]", 0, 0.0

    raw_b64 = audio_b64.split(",", 1)[-1]
    audio_bytes = base64.b64decode(raw_b64)
    buf = io.BytesIO(audio_bytes)
    buf.name = "input.wav"

    client = get_openai_client()
    transcript = await client.audio.transcriptions.create(model="whisper-1", file=buf)
    text = getattr(transcript, "text", str(transcript)).strip()
    # Whisper pricing ~$0.006/min; estimate small fixed cost
    return f"Audio Transcript: {text}", 0, 0.002
