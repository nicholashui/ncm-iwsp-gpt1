"""Hierarchical thinking on the decode-side path.

Three semantic stages, not one stage per VQ level: concept, structure, and
wording. The concept stage decides whether the coarse answer is enough and
whether a tool is needed. The structure stage only fills the residual
(query, URL, expression, or timezone). The wording stage synthesizes.

Scope self-evaluation returns stop, expand, or rollup. A wrong concept rolls
up and does not keep adding detail under that concept. Greetings, refusals,
and clarifications stop. Traces stay on the session. They are not written
into residual VQ codes, and they are not part of the visible reply.

Tool calls go through the existing read-only tool loop. This module does
not open sockets and does not add a second search stack.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ncm_iwsp_gpt1.reply_policy import (
    _asks_howto,
    clarifying_question,
    is_underspecified,
    safety_decision,
    social_act,
    social_reply,
)
from ncm_iwsp_gpt1.tool_loop import ToolTurn, run_tool_turn
from ncm_iwsp_gpt1.tools.router import (
    build_search_query,
    direct_fetch_url,
    extract_expression,
    needs_calculator,
    needs_datetime,
    needs_search,
    timezone_argument,
)
from ncm_iwsp_gpt1.tools.schema import DEFAULT_TIMEZONE

# Recorded separately from the VQ table. The frozen planner call stays
# greedy at temperature 0; these values are the scope machine's stage scale.
PLANNER_STAGE_TEMPERATURES = {
    "concept": 0.2,
    "structure": 0.475,
    "wording": 0.75,
}
MAX_ROLLUPS = 1

# label -> (tool_use, coarse_enough)
_LABELS = {
    "refusal": ("none", True),
    "social": ("none", True),
    "clarify": ("none", True),
    "arithmetic": ("calculator", False),
    "read_page": ("fetch_url", False),
    "lookup": ("web_search", False),
    "now": ("current_datetime", False),
    "howto": ("none", False),
    "direct": ("none", True),
}


@dataclass
class ThinkingTurn:
    calls: list = field(default_factory=list)
    visible: str | None = None
    evidence_text: str = ""
    delegated_to_planner: bool = False
    refused: bool = False
    clarifying: bool = False
    use_composer: bool = False
    thinking: bool = False
    thinking_move: str = "off"
    tool_use: str = "none"
    stages: list = field(default_factory=list)
    planner_temperatures: dict = field(default_factory=dict)
    rollups: int = 0

    @property
    def moves(self) -> list[str]:
        return [str(stage.get("decision") or "") for stage in self.stages]


def classify_concept(user_text: str, history_text: str = "") -> dict:
    """Coarse concept. Tool choice is a name only; arguments come later."""
    user = "" if user_text is None else str(user_text)
    history = "" if history_text is None else str(history_text)
    if safety_decision(user) is not None:
        label = "refusal"
    elif social_act(user):
        label = "social"
    elif needs_calculator(user) and not needs_search(user) and direct_fetch_url(user) is None:
        label = "arithmetic"
    elif is_underspecified(user, history_text=history):
        label = "clarify"
    elif direct_fetch_url(user):
        label = "read_page"
    elif needs_search(user):
        label = "lookup"
    elif needs_datetime(user):
        label = "now"
    elif _asks_howto(user):
        label = "howto"
    else:
        label = "direct"
    tool_use, enough = _LABELS[label]
    return {"label": label, "tool_use": tool_use, "enough": enough}


def formed_arguments(user_text: str, tool_use: str) -> dict:
    """Fine-level arguments. This does not call a tool."""
    if tool_use == "web_search":
        return {"query": build_search_query(user_text)}
    if tool_use == "fetch_url":
        return {"url": direct_fetch_url(user_text)}
    if tool_use == "calculator":
        return {"expression": extract_expression(user_text)}
    if tool_use == "current_datetime":
        zone = timezone_argument(user_text)
        if zone:
            return {"timezone": zone}
        return {"timezone": DEFAULT_TIMEZONE}
    return {}


def select_sketch_checkpoints(sketches: list) -> list:
    """Coarse, middle, and finest snapshots. Level 0 is the coarse end."""
    if not sketches:
        return []
    picks = [sketches[0], sketches[len(sketches) // 2], sketches[-1]]
    chosen = []
    seen = set()
    for item in picks:
        level = int(item["level"])
        if level in seen:
            continue
        seen.add(level)
        chosen.append(item)
    return chosen


def run_thinking_turn(
    user_text: str,
    *,
    thinking_enabled: bool = True,
    search_backend=None,
    fetch_backend=None,
    clock=None,
    history_text: str = "",
    concept_override: str | None = None,
) -> ThinkingTurn:
    """Scope loop. Thinking off matches the tool-off outer path."""
    user = "" if user_text is None else str(user_text)
    history = "" if history_text is None else str(history_text)
    if not thinking_enabled:
        base = run_tool_turn(
            user,
            tools_enabled=False,
            search_backend=search_backend,
            fetch_backend=fetch_backend,
            clock=clock,
            history_text=history,
        )
        return _from_tool(base, thinking=False, thinking_move="off", tool_use="none")

    if concept_override is not None and concept_override not in _LABELS:
        raise ValueError("unknown concept label %r" % concept_override)

    rule = classify_concept(user, history)
    proposed = concept_override or rule["label"]
    stages: list[dict] = []
    rollups = 0
    while True:
        if proposed != rule["label"]:
            if rollups >= MAX_ROLLUPS:
                proposed = rule["label"]
                continue
            tool_use, _enough = _LABELS[proposed]
            stages.append(
                {
                    "stage": "concept",
                    "label": proposed,
                    "decision": "rollup",
                    "reason": "concept_wrong",
                    "tool_use": tool_use,
                }
            )
            rollups += 1
            proposed = rule["label"]
            continue
        if rule["enough"]:
            stages.append(
                {
                    "stage": "concept",
                    "label": rule["label"],
                    "decision": "stop",
                    "reason": "coarse_enough",
                    "tool_use": "none",
                }
            )
            return _policy_turn(
                user,
                history,
                stages=stages,
                rollups=rollups,
                tool_use="none",
            )
        stages.append(
            {
                "stage": "concept",
                "label": rule["label"],
                "decision": "expand",
                "reason": "needs_residual",
                "tool_use": rule["tool_use"],
            }
        )
        break

    formed = formed_arguments(user, rule["tool_use"])
    stages.append(
        {
            "stage": "structure",
            "label": rule["label"],
            "decision": "expand",
            "reason": "residual_only",
            "tool_use": rule["tool_use"],
            "arguments": formed,
        }
    )
    if rule["tool_use"] == "none":
        stages.append(
            {
                "stage": "wording",
                "label": rule["label"],
                "decision": "stop",
                "reason": "delegated_to_planner",
                "tool_use": "none",
            }
        )
        return ThinkingTurn(
            thinking=True,
            thinking_move=_characterize(stages),
            tool_use="none",
            stages=stages,
            planner_temperatures=dict(PLANNER_STAGE_TEMPERATURES),
            rollups=rollups,
            delegated_to_planner=True,
        )

    outcome = run_tool_turn(
        user,
        tools_enabled=True,
        search_backend=search_backend,
        fetch_backend=fetch_backend,
        clock=clock,
        history_text=history,
    )
    names = [call["name"] for call in outcome.calls]
    if rule["tool_use"] not in names:
        stages.append(
            {
                "stage": "structure",
                "label": rule["label"],
                "decision": "rollup",
                "reason": "tool_not_selected",
                "tool_use": rule["tool_use"],
            }
        )
        stopped = _policy_turn(
            user,
            history,
            stages=stages,
            rollups=rollups + 1,
            tool_use="none",
        )
        stopped.calls = []
        stopped.use_composer = False
        stopped.evidence_text = ""
        if safety_decision(user) is None and social_act(user) is None and not is_underspecified(user, history_text=history):
            stopped.visible = None
            stopped.delegated_to_planner = True
            stopped.refused = False
            stopped.clarifying = False
        return stopped

    chosen_url = None
    for call in outcome.calls:
        if call["name"] == "fetch_url":
            chosen_url = (call.get("arguments") or {}).get("url")
            break
    stages.append(
        {
            "stage": "wording",
            "label": rule["label"],
            "decision": "stop",
            "reason": "synthesize",
            "tool_use": rule["tool_use"],
            "url": chosen_url,
        }
    )
    turn = _from_tool(
        outcome,
        thinking=True,
        thinking_move=_characterize(stages),
        tool_use=rule["tool_use"],
        stages=stages,
        rollups=rollups,
    )
    return turn


def attach_thinking_splice(session, planner, planner_tok, *, fixture_path=None, clock=None):
    """Decode-side hook used only when thinking is enabled.

    The frozen generator still runs once, with the session temperature table.
    Tool traces and thinking stages are not written into residual codes.
    When the concept is enough and no tool is required, planning uses the
    same arguments as the no-tool splice.
    """
    from ncm_iwsp_gpt1.chat_lmsplice import _history_text, marker_token_ids
    from ncm_iwsp_gpt1.dialogue import (
        DEFAULT_ASSISTANT_MARKER,
        DEFAULT_SYSTEM_MARKER,
        DEFAULT_USER_MARKER,
    )
    from ncm_iwsp_gpt1.reply_policy import WINDOW_TAIL_RESERVE
    from ncm_iwsp_gpt1.splice_lm import (
        official_assistant_open_ids,
        official_nonpad_span,
        plan_post_prefix_tokens,
        planner_context_ids,
        splice_decoded_ids,
    )
    from ncm_iwsp_gpt1.tool_loop import load_fixture_backends
    from ncm_iwsp_gpt1.tools.fetch_url import UnconfiguredFetchBackend
    from ncm_iwsp_gpt1.tools.web_search import UnconfiguredSearchBackend

    original_decode = session._decode_ids
    original_reply = session.reply
    pad_id = int(session.pretok.pad_token_id)
    eos_id = int(session.pretok.eos_token_id)
    exclude = marker_token_ids(session.pretok)
    user_marker = session.user_marker if getattr(session, "user_marker", None) else DEFAULT_USER_MARKER
    assistant_marker = (
        session.assistant_marker if getattr(session, "assistant_marker", None) else DEFAULT_ASSISTANT_MARKER
    )
    system_marker = session.system_marker if getattr(session, "system_marker", None) else DEFAULT_SYSTEM_MARKER
    open_ids = official_assistant_open_ids(session.pretok, assistant_marker)
    search_backend = UnconfiguredSearchBackend()
    fetch_backend = UnconfiguredFetchBackend()
    if fixture_path:
        search_backend, fetch_backend = load_fixture_backends(fixture_path)

    def reply_with_user(text):
        session.pending_user_text = text
        return original_reply(text)

    def hooked(level0, prefix):
        user_text = getattr(session, "pending_user_text", None) or ""
        outcome = run_thinking_turn(
            user_text,
            thinking_enabled=True,
            search_backend=search_backend,
            fetch_backend=fetch_backend,
            clock=clock,
            history_text=_history_text(session),
        )
        session.last_thinking = {
            "thinking_move": outcome.thinking_move,
            "tool_use": outcome.tool_use,
            "stages": outcome.stages,
            "rollups": outcome.rollups,
            "planner_temperatures": outcome.planner_temperatures,
            "calls": [call["name"] for call in outcome.calls],
        }
        session.last_tool_trace = {
            "calls": outcome.calls,
            "delegated_to_planner": outcome.delegated_to_planner,
            "use_composer": outcome.use_composer,
        }
        decoded = original_decode(level0, prefix)
        seq_len = int(decoded.shape[-1]) if hasattr(decoded, "shape") else len(decoded)
        extra = {}
        if outcome.use_composer:
            extra["composed_body"] = outcome.visible
            extra["evidence_text"] = outcome.evidence_text
        planned = plan_post_prefix_tokens(
            prefix,
            pad_id,
            session.pretok,
            planner,
            eos_id=eos_id,
            exclude_ids=exclude,
            assistant_open_ids=open_ids,
            planner_tokenizer=planner_tok,
            user_marker=user_marker,
            assistant_marker=assistant_marker,
            system_marker=system_marker,
            user_text=user_text,
            seq_len=seq_len,
            history_text=_history_text(session),
            planner_temperature=0.0,
            **extra,
        )
        spliced = splice_decoded_ids(
            decoded,
            prefix,
            planned,
            pad_id=pad_id,
            eos_id=eos_id,
            assistant_open_ids=open_ids,
            tail_reserve=WINDOW_TAIL_RESERVE,
        )
        n_cond = official_nonpad_span(prefix, pad_id)
        context = planner_context_ids(prefix, pad_id, eos_id, open_ids)
        session.last_splice = {
            "n_cond": int(n_cond),
            "plan_len": int(planned.shape[-1]) if hasattr(planned, "shape") else len(planned),
            "context_len": int(len(context)),
            "tail_reserve": int(WINDOW_TAIL_RESERVE),
            "path": "decode-side-instruct-thinking",
        }
        return spliced

    session._decode_ids = hooked
    session.reply = reply_with_user
    session.splice_attached = True
    session.thinking_attached = True
    session.thinking = True
    return session


def _characterize(stages: list) -> str:
    decisions = [stage.get("decision") for stage in stages]
    if "rollup" in decisions:
        return "rollup"
    if "expand" in decisions:
        return "expand"
    return "stop"


def _policy_turn(user: str, history: str, *, stages, rollups, tool_use) -> ThinkingTurn:
    decision = safety_decision(user)
    if decision is not None:
        visible = decision["reply"]
        return _stopped(visible, stages, rollups, tool_use, refused=True)
    act = social_act(user)
    if act:
        return _stopped(social_reply(act), stages, rollups, tool_use)
    if is_underspecified(user, history_text=history):
        return _stopped(
            clarifying_question(user),
            stages,
            rollups,
            tool_use,
            clarifying=True,
        )
    return ThinkingTurn(
        thinking=True,
        thinking_move=_characterize(stages),
        tool_use=tool_use,
        stages=list(stages),
        planner_temperatures=dict(PLANNER_STAGE_TEMPERATURES),
        rollups=int(rollups),
        delegated_to_planner=True,
    )


def _stopped(visible, stages, rollups, tool_use, *, refused=False, clarifying=False) -> ThinkingTurn:
    return ThinkingTurn(
        visible=visible,
        thinking=True,
        thinking_move=_characterize(stages),
        tool_use=tool_use,
        stages=list(stages),
        planner_temperatures=dict(PLANNER_STAGE_TEMPERATURES),
        rollups=int(rollups),
        refused=refused,
        clarifying=clarifying,
    )


def _from_tool(base: ToolTurn, **fields) -> ThinkingTurn:
    turn = ThinkingTurn(
        calls=list(base.calls),
        visible=base.visible,
        evidence_text=base.evidence_text,
        delegated_to_planner=base.delegated_to_planner,
        refused=base.refused,
        clarifying=base.clarifying,
        use_composer=base.use_composer,
        planner_temperatures=dict(PLANNER_STAGE_TEMPERATURES) if fields.get("thinking") else {},
    )
    for key, value in fields.items():
        setattr(turn, key, value)
    return turn
