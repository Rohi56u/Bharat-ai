"""
BHARAT AI v3 — LangGraph Workflow
Multi-agent pipeline definition

Flow:
  START
    ↓
  memory_retrieve  (ChromaDB + mem0)
    ↓
  planner          (decide what tools needed)
    ↓
  [router]
  ├─→ web_search   (if needs_search)
  ├─→ calculator   (if needs_calc)
  └─→ responder    (if direct answer)
    ↓
  responder        (final answer generation)
    ↓
  memory_store     (save to RAG + mem0)
    ↓
  END
"""

import logging
from langgraph.graph import StateGraph, END

from core.graph.state import BharatAIState
from core.graph.nodes import (
    memory_node,
    planner_node,
    search_node,
    calculator_node,
    responder_node,
    memory_store_node
)

logger = logging.getLogger(__name__)


def _route_after_planner(state: BharatAIState) -> str:
    """
    Planner ke decision ke baad konsa node chalega?
    """
    if state.get("needs_search") and state.get("needs_calc"):
        return "web_search"   # Search pehle, calc baad mein responder se hoga
    elif state.get("needs_search"):
        return "web_search"
    elif state.get("needs_calc"):
        return "calculator"
    else:
        return "responder"    # Direct answer


def build_graph() -> StateGraph:
    """
    LangGraph workflow build karo.
    Returns compiled graph — .invoke() ya .ainvoke() se use karo.
    """
    workflow = StateGraph(BharatAIState)

    # ── Nodes Register ────────────────────────────
    workflow.add_node("memory_retrieve", memory_node)
    workflow.add_node("planner",         planner_node)
    workflow.add_node("web_search",      search_node)
    workflow.add_node("calculator",      calculator_node)
    workflow.add_node("responder",       responder_node)
    workflow.add_node("memory_store",    memory_store_node)

    # ── Entry Point ───────────────────────────────
    workflow.set_entry_point("memory_retrieve")

    # ── Edges ─────────────────────────────────────
    # Memory → Planner (hamesha)
    workflow.add_edge("memory_retrieve", "planner")

    # Planner → [conditional routing]
    workflow.add_conditional_edges(
        "planner",
        _route_after_planner,
        {
            "web_search": "web_search",
            "calculator": "calculator",
            "responder":  "responder"
        }
    )

    # Search/Calc → Responder
    workflow.add_edge("web_search", "responder")
    workflow.add_edge("calculator", "responder")

    # Responder → Memory Store
    workflow.add_edge("responder", "memory_store")

    # Memory Store → END
    workflow.add_edge("memory_store", END)

    compiled = workflow.compile()
    logger.info("✅ LangGraph compiled successfully")
    return compiled


# ── Singleton graph instance ──────────────────────
_graph = None

def get_graph():
    global _graph
    if _graph is None:
        _graph = build_graph()
    return _graph


# ── Main Entry ────────────────────────────────────

def run_graph_sync(
    user_message: str,
    user_id: str,
    conversation_history: list = []
) -> str:
    """
    LangGraph workflow synchronously run karo.
    asyncio.to_thread() se call hoga — blocking safe hai.
    """
    graph = get_graph()

    initial_state: BharatAIState = {
        "user_id":              user_id,
        "user_message":         user_message,
        "conversation_history": list(conversation_history),
        "rag_context":          "",
        "mem0_context":         "",
        "combined_memory":      "",
        "needs_search":         False,
        "needs_calc":           False,
        "search_query":         "",
        "calc_expression":      "",
        "search_results":       "",
        "calc_result":          "",
        "final_answer":         "",
        "user_type":            "general"
    }

    try:
        result = graph.invoke(initial_state)
        answer = result.get("final_answer", "").strip()
        if not answer:
            raise ValueError("Empty answer from graph")
        return answer

    except Exception as e:
        logger.error("Graph run error: %s", e)
        return (
            "Maafi chahta hoon, abhi thodi takleef ho rahi hai. 🙏\n"
            "Thodi der baad dobara try karein."
        )
