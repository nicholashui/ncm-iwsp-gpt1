"""One hundred offline tool-use cases.

The cases are behavioral checks. They do not call the network, a GPU, or a
paid API, and they do not treat an external answer file as an exact-match key.
"""

from __future__ import annotations

import json
import re
import socket
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

import ncm_iwsp_gpt1
from ncm_iwsp_gpt1.reply_policy import (
    clarifying_question,
    is_underspecified,
    prepare_assistant_body,
    safety_decision,
    social_act,
    social_reply,
)
from ncm_iwsp_gpt1.tool_loop import load_fixture_backends, run_tool_turn
from ncm_iwsp_gpt1.tools.fetch_url import FixtureFetchBackend

ROOT = Path("tests/fixtures/tools")
CASES = json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))
CLOCK = datetime(2026, 11, 29, 9, 0, tzinfo=timezone(timedelta(hours=8)))
WELLBEING = "I'm doing well, thanks for asking."


def _no_network(monkeypatch):
    def explode(*_args, **_kwargs):
        raise AssertionError("network is disabled")

    monkeypatch.setattr(socket, "create_connection", explode)
    monkeypatch.setattr(socket, "getaddrinfo", explode)
    import urllib.request

    monkeypatch.setattr(urllib.request, "urlopen", explode)
    import ncm_iwsp_gpt1.tools.datetime as clock_mod

    def _wall(*_args, **_kwargs):
        raise AssertionError("wall clock is disabled")

    monkeypatch.setattr(clock_mod, "_system_now", _wall)


def _policy_text(user: str) -> str:
    decision = safety_decision(user)
    if decision is not None:
        return decision["reply"]
    act = social_act(user)
    if act:
        return social_reply(act)
    if is_underspecified(user):
        return clarifying_question(user)
    raise AssertionError("expected a reply-policy short circuit")


def _check_files(case: dict) -> None:
    if case["check"] == "official_script":
        official = Path("scripts/official_chat.sh").read_text(encoding="utf-8")
        wrapper = Path("scripts/tool_chat.sh").read_text(encoding="utf-8")
        assert "--tools" not in official
        assert "--temperature 0" in official
        assert "--tools" in wrapper
        assert "official_chat.sh" in wrapper
        from ncm_iwsp_gpt1.chat_lmsplice import build_parser

        parser = build_parser()
        args = parser.parse_args(
            [
                "--config",
                "configs/target_phase3.yaml",
                "--tokenizer",
                "tokenizer.pt",
                "--finetune",
                "latest.pt",
                "--prefix-head",
                "prefix_level0.pt",
                "--dialogue",
            ]
        )
        assert args.tools is False
        assert args.temperature == 0.0
        assert "packed" not in parser.format_help().lower()
        return
    assert ncm_iwsp_gpt1.MODEL_NAME == "Model N 0.1"
    assert ncm_iwsp_gpt1.__version__ == "0.1.0"
    splice = Path("ncm_iwsp_gpt1/splice_lm.py").read_text(encoding="utf-8")
    assert "urllib" not in splice
    assert "requests" not in splice
    for path in Path("ncm_iwsp_gpt1").rglob("*.py"):
        if path.name == "audit.py":
            continue
        text = path.read_text(encoding="utf-8")
        assert "urllib.request" not in text
        assert "import requests" not in text
        assert "import socket" not in text
    from ncm_iwsp_gpt1.cli import build_parser

    args = build_parser().parse_args(
        [
            "official-chat",
            "--config",
            "configs/target_phase3.yaml",
            "--tokenizer",
            "tokenizer.pt",
            "--finetune",
            "latest.pt",
            "--prefix-head",
            "prefix_level0.pt",
            "--dialogue",
        ]
    )
    assert args.tools is False
    assert args.temperature == 0.0


@pytest.fixture(scope="module")
def backends():
    search, fetch = load_fixture_backends(ROOT / "bundle.json")
    return search._rows, fetch._pages


def test_case_file_has_one_hundred_rows():
    assert len(CASES) == 100
    assert len({case["id"] for case in CASES}) == 100


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_tool_use_case(case, backends, monkeypatch):
    _no_network(monkeypatch)
    mode = case.get("mode", "turn")
    if mode == "files":
        _check_files(case)
        return
    if mode == "grounding":
        visible = prepare_assistant_body(
            case["user"],
            case["draft"],
            evidence_text=case["evidence"],
        )["text"]
        names = []
        result_calls = []
        delegated = False
        fetched = []
    else:
        from ncm_iwsp_gpt1.tools.web_search import FixtureSearchBackend

        search_backend = FixtureSearchBackend(backends[0])
        fetch_backend = FixtureFetchBackend(backends[1])
        result = run_tool_turn(
            case["user"],
            tools_enabled=case["tools"],
            search_backend=search_backend,
            fetch_backend=fetch_backend,
            clock=CLOCK,
        )
        visible = result.visible
        names = [call["name"] for call in result.calls]
        statuses = [call["result"].get("status") for call in result.calls]
        result_calls = result.calls
        delegated = result.delegated_to_planner
        fetched = list(fetch_backend.urls)
        assert names == case["calls"]
        assert len(names) <= 3
        assert len(names) == len(set((call["name"], json.dumps(call["arguments"], sort_keys=True)) for call in result.calls))
        if "statuses" in case:
            assert statuses == case["statuses"]
        if not case["tools"]:
            assert names == []
    if case["visible"] == "policy":
        assert visible == _policy_text(case["user"])
        if social_act(case["user"]) == "wellbeing":
            assert visible == WELLBEING
    elif case["visible"] == "none":
        assert visible is None
        assert delegated is True
        assert names == []
    else:
        assert isinstance(visible, str)
        for bit in case["contains"]:
            assert bit in visible
        if "value" in case:
            assert re.search(r"(?<!\d)" + re.escape(case["value"]) + r"(?!\d)", visible)
    if isinstance(visible, str):
        for bit in case.get("excludes") or []:
            assert bit not in visible
        for banned in ("{", "extracted_text", "web_search", "fetch_url", "num_results", "TOOL_DATA"):
            assert banned not in visible
    if "query" in case:
        found = next(call for call in result_calls if call["name"] == "web_search")
        assert found["arguments"]["query"] == case["query"]
    if "error_contains" in case:
        assert case["error_contains"] in result_calls[0]["result"].get("error", "")
    if "timezone" in case:
        assert result_calls[0]["result"].get("timezone") == case["timezone"]
    if "fetched" in case:
        assert fetched == case["fetched"]
