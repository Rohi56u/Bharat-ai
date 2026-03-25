"""
BHARAT AI v3 — mem0 Smart Memory
Automatically extract karke important facts store karta hai.
"User kisan hai", "Beta class 10 mein hai" — khud samjhta hai.
"""

import logging
import os
from typing import Optional

from config import (
    GROQ_API_KEY, GROQ_CHAT_MODEL,
    CHROMA_DB_PATH, EMBEDDING_MODEL, MEM0_COLLECTION
)

logger = logging.getLogger(__name__)

_memory = None


def _get_memory():
    """mem0 Memory instance — lazy load"""
    global _memory
    if _memory is not None:
        return _memory

    try:
        from mem0 import Memory

        config = {
            "vector_store": {
                "provider": "chroma",
                "config": {
                    "collection_name": MEM0_COLLECTION,
                    "path": CHROMA_DB_PATH
                }
            },
            "llm": {
                "provider": "groq",
                "config": {
                    "model":       GROQ_CHAT_MODEL,
                    "api_key":     GROQ_API_KEY,
                    "temperature": 0.1,
                    "max_tokens":  1000,
                }
            },
            "embedder": {
                "provider": "huggingface",
                "config": {
                    "model": f"sentence-transformers/{EMBEDDING_MODEL}"
                }
            }
        }

        _memory = Memory.from_config(config)
        logger.info("✅ mem0 initialized successfully")
        return _memory

    except Exception as e:
        logger.warning("mem0 init failed (non-critical): %s", e)
        return None


# ── Public Functions ─────────────────────────────────

def add_to_mem0(
    messages: list[dict],
    user_id: str
) -> bool:
    """
    Conversation ko mem0 mein add karo.
    mem0 khud samjhega important cheezein extract karke.
    """
    memory = _get_memory()
    if not memory:
        return False
    try:
        memory.add(messages, user_id=user_id, infer=True)
        logger.debug("mem0 add OK: user %s", user_id[-6:])
        return True
    except TypeError:
        # Older mem0 versions mein infer parameter nahi hota
        try:
            memory.add(messages, user_id=user_id)
            return True
        except Exception as e2:
            logger.error("mem0 add error (fallback): %s", e2)
            return False
    except Exception as e:
        logger.error("mem0 add error: %s", e)
        return False


def search_mem0(query: str, user_id: str, limit: int = 5) -> list[dict]:
    """
    mem0 se relevant memories search karo.
    Newer mem0 versions {"results": [...]} return karte hain — dono handle.
    """
    memory = _get_memory()
    if not memory:
        return []
    try:
        raw = memory.search(query=query, user_id=user_id, limit=limit)

        # mem0 v0.1+ returns {"results": [...], ...}
        if isinstance(raw, dict):
            results = raw.get("results", [])
        elif isinstance(raw, list):
            results = raw
        else:
            results = []

        logger.info("mem0 found %d memories for: %s", len(results), query[:40])
        return results
    except Exception as e:
        logger.error("mem0 search error: %s", e)
        return []


def get_all_mem0(user_id: str) -> list[dict]:
    """User ki saari mem0 memories lo"""
    memory = _get_memory()
    if not memory:
        return []
    try:
        return memory.get_all(user_id=user_id)
    except Exception as e:
        logger.error("mem0 get_all error: %s", e)
        return []


def delete_mem0(user_id: str) -> bool:
    """User ki mem0 memories delete karo"""
    memory = _get_memory()
    if not memory:
        return False
    try:
        memory.delete_all(user_id=user_id)
        logger.info("mem0 deleted for: %s", user_id[-6:])
        return True
    except Exception as e:
        logger.error("mem0 delete error: %s", e)
        return False


def format_mem0_context(memories: list[dict]) -> str:
    """mem0 memories ko readable context mein convert karo"""
    if not memories:
        return ""

    lines = ["═══ TUMHARE BAARE MEIN YAAD HAI ═══"]
    for m in memories:
        fact = m.get("memory", "")
        if fact:
            lines.append(f"• {fact}")
    lines.append("═══════════════════════════════════")
    return "\n".join(lines)
