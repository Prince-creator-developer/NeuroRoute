"""
RAG Tool — FAISS-based retrieval over backend/data/corpus/*.txt
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Optional

from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_core.documents import Document

CORPUS_DIR = Path(__file__).parent.parent / "data" / "corpus"
INDEX_PATH = (
    Path(tempfile.gettempdir()) / "neuroroute_faiss_index"
    if os.getenv("VERCEL")
    else Path(__file__).parent.parent / "data" / "faiss_index"
)
EMBED_MODEL = "all-MiniLM-L6-v2"

_store: Optional[FAISS] = None


def _load_or_build() -> FAISS:
    global _store
    if _store is not None:
        return _store

    embeddings = HuggingFaceEmbeddings(model_name=EMBED_MODEL)

    if INDEX_PATH.exists():
        _store = FAISS.load_local(str(INDEX_PATH), embeddings, allow_dangerous_deserialization=True)
        return _store

    CORPUS_DIR.mkdir(parents=True, exist_ok=True)
    loader = DirectoryLoader(str(CORPUS_DIR), glob="**/*.txt", loader_cls=TextLoader)
    docs = loader.load()
    if not docs:
        docs = [Document(page_content="NeuroRoute knowledge corpus.", metadata={})]

    splitter = RecursiveCharacterTextSplitter(chunk_size=512, chunk_overlap=64)
    chunks = splitter.split_documents(docs)
    _store = FAISS.from_documents(chunks, embeddings)
    _store.save_local(str(INDEX_PATH))
    return _store


async def run(query: str, ctx: dict, params: dict, model_id: str) -> tuple[str, int, float]:
    store = _load_or_build()
    docs = store.similarity_search(query, k=params.get("k", 3))
    context = "\n\n".join(d.page_content for d in docs)
    return context or "[No relevant documents found]", 0, 0.0
