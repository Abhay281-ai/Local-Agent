"""
Web research tool via Tavily — returns clean, summarized results
instead of raw HTML, which is far easier for a small model to use well.
"""

import os
from tavily import TavilyClient

_client = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])


def search_web(query: str, max_results: int = 5) -> str:
    """Search the web and return concise, cited results."""
    try:
        results = _client.search(query=query, max_results=max_results)
    except Exception as e:
        return f"Search failed: {e}"

    items = results.get("results", [])
    if not items:
        return "No results found."

    lines = []
    for r in items:
        lines.append(f"- {r.get('title')} ({r.get('url')})\n  {r.get('content', '')[:300]}")
    return "\n".join(lines)
