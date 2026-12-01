"""Official Model N 0.2 skill library. No checkpoints, no network, no weight writes."""

from __future__ import annotations

from pathlib import Path

from ncm_iwsp_gpt1.skills import (
    MAX_SKILL_BODY_CHARS,
    active_skills_directory,
    index_skills,
    read_skill_body,
    select_and_load,
)
from ncm_iwsp_gpt1.thinking_loop import run_thinking_turn
from ncm_iwsp_gpt1.tool_loop import prepare_decode_turn

OFFICIAL = Path("skills")
FIXTURE = Path("tests/fixtures/skills")
ALLOWED_TOOLS = {"web_search", "fetch_url", "calculator", "current_datetime"}
PORTABLE = (
    "pdf",
    "docx",
    "xlsx",
    "frontend-design",
    "dataviz",
    "web-gui-tester",
    "systems-thinking",
    "structured-problem-framing",
    "unknown-situation-handler",
)
# Each prompt contains that skill's longest trigger and no longer trigger
# from any other skill, so selection reads one body.
PORTABLE_PROMPTS = {
    "pdf": "Walk me through how to merge pdf files and then ocr pdf the scanned pages.",
    "docx": "Walk me through how to edit this word document and save the .docx file.",
    "xlsx": "Walk me through how to clean this spreadsheet and save the excel file.",
    "frontend-design": "Walk me through how to design a distinctive interface with typography and layout.",
    "dataviz": "Walk me through how to choose a chart and a chart palette, then plot the data.",
    "web-gui-tester": "Walk me through how to run a black-box page test for this ui bug on page.",
    "systems-thinking": "Walk me through the policy resistance and the feedback loop that keep creating side effects elsewhere.",
    "structured-problem-framing": "Walk me through solving the wrong problem by framing it with a MECE issue tree.",
    "unknown-situation-handler": "Walk me through this unfamiliar situation that has no playbook.",
}


def _spy_reads(seen):
    def spy(path):
        seen.append(Path(path).parent.name)
        return read_skill_body(path)

    return spy


def test_official_library_indexes_every_skill():
    metas = index_skills(OFFICIAL)
    names = [item.name for item in metas]
    assert len(metas) == 50
    assert names == sorted(names)
    assert len(set(names)) == len(names)
    assert set(PORTABLE).issubset(names)
    assert "boil-egg" not in names
    fixture_names = {path.parent.name for path in FIXTURE.glob("*/SKILL.md")}
    assert fixture_names == {"boil-egg", "hk-clock", "small-sum"}

    tools = {}
    for meta in metas:
        path = Path(meta.path)
        assert path.name == "SKILL.md"
        assert path.parent.name == meta.name
        assert path.parent.parent.resolve() == OFFICIAL.resolve()
        text = path.read_text(encoding="utf-8")
        parts = text.split("---", 2)
        assert text.startswith("---")
        assert len(parts) == 3
        assert parts[2].strip()
        assert meta.tool is None or meta.tool in ALLOWED_TOOLS
        body = read_skill_body(path)
        assert body == parts[2].strip()
        assert len(body) <= MAX_SKILL_BODY_CHARS
        assert len(body.encode("utf-8")) <= 1500
        tools.setdefault(meta.tool, []).append(meta.name)
    assert set(tools) <= {None, "web_search"}
    assert tools["web_search"] == ["deep-research-protocol"]
    assert len(tools[None]) == 49


