"""
BHARAT AI v3 — LangGraph State
Poore agent workflow ka shared state
"""

from typing import TypedDict, Optional


class BharatAIState(TypedDict):
    """
    Har node yeh state padhta hai aur update karta hai.
    LangGraph isko automatically forward karta hai.
    """
    # ── Input ──────────────────────────────────
    user_id:              str
    user_message:         str
    conversation_history: list[dict]

    # ── Memory Nodes ───────────────────────────
    rag_context:          str   # ChromaDB retrieved memories
    mem0_context:         str   # mem0 smart facts
    combined_memory:      str   # Both combined

    # ── Planner Decision ───────────────────────
    needs_search:         bool
    needs_calc:           bool
    search_query:         str
    calc_expression:      str

    # ── Tool Results ───────────────────────────
    search_results:       str
    calc_result:          str

    # ── Final ──────────────────────────────────
    final_answer:         str
    user_type:            str   # child / elder / general
