"""Research = web search + LLM synthesis (ChatGPT-with-browsing style).

Uses Tavily (free tier) for search if a key is set. Falls back to the
keyless DuckDuckGo Instant Answer API for a basic result otherwise.
Then it feeds the snippets to the chat LLM for synthesis with citations.
"""

from __future__ import annotations

import urllib.parse

from ..config import CONFIG
from ..http import post_json, get_json, HttpError
from . import chat


def available() -> tuple[bool, str]:
    chat_ok, chat_msg = chat.available()
    if not chat_ok:
        return False, "Research needs a chat backend. " + chat_msg
    if CONFIG.tavily_key:
        return True, "Tavily search + LLM synthesis"
    return True, "DuckDuckGo (basic, keyless) + LLM synthesis — set OMNI_TAVILY_KEY for better results"


def _search_tavily(query: str, max_results: int = 5) -> list[dict]:
    resp = post_json(
        "https://api.tavily.com/search",
        {
            "api_key": CONFIG.tavily_key,
            "query": query,
            "max_results": max_results,
            "search_depth": "basic",
        },
    )
    return [
        {"title": r.get("title", ""), "url": r.get("url", ""), "content": r.get("content", "")}
        for r in resp.get("results", [])
    ]


def _search_ddg(query: str) -> list[dict]:
    url = "https://api.duckduckgo.com/?" + urllib.parse.urlencode(
        {"q": query, "format": "json", "no_html": 1, "skip_disambig": 1}
    )
    try:
        data = get_json(url)
    except HttpError:
        return []
    results: list[dict] = []
    if data.get("AbstractText"):
        results.append(
            {"title": data.get("Heading", query), "url": data.get("AbstractURL", ""),
             "content": data["AbstractText"]}
        )
    for topic in data.get("RelatedTopics", [])[:5]:
        if isinstance(topic, dict) and topic.get("Text"):
            results.append(
                {"title": topic.get("Text", "")[:80], "url": topic.get("FirstURL", ""),
                 "content": topic.get("Text", "")}
            )
    return results


def answer(query: str) -> str:
    results = _search_tavily(query) if CONFIG.tavily_key else _search_ddg(query)

    if not results:
        # No search hits — let the model answer from its own knowledge, with a caveat.
        note = chat.complete(query, mode="research")
        return ("(No live web results found; answering from model knowledge.)\n\n" + note)

    context_lines, sources = [], []
    for i, r in enumerate(results, 1):
        context_lines.append(f"[{i}] {r['title']}\n{r['content']}\nURL: {r['url']}")
        sources.append(f"[{i}] {r['title']} — {r['url']}")
    context = "\n\n".join(context_lines)

    prompt = (
        f"Question: {query}\n\n"
        f"Search results:\n{context}\n\n"
        "Write a clear answer using these results. Cite as [n]."
    )
    synthesis = chat.complete(prompt, mode="research", temperature=0.3)
    return synthesis + "\n\nSources:\n" + "\n".join(sources)
