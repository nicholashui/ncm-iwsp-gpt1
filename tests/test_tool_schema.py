"""Schema checks for the four read-only tools."""

import pytest

from ncm_iwsp_gpt1.tools.schema import (
    DEFAULT_TIMEZONE,
    MAX_TOOL_CALLS,
    TOOL_NAMES,
    ToolSchemaError,
    validate_call,
)


def test_names_and_budget():
    assert TOOL_NAMES == ("web_search", "fetch_url", "calculator", "current_datetime")
    assert MAX_TOOL_CALLS == 3
    assert DEFAULT_TIMEZONE == "Asia/Hong_Kong"


def test_web_search_requires_a_query_and_caps_results():
    assert validate_call("web_search", {"query": "  tea price  "}) == {
        "query": "tea price",
        "num_results": 5,
    }
    with pytest.raises(ToolSchemaError):
        validate_call("web_search", {})
    with pytest.raises(ToolSchemaError):
        validate_call("web_search", {"query": "tea", "num_results": 9})
    with pytest.raises(ToolSchemaError):
        validate_call("web_search", {"query": "tea", "num_results": 0})


def test_fetch_requires_a_url_and_unknown_tools_are_rejected():
    assert validate_call("fetch_url", {"url": " https://example.test/a "})["url"] == "https://example.test/a"
    with pytest.raises(ToolSchemaError):
        validate_call("fetch_url", {"url": "  "})
    with pytest.raises(ToolSchemaError):
        validate_call("shell", {"command": "ls"})


def test_calculator_rejects_a_long_expression_and_datetime_accepts_a_zone():
    with pytest.raises(ToolSchemaError):
        validate_call("calculator", {"expression": "1+" * 80})
    assert validate_call("current_datetime", {}) == {}
    assert validate_call("current_datetime", {"timezone": "Asia/Hong_Kong"}) == {
        "timezone": "Asia/Hong_Kong"
    }
    with pytest.raises(ToolSchemaError):
        validate_call("current_datetime", {"timezone": "Not A Zone"})
