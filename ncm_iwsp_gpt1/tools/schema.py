"""Argument checks for the four read-only tools.

Failures are structured results, not guesses. Unknown tool names are rejected.
"""

from __future__ import annotations

TOOL_NAMES = ("web_search", "fetch_url", "calculator", "current_datetime")
MAX_TOOL_CALLS = 3
DEFAULT_SEARCH_RESULTS = 5
MAX_SEARCH_RESULTS = 8
DEFAULT_TIMEZONE = "Asia/Hong_Kong"
MAX_EXPRESSION_LENGTH = 120
MAX_QUERY_LENGTH = 300
MAX_EXTRACT_CHARS = 4000
MAX_SNIPPET_CHARS = 320


class ToolSchemaError(ValueError):
    """The call does not match the tool schema."""


def _text(value, field: str) -> str:
    if not isinstance(value, str):
        raise ToolSchemaError("%s must be a string" % field)
    cleaned = " ".join(value.split()).strip()
    if not cleaned:
        raise ToolSchemaError("%s is required" % field)
    return cleaned


def validate_call(name: str, arguments) -> dict:
    """Return normalized arguments for one known tool."""
    if name not in TOOL_NAMES:
        raise ToolSchemaError("unknown tool")
    raw = dict(arguments or {})
    if name == "web_search":
        query = _text(raw.get("query"), "query")
        if len(query) > MAX_QUERY_LENGTH:
            raise ToolSchemaError("query is too long")
        if "num_results" in raw and raw.get("num_results") is not None:
            number = raw.get("num_results")
            if isinstance(number, bool) or not isinstance(number, int):
                raise ToolSchemaError("num_results must be an integer")
            if number < 1 or number > MAX_SEARCH_RESULTS:
                raise ToolSchemaError("num_results is out of range")
        else:
            number = DEFAULT_SEARCH_RESULTS
        return {"query": query, "num_results": int(number)}
    if name == "fetch_url":
        url = raw.get("url")
        if not isinstance(url, str) or not url.strip():
            raise ToolSchemaError("url is required")
        return {"url": url.strip()}
    if name == "calculator":
        expression = _text(raw.get("expression"), "expression")
        if len(expression) > MAX_EXPRESSION_LENGTH:
            raise ToolSchemaError("expression is too long")
        return {"expression": expression}
    timezone = raw.get("timezone")
    if timezone is None or timezone == "":
        return {}
    if not isinstance(timezone, str):
        raise ToolSchemaError("timezone must be a string")
    cleaned = timezone.strip()
    if not cleaned or any(char.isspace() for char in cleaned):
        raise ToolSchemaError("timezone is not a name")
    return {"timezone": cleaned}
