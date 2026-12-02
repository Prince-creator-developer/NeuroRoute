"""
NeuroRoute — FastAPI entrypoint
Run: uvicorn main:app --reload --port 8000
"""

from pathlib import Path
from dotenv import load_dotenv

# Load .env before importing modules that read environment variables
load_dotenv(Path(__file__).parent / ".env")

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import router as api_router
from api.store import metrics_router

app = FastAPI(
    title="NeuroRoute",
    description="Self-Optimizing AI Inference Architecture (SNH-AI-02)",
    version="2.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api")
app.include_router(metrics_router, prefix="/api/metrics")
app.include_router(metrics_router, prefix="/metrics")


@app.get("/health")
@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "neuroroute", "version": "2.0.0"}
