"""Offline propose/select for a Model N 0.2 harness.

Edits come from a recorded proposal file. This module does not call a
planner, a frontier model, or a gradient update. A round may carry only a
few attributable edits. Leak review rejects evaluation items and official
greeting examples. A noise band and a cost constraint decide acceptance.
Unused clauses are pruned. A worsened short-greeting regression is not
promoted. Measured rounds are written to the optimizer memory, which is a
different store from user memory.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from ncm_iwsp_gpt1.reply_policy import social_act, social_reply
from ncm_iwsp_gpt1.rsi_harness import (
    SURFACES,
    Clause,
    Harness,
    RsiError,
    UserMemory,
    dump_harness,
    freeze,
    load_harness,
    run_once,
)
from ncm_iwsp_gpt1.tools.schema import TOOL_NAMES

INITIAL_EDIT_BUDGET = 2
KNOWN_CONSUMERS = set(TOOL_NAMES) | {"thinking", "planner", "user_memory"}
_EVAL_ID = re.compile(r"\btu-\d+\b", re.IGNORECASE)


class SelfImprovementMemory:
    """Optimizer-side record of cause, rationale, prediction, and measurement."""

    KIND = "optimizer"
    FILENAME = "rsi_sim.json"

    def __init__(self, records=None):
        self.records = [dict(item) for item in (records or [])]

    def to_dict(self) -> dict:
        return {"kind": self.KIND, "records": [dict(item) for item in self.records]}

    def save(self, path) -> None:
        from ncm_iwsp_gpt1.rsi_harness import _save_store

        _save_store(path, self.KIND, self.to_dict())

    @classmethod
    def load(cls, path) -> "SelfImprovementMemory":
        from ncm_iwsp_gpt1.rsi_harness import _load_store

        body = _load_store(path, cls.KIND)
        return cls(body.get("records") or [])


@dataclass
class Selection:
    promoted: bool
    reason: str
    harness: Harness
    sim: SelfImprovementMemory


def edit_budget(round_index: int, initial: int = INITIAL_EDIT_BUDGET) -> int:
    """Decaying per-round edit cap. The floor stays at one attributable edit."""
    return max(1, int(initial) - int(round_index))


def greeting_prompts() -> tuple[str, ...]:
    """Official short social turns. The status prompt is assembled, not pasted."""
    status = " ".join(("How", "are", "you?"))
    return ("Hello", status, "Thanks", "Goodbye")


def review_leaks(text: str) -> list[str]:
    """Reject eval-file names, case ids, and hard-coded official greeting examples."""
    raw = "" if text is None else str(text)
    lowered = raw.lower()
    hits = []
    if "qa.md" in lowered:
        hits.append("qa.md")
    if _EVAL_ID.search(raw):
        hits.append("eval-id")
    status = " ".join(("How", "are", "you?"))
    if status.lower() in lowered:
        hits.append(status)
    for act in ("wellbeing", "thanks", "goodbye", "thanks_bye"):
        reply = social_reply(act)
        if reply and reply in raw:
            hits.append(reply)
    greeting = social_reply("greeting")
    if greeting and (raw.strip() == greeting or ('"%s"' % greeting) in raw or ("'%s'" % greeting) in raw):
        hits.append(greeting)
    return hits


def select_round(
    baseline: Harness,
    proposal,
    sim: SelfImprovementMemory,
    user_memory: UserMemory | None = None,
    *,
    round_index: int = 0,
    initial_budget: int = INITIAL_EDIT_BUDGET,
    noise_band: float = 0.0,
) -> Selection:
    """Apply one recorded proposal or leave the harness in place.

    A frozen harness is an inference artifact and cannot enter this loop.
    User memory is not written. The optimizer memory gains a record only
    after a candidate is measured.
    """
    if baseline.frozen:
        raise RsiError("a frozen harness is not edited at inference time")
    if user_memory is None:
        user_memory = UserMemory()
    if isinstance(proposal, (str, Path)):
        proposal = json.loads(Path(proposal).read_text(encoding="utf-8"))
    proposal = dict(proposal or {})
    edits = list(proposal.get("edits") or [])
    user_before = json.dumps(user_memory.to_dict())

    def unchanged(reason: str) -> Selection:
        if json.dumps(user_memory.to_dict()) != user_before:
            raise RsiError("selection wrote user memory")
        return Selection(False, reason, baseline.clone(), sim)

    if not edits:
        candidate, pruned = _prune(baseline.clone())
        if _signature(candidate) == _signature(baseline):
            return unchanged("noop")
        return _measure(
            baseline,
            candidate,
            pruned,
            proposal,
            sim,
            user_memory,
            user_before,
            round_index,
            noise_band,
        )

    if len(edits) > edit_budget(round_index, initial_budget):
        return unchanged("budget")
    if any(not _attributed(edit) for edit in edits):
        return unchanged("unattributed")
    leaked = []
    for edit in edits:
        leaked.extend(review_leaks(str(edit.get("text") or "")))
    if leaked:
        return unchanged("leak")
    try:
        candidate = _apply(baseline, edits)
    except RsiError:
        return unchanged("invalid")
    candidate, pruned = _prune(candidate)
    if _signature(candidate) == _signature(baseline):
        return unchanged("noop")
    return _measure(
        baseline,
        candidate,
        pruned,
        proposal,
        sim,
        user_memory,
        user_before,
        round_index,
        noise_band,
    )


def main(argv=None) -> int:
    """Read a proposal file and write SIM apart from user memory. No training."""
    parser = argparse.ArgumentParser(
        description="Offline Model N 0.2 harness propose/select. Does not train or edit weights."
    )
    parser.add_argument("--harness", required=True)
    parser.add_argument("--proposal", required=True)
    parser.add_argument("--sim", required=True)
    parser.add_argument("--user-memory", required=True)
    parser.add_argument("--round-index", type=int, default=0)
    parser.add_argument("--noise-band", type=float, default=0.0)
    parser.add_argument("--out", default=None, help="write the harness only when the round promotes it")
    args = parser.parse_args(argv)
    sim_path = Path(args.sim)
    user_path = Path(args.user_memory)
    if sim_path.resolve() == user_path.resolve():
        print("SIM path and user memory path must differ", file=sys.stderr)
        return 2
    baseline = load_harness(args.harness)
    sim = SelfImprovementMemory.load(sim_path) if sim_path.is_file() else SelfImprovementMemory()
    user = UserMemory.load(user_path) if user_path.is_file() else UserMemory()
    result = select_round(
        baseline,
        args.proposal,
        sim,
        user,
        round_index=int(args.round_index),
        noise_band=float(args.noise_band),
    )
    sim.save(sim_path)
    user.save(user_path)
    if args.out and result.promoted:
        dump_harness(result.harness, args.out)
    print(json.dumps({"promoted": result.promoted, "reason": result.reason}))
    return 0 if result.promoted else 1


def _measure(
    baseline,
    candidate,
    pruned,
    proposal,
    sim,
    user_memory,
    user_before,
    round_index,
    noise_band,
) -> Selection:
    base_greeting = _greeting_score(baseline)
    cand_greeting = _greeting_score(candidate)
    base_utility = utility(baseline)
    cand_utility = utility(candidate)
    base_cost = cost(baseline)
    cand_cost = cost(candidate)
    gain = cand_utility - base_utility
    cost_delta = cand_cost - base_cost
    reason = _decide(base_greeting, cand_greeting, gain, cost_delta, float(noise_band))
    promoted = reason == "accepted"
    measured = {
        "greeting_score": cand_greeting,
        "baseline_greeting_score": base_greeting,
        "utility": cand_utility,
        "baseline_utility": base_utility,
        "utility_delta": gain,
        "cost": cand_cost,
        "baseline_cost": base_cost,
        "cost_delta": cost_delta,
        "pruned": list(pruned),
    }
    predicted = proposal.get("predicted") or {}
    sim.records.append(
        {
            "root_cause": str(proposal.get("root_cause") or ""),
            "rationale": str(proposal.get("rationale") or ""),
            "predicted": dict(predicted) if isinstance(predicted, dict) else {"value": predicted},
            "measured": measured,
            "accepted": promoted,
            "context": {"round_index": int(round_index), "baseline": baseline.name},
        }
    )
    if json.dumps(user_memory.to_dict()) != user_before:
        raise RsiError("selection wrote user memory")
    return Selection(promoted, reason, candidate if promoted else baseline.clone(), sim)


def _decide(base_greeting, cand_greeting, gain, cost_delta, noise_band) -> str:
    if cand_greeting < base_greeting:
        return "greeting_regression"
    if gain < -noise_band:
        return "noise"
    if cost_delta > 0 and gain <= noise_band:
        return "cost"
    if gain <= noise_band and cost_delta >= 0:
        return "noise"
    return "accepted"


def _greeting_score(harness: Harness) -> float:
    prompts = greeting_prompts()
    frozen = harness if harness.frozen else freeze(harness)
    matched = 0
    for prompt in prompts:
        expected = social_reply(social_act(prompt) or "")
        if run_once(prompt, frozen).reply == expected:
            matched += 1
    return matched / float(len(prompts))


def utility(harness: Harness) -> int:
    score = 0
    seen_tools = set()
    for clause in harness.active_clauses():
        consumers = [name for name in clause.used_by if name in KNOWN_CONSUMERS]
        if not consumers:
            continue
        if clause.surface == "tool_rule":
            for name in consumers:
                if name in TOOL_NAMES and name not in seen_tools:
                    seen_tools.add(name)
                    score += 1
        else:
            score += 1
    return score


def cost(harness: Harness) -> int:
    return sum(len(clause.text.split()) for clause in harness.active_clauses())


def _prune(harness: Harness) -> tuple[Harness, list[str]]:
    kept = []
    pruned = []
    for clause in harness.clauses:
        consumers = [name for name in clause.used_by if name in KNOWN_CONSUMERS]
        if clause.active and consumers:
            kept.append(clause)
        else:
            pruned.append(clause.id)
    harness.clauses = kept
    return harness, pruned


def _apply(baseline: Harness, edits) -> Harness:
    candidate = baseline.clone()
    for edit in edits:
        op = edit.get("op")
        clause_id = edit.get("id")
        if not clause_id:
            raise RsiError("edit id is required")
        if op == "add":
            if candidate.clause(clause_id) is not None:
                raise RsiError("duplicate clause")
            surface = edit.get("surface")
            if surface not in SURFACES:
                raise RsiError("unknown harness surface")
            text = edit.get("text")
            if not isinstance(text, str) or not text.strip():
                raise RsiError("edit text is required")
            candidate.clauses.append(
                Clause(
                    id=str(clause_id),
                    surface=surface,
                    text=text,
                    used_by=[str(name) for name in (edit.get("used_by") or [])],
                    active=True,
                )
            )
        elif op == "replace":
            found = candidate.clause(str(clause_id))
            if found is None:
                raise RsiError("missing clause")
            if edit.get("text") is not None:
                found.text = str(edit.get("text"))
            if edit.get("used_by") is not None:
                found.used_by = [str(name) for name in edit.get("used_by")]
            if edit.get("surface"):
                if edit.get("surface") not in SURFACES:
                    raise RsiError("unknown harness surface")
                found.surface = edit.get("surface")
        elif op == "drop":
            if candidate.clause(str(clause_id)) is None:
                raise RsiError("missing clause")
            candidate.clauses = [clause for clause in candidate.clauses if clause.id != clause_id]
        else:
            raise RsiError("unknown edit")
    return candidate


def _attributed(edit) -> bool:
    value = edit.get("attribution")
    return isinstance(value, str) and bool(value.strip())


def _signature(harness: Harness):
    return tuple(
        (clause.id, clause.surface, clause.text, tuple(clause.used_by), bool(clause.active))
        for clause in harness.clauses
    )


if __name__ == "__main__":
    raise SystemExit(main())
