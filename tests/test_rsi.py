"""Harness-level RSI stays off the official Model N 0.1 path.

These tests do not load a GPU, a frozen generator, or planner weights.
They do not read qa.md or thinking-qa.md.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import ncm_iwsp_gpt1
from ncm_iwsp_gpt1.chat_lmsplice import build_parser, splice_mode
from ncm_iwsp_gpt1.reply_policy import social_act, social_reply
from ncm_iwsp_gpt1.rsi_harness import (
    RsiError,
    UserMemory,
    freeze,
    load_harness,
    run_once,
)
from ncm_iwsp_gpt1.rsi_loop import (
    SelfImprovementMemory,
    edit_budget,
    main as rsi_main,
    review_leaks,
    select_round,
)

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
GREETINGS = ("Hello", "How are you?", "Thanks", "Goodbye")


def _proposal(edits, **extra):
    body = {
        "root_cause": extra.pop("root_cause", "a harness clause can be stated more tightly"),
        "rationale": extra.pop("rationale", "record the edit against that cause"),
        "predicted": extra.pop("predicted", {"utility_delta": 1, "greeting_delta": 0}),
        "edits": edits,
    }
    body.update(extra)
    return body


def _add(clause_id, text, *, surface="thinking_prompt", used_by=None, attribution="recorded#add"):
    return {
        "op": "add",
        "id": clause_id,
        "surface": surface,
        "text": text,
        "used_by": ["thinking"] if used_by is None else used_by,
        "attribution": attribution,
    }


def test_official_path_is_unchanged_when_rsi_is_off():
    official = Path("scripts/official_chat.sh").read_text(encoding="utf-8")
    wrapper = Path("scripts/rsi_chat.sh").read_text(encoding="utf-8")
    assert "--rsi" not in official
    assert "--thinking" not in official
    assert "--tools" not in official
    assert "--infini-attention" not in official
    assert "--temperature 0" in official
    assert "--rsi" in wrapper
    assert "official_chat.sh" in wrapper
    assert "MODEL_NAME" not in wrapper

    parser = build_parser()
    args = parser.parse_args(REQUIRED)
    assert args.rsi is False
    assert args.thinking is False
    assert args.tools is False
    assert args.temperature == 0.0
    assert args.rsi_harness is None
    assert args.rsi_sim is None
    assert args.rsi_user_memory is None
    assert splice_mode(args) == "official"

    enabled = parser.parse_args(REQUIRED + ["--rsi"])
    assert enabled.rsi is True
    assert enabled.thinking is False
    assert enabled.tools is False
    assert splice_mode(enabled) == "rsi"
    assert splice_mode(parser.parse_args(REQUIRED + ["--thinking"])) == "thinking"
    assert splice_mode(parser.parse_args(REQUIRED + ["--tools"])) == "tools"

    assert ncm_iwsp_gpt1.MODEL_NAME == "Model N 0.1"
    assert ncm_iwsp_gpt1.__version__ == "0.1.0"


def test_loop_loads_a_frozen_harness_when_rsi_is_on():
    args = build_parser().parse_args(REQUIRED + ["--rsi"])
    assert splice_mode(args) == "rsi"
    harness = load_harness(args.rsi_harness)
    assert harness.frozen is False
    assert harness.clauses
    frozen = freeze(harness)
    assert frozen is not harness
    assert frozen.frozen is True
    assert harness.frozen is False
    for prompt in GREETINGS:
        turn = run_once(prompt, frozen)
        assert turn.edited is False
        assert turn.frozen is True
        assert turn.reply == social_reply(social_act(prompt))
    with pytest.raises(RsiError):
        run_once("Hello", harness)


def test_leak_review_rejects_hardcoded_greeting_examples_and_eval_files():
    leaked = 'When the user says "How are you?" answer "I\'m doing well, thanks for asking."'
    assert review_leaks(leaked)
    assert review_leaks("paste an item from qa.md")
    assert review_leaks("paste an item from thinking-qa.md")
    assert review_leaks("case tu-005 belongs in the prompt")
    for clause in load_harness().clauses:
        assert review_leaks(clause.text) == []

    sim = SelfImprovementMemory()
    user = UserMemory()
    baseline = load_harness()
    result = select_round(
        baseline,
        _proposal([_add("leak-greeting", leaked)], predicted={"utility_delta": 1}),
        sim,
        user,
    )
    assert result.promoted is False
    assert result.reason == "leak"
    assert sim.records == []
    assert user.entries == []
    assert result.harness.clause("planner-social").text == baseline.clause("planner-social").text
    assert all(clause.id != "leak-greeting" for clause in result.harness.clauses)


def test_worsened_greeting_regression_is_not_promoted():
    baseline = load_harness()
    frozen = freeze(baseline)
    for prompt in GREETINGS:
        assert run_once(prompt, frozen).reply == social_reply(social_act(prompt))

    sim = SelfImprovementMemory()
    user = UserMemory()
    proposal = _proposal(
        [
            {
                "op": "replace",
                "id": "planner-social",
                "text": "Replace the short greeting with a long welcome and a follow-up question.",
                "used_by": ["planner"],
                "attribution": "recorded#greeting",
            }
        ],
        root_cause="short greetings look too brief",
        rationale="try a longer welcome",
        predicted={"utility_delta": 3, "greeting_delta": 0},
    )
    result = select_round(baseline, proposal, sim, user, noise_band=1.0)
    assert result.promoted is False
    assert result.reason == "greeting_regression"
    assert result.harness.clause("planner-social").text == baseline.clause("planner-social").text
    assert "long welcome" not in baseline.clause("planner-social").text
    assert user.entries == []
    assert len(sim.records) == 1
    record = sim.records[0]
    assert record["accepted"] is False
    assert record["root_cause"] == "short greetings look too brief"
    assert record["rationale"] == "try a longer welcome"
    assert record["predicted"]["utility_delta"] == 3
    assert record["measured"]["greeting_score"] < record["measured"]["baseline_greeting_score"]
    assert record["root_cause"] not in json.dumps(user.to_dict())


def test_sim_stays_separate_from_user_memory(tmp_path):
    assert SelfImprovementMemory.FILENAME != UserMemory.FILENAME
    assert SelfImprovementMemory.KIND == "optimizer"
    assert UserMemory.KIND == "user"

    baseline = load_harness()
    sim = SelfImprovementMemory()
    user = UserMemory()
    user.remember("the user asked to keep a note about tea")
    proposal = _proposal(
        [
            _add(
                "thinking-structure",
                "A structure stage names only the missing query, page, expression, or timezone.",
            )
        ]
    )
    result = select_round(baseline, proposal, sim, user)
    assert result.promoted is True
    assert result.reason == "accepted"
    assert result.harness.clause("thinking-structure").text.startswith("A structure stage")
    assert baseline.clause("thinking-structure") is None
    assert len(user.entries) == 1
    assert user.entries[0] == {"text": "the user asked to keep a note about tea"}
    assert "root_cause" not in json.dumps(user.to_dict())
    record = sim.records[0]
    assert record["accepted"] is True
    assert record["root_cause"]
    assert record["rationale"]
    assert record["predicted"]["utility_delta"] == 1
    assert record["measured"]["utility_delta"] == 1
    assert record["measured"]["greeting_score"] == 1.0
    assert set(record) >= {"root_cause", "rationale", "predicted", "measured", "accepted"}

    sim_path = tmp_path / SelfImprovementMemory.FILENAME
    user_path = tmp_path / UserMemory.FILENAME
    sim.save(sim_path)
    user.save(user_path)
    assert json.loads(sim_path.read_text(encoding="utf-8"))["kind"] == "optimizer"
    assert json.loads(user_path.read_text(encoding="utf-8"))["kind"] == "user"
    assert "records" not in json.loads(user_path.read_text(encoding="utf-8"))
    assert "entries" not in json.loads(sim_path.read_text(encoding="utf-8"))
    with pytest.raises(RsiError):
        sim.save(user_path)
    with pytest.raises(RsiError):
        user.remember({"root_cause": "should not land in the user buffer", "text": "no"})


def test_cost_and_noise_band_block_unpaid_edits():
    baseline = load_harness()
    duplicate = _proposal(
        [
            _add(
                "tool-calculator-again",
                "Repeat that the calculator does not open a network connection.",
                surface="tool_rule",
                used_by=["calculator"],
            )
        ],
        root_cause="calculator wording could be repeated",
        rationale="add a second calculator sentence",
        predicted={"utility_delta": 1, "cost_delta": 8},
    )
    sim = SelfImprovementMemory()
    result = select_round(baseline, duplicate, sim, UserMemory())
    assert result.promoted is False
    assert result.reason == "cost"
    assert result.harness.clause("tool-calculator-again") is None
    assert sim.records[-1]["accepted"] is False
    assert sim.records[-1]["measured"]["utility_delta"] <= 0
    assert sim.records[-1]["measured"]["cost_delta"] > 0

    noisy = SelfImprovementMemory()
    held = select_round(baseline, duplicate, noisy, UserMemory(), noise_band=5)
    assert held.promoted is False
    assert held.reason == "cost"

    dropped = _proposal(
        [{"op": "drop", "id": "thinking-scope", "attribution": "recorded#drop"}],
        root_cause="the concept clause might be optional",
        rationale="remove it and see",
        predicted={"utility_delta": 0},
    )
    sim_drop = SelfImprovementMemory()
    drop_result = select_round(baseline, dropped, sim_drop, UserMemory())
    assert drop_result.promoted is False
    assert drop_result.reason == "noise"
    assert drop_result.harness.clause("thinking-scope") is not None
    assert sim_drop.records[-1]["measured"]["utility_delta"] < 0
    assert sim_drop.records[-1]["measured"]["greeting_score"] == 1.0


def test_unused_clauses_are_pruned_and_over_budget_edits_are_not_measured():
    assert edit_budget(0) == 2
    assert edit_budget(1) == 1
    assert edit_budget(4) == 1

    baseline = load_harness()
    extra = baseline.clone()
    extra.clauses.append(
        extra.clause("thinking-scope").__class__(
            id="unused-note",
            surface="thinking_prompt",
            text="This clause names no consumer.",
            used_by=[],
            active=True,
        )
    )
    sim = SelfImprovementMemory()
    user = UserMemory()
    result = select_round(
        extra,
        _proposal([], root_cause="an unreferenced prompt clause adds cost", rationale="prune clauses with no consumer", predicted={"utility_delta": 0, "cost_delta": -1}),
        sim,
        user,
    )
    assert result.promoted is True
    assert result.reason == "accepted"
    assert result.harness.clause("unused-note") is None
    assert extra.clause("unused-note") is not None
    assert sim.records[-1]["measured"]["pruned"] == ["unused-note"]
    assert sim.records[-1]["accepted"] is True
    assert user.entries == []

    empty = SelfImprovementMemory()
    noop = select_round(baseline, _proposal([]), empty, UserMemory())
    assert noop.promoted is False
    assert noop.reason == "noop"
    assert empty.records == []

    crowded = _proposal(
        [
            _add("one", "Name the missing query before any tool call.", attribution="recorded#1"),
            _add("two", "Name the missing page before a fetch.", attribution="recorded#2"),
            _add("three", "Name the missing expression before a calculation.", attribution="recorded#3"),
        ]
    )
    quiet = SelfImprovementMemory()
    rejected = select_round(baseline, crowded, quiet, UserMemory(), round_index=0)
    assert rejected.promoted is False
    assert rejected.reason == "budget"
    assert quiet.records == []

    bare = _proposal([_add("naked", "A timezone is a name, not a sentence.", attribution="")])
    blank = SelfImprovementMemory()
    missing = select_round(baseline, bare, blank, UserMemory())
    assert missing.promoted is False
    assert missing.reason == "unattributed"
    assert blank.records == []


def test_frozen_harness_is_not_revised_at_inference_time():
    frozen = freeze(load_harness())
    first = run_once("How are you?", frozen)
    second = run_once("How are you?", frozen)
    assert first.reply == second.reply == social_reply("wellbeing")
    assert first.edited is False
    sim = SelfImprovementMemory()
    with pytest.raises(RsiError):
        select_round(frozen, _proposal([]), sim, UserMemory())
    assert sim.records == []


def test_offline_main_reads_a_proposal_file_and_keeps_the_stores_apart(tmp_path):
    proposal_path = tmp_path / "proposal.json"
    sim_path = tmp_path / "rsi_sim.json"
    user_path = tmp_path / "rsi_user_memory.json"
    proposal_path.write_text(
        json.dumps(
            _proposal(
                [
                    _add(
                        "thinking-structure",
                        "A structure stage names only the missing query, page, expression, or timezone.",
                        attribution="proposal.json#edits[0]",
                    )
                ]
            )
        ),
        encoding="utf-8",
    )
    code = rsi_main(
        [
            "--harness",
            str(Path("configs/rsi_harness_h0.json")),
            "--proposal",
            str(proposal_path),
            "--sim",
            str(sim_path),
            "--user-memory",
            str(user_path),
            "--out",
            str(tmp_path / "harness.json"),
        ]
    )
    assert code == 0
    saved = load_harness(tmp_path / "harness.json")
    assert saved.frozen is False
    assert saved.clause("thinking-structure") is not None
    assert review_leaks(saved.clause("thinking-structure").text) == []
    sim_body = json.loads(sim_path.read_text(encoding="utf-8"))
    user_body = json.loads(user_path.read_text(encoding="utf-8"))
    assert sim_body["kind"] == "optimizer"
    assert sim_body["records"][0]["accepted"] is True
    assert sim_body["records"][0]["measured"]["greeting_score"] == 1.0
    assert user_body["kind"] == "user"
    assert user_body["entries"] == []


def test_docs_describe_a_default_off_harness_loop():
    doc = Path("docs/rsi.md").read_text(encoding="utf-8")
    assert "off by default" in doc.lower()
    assert "Model N 0.1" in doc
    assert "official_chat.sh" in doc
    assert "scripts/rsi_chat.sh" in doc
    readme = Path("README.md").read_text(encoding="utf-8")
    official_doc = Path("docs/official_chat.md").read_text(encoding="utf-8")
    assert "--rsi" in readme
    assert "scripts/rsi_chat.sh" in readme
    assert "--rsi" in official_doc
    for path in (
        Path("ncm_iwsp_gpt1/rsi_harness.py"),
        Path("ncm_iwsp_gpt1/rsi_loop.py"),
        Path("configs/rsi_harness_h0.json"),
    ):
        text = path.read_text(encoding="utf-8")
        assert ".backward(" not in text
        assert "torch.optim" not in text
        assert "qa.md" not in text or path.name.endswith(".py")
        assert "How are you" not in text
