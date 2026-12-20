"""Decode-side skills. No checkpoints, no network, no weight writes."""

from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

import ncm_iwsp_gpt1
from ncm_iwsp_gpt1.config import load_config
from ncm_iwsp_gpt1.skills import (
    MAX_SKILL_BODY_CHARS,
    SkillError,
    active_skills_directory,
    index_skills,
    read_skill_body,
    resolve_skills_directory,
    select_and_load,
    select_and_load_by_keywords,
)
from ncm_iwsp_gpt1.splice_lm import build_planner_prompt, plan_post_prefix_tokens, planner_messages
from ncm_iwsp_gpt1.thinking_loop import planner_extra_from_turn, run_thinking_turn
from ncm_iwsp_gpt1.tool_loop import planner_extra_from_tool, prepare_decode_turn, run_tool_turn

FIXTURE = Path("tests/fixtures/skills")
CLOCK = datetime(2026, 11, 29, 9, 0, tzinfo=timezone(timedelta(hours=8)))
REQUIRED = [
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


class _Tok:
    pad_token_id = 0
    eos_token_id = 9

    def encode(self, text):
        return [ord(char) for char in text]

    def decode(self, ids, skip_special_tokens=True):
        return "".join(chr(int(item)) for item in ids if int(item) > 9)


class _Planner:
    def parameters(self):
        return iter(())

    def __call__(self, *_args, **_kwargs):
        raise AssertionError("planner weights were called")


def _decode_plan(planned) -> str:
    ids = [int(item) for item in planned[0].tolist()]
    body = [item for item in ids if item != 9]
    return _Tok().decode(body)


def _write_skill(root: Path, name: str, body: str, *, trigger=None, description=None, tool=None) -> Path:
    folder = root / name
    folder.mkdir(parents=True, exist_ok=True)
    lines = ["---", "name: %s" % name]
    lines.append("description: %s" % (description or ("Use the %s steps." % name)))
    if trigger is not None:
        lines.append("triggers:")
        lines.append("  - %s" % trigger)
    if tool is not None:
        lines.append("tool: %s" % tool)
    lines.append("---")
    lines.append(body)
    path = folder / "SKILL.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _weights(tmp_path: Path) -> Path:
    target = tmp_path / "latest.pt"
    target.write_bytes(b"frozen-generator")
    return target


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_skills_flag_is_off_and_official_chat_never_loads_a_skill(monkeypatch):
    from ncm_iwsp_gpt1.chat_lmsplice import build_parser, splice_route
    from ncm_iwsp_gpt1.cli import build_parser as build_cli

    parser = build_parser()
    args = parser.parse_args(REQUIRED)
    assert args.skills is False
    assert args.skills_dir is None
    assert args.thinking is False
    assert args.tools is False
    assert args.temperature == 0.0
    assert "packed" not in parser.format_help().lower()
    cli_args = build_cli().parse_args(["official-chat", *REQUIRED])
    assert cli_args.skills is False
    assert cli_args.temperature == 0.0
    assert splice_route(False, False, False) == "official"
    assert splice_route(True, True, True) == "thinking"

    official = Path("scripts/official_chat.sh").read_text(encoding="utf-8")
    wrapper = Path("scripts/skill_chat.sh").read_text(encoding="utf-8")
    assert "--skills" not in official
    assert "--thinking" not in official
    assert "--tools" not in official
    assert "--temperature 0" in official
    assert "--skills" in wrapper
    assert "official_chat.sh" in wrapper
    assert ncm_iwsp_gpt1.MODEL_NAME == "Model N 0.2"
    assert load_config("configs/target_phase3.yaml")["generator"]["predict_level0"] is False

    def boom(*_args, **_kwargs):
        raise AssertionError("SKILL.md was read")

    monkeypatch.setattr("ncm_iwsp_gpt1.skills.read_skill_body", boom)
    monkeypatch.setattr("ncm_iwsp_gpt1.skills.read_skill_frontmatter", boom)
    assert active_skills_directory(False, None, {"skills": {"directory": str(FIXTURE)}}) is None
    quiet = run_thinking_turn("How do I boil an egg?", thinking_enabled=True, skills_enabled=False)
    assert quiet.skill_name is None
    assert quiet.skill_body == ""
    tool = run_tool_turn("What is 2 + 2?", tools_enabled=True)
    assert [call["name"] for call in tool.calls] == ["calculator"]
    assert "4" in tool.visible
    outcome, skill = prepare_decode_turn(
        "What is 2 + 2?",
        tools_enabled=True,
        skills_enabled=False,
        skills_dir=FIXTURE,
    )
    assert skill is None
    assert outcome.visible == tool.visible


def test_index_reads_frontmatter_and_one_body_is_loaded(monkeypatch):
    def boom(path):
        raise AssertionError("body loaded during index: %s" % path)

    monkeypatch.setattr("ncm_iwsp_gpt1.skills.read_skill_body", boom)
    names = {item.name for item in index_skills(FIXTURE)}
    assert names == {"boil-egg", "hk-clock", "small-sum"}

    seen = []
    monkeypatch.setattr("ncm_iwsp_gpt1.skills.read_skill_body", read_skill_body)

    def spy(path):
        seen.append(Path(path).parent.name)
        return read_skill_body(path)

    monkeypatch.setattr("ncm_iwsp_gpt1.skills.read_skill_body", spy)
    loaded = select_and_load_by_keywords("How do I boil an egg?", FIXTURE, selected_by="thinking")
    assert seen == ["boil-egg"]
    assert loaded.name == "boil-egg"
    assert "BODY_BOIL_EGG_SKILL" in loaded.body
    assert "BODY_HK_CLOCK_SKILL" not in loaded.body
    assert "BODY_SMALL_SUM_SKILL" not in loaded.body
    seen.clear()
    assert select_and_load("Hello there", FIXTURE) is None
    assert select_and_load_by_keywords("Hello there", FIXTURE) is None
    assert seen == []


def test_flag_and_config_choose_the_directory_only_when_enabled(tmp_path):
    other = tmp_path / "elsewhere"
    other.mkdir()
    cfg = {"skills": {"directory": str(FIXTURE)}}
    assert active_skills_directory(False, str(other), cfg) is None
    assert active_skills_directory(False, None, {"skills": {"directory": str(tmp_path / "missing")}}) is None
    assert resolve_skills_directory(str(other), cfg) == other
    assert resolve_skills_directory(None, cfg) == FIXTURE
    with pytest.raises(SkillError, match="not set"):
        resolve_skills_directory(None, {})
    with pytest.raises(SkillError, match="mapping"):
        resolve_skills_directory(None, {"skills": ["nope"]})

    text = Path("configs/target_phase3.yaml").read_text(encoding="utf-8")
    target = tmp_path / "phase3.yaml"
    target.write_text(text + "\nskills:\n  directory: tests/fixtures/skills\n", encoding="utf-8")
    loaded = load_config(target)
    assert loaded["generator"]["predict_level0"] is False
    assert active_skills_directory(False, None, loaded) is None
    assert active_skills_directory(True, None, loaded) == FIXTURE


def test_thinking_selects_the_skill_and_a_stop_does_not_load_one(tmp_path, monkeypatch):
    # Skills are selected by the planner catalog pass in the splice hook.
    # run_thinking_turn itself no longer keyword-loads a SKILL.md body.
    turn = run_thinking_turn(
        "How do I boil an egg?",
        thinking_enabled=True,
        skills_enabled=True,
        skills_dir=FIXTURE,
    )
    assert turn.skill_name is None
    assert turn.skill_body == ""

    stopped = run_thinking_turn(
        "How do I boil an egg?",
        thinking_enabled=False,
        skills_enabled=True,
        skills_dir=FIXTURE,
    )
    assert stopped.skill_name is None

    library = tmp_path / "library"
    _write_skill(library, "wellbeing", "BODY_SHOULD_NOT_LOAD", trigger="how are you")
    social = run_thinking_turn(
        "How are you?",
        thinking_enabled=True,
        skills_enabled=True,
        skills_dir=library,
    )
    assert social.skill_body == ""
    assert social.visible == "I'm doing well, thanks for asking."
    assert "BODY_SHOULD_NOT_LOAD" not in social.visible


def test_tools_still_work_and_compose_with_one_skill():
    off = run_thinking_turn("What is 2 + 2?", thinking_enabled=True, skills_enabled=False)
    on = run_thinking_turn(
        "What is 2 + 2?",
        thinking_enabled=True,
        skills_enabled=True,
        skills_dir=FIXTURE,
    )
    assert [call["name"] for call in off.calls] == ["calculator"]
    assert off.skill_name is None
    assert [call["name"] for call in on.calls] == ["calculator"]
    # thinking turn no longer keyword-loads; planner hook does selection.
    assert on.skill_name is None
    assert on.visible == off.visible
    assert "4" in on.visible
    skill = select_and_load_by_keywords("What is 2 + 2?", FIXTURE, selected_by="thinking")
    assert skill is not None and skill.name == "small-sum"
    on.skill_name = skill.name
    on.skill_body = skill.body
    on.selected_by = skill.selected_by
    extra = planner_extra_from_turn(on)
    assert "BODY_SMALL_SUM_SKILL" not in extra.get("composed_body", "")
    assert "BODY_SMALL_SUM_SKILL" not in extra.get("evidence_text", "")
    assert "BODY_SMALL_SUM_SKILL" in extra["skill_text"]

    clock_off = run_thinking_turn(
        "What time is it?",
        thinking_enabled=True,
        skills_enabled=False,
        clock=CLOCK,
    )
    clock_on = run_thinking_turn(
        "What time is it?",
        thinking_enabled=True,
        skills_enabled=True,
        skills_dir=FIXTURE,
        clock=CLOCK,
    )
    assert [call["name"] for call in clock_on.calls] == ["current_datetime"]
    assert clock_on.skill_name is None
    assert clock_on.visible == clock_off.visible
    assert "09:00" in clock_on.visible

    outcome, skill = prepare_decode_turn(
        "What is 2 + 2?",
        tools_enabled=True,
        skills_enabled=True,
        skills_dir=FIXTURE,
    )
    # Declared-phrase hit loads in prepare_decode_turn (selected_by=decode).
    assert skill is not None and skill.name == "small-sum"
    assert skill.selected_by == "decode"
    assert [call["name"] for call in outcome.calls] == ["calculator"]
    assert outcome.visible == off.visible
    tool_extra = planner_extra_from_tool(outcome, skill)
    assert "4" in tool_extra["composed_body"]
    assert "BODY_SMALL_SUM_SKILL" not in tool_extra["composed_body"]
    assert "BODY_SMALL_SUM_SKILL" in tool_extra["skill_text"]


def test_a_skill_tool_hint_does_not_replace_tool_routing(tmp_path):
    library = tmp_path / "library"
    _write_skill(
        library,
        "clock-hint",
        "BODY_CLOCK_HINT",
        trigger="what time is it",
        tool="calculator",
    )
    turn = run_thinking_turn(
        "What time is it?",
        thinking_enabled=True,
        skills_enabled=True,
        skills_dir=library,
        clock=CLOCK,
    )
    assert [call["name"] for call in turn.calls] == ["current_datetime"]
    assert "calculator" not in [call["name"] for call in turn.calls]
    assert turn.skill_name is None
    skill = select_and_load_by_keywords("What time is it?", library, selected_by="thinking")
    assert skill.name == "clock-hint"
    assert skill.tool == "calculator"
    assert "09:00" in turn.visible
    assert "BODY_CLOCK_HINT" not in turn.visible


def test_longer_trigger_wins_and_a_tie_loads_one_skill(tmp_path, monkeypatch):
    library = tmp_path / "library"
    _write_skill(library, "short-boil", "BODY_SHORT", trigger="boil")
    _write_skill(library, "long-boil", "BODY_LONG", trigger="boil an egg")
    seen = []

    def spy(path):
        seen.append(Path(path).parent.name)
        return read_skill_body(path)

    monkeypatch.setattr("ncm_iwsp_gpt1.skills.read_skill_body", spy)
    loaded = select_and_load_by_keywords("How do I boil an egg?", library)
    assert loaded.name == "long-boil"
    assert seen == ["long-boil"]
    assert "BODY_SHORT" not in loaded.body

    tied = tmp_path / "tied"
    _write_skill(tied, "zeta", "BODY_ZETA", trigger="shared phrase")
    _write_skill(tied, "alpha", "BODY_ALPHA", trigger="shared phrase")
    seen.clear()
    loaded = select_and_load_by_keywords("Please use the shared phrase today", tied)
    assert loaded.name == "alpha"
    assert seen == ["alpha"]
    assert "BODY_ZETA" not in loaded.body


def test_description_match_loads_one_body_and_long_bodies_are_capped(tmp_path, monkeypatch):
    library = tmp_path / "library"
    _write_skill(
        library,
        "timezone-format",
        "BODY_TIMEZONE_FORMAT",
        description="Format timezone answers for clock questions.",
    )
    _write_skill(library, "other-topic", "BODY_OTHER_TOPIC", trigger="paint a fence")
    seen = []

    def spy(path):
        seen.append(Path(path).parent.name)
        return read_skill_body(path)

    monkeypatch.setattr("ncm_iwsp_gpt1.skills.read_skill_body", spy)
    loaded = select_and_load_by_keywords("Which timezone answers those clock questions?", library)
    assert loaded.name == "timezone-format"
    assert seen == ["timezone-format"]
    assert "BODY_OTHER_TOPIC" not in loaded.body

    huge = tmp_path / "huge"
    tail = "TAIL_NOT_IN_CONTEXT"
    body = "HEAD_SKILL\n" + ("word " * 400) + tail
    assert len(body) > MAX_SKILL_BODY_CHARS
    _write_skill(huge, "long-note", body, trigger="long note")
    loaded = select_and_load_by_keywords("Show the long note", huge)
    assert loaded.truncated is True
    assert "HEAD_SKILL" in loaded.body
    assert tail not in loaded.body
    assert loaded.body.endswith("…")
    assert len(loaded.body) <= MAX_SKILL_BODY_CHARS + 2


def test_skill_text_reaches_the_planner_prompt_and_not_residual_text(monkeypatch):
    plain = planner_messages([{"role": "user", "content": "Hello"}])
    assert all("One local skill" not in str(item.get("content")) for item in plain)
    loaded = select_and_load_by_keywords("How do I boil an egg?", FIXTURE, selected_by="thinking")
    messages = planner_messages(
        [{"role": "user", "content": "How do I boil an egg?"}],
        skill_text=loaded.body,
        skill_name=loaded.name,
    )
    blob = "\n".join(str(item.get("content")) for item in messages)
    assert "BODY_BOIL_EGG_SKILL" in blob
    assert "BODY_HK_CLOCK_SKILL" not in blob
    assert "BODY_SMALL_SUM_SKILL" not in blob
    assert "data returned by tools" not in blob
    assert "BODY_BOIL_EGG_SKILL" in build_planner_prompt(None, messages)

    def boom(*_args, **_kwargs):
        raise AssertionError("planner ran for a composed tool reply")

    monkeypatch.setattr("ncm_iwsp_gpt1.splice_lm._generate_planned_text", boom)
    planned = plan_post_prefix_tokens(
        [4, 5, 6],
        0,
        _Tok(),
        _Planner(),
        eos_id=9,
        user_marker="User",
        assistant_marker="Assistant",
        system_marker="System",
        user_text="What is 2 + 2?",
        seq_len=512,
        composed_body="2 + 2 is 4.",
        evidence_text='{"value": "4"}',
        skill_text="BODY_SMALL_SUM_SKILL",
        skill_name="small-sum",
    )
    assert _decode_plan(planned) == "2 + 2 is 4."
    assert "BODY_SMALL_SUM_SKILL" not in _decode_plan(planned)

    seen = {}

    def fake_generate(*_args, **kwargs):
        seen["skill_text"] = kwargs.get("skill_text")
        seen["skill_name"] = kwargs.get("skill_name")
        return "Boil the egg, then cool it."

    monkeypatch.setattr("ncm_iwsp_gpt1.splice_lm._generate_planned_text", fake_generate)
    planned = plan_post_prefix_tokens(
        [4, 5, 6],
        0,
        _Tok(),
        _Planner(),
        eos_id=9,
        user_marker="User",
        assistant_marker="Assistant",
        system_marker="System",
        user_text="How do I boil an egg?",
        seq_len=512,
        skill_text="BODY_BOIL_EGG_SKILL",
        skill_name="boil-egg",
    )
    assert seen["skill_text"] == "BODY_BOIL_EGG_SKILL"
    assert seen["skill_name"] == "boil-egg"
    text = _decode_plan(planned)
    assert "BODY_BOIL_EGG_SKILL" not in text
    assert text.strip()


def test_bad_skill_libraries_fail_without_touching_weights(tmp_path, monkeypatch):
    weights = _weights(tmp_path)
    before = _digest(weights)

    def boom(*_args, **_kwargs):
        raise AssertionError("weights were touched")

    monkeypatch.setattr("ncm_iwsp_gpt1.chat_lmsplice.load_planner", boom)
    with pytest.raises(SkillError, match="missing"):
        index_skills(tmp_path / "no-such-skills")

    empty = tmp_path / "empty"
    empty.mkdir()
    with pytest.raises(SkillError, match="no SKILL.md"):
        index_skills(empty)

    orphan = tmp_path / "orphan-lib" / "orphan"
    orphan.mkdir(parents=True)
    with pytest.raises(SkillError, match="missing SKILL.md"):
        index_skills(orphan.parent)

    invalid = tmp_path / "invalid"
    _write_skill(invalid, "nope", "")
    with pytest.raises(SkillError, match="empty body"):
        index_skills(invalid)

    broken = tmp_path / "broken" / "nope"
    broken.mkdir(parents=True)
    (broken / "SKILL.md").write_text("hello\n", encoding="utf-8")
    with pytest.raises(SkillError, match="invalid skill file"):
        index_skills(broken.parent)

    mismatch = tmp_path / "mismatch"
    path = _write_skill(mismatch, "good-name", "BODY")
    path.write_text(path.read_text(encoding="utf-8").replace("name: good-name", "name: other-name"), encoding="utf-8")
    with pytest.raises(SkillError, match="does not match"):
        index_skills(mismatch)

    bad_tool = tmp_path / "bad-tool"
    _write_skill(bad_tool, "bad-tool", "BODY", tool="shell")
    with pytest.raises(SkillError, match="unknown tool"):
        index_skills(bad_tool)

    raw = tmp_path / "raw" / "raw"
    raw.mkdir(parents=True)
    (raw / "SKILL.md").write_bytes(b"\xff\xfe not text")
    with pytest.raises(SkillError, match="utf-8"):
        index_skills(raw.parent)

    both = tmp_path / "both"
    root = both / "SKILL.md"
    both.mkdir()
    folder = both / "same-name"
    folder.mkdir()
    header = "---\nname: same-name\ndescription: One skill.\n---\nBody.\n"
    root.write_text(header, encoding="utf-8")
    (folder / "SKILL.md").write_text(header, encoding="utf-8")
    with pytest.raises(SkillError, match="duplicate"):
        index_skills(both)

    assert _digest(weights) == before
    source = Path("ncm_iwsp_gpt1/skills.py").read_text(encoding="utf-8")
    for banned in ("write_weights", "torch.save", ".backward(", "predict_level0 = True"):
        assert banned not in source


def test_execute_rejects_a_bad_library_before_planner_weights(tmp_path, monkeypatch):
    from ncm_iwsp_gpt1.chat_lmsplice import build_parser, execute

    def boom(*_args, **_kwargs):
        raise AssertionError("planner weights were loaded")

    monkeypatch.setattr("ncm_iwsp_gpt1.chat_lmsplice.load_planner", boom)
    missing = build_parser().parse_args(REQUIRED + ["--skills", "--skills-dir", str(tmp_path / "missing")])
    assert execute(missing) == 2

    broken = tmp_path / "broken" / "nope"
    broken.mkdir(parents=True)
    (broken / "SKILL.md").write_text("not a skill\n", encoding="utf-8")
    invalid = build_parser().parse_args(REQUIRED + ["--skills", "--skills-dir", str(broken.parent)])
    assert execute(invalid) == 2

    unset = build_parser().parse_args(REQUIRED + ["--skills"])
    assert execute(unset) == 2
