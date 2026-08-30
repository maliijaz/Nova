try:
    from ddgs import DDGS
except ImportError:
    from duckduckgo_search import DDGS

WEB_SEARCH_SCHEMA = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": "Search the web for current information, facts, or answers not in your training data.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "The search query."}
            },
            "required": ["query"],
        },
    },
}


def web_search(query: str) -> str:
    query = query.strip()
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=3))
    except Exception as exc:
        return f"Web search failed: {exc}"

    if not results:
        return f"No web results found for '{query}'."

    lines = [f"Top results for '{query}':"]
    for r in results:
        title = r.get("title", "").strip()
        body = r.get("body", "").strip()
        href = r.get("href", "").strip()
        lines.append(f"- {title}: {body} ({href})")
    return "\n".join(lines)
