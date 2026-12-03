"""
RAG Tool — Document retrieval over backend/data/corpus/*.txt + runtime corporate docs.
Uses FAISS when available locally, and falls back to a zero-dependency
pure-Python TF-IDF cosine retriever in serverless environments (e.g. Vercel).
"""
from __future__ import annotations

import math
import os
import re
import tempfile
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Tuple

CORPUS_DIR = Path(__file__).parent.parent / "data" / "corpus"
INDEX_PATH = (
    Path(tempfile.gettempdir()) / "neuroroute_faiss_index"
    if os.getenv("VERCEL")
    else Path(__file__).parent.parent / "data" / "faiss_index"
)
EMBED_MODEL = "all-MiniLM-L6-v2"

_faiss_store = None
_faiss_unavailable = bool(os.getenv("VERCEL"))
_runtime_docs: List[Dict[str, str]] = []
_tfidf_chunks: Optional[List[Tuple[str, Counter]]] = None
_idf_weights: Optional[dict[str, float]] = None


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def list_corpus_documents() -> List[Dict[str, str]]:
    """Return metadata & previews for all indexed corporate corpus documents."""
    docs: List[Dict[str, str]] = []
    if CORPUS_DIR.exists():
        for txt_file in sorted(CORPUS_DIR.glob("**/*.txt")):
            content = txt_file.read_text(encoding="utf-8", errors="ignore").strip()
            docs.append({
                "id": txt_file.stem,
                "title": txt_file.name,
                "source": "repository",
                "chars": len(content),
                "preview": content[:220],
            })
    for rdoc in _runtime_docs:
        docs.append({
            "id": rdoc["id"],
            "title": rdoc["title"],
            "source": "runtime",
            "chars": len(rdoc["content"]),
            "preview": rdoc["content"][:220],
        })
    return docs


def add_corpus_document(title: str, content: str) -> Dict[str, str]:
    """
    Add a custom corporate document to the live RAG corpus and invalidate caches.
    Persists to disk locally when writable; keeps in-memory on read-only Vercel.
    """
    global _tfidf_chunks, _idf_weights, _faiss_store
    safe_name = re.sub(r"[^a-zA-Z0-9_\-]+", "_", title.strip()).strip("_") or "custom_doc"
    doc_entry = {"id": safe_name.lower(), "title": f"{safe_name}.txt", "content": content.strip()}

    if not os.getenv("VERCEL"):
        try:
            CORPUS_DIR.mkdir(parents=True, exist_ok=True)
            target = CORPUS_DIR / f"{safe_name}.txt"
            target.write_text(content.strip(), encoding="utf-8")
        except OSError:
            _runtime_docs.append(doc_entry)
    else:
        _runtime_docs.append(doc_entry)

    _tfidf_chunks = None
    _idf_weights = None
    _faiss_store = None
    return {
        "id": doc_entry["id"],
        "title": doc_entry["title"],
        "chars": len(doc_entry["content"]),
    }


def _load_corpus_chunks() -> List[str]:
    chunks: List[str] = []
    if CORPUS_DIR.exists():
        for txt_file in sorted(CORPUS_DIR.glob("**/*.txt")):
            content = txt_file.read_text(encoding="utf-8", errors="ignore").strip()
            if not content:
                continue
            paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()]
            chunks.extend(paragraphs if paragraphs else [content])
    for rdoc in _runtime_docs:
        paragraphs = [p.strip() for p in rdoc["content"].split("\n\n") if p.strip()]
        chunks.extend(paragraphs if paragraphs else [rdoc["content"]])
    return chunks or ["NeuroRoute knowledge corpus."]


def _ensure_tfidf():
    global _tfidf_chunks, _idf_weights
    if _tfidf_chunks is not None and _idf_weights is not None:
        return
    chunks = _load_corpus_chunks()
    doc_tokens = [_tokenize(c) for c in chunks]
    n_docs = len(doc_tokens)
    df: Counter = Counter()
    for toks in doc_tokens:
        df.update(set(toks))
    _idf_weights = {
        term: math.log((n_docs + 1) / (freq + 1)) + 1.0
        for term, freq in df.items()
    }
    _tfidf_chunks = [(chunks[i], Counter(doc_tokens[i])) for i in range(n_docs)]


def _tfidf_search(query: str, k: int = 3) -> str:
    _ensure_tfidf()
    assert _tfidf_chunks is not None and _idf_weights is not None
    q_counts = Counter(_tokenize(query))
    if not q_counts:
        return "\n\n".join(c for c, _ in _tfidf_chunks[:k])

    def vec_norm(counts: Counter) -> float:
        return math.sqrt(sum((cnt * _idf_weights.get(t, 1.0)) ** 2 for t, cnt in counts.items()))

    q_norm = vec_norm(q_counts) or 1.0
    scored = []
    for chunk_text, d_counts in _tfidf_chunks:
        dot = sum(
            q_counts[t] * d_counts[t] * (_idf_weights.get(t, 1.0) ** 2)
            for t in q_counts if t in d_counts
        )
        d_norm = vec_norm(d_counts) or 1.0
        scored.append((dot / (q_norm * d_norm), chunk_text))

    scored.sort(key=lambda x: x[0], reverse=True)
    top = [text for score, text in scored[:k] if score > 0]
    if not top:
        top = [text for _, text in scored[:k]]
    return "\n\n".join(top) or "[No relevant documents found]"


def _try_faiss_search(query: str, k: int = 3) -> Optional[str]:
    global _faiss_store, _faiss_unavailable
    if _faiss_unavailable or _runtime_docs:
        return None
    try:
        from langchain_community.vectorstores import FAISS
        from langchain_community.embeddings import HuggingFaceEmbeddings
        from langchain.text_splitter import RecursiveCharacterTextSplitter
        from langchain_community.document_loaders import DirectoryLoader, TextLoader
        from langchain_core.documents import Document

        if _faiss_store is None:
            embeddings = HuggingFaceEmbeddings(model_name=EMBED_MODEL)
            if INDEX_PATH.exists():
                _faiss_store = FAISS.load_local(
                    str(INDEX_PATH), embeddings, allow_dangerous_deserialization=True
                )
            else:
                CORPUS_DIR.mkdir(parents=True, exist_ok=True)
                loader = DirectoryLoader(str(CORPUS_DIR), glob="**/*.txt", loader_cls=TextLoader)
                docs = loader.load() or [Document(page_content="NeuroRoute knowledge corpus.", metadata={})]
                splitter = RecursiveCharacterTextSplitter(chunk_size=512, chunk_overlap=64)
                chunks = splitter.split_documents(docs)
                _faiss_store = FAISS.from_documents(chunks, embeddings)
                _faiss_store.save_local(str(INDEX_PATH))

        docs = _faiss_store.similarity_search(query, k=k)
        return "\n\n".join(d.page_content for d in docs) or "[No relevant documents found]"
    except Exception:
        _faiss_unavailable = True
        return None


async def run(query: str, ctx: dict, params: dict, model_id: str) -> tuple[str, int, float]:
    k = params.get("k", 3)
    faiss_res = _try_faiss_search(query, k=k)
    if faiss_res is not None:
        return faiss_res, 0, 0.0
    return _tfidf_search(query, k=k), 0, 0.0
