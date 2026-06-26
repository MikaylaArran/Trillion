def _search(query: str, max_results: int = 5) -> str:
    try:
        from duckduckgo_search import DDGS
    except ImportError:
        return "Web search unavailable — install duckduckgo-search."

    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
        if not results:
            return "No results found."
        parts = []
        for r in results:
            parts.append(f"[{r.get('title', '')}]\n{r.get('body', '')}\nSource: {r.get('href', '')}")
        return "\n\n".join(parts)
    except Exception as e:
        return f"Search failed: {e}"


def _register() -> None:
    from jarvis.tools.registry import register
    register(
        name="web_search",
        description=(
            "Search the web for current information about a topic. "
            "Use when the user asks something that may have changed recently or "
            "that you don't know the answer to from memory."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query.",
                },
                "max_results": {
                    "type": "integer",
                    "description": "Number of results to return (default 5, max 10).",
                    "default": 5,
                },
            },
            "required": ["query"],
        },
        fn=_search,
        requires_confirmation=False,
    )


_register()
