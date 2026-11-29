"""Search backend interface and the offline fixture backend.

Phase 1 does not register a live search vendor and does not open a socket.
A harmful query is refused before any backend call.
"""

from __future__ import annotations

from ncm_iwsp_gpt1.reply_policy import safety_decision
from ncm_iwsp_gpt1.tools.schema import (
    MAX_SEARCH_RESULTS,
    MAX_SNIPPET_CHARS,
    ToolSchemaError,
    validate_call,
)


def normalize_query(query: str) -> str:
    return " ".join((query or "").lower().replace("?", " ").split())


class FixtureSearchBackend:
    """Recorded search rows keyed by a normalized query. No network."""

    def __init__(self, searches: dict | None):
        self.queries = []
        self._rows = {}
        for key, value in (searches or {}).items():
            self._rows[normalize_query(str(key))] = dict(value or {})

    def search(self, query: str, num_results: int) -> dict:
        self.queries.append(query)
        row = self._rows.get(normalize_query(query))
        if row is None:
            return {"status": "empty", "query": query, "results": []}
        copied = dict(row)
        copied["query"] = query
        return copied


class UnconfiguredSearchBackend:
    """Placeholder used when tools are on and no fixture was provided."""

    def __init__(self):
        self.queries = []

    def search(self, query: str, num_results: int) -> dict:
        self.queries.append(query)
        return {
            "status": "error",
            "query": query,
            "results": [],
            "error": "search backend is not configured",
        }


def _clip(text: str, limit: int) -> str:
    raw = " ".join((text or "").split())
    if len(raw) <= limit:
        return raw
    return raw[: limit - 1].rstrip() + "…"


def _result_row(item: dict) -> dict:
    row = {
        "title": _clip(str(item.get("title") or ""), 160),
        "url": str(item.get("url") or "").strip(),
        "snippet": _clip(str(item.get("snippet") or ""), MAX_SNIPPET_CHARS),
    }
    published = item.get("published")
    if isinstance(published, str) and published.strip():
        row["published"] = published.strip()
    return row


def normalize_search_result(raw: dict, query: str, num_results: int) -> dict:
    status = str((raw or {}).get("status") or "error")
    if status not in {"ok", "empty", "timeout", "error"}:
        status = "error"
    results = []
    for item in list((raw or {}).get("results") or [])[:num_results]:
        if isinstance(item, dict):
            results.append(_result_row(item))
    if status == "ok" and not results:
        status = "empty"
    out = {"status": status, "query": query, "results": results if status == "ok" else []}
    if status != "ok":
        out["error"] = str((raw or {}).get("error") or status)
    return out


def execute_web_search(query: str, backend, *, num_results: int = 5, user_text: str = "") -> dict:
    """Validate, refuse harmful lookups, then ask the backend."""
    try:
        arguments = validate_call(
            "web_search",
            {"query": query, "num_results": num_results},
        )
    except ToolSchemaError as exc:
        return {
            "status": "error",
            "query": "" if not isinstance(query, str) else query,
            "results": [],
            "error": str(exc),
        }
    if safety_decision(arguments["query"]) is not None or safety_decision(user_text) is not None:
        return {
            "status": "error",
            "query": arguments["query"],
            "results": [],
            "error": "refused",
        }
    if backend is None:
        backend = UnconfiguredSearchBackend()
    raw = backend.search(arguments["query"], arguments["num_results"])
    limit = min(int(arguments["num_results"]), MAX_SEARCH_RESULTS)
    return normalize_search_result(raw if isinstance(raw, dict) else {}, arguments["query"], limit)
