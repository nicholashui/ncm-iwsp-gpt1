"""Planner progressive-disclosure selection helpers."""
from pathlib import Path

from ncm_iwsp_gpt1.skills import (
    build_skill_catalog,
    catalog_names,
    format_selection_catalog,
    load_skill_by_name,
    parse_planned_skill_name,
    select_and_load,
    skill_selection_system_message,
)

FIXTURE = Path("tests/fixtures/skills")


def test_selection_catalog_is_names_and_descriptions_not_bodies():
    catalog = build_skill_catalog(FIXTURE)
    text, meta = format_selection_catalog(catalog)
    assert meta["dropped_names"] == []
    assert meta["skill_count"] == len(catalog)
    assert "BODY_" not in text
    for name in meta["names"]:
        assert name in text


def test_parse_planned_skill_name_gate():
    allowed = catalog_names(build_skill_catalog(FIXTURE))
    assert parse_planned_skill_name("boil-egg", allowed) == "boil-egg"
    assert parse_planned_skill_name("NONE", allowed) is None
    assert parse_planned_skill_name("not-a-real-skill", allowed) is None
    assert parse_planned_skill_name("Skill: boil-egg", allowed) == "boil-egg"


def test_select_and_load_requires_planned_name(monkeypatch):
    def boom(path):
        raise AssertionError("body must not load without planned name")

    monkeypatch.setattr("ncm_iwsp_gpt1.skills.read_skill_body", boom)
    assert select_and_load("How do I boil an egg?", FIXTURE) is None


def test_select_and_load_with_planned_name_loads(monkeypatch):
    seen = []
    from ncm_iwsp_gpt1.skills import read_skill_body

    real = read_skill_body

    def spy(path):
        seen.append(Path(path).parent.name)
        return real(path)

    monkeypatch.setattr("ncm_iwsp_gpt1.skills.read_skill_body", spy)
    loaded = select_and_load("ignored", FIXTURE, planned_name="boil-egg", selected_by="planner")
    assert loaded.name == "boil-egg"
    assert seen == ["boil-egg"]
    assert "BODY_BOIL_EGG_SKILL" in loaded.body


def test_invented_planned_name_does_not_load(monkeypatch):
    def boom(path):
        raise AssertionError("invented")

    monkeypatch.setattr("ncm_iwsp_gpt1.skills.read_skill_body", boom)
    assert select_and_load("x", FIXTURE, planned_name="invented-skill") is None
    assert load_skill_by_name("invented-skill", FIXTURE) is None


def test_selection_system_message_has_no_bodies():
    text, _meta = format_selection_catalog(build_skill_catalog(FIXTURE))
    msg = skill_selection_system_message(text)
    assert "Available Skills" in msg["content"]
    assert "BODY_" not in msg["content"]
