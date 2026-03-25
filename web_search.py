"""
BHARAT AI v3 — Hybrid Web Search
Tavily (primary) + DuckDuckGo (fallback/extra)
Dono milake best results denge
"""

import logging
from config import TAVILY_API_KEY, MAX_SEARCH_RESULTS

logger = logging.getLogger(__name__)

_tavily_client = None


def _get_tavily():
    global _tavily_client
    if _tavily_client is None and TAVILY_API_KEY:
        try:
            from tavily import TavilyClient
            _tavily_client = TavilyClient(api_key=TAVILY_API_KEY)
        except Exception as e:
            logger.warning("Tavily init failed: %s", e)
    return _tavily_client


def _search_tavily(query: str) -> list[dict]:
    """Tavily search"""
    client = _get_tavily()
    if not client:
        return []
    try:
        response = client.search(
            query=query,
            search_depth="basic",
            max_results=MAX_SEARCH_RESULTS,
            include_answer=True
        )
        results = []
        # AI-generated answer
        if response.get("answer"):
            results.append({
                "source": "Tavily AI",
                "content": response["answer"],
                "url": ""
            })
        # Individual sources
        for r in response.get("results", [])[:3]:
            results.append({
                "source": r.get("title", "Web"),
                "content": r.get("content", "")[:250],
                "url": r.get("url", "")
            })
        return results
    except Exception as e:
        logger.warning("Tavily search error: %s", e)
        return []


def _search_duckduckgo(query: str) -> list[dict]:
    """DuckDuckGo search — completely free, no API key"""
    try:
        from duckduckgo_search import DDGS
        results = []
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=3):
                results.append({
                    "source": r.get("title", "DuckDuckGo"),
                    "content": r.get("body", "")[:250],
                    "url": r.get("href", "")
                })
        return results
    except Exception as e:
        logger.warning("DuckDuckGo search error: %s", e)
        return []


def hybrid_search(query: str) -> str:
    """
    Tavily + DuckDuckGo — dono se search karo.
    Best results merge karke return karo.
    """
    logger.info("Hybrid search: %s", query)

    # Dono se parallel results lo
    tavily_results = _search_tavily(query)
    ddg_results    = _search_duckduckgo(query)

    # Merge — Tavily pehle (more reliable for AI)
    all_results = tavily_results + ddg_results

    if not all_results:
        return "Internet search mein koi result nahi mila."

    # Format
    parts = [f"🔍 '{query}' ke baare mein:\n"]
    seen_content = set()

    for r in all_results[:MAX_SEARCH_RESULTS]:
        content = r["content"].strip()
        # Duplicate remove karo
        key = content[:80]
        if key in seen_content or not content:
            continue
        seen_content.add(key)
        source = r["source"]
        parts.append(f"📌 {source}:\n{content}\n")

    return "\n".join(parts)
