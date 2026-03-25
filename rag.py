"""
BHARAT AI v3 — RAG Engine
ChromaDB + Cross-Encoder Reranking
Hindi/Hinglish multilingual support
"""

import logging
from datetime import datetime
from typing import Optional

import chromadb
from chromadb.utils import embedding_functions
from sentence_transformers import CrossEncoder

from config import (
    CHROMA_DB_PATH, EMBEDDING_MODEL,
    RAG_TOP_K, RAG_MIN_SCORE, RERANK_TOP_N
)

logger = logging.getLogger(__name__)

# ── Lazy-loaded globals ──────────────────────────────
_chroma_client  = None
_embedding_fn   = None
_reranker       = None


def _get_embedding_fn():
    global _embedding_fn
    if _embedding_fn is None:
        logger.info("Loading embedding model: %s", EMBEDDING_MODEL)
        _embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=EMBEDDING_MODEL
        )
    return _embedding_fn


def _get_reranker():
    """Cross-encoder reranker — bilkul free"""
    global _reranker
    if _reranker is None:
        logger.info("Loading cross-encoder reranker")
        try:
            _reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
        except Exception as e:
            logger.warning("Reranker load failed (non-critical): %s", e)
            _reranker = None
    return _reranker


def _get_client():
    global _chroma_client
    if _chroma_client is None:
        _chroma_client = chromadb.PersistentClient(path=CHROMA_DB_PATH)
    return _chroma_client


def _safe_collection_name(user_id: str) -> str:
    """ChromaDB ke liye safe collection name"""
    safe = "u_" + "".join(c if c.isalnum() else "_" for c in user_id)
    return safe[-60:]


def _get_collection(user_id: str):
    return _get_client().get_or_create_collection(
        name=_safe_collection_name(user_id),
        embedding_function=_get_embedding_fn(),
        metadata={"hnsw:space": "cosine"}
    )


# ── Public Functions ─────────────────────────────────

def store_memory(
    user_id: str,
    role: str,
    content: str,
    metadata: Optional[dict] = None
) -> bool:
    """Memory store karo"""
    if not content or len(content.strip()) < 5:
        return False
    try:
        collection = _get_collection(user_id)
        doc_id = f"{_safe_collection_name(user_id)}_{datetime.now().timestamp()}_{role}"
        collection.add(
            documents=[content.strip()],
            ids=[doc_id],
            metadatas=[{
                "role":      role,
                "timestamp": datetime.now().isoformat(),
                "user_id":   user_id[:20],
                **(metadata or {})
            }]
        )
        return True
    except Exception as e:
        logger.error("RAG store error: %s", e)
        return False


def retrieve_and_rerank(user_id: str, query: str) -> list[dict]:
    """
    1. ChromaDB se top-K retrieve karo
    2. Cross-encoder se rerank karo
    3. Top-N return karo
    """
    try:
        collection = _get_collection(user_id)
        if collection.count() == 0:
            return []

        # Step 1: Initial retrieval
        k = min(RAG_TOP_K * 2, collection.count())  # Extra lo reranking ke liye
        results = collection.query(
            query_texts=[query],
            n_results=k,
            include=["documents", "metadatas", "distances"]
        )

        docs     = results["documents"][0]
        metas    = results["metadatas"][0]
        dists    = results["distances"][0]

        if not docs:
            return []

        # Step 2: Score filter
        candidates = []
        for doc, meta, dist in zip(docs, metas, dists):
            score = 1 - dist  # cosine distance → similarity
            if score >= RAG_MIN_SCORE:
                candidates.append({
                    "content":   doc,
                    "role":      meta.get("role", "user"),
                    "timestamp": meta.get("timestamp", ""),
                    "score":     round(score, 3)
                })

        if not candidates:
            return []

        # Step 3: Rerank with cross-encoder
        reranker = _get_reranker()
        if reranker and len(candidates) > RERANK_TOP_N:
            try:
                pairs  = [(query, c["content"]) for c in candidates]
                scores = reranker.predict(pairs)
                for i, c in enumerate(candidates):
                    c["rerank_score"] = float(scores[i])
                candidates.sort(key=lambda x: x.get("rerank_score", x["score"]), reverse=True)
                logger.info("Reranked %d → top %d", len(candidates), RERANK_TOP_N)
            except Exception as e:
                logger.warning("Reranking failed, using cosine order: %s", e)
                candidates.sort(key=lambda x: x["score"], reverse=True)
        else:
            candidates.sort(key=lambda x: x["score"], reverse=True)

        return candidates[:RERANK_TOP_N]

    except Exception as e:
        logger.error("RAG retrieve error: %s", e)
        return []


def format_for_context(memories: list[dict]) -> str:
    if not memories:
        return ""
    lines = ["═══ TUMHARI PAST BAATEIN (Memory) ═══"]
    for i, m in enumerate(memories, 1):
        label = "Tune kaha" if m["role"] == "user" else "Maine kaha"
        lines.append(f"{i}. [{label}]: {m['content']}")
    lines.append("════════════════════════════════════")
    return "\n".join(lines)


def delete_user_memory(user_id: str) -> bool:
    try:
        _get_client().delete_collection(_safe_collection_name(user_id))
        logger.info("RAG memory deleted: %s", user_id[-6:])
        return True
    except Exception as e:
        logger.error("RAG delete error: %s", e)
        return False


def get_stats(user_id: str) -> dict:
    try:
        col = _get_collection(user_id)
        return {"rag_entries": col.count(), "user": user_id[-6:]}
    except Exception as e:
        return {"error": str(e)}
