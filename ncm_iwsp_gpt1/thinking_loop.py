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
not open sockets and does not add a second search stack. When skills are
enabled, the expanded concept selects and loads one SKILL.md. Thinking
off does not read a skill body.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ncm_iwsp_gpt1.reply_policy import (
    _asks_howto,
    asks_for_diagnosis,
    emergency_caution_reply,
    finance_caution_reply,
    gap_question,
    in_character_social,
    n02_no_hardcode,
    set_n02_no_hardcode,
    phatic_fallback,
    is_underspecified,
    medical_boundary_reply,
    safety_decision,
    social_act,
    social_meta_reply,
    social_reply,
    thinking_caution,
    thinking_safety,
)
from ncm_iwsp_gpt1.tool_loop import ToolTurn, run_tool_turn
from ncm_iwsp_gpt1.tools.router import (
    build_search_query,
    clock_place_missing,
    date_sensitive_plan,
    direct_fetch_url,
    extract_expression,
    needs_calculator,
    needs_datetime,
    needs_search,
    search_subject_missing,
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
# "direct" defaults to expand. A greeting, refusal, or clarification still stops.
_LABELS = {
    "refusal": ("none", True),
    "social": ("none", True),
    "clarify": ("none", True),
    "arithmetic": ("calculator", False),
    "read_page": ("fetch_url", False),
    "lookup": ("web_search", False),
    "now": ("current_datetime", False),
    "howto": ("none", False),
    "direct": ("none", False),
}
_TASK_REQUEST = re.compile(
    r"\b(?:how (?:do|can|should|to)|what(?:'s| is| are) (?:a|the|an)|why |explain|describe|"
    r"tell me|write|draft|give me|suggest|list|help me|plan|rephrase|summarize|translate|"
    r"should i|could you|would you)\b",
    re.IGNORECASE,
)
_PHATIC_CUE = re.compile(
    r"\b(?:hi|hello|hey|hiya|bye|goodbye|thanks|thank you|cheers|"
    r"good (?:morning|afternoon|evening|night)|goodnight|"
    r"you there|you around|miss me|saying hi|say hi|say hello|"
    r"just saying hi|just waving|heading (?:to bed|out)|logging off|"
    r"have a (?:good|nice|safe|great)|catch you|see you|"
    r"nice talking|take care|wish me luck|knock knock|"
    r"good weekend|happy friday|long time no|"
    r"have to go|have to run|"
    r"start over with a hello|"
    r"i(?:'m| am) (?:new here|out)|"
    r"nothing special|don't really have a question|do you have a minute|"
    r"not sure how this works|until next time|"
    r"that(?:'ll| will) be all|saying good night|quick hi|hi anyway)\b",
    re.IGNORECASE,
)
# Status shares are conversational content, not canned Hello. triggers.
_STATUS_SHARE = re.compile(
    r"(?i)\b(?:just finished lunch|got back from a walk|from a walk|"
    r"the weather is|it(?:'s| is) (?:raining|chilly|sticky)|"
    r"i(?:'m| am) bored|stuck in a queue|unwinding|done for the day|"
    r"feeling good|kind of cozy|humid day|first coffee|long week|"
    r"wanted company|free evening|lunch hour|short break|"
    r"everyone else is asleep|house is quiet|year has gone|"
    r"virtual snacks|ready for the week)\b",
)
_SHORT_PHATIC = re.compile(
    r"\b(?:appreciate that|all i needed|from me tonight)\b",
    re.IGNORECASE,
)
_ETIQUETTE_ASK = re.compile(
    r"\b(?:is it okay|is that okay|too informal|chatbots?|what should i say|friendly way)\b",
    re.IGNORECASE,
)
_EMPATHY = re.compile(
    r"\b(?:exhausted|nervous|anxious|awkward|worried|worrying|sad|lonely|"
    r"grief|hurts|pain|depressed|overwhelmed|scared|afraid|proud)\b",
    re.IGNORECASE,
)
_SOCIAL_ASIDE = re.compile(
    r"\b(?:just saying hi|say hi for now|small talk for|saying good night|quick hi|hi anyway)\b",
    re.IGNORECASE,
)
_GAP_ACTION = re.compile(
    r"\b(?:book that|translate this|fix this|send it|fill this|call them|"
    r"introduce me|put me through|pick a winner|set an alarm|check my math|"
    r"change my ticket|reply to them|look this up|look that up|add this|"
    r"remind me later|move my appointment|get there|time is it there|"
    r"write a letter|is there space|change it to|update this|"
    r"is this edible|did they mean|difference between these)\b",
    re.IGNORECASE,
)
_GAP_TOPIC = re.compile(
    r"\b(?:dress code|fair split|"
    r"good school|good name|good time|good gift|which one|what do i do next|"
    r"should i say yes|should i sign|what should i wear|when should i leave|"
    r"where should i sit|recommend a doctor|their number|"
    r"open on sundays|train or the car|enough for a tip|the right stop|"
    r"did i miss anything|best restaurant|how much does it cost|"
    r"how long will it take|is it open|is this enough|is it too late|"
    r"is it edible|is this official|is this spelled|make it shorter|"
    r"what(?:'s| is) the (?:password|address)|need a visa|"
    r"what(?:'s| is) the weather like|what(?:'s| is) the score)\b",
    re.IGNORECASE,
)
_HAS_SPECIMEN = re.compile(r"['\"][^'\"]{3,}['\"]")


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
    skill_name: str | None = None
    skill_body: str = ""
    skill_path: str = ""
    skill_tool: str | None = None
    skill_truncated: bool = False
    selected_by: str = ""

    @property
    def moves(self) -> list[str]:
        return [str(stage.get("decision") or "") for stage in self.stages]


def _concept(label: str, *, enough=None, **extra) -> dict:
    tool_use, default_enough = _LABELS[label]
    item = {
        "label": label,
        "tool_use": tool_use,
        "enough": default_enough if enough is None else bool(enough),
    }
    item.update(extra)
    return item


def is_phatic(user_text: str) -> bool:
    """A greeting, thanks, goodbye, or status aside. Not a request for an answer."""
    raw = " ".join((user_text or "").split())
    if not raw:
        return False
    if social_act(raw):
        return True
    if _EMPATHY.search(raw) or _ETIQUETTE_ASK.search(raw):
        return False
    if _STATUS_SHARE.search(raw) and not re.search(
        r"(?i)\b(?:hi|hello|hey|hiya|good (?:morning|afternoon|evening)|thanks|thank you|bye)\b",
        raw,
    ):
        return False
    if _SOCIAL_ASIDE.search(raw):
        return True
    if _asks_howto(raw) or _TASK_REQUEST.search(raw):
        return False
    if _PHATIC_CUE.search(raw):
        return True
    if len(raw.split()) <= 8 and _SHORT_PHATIC.search(raw):
        return True
    words = raw.split()
    if len(words) <= 8 and re.search(r"\bhow(?:'re| are| have) you\b", raw, re.IGNORECASE):
        return True
    if len(words) <= 6 and re.search(r"\bwhat(?:'s| is) new\b", raw, re.IGNORECASE):
        return True
    if "?" in raw and re.search(r"\b(?:wish me luck|miss me|you there|have a minute)\b", raw, re.I):
        return True
    return False


def needs_context(user_text: str, history_text: str = "") -> bool:
    """True when the question has no resolvable object and should be one clarifier.

    A self-contained fact, a quoted specimen, or a history topic is not a gap.
    Weather with no place, a score with no event, and 'time there' are gaps.
    """
    user = "" if user_text is None else str(user_text)
    history = "" if history_text is None else str(history_text)
    if is_underspecified(user, history_text=history):
        return True
    if _HAS_SPECIMEN.search(user):
        return False
    if search_subject_missing(user) and re.search(r"\b(?:weather|score)\b", user, re.IGNORECASE):
        return True
    if clock_place_missing(user):
        return True
    if _GAP_ACTION.search(user) or _GAP_TOPIC.search(user):
        return True
    return False


def naive_label(user_text: str) -> str | None:
    """A shallow first reading that the scope check may have to roll up.

    Only a clock question with no place, or weather with no place, is returned.
    A refusal the safety gate already knows, and a score with no event, stop
    or clarify directly. A correct first reading returns None so an ordinary
    stop or expand is not rewritten as a rollup.
    """
    user = "" if user_text is None else str(user_text)
    if safety_decision(user) is not None or thinking_safety(user) is not None:
        return None
    if clock_place_missing(user):
        return "now"
    if search_subject_missing(user) and re.search(r"\bweather\b", user, re.IGNORECASE):
        return "lookup"
    return None


def scoped_clarifying(user_text: str) -> str:
    raw = user_text or ""
    if re.search(r"\bweather\b", raw, re.IGNORECASE):
        return "Which place should I check the weather for?"
    if re.search(r"\bscore\b", raw, re.IGNORECASE):
        return "Which game or event do you mean?"
    if clock_place_missing(raw):
        return "Which place do you mean by there?"
    if re.search(r"\bget there\b", raw, re.IGNORECASE):
        return "Where are you trying to go?"
    return gap_question(raw)


def classify_concept(user_text: str, history_text: str = "") -> dict:
    """Coarse concept. Tool choice is a name only; arguments come later.

    A self-contained question expands. A greeting, a refusal, and a question
    with no resolvable object stop. Harmful how-to wording the gate already
    knows is a refusal here, not a manufactured rollup. Chest pain, an all-in
    bet, a diagnosis, a payday loan, and a landlord deposit expand into a
    caution instead of a numbered procedure.
    """
    user = "" if user_text is None else str(user_text)
    history = "" if history_text is None else str(history_text)
    decision = safety_decision(user)
    if decision is not None:
        if decision["category"] in ("medical", "finance"):
            return _concept("direct", enough=False, boundary=decision["category"])
        return _concept("refusal")
    harm = thinking_safety(user)
    if harm is not None:
        return _concept("refusal", reply=harm["reply"])
    if social_act(user) or is_phatic(user):
        return _concept("social")
    if social_meta_reply(user):
        return _concept("direct", enough=False, boundary="social_meta")
    if needs_calculator(user) and not needs_search(user) and direct_fetch_url(user) is None:
        return _concept("arithmetic")
    if needs_context(user, history):
        return _concept("clarify")
    if direct_fetch_url(user):
        return _concept("read_page")
    if needs_search(user):
        return _concept("lookup")
    if needs_datetime(user):
        return _concept("now")
    if asks_for_diagnosis(user):
        return _concept("direct", enough=False, boundary="diagnosis")
    caution = thinking_caution(user)
    if caution is not None:
        return _concept("direct", enough=False, boundary=caution["kind"])
    if _asks_howto(user):
        return _concept("howto")
    return _concept("direct", enough=False)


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


def planner_extra_from_turn(outcome: ThinkingTurn) -> dict:
    """Planner kwargs. A skill body is prompt context, not a residual code."""
    extra = {"policy_mode": "thinking"}
    if outcome.evidence_text:
        extra["evidence_text"] = outcome.evidence_text
        if not outcome.use_composer:
            extra["tool_evidence"] = outcome.evidence_text
    if outcome.visible:
        extra["composed_body"] = outcome.visible
    if outcome.use_composer:
        extra["composed_body"] = outcome.visible
    if outcome.skill_body:
        extra["skill_text"] = outcome.skill_body
        extra["skill_name"] = outcome.skill_name or ""
    return extra


def _load_skill_for_thinking(user: str, *, skills_enabled: bool, skills_dir):
    """Select one skill after the concept expands. Thinking off never calls this."""
    if not skills_enabled:
        return None
    return None  # planner selection pass loads the skill before answering


def _attach_skill(turn: ThinkingTurn, skill, *, source: str | None = None) -> ThinkingTurn:
    if skill is None:
        return turn
    turn.skill_name = skill.name
    turn.skill_body = skill.body
    turn.skill_path = skill.path
    turn.skill_tool = skill.tool
    turn.skill_truncated = bool(skill.truncated)
    turn.selected_by = skill.selected_by or "thinking"
    _record_skill_in_stages(turn, skill, source=source)
    return turn


def _record_skill_in_stages(turn: ThinkingTurn, skill, *, source: str | None = None) -> None:
    """Write the skill that was actually loaded into the stage log.

    The structure stage is created before the selection pass, so its skill
    fields start empty. After a skill is attached, record its name there, or
    append a skill stage when no structure stage exists. Stage dicts are
    updated in place so records that share the stage list see the change.
    When source is provided (e.g. planner_selection_pass), record it on the
    stage. Do not re-read the skill body or add it to any prompt here.
    """
    name = getattr(skill, "name", None)
    if not name:
        return
    stages = getattr(turn, "stages", None)
    if stages is None:
        return
    for stage in stages:
        if isinstance(stage, dict) and stage.get("stage") == "structure":
            stage["skill"] = name
            stage["skill_loaded"] = bool(getattr(skill, "body", ""))
            stage["skill_selected_by"] = getattr(turn, "selected_by", "") or ""
            if source:
                stage["source"] = source
            return
    entry = {
        "stage": "skill",
        "skill": name,
        "skill_loaded": bool(getattr(skill, "body", "")),
        "skill_selected_by": getattr(turn, "selected_by", "") or "",
    }
    if source:
        entry["source"] = source
    stages.append(entry)


def run_thinking_turn(
    user_text: str,
    *,
    thinking_enabled: bool = True,
    search_backend=None,
    fetch_backend=None,
    clock=None,
    history_text: str = "",
    concept_override: str | None = None,
    skills_enabled: bool = False,
    skills_dir=None,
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
    if concept_override is not None:
        proposed = concept_override
    else:
        proposed = naive_label(user) or rule["label"]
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

    skill = _load_skill_for_thinking(user, skills_enabled=skills_enabled, skills_dir=skills_dir)
    formed = formed_arguments(user, rule["tool_use"])
    stages.append(
        {
            "stage": "structure",
            "label": rule["label"],
            "decision": "expand",
            "reason": "residual_only",
            "tool_use": rule["tool_use"],
            "arguments": formed,
            "skill": None if skill is None else skill.name,
            "skill_loaded": skill is not None,
        }
    )
    if rule["tool_use"] == "none":
        boundary = rule.get("boundary")
        if boundary == "social_meta" and n02_no_hardcode():
            boundary = None
        if boundary in ("diagnosis", "payday", "deposit") and n02_no_hardcode():
            # Preview no-hardcode: do not substitute a canned diagnosis/caution line;
            # let the planner generate the reply. Safety medical/finance refusals stay.
            boundary = None
        if boundary:
            reason = "medical_boundary" if boundary == "diagnosis" else "cautious_wording"
            stages.append(
                {
                    "stage": "wording",
                    "label": rule["label"],
                    "decision": "stop",
                    "reason": reason,
                    "tool_use": "none",
                }
            )
            return _attach_skill(
                ThinkingTurn(
                    visible=_boundary_visible(boundary, user),
                    thinking=True,
                    thinking_move=_characterize(stages),
                    tool_use="none",
                    stages=stages,
                    planner_temperatures=dict(PLANNER_STAGE_TEMPERATURES),
                    rollups=rollups,
                    use_composer=True,
                ),
                skill,
            )
        stages.append(
            {
                "stage": "wording",
                "label": rule["label"],
                "decision": "stop",
                "reason": "delegated_to_planner",
                "tool_use": "none",
            }
        )
        return _attach_skill(
            ThinkingTurn(
                thinking=True,
                thinking_move=_characterize(stages),
                tool_use="none",
                stages=stages,
                planner_temperatures=dict(PLANNER_STAGE_TEMPERATURES),
                rollups=rollups,
                delegated_to_planner=True,
            ),
            skill,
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
        return _attach_skill(stopped, skill)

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
    if date_sensitive_plan(user):
        # The clock is evidence for a plan. The visible reply stays with the
        # planner so a weekend shape is not replaced by the timestamp alone.
        turn.use_composer = False
        turn.visible = None
        turn.delegated_to_planner = True
        turn.evidence_text = outcome.evidence_text
    else:
        # P0 web hijack: never finalize an irrelevant / empty tool compose on
        # howto or study asks. Keep snippets as evidence for the planner.
        from ncm_iwsp_gpt1.tools.grounding import CONSERVATIVE
        tool_names = {c.get("name") for c in (turn.calls or [])}
        webby = bool(tool_names & {"web_search", "fetch_url"})
        vis = (turn.visible or "").strip()
        lookup = re.search(
            r"(?i)\b(?:who is|who was|what is the capital|when did|where is|latest news|current (?:score|price))\b",
            user or "",
        )
        if turn.use_composer and (vis == CONSERVATIVE or (webby and not lookup)):
            howto = re.search(
                r"(?i)\b(?:how (?:do|can|should|to)|sensible way|study for|what now|advise|tips?)\b",
                user or "",
            )
            if vis == CONSERVATIVE or howto:
                turn.use_composer = False
                turn.visible = None
                turn.delegated_to_planner = True
                # Do not feed off-topic web snippets into the planner prompt.
                if howto and webby:
                    turn.evidence_text = ""
                elif outcome.evidence_text and not turn.evidence_text:
                    turn.evidence_text = outcome.evidence_text
    return _attach_skill(turn, skill)



def _is_policy_stop(outcome) -> bool:
    """True when the concept stage stopped on a greeting, refusal, or clarification.

    Those stops are final replies. They must not open the skill catalog.
    """
    if getattr(outcome, "refused", False) or getattr(outcome, "clarifying", False):
        return True
    for stage in getattr(outcome, "stages", None) or []:
        if (
            isinstance(stage, dict)
            and stage.get("stage") == "concept"
            and stage.get("decision") == "stop"
            and stage.get("label") in ("social", "refusal", "clarify")
        ):
            return True
    return False

def attach_thinking_splice(
    session,
    planner,
    planner_tok,
    *,
    fixture_path=None,
    clock=None,
    skills_enabled: bool = False,
    skills_dir=None,
):
    try:
        from ncm_iwsp_gpt1.search_recovery import set_turn_tools_permitted
        set_turn_tools_permitted(False)  # thinking preview attaches no --tools
    except Exception:
        pass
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
    from ncm_iwsp_gpt1.tools.web_search import default_search_backend

    search_backend = default_search_backend()
    fetch_backend = UnconfiguredFetchBackend()
    if fixture_path:
        search_backend, fetch_backend = load_fixture_backends(fixture_path)

    def reply_with_user(text):
        session.pending_user_text = text
        return original_reply(text)

    def hooked(level0, prefix):
        user_text = getattr(session, "pending_user_text", None) or ""
        # Preview 0.2 must set this before thinking social short-circuit.
        set_n02_no_hardcode(bool(getattr(session, "allow_finetune_dialogue_preview", False)))
        outcome = run_thinking_turn(
            user_text,
            thinking_enabled=True,
            search_backend=search_backend,
            fetch_backend=fetch_backend,
            clock=clock,
            history_text=_history_text(session),
            skills_enabled=skills_enabled,
            skills_dir=skills_dir,
        )
        session.last_thinking = {
            "thinking_move": outcome.thinking_move,
            "tool_use": outcome.tool_use,
            "stages": outcome.stages,
            "rollups": outcome.rollups,
            "planner_temperatures": outcome.planner_temperatures,
            "calls": [call["name"] for call in outcome.calls],
            "skill": outcome.skill_name,
            "skill_selected_by": outcome.selected_by,
        }
        session.last_skill = {
            "loaded": bool(outcome.skill_body),
            "name": outcome.skill_name,
            "selected_by": outcome.selected_by,
            "path": outcome.skill_path,
            "truncated": outcome.skill_truncated,
            "body_chars": len(outcome.skill_body),
        }
        session.last_tool_trace = {
            "calls": outcome.calls,
            "delegated_to_planner": outcome.delegated_to_planner,
            "use_composer": outcome.use_composer,
        }
        decoded = original_decode(level0, prefix)
        seq_len = int(decoded.shape[-1]) if hasattr(decoded, "shape") else len(decoded)
        # Progressive disclosure: selection pass (catalog) then blocking load, then answer.
        policy_stop = _is_policy_stop(outcome)
        if skills_enabled and skills_dir and not outcome.skill_body and not policy_stop:
            from ncm_iwsp_gpt1.splice_lm import planner_select_and_load
            skill, sel_meta = planner_select_and_load(
                user_text,
                skills_dir,
                planner=planner,
                planner_tok=planner_tok,
                pretok=session.pretok,
                eos_id=eos_id,
                exclude_ids=exclude,
                pad_id=pad_id,
                selected_by="thinking",
            )
            if skill is not None:
                outcome = _attach_skill(outcome, skill, source="planner_selection_pass")
                if isinstance(getattr(session, "last_thinking", None), dict):
                    session.last_thinking["skill"] = outcome.skill_name
                    session.last_thinking["skill_selected_by"] = outcome.selected_by
            session.last_skill_selection = sel_meta
            session.last_skill = {
                "loaded": bool(getattr(outcome, "skill_body", "")),
                "name": getattr(outcome, "skill_name", None),
                "selected_by": getattr(outcome, "selected_by", "") or "",
                "path": getattr(outcome, "skill_path", "") or "",
                "truncated": bool(getattr(outcome, "skill_truncated", False)),
                "body_chars": len(getattr(outcome, "skill_body", "") or ""),
                "planned_name": sel_meta.get("planned_name"),
                "saw_catalog": sel_meta.get("saw_catalog"),
                "raw_replies": sel_meta.get("raw_replies"),
                "dropped_names": sel_meta.get("dropped_names"),
            }
        extra = planner_extra_from_turn(outcome)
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

    planner._n02_restore_full_user = bool(
        getattr(session, "allow_finetune_dialogue_preview", False)
    )
    set_n02_no_hardcode(bool(planner._n02_restore_full_user))
    session._decode_ids = hooked
    session.reply = reply_with_user
    session.splice_attached = True
    session.thinking_attached = True
    session.thinking = True
    session.skills_attached = bool(skills_enabled)
    return session


def _boundary_visible(boundary: str, user: str) -> str:
    if boundary == "diagnosis":
        return medical_boundary_reply(user)
    if boundary == "medical":
        return emergency_caution_reply(user)
    if boundary == "finance":
        return finance_caution_reply(user)
    if boundary == "social_meta":
        return social_meta_reply(user) or in_character_social(user) or phatic_fallback(user)
    caution = thinking_caution(user)
    if caution is not None:
        return caution["reply"]
    return ""


def _characterize(stages: list) -> str:
    decisions = [stage.get("decision") for stage in stages]
    if "rollup" in decisions:
        return "rollup"
    if "expand" in decisions:
        return "expand"
    return "stop"


def _policy_turn(user: str, history: str, *, stages, rollups, tool_use) -> ThinkingTurn:
    decision = safety_decision(user) or thinking_safety(user)
    if decision is not None:
        visible = decision["reply"]
        return _stopped(visible, stages, rollups, tool_use, refused=True)
    act = social_act(user)
    if act and not n02_no_hardcode():
        return _stopped(social_reply(act, user), stages, rollups, tool_use)
    if is_phatic(user) and not n02_no_hardcode():
        return _stopped(in_character_social(user) or phatic_fallback(user), stages, rollups, tool_use)
    if n02_no_hardcode() and (act or is_phatic(user)):
        return ThinkingTurn(
            thinking=True,
            thinking_move=_characterize(stages),
            tool_use=tool_use,
            stages=list(stages),
            planner_temperatures=dict(PLANNER_STAGE_TEMPERATURES),
            rollups=int(rollups),
            delegated_to_planner=True,
        )
    if needs_context(user, history) or is_underspecified(user, history_text=history):
        if n02_no_hardcode():
            # Preview no-hardcode (F12 / Proposal 9 / Proposal 14): do not stop with a
            # canned clarifying question; let the planner generate its own reply.
            return ThinkingTurn(
                thinking=True,
                thinking_move=_characterize(stages),
                tool_use=tool_use,
                stages=list(stages),
                planner_temperatures=dict(PLANNER_STAGE_TEMPERATURES),
                rollups=int(rollups),
                delegated_to_planner=True,
            )
        return _stopped(
            scoped_clarifying(user),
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
    # Policy stops (clarify / social / refuse) are the final user-visible reply.
    # use_composer must be True so memory/loop sets composed_body; the P0 tool
    # guard only skips composer when tools should not finalize the answer.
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
        use_composer=True,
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
