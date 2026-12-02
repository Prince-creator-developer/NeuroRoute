# NeuroRoute 🚀
### SNH-AI-02 | SpectoV National Hackathon 2026

> **NeuroRoute** is a self-optimizing AI inference engine that scores each query's complexity and dynamically routes it through the cheapest, fastest combination of models, tools, and verification needed.

---

## Architecture

```
Input (+ Optional Image / Audio)
  → Complexity Estimator (Semantic + Domain Sensitivity + Ambiguity + Tool/Modality Signals)
  → Dynamic DAG Router (Budget-Aware Model + Tool Graph Generation)
  → Parallel DAG Executor (Concurrent topological generations via asyncio)
  → Confidence Scorer (Hedge ratio + Length + Verifier consistency)
  → Automatic Escalation / Early Termination
```

| Tier | Score | Default Pipeline | Target Latency |
|---|---|---|---|
| **EASY** | `< 0.28` | Small LLM (Ollama Llama 3.2 1B / GPT-4o-mini) | ~150 ms |
| **MODERATE** | `0.28 – 0.52` | RAG / Calculator / Search (parallel) → GPT-3.5-turbo | ~650 ms |
| **HARD** | `0.52 – 0.74` | Web Search + Tools → GPT-4o | ~1800 ms |
| **CRITICAL** | `>= 0.74` | RAG + Search → GPT-4o → Verifier → Aggregator | ~2800 ms |

---

## Key Capabilities

- **Dynamic Capability Selection**: Automatically decides when to invoke **FAISS RAG**, **DuckDuckGo Web Search**, **Safe Math Calculator**, **Vision (GPT-4o-mini)**, **Audio (Whisper)**, and an **Independent Verifier**.
- **Parallel DAG Execution**: Independent pre-processing steps run concurrently via `networkx.topological_generations` and `asyncio.gather`.
- **Budget Enforcement**: Respects `max_budget_usd` per request, automatically adapting tier selection when budgets are tight.
- **Automatic Escalation**: When output confidence falls below threshold and budget allows, automatically escalates to the next tier and tracks the escalation trail.
- **Live Savings & Telemetry**: Tracks real-time latency, cost, and percentage saved vs. a Fixed GPT-4o baseline, exposed via Prometheus (`/metrics/prometheus`), REST (`/api/metrics/summary`), and an interactive ReactFlow + Recharts dashboard.

---

## Quickstart

### 1. Backend
```powershell
cd backend
Copy-Item .env.example .env   # Add your OPENAI_API_KEY
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### 2. Frontend
```powershell
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** for the dashboard or **http://localhost:8000/docs** for Swagger API docs.

---

## Tests & Benchmarks

```powershell
cd backend
.venv\Scripts\pytest tests/ -v
python -m benchmarks.benchmark_runner
```