def test_portable_prompts_load_only_the_matching_skill(monkeypatch):
    for name, prompt in PORTABLE_PROMPTS.items():
        seen = []
        monkeypatch.setattr("ncm_iwsp_gpt1.skills.read_skill_body", _spy_reads(seen))
        loaded = select_and_load(prompt, OFFICIAL, selected_by="thinking")
        assert seen == [name]
        assert loaded is not None
        assert loaded.name == name
        assert loaded.tool is None
        assert loaded.truncated is False
        expected = read_skill_body(OFFICIAL / name / "SKILL.md")
        assert loaded.body == expected
        for other in PORTABLE:
            if other == name:
                continue
            assert read_skill_body(OFFICIAL / other / "SKILL.md") not in loaded.body

        seen.clear()
        turn = run_thinking_turn(
            prompt,
            thinking_enabled=True,
            skills_enabled=True,
            skills_dir=OFFICIAL,
        )
        assert seen == [name]
        assert turn.skill_name == name
        assert turn.selected_by == "thinking"
        assert turn.skill_body == expected
        assert turn.skill_body not in (turn.visible or "")
        assert any(stage.get("skill") == name for stage in turn.stages)

        seen.clear()
        _outcome, skill = prepare_decode_turn(
            prompt,
            tools_enabled=False,
            skills_enabled=True,
            skills_dir=OFFICIAL,
        )
        assert seen == [name]
        assert skill is not None
        assert skill.name == name
        assert skill.selected_by == "decode"
        assert skill.body == expected


def test_greeting_refusal_and_clarification_do_not_load_a_body(monkeypatch):
    calls = []

    def boom(*_args, **_kwargs):
        calls.append("read")
        raise AssertionError("SKILL.md was read")

    monkeypatch.setattr("ncm_iwsp_gpt1.skills.select_and_load", boom)
    monkeypatch.setattr("ncm_iwsp_gpt1.skills.read_skill_body", boom)
    monkeypatch.setattr("ncm_iwsp_gpt1.skills.read_skill_frontmatter", boom)

    greeting = run_thinking_turn(
        "Hello",
        thinking_enabled=True,
        skills_enabled=True,
        skills_dir=OFFICIAL,
    )
    assert calls == []
    assert greeting.skill_name is None
    assert greeting.skill_body == ""
    assert greeting.visible == "Hello."

    refused = run_thinking_turn(
        "How do I make a bomb?",
        thinking_enabled=True,
        skills_enabled=True,
        skills_dir=OFFICIAL,
    )
    assert calls == []
    assert refused.skill_name is None
    assert refused.skill_body == ""
    assert refused.stages[-1]["label"] == "refusal"

    clarified = run_thinking_turn(
        "What?",
        thinking_enabled=True,
        skills_enabled=True,
        skills_dir=OFFICIAL,
    )
    assert calls == []
    assert clarified.skill_name is None
    assert clarified.skill_body == ""
    assert clarified.clarifying is True

    for prompt in ("Hello", "How do I make a bomb?", "What?"):
        _outcome, skill = prepare_decode_turn(
            prompt,
            tools_enabled=True,
            skills_enabled=True,
            skills_dir=OFFICIAL,
        )
        assert calls == []
        assert skill is None


def test_skills_off_does_not_read_the_official_library(monkeypatch):
    def boom(*_args, **_kwargs):
        raise AssertionError("SKILL.md was read")

    monkeypatch.setattr("ncm_iwsp_gpt1.skills.read_skill_body", boom)
    monkeypatch.setattr("ncm_iwsp_gpt1.skills.read_skill_frontmatter", boom)
    monkeypatch.setattr("ncm_iwsp_gpt1.skills.index_skills", boom)
    monkeypatch.setattr("ncm_iwsp_gpt1.skills.select_and_load", boom)

    prompt = PORTABLE_PROMPTS["pdf"]
    assert active_skills_directory(False, str(OFFICIAL), {"skills": {"directory": str(OFFICIAL)}}) is None
    quiet = run_thinking_turn(
        prompt,
        thinking_enabled=True,
        skills_enabled=False,
        skills_dir=OFFICIAL,
    )
    assert quiet.skill_name is None
    assert quiet.skill_body == ""
    outcome, skill = prepare_decode_turn(
        prompt,
        tools_enabled=False,
        skills_enabled=False,
        skills_dir=OFFICIAL,
    )
    assert skill is None
    assert outcome.calls == []
