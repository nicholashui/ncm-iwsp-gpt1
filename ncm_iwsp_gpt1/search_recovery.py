"""Bounded post-generation search recovery (suggestion-4 F18).

Does not fabricate search results. If search is not configured, reports that
fact without pretending a search ran.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class SearchRecoveryResult:
    attempted: bool
    configured: bool
    query: str
    results: tuple = ()
    note: str = ""


_TURN_TOOLS_PERMITTED = False


def set_turn_tools_permitted(value) -> None:
    """Record whether this session's tool flag (--tools) permits search."""
    global _TURN_TOOLS_PERMITTED
    _TURN_TOOLS_PERMITTED = bool(value)


def turn_tools_permitted() -> bool:
    return bool(_TURN_TOOLS_PERMITTED)


def bounded_search_recovery(
    *,
    user_text: str,
    draft: str = "",
    backend: Any = None,
    num_results: int = 5,
) -> SearchRecoveryResult:
    from ncm_iwsp_gpt1.tools.web_search import (
        UnconfiguredSearchBackend,
        default_search_backend,
        execute_web_search,
        live_search_enabled,
        normalize_query,
    )

    query = normalize_query(user_text or "")
    if backend is None:
        backend = default_search_backend()
    configured = live_search_enabled() and not isinstance(backend, UnconfiguredSearchBackend)
    if not turn_tools_permitted():
        return SearchRecoveryResult(
            attempted=False,
            configured=configured,
            query=query,
            results=(),
            note="Search is not permitted because tools are disabled for this session.",
        )
    if not configured:
        return SearchRecoveryResult(
            attempted=False,
            configured=False,
            query=query,
            results=(),
            note="Search is not configured for this preview; no results were invented.",
        )
    if not query:
        return SearchRecoveryResult(
            attempted=False,
            configured=True,
            query="",
            results=(),
            note="No searchable query derived from the user turn.",
        )
    raw = execute_web_search(query, backend, num_results=num_results, user_text=user_text or "")
    rows = tuple(raw.get("results") or []) if isinstance(raw, dict) else ()
    return SearchRecoveryResult(
        attempted=True,
        configured=True,
        query=query,
        results=rows,
        note="Live search executed once for this recovery attempt.",
    )


def apply_permitted_search_once(turn: dict, facts: Any, review: Any = None) -> Any:
    """F17 hook: run at most one configured search; never fabricate rows."""
    user_text = str((turn or {}).get("user_text") or "")
    result = bounded_search_recovery(user_text=user_text)
    # Attach observation onto facts when possible without claiming success falsely.
    try:
        from dataclasses import replace

        supplied = list(getattr(facts, "supplied_evidence", ()) or ())
        if result.attempted and result.results:
            supplied.append(f"search:{result.query}:{len(result.results)}")
            for row in result.results:
                if not isinstance(row, dict):
                    continue
                snippet = str(row.get("snippet") or row.get("title") or "").strip()
                if snippet:
                    supplied.append("search result: " + snippet[:400])
        elif not result.configured:
            supplied.append("search:unconfigured")
        if hasattr(facts, "supplied_evidence"):
            return replace(facts, supplied_evidence=tuple(supplied))
    except Exception:
        pass
    return facts
