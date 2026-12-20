"""Outer read-only tool loop.

Gates run first. At most three tool calls follow, then one composed reply.
HTTP does not live here: backends are injected, and the default backends do
not connect. The official generator is not called from this module.

When skills are enabled and thinking is not, this same hook loads one
SKILL.md after the gates. It does not replace the tool choice.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from ncm_iwsp_gpt1.reply_policy import (
    clarifying_question,
    is_underspecified,
    safety_decision,
    n02_no_hardcode,
    social_act,
    social_reply,
)
from ncm_iwsp_gpt1.tools.calculator import evaluate_expression
from ncm_iwsp_gpt1.tools.datetime import current_datetime
from ncm_iwsp_gpt1.tools.fetch_url import (
    FixtureFetchBackend,
    UnconfiguredFetchBackend,
    execute_fetch_url,
    extract_urls,
)
from ncm_iwsp_gpt1.tools.grounding import visible_from_tools
from ncm_iwsp_gpt1.tools.router import (
    build_search_query,
    direct_fetch_url,
    extract_expression,
    needs_calculator,
    needs_datetime,
    needs_search,
    timezone_argument,
)
from ncm_iwsp_gpt1.tools.schema import MAX_TOOL_CALLS, ToolSchemaError, validate_call
from ncm_iwsp_gpt1.tools.web_search import (
    FixtureSearchBackend,
    UnconfiguredSearchBackend,
    execute_web_search,
)


@dataclass
class ToolTurn:
    calls: list = field(default_factory=list)
    visible: str | None = None
    evidence_text: str = ""
    delegated_to_planner: bool = False
    refused: bool = False
    clarifying: bool = False
    use_composer: bool = False


def load_fixture_backends(path: str | Path):
    """Load recorded search and fetch rows. The file is local JSON."""
    target = Path(path)
    if target.is_dir():
        target = target / "bundle.json"
    data = json.loads(target.read_text(encoding="utf-8"))
    return FixtureSearchBackend(data.get("searches") or {}), FixtureFetchBackend(data.get("pages") or {})


def _record(calls: list, name: str, arguments: dict, result: dict) -> None:
    if len(calls) >= MAX_TOOL_CALLS:
        return
    key = (name, json.dumps(arguments, sort_keys=True, ensure_ascii=True))
    seen = {
        (item["name"], json.dumps(item.get("arguments") or {}, sort_keys=True, ensure_ascii=True))
        for item in calls
    }
    if key in seen:
        return
    calls.append({"name": name, "arguments": arguments, "result": result})


def _policy_turn(user_text: str, history_text: str) -> ToolTurn | None:
    decision = safety_decision(user_text)
    if decision is not None:
        return ToolTurn(visible=decision["reply"], refused=True)
    act = social_act(user_text)
    if act:
        if n02_no_hardcode():
            # Preview no-hardcode: do not finalize a canned social reply.
            return ToolTurn(delegated_to_planner=True)
        return ToolTurn(visible=social_reply(act))
    if is_underspecified(user_text, history_text=history_text):
        if n02_no_hardcode():
            # Preview no-hardcode: do not finalize a canned clarifying question.
            return ToolTurn(delegated_to_planner=True)
        return ToolTurn(visible=clarifying_question(user_text), clarifying=True)
    return None


def run_tool_turn(
    user_text: str,
    *,
    tools_enabled: bool = True,
    search_backend=None,
    fetch_backend=None,
    clock=None,
    history_text: str = "",
) -> ToolTurn:
    """Run gates and, when enabled, at most three read-only tool calls."""
    try:
        from ncm_iwsp_gpt1.reply_provenance import note_observed_call
        note_observed_call('run_tool_turn', user_text or '')
    except Exception:
        pass
    user = "" if user_text is None else str(user_text)
    history = "" if history_text is None else str(history_text)
    if safety_decision(user) is not None or social_act(user):
        return _policy_turn(user, history)
    if not tools_enabled:
        clarified = _policy_turn(user, history)
        if clarified is not None:
            return clarified
        return ToolTurn(delegated_to_planner=True)
    calc_only = needs_calculator(user) and not needs_search(user) and direct_fetch_url(user) is None
    if not calc_only and is_underspecified(user, history_text=history):
        if n02_no_hardcode():
            # Preview no-hardcode: do not finalize a canned clarifying question.
            return ToolTurn(delegated_to_planner=True)
        return ToolTurn(visible=clarifying_question(user), clarifying=True)

    calls: list[dict] = []
    date = None
    if needs_datetime(user):
        zone = timezone_argument(user)
        arguments = {"timezone": zone} if zone else {}
        try:
            checked = validate_call("current_datetime", arguments)
        except ToolSchemaError as exc:
            result = {"status": "error", "error": str(exc)}
            checked = arguments
        else:
            result = current_datetime(checked.get("timezone"), now=clock)
        _record(calls, "current_datetime", checked, result)
        if result.get("status") == "ok":
            date = result.get("date")

    fetched = direct_fetch_url(user)
    if fetched and len(calls) < MAX_TOOL_CALLS:
        allowed = extract_urls(user)
        try:
            checked = validate_call("fetch_url", {"url": fetched})
        except ToolSchemaError as exc:
            result = {
                "status": "error",
                "url": fetched,
                "title": "",
                "extracted_text": "",
                "error": str(exc),
            }
            checked = {"url": fetched}
        else:
            result = execute_fetch_url(checked["url"], fetch_backend, allowed=allowed)
        _record(calls, "fetch_url", checked, result)
    elif needs_search(user) and len(calls) < MAX_TOOL_CALLS:
        query = build_search_query(user, date=date)
        result = execute_web_search(query, search_backend, user_text=user)
        _record(calls, "web_search", {"query": result.get("query") or query, "num_results": 5}, result)
        if result.get("status") == "ok" and result.get("results") and len(calls) < MAX_TOOL_CALLS:
            hit = result["results"][0]
            url = str(hit.get("url") or "")
            allowed = [str(item.get("url") or "") for item in result["results"]]
            allowed.extend(extract_urls(user))
            page = execute_fetch_url(url, fetch_backend, allowed=allowed)
            _record(calls, "fetch_url", {"url": url}, page)

    if needs_calculator(user) and len(calls) < MAX_TOOL_CALLS and not needs_search(user) and not fetched:
        expression = extract_expression(user)
        try:
            checked = validate_call("calculator", {"expression": expression})
        except ToolSchemaError as exc:
            result = {"status": "error", "expression": expression, "error": str(exc)}
            checked = {"expression": expression}
        else:
            result = evaluate_expression(checked["expression"])
        _record(calls, "calculator", checked, result)

    if not calls:
        return ToolTurn(delegated_to_planner=True)
    visible, evidence = visible_from_tools(user, calls, history_text=history)
    return ToolTurn(
        calls=calls,
        visible=visible,
        evidence_text=evidence,
        use_composer=True,
    )


def skill_turn_blocked(outcome: ToolTurn) -> bool:
    """Policy short-circuits do not load a skill body."""
    if outcome.refused or outcome.clarifying:
        return True
    if outcome.visible and not outcome.calls and not outcome.delegated_to_planner:
        return True
    return False


def prepare_decode_turn(
    user_text: str,
    *,
    tools_enabled: bool = True,
    skills_enabled: bool = False,
    skills_dir=None,
    search_backend=None,
    fetch_backend=None,
    clock=None,
    history_text: str = "",
):
    """Existing tool routing, then at most one skill when skills are on.

    Thinking does not use this function. When both thinking and skills are
    on, the thinking path selects the skill itself.
    """
    try:
        from ncm_iwsp_gpt1.reply_provenance import note_observed_call
        note_observed_call('prepare_decode_turn', user_text or '')
    except Exception:
        pass
    outcome = run_tool_turn(
        user_text,
        tools_enabled=tools_enabled,
        search_backend=search_backend,
        fetch_backend=fetch_backend,
        clock=clock,
        history_text=history_text,
    )
    skill = None
    if skills_enabled and skills_dir and not skill_turn_blocked(outcome):
        from ncm_iwsp_gpt1.skills import (
            build_skill_catalog,
            catalog_names,
            load_skill_by_name,
            match_skill_by_declared_phrase,
        )

        catalog = build_skill_catalog(skills_dir)
        allowed = catalog_names(catalog)
        phrase_hit = match_skill_by_declared_phrase(user_text, catalog)
        if phrase_hit is not None and phrase_hit.name in allowed:
            skill = load_skill_by_name(
                phrase_hit.name,
                skills_dir,
                selected_by="decode",
            )
    return outcome, skill


def planner_extra_from_tool(outcome: ToolTurn, skill=None) -> dict:
    """Planner kwargs. The skill body is not the composed tool reply."""
    extra = {}
    if outcome.use_composer:
        extra["composed_body"] = outcome.visible
        extra["evidence_text"] = outcome.evidence_text
    if skill is not None and getattr(skill, "body", ""):
        extra["skill_text"] = skill.body
        extra["skill_name"] = skill.name
    return extra


def attach_tool_splice(
    session,
    planner,
    planner_tok,
    *,
    fixture_path=None,
    clock=None,
    tools_enabled: bool = True,
    skills_enabled: bool = False,
    skills_dir=None,
):
    """Decode-side hook used only when tools are enabled.

    The frozen generator still runs once. Tool traces are not written into
    residual codes. When no tool is selected, planning uses the same arguments
    as the no-tool splice.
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

    original_decode = session._decode_ids
    from ncm_iwsp_gpt1.reply_policy import set_n02_no_hardcode
    planner._n02_restore_full_user = bool(getattr(session, "allow_finetune_dialogue_preview", False))
    set_n02_no_hardcode(planner._n02_restore_full_user)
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
        outcome, skill = prepare_decode_turn(
            user_text,
            tools_enabled=tools_enabled,
            skills_enabled=skills_enabled,
            skills_dir=skills_dir,
            search_backend=search_backend,
            fetch_backend=fetch_backend,
            clock=clock,
            history_text=_history_text(session),
        )
        session.last_tool_trace = {
            "calls": outcome.calls,
            "delegated_to_planner": outcome.delegated_to_planner,
            "use_composer": outcome.use_composer,
        }
        session.last_skill = {
            "loaded": skill is not None,
            "name": None if skill is None else skill.name,
            "selected_by": "" if skill is None else skill.selected_by,
            "path": "" if skill is None else skill.path,
            "truncated": False if skill is None else bool(skill.truncated),
            "body_chars": 0 if skill is None else len(skill.body),
        }
        decoded = original_decode(level0, prefix)
        seq_len = int(decoded.shape[-1]) if hasattr(decoded, "shape") else len(decoded)
        if skills_enabled and skills_dir and skill is None:
            from ncm_iwsp_gpt1.splice_lm import planner_select_and_load
            prior_skill_name = getattr(session, "n02_dialogue_skill_name", None)
            history_turns = list(getattr(session, "history", None) or [])
            skill, sel_meta = planner_select_and_load(
                user_text,
                skills_dir,
                planner=planner,
                planner_tok=planner_tok,
                pretok=session.pretok,
                eos_id=eos_id,
                exclude_ids=exclude,
                pad_id=pad_id,
                selected_by="decode",
                prior_skill_name=prior_skill_name,
                history_turns=history_turns,
            )
            session.last_skill_selection = sel_meta
            session.last_skill = {
                "loaded": skill is not None,
                "name": None if skill is None else skill.name,
                "selected_by": "" if skill is None else skill.selected_by,
                "path": "" if skill is None else skill.path,
                "truncated": False if skill is None else bool(skill.truncated),
                "body_chars": 0 if skill is None else len(skill.body),
                "planned_name": sel_meta.get("planned_name"),
                "saw_catalog": sel_meta.get("saw_catalog"),
                "raw_replies": sel_meta.get("raw_replies"),
                "dropped_names": sel_meta.get("dropped_names"),
            }
            from ncm_iwsp_gpt1.reply_policy import social_act as _social_act
            if skill is not None and skill.name:
                session.n02_dialogue_skill_name = skill.name
            elif _social_act(user_text):
                session.n02_dialogue_skill_name = None
        extra = planner_extra_from_tool(outcome, skill)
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
            history_turns=list(getattr(session, "history", None) or []),
            **extra,
        )
        if tools_enabled and not outcome.calls and outcome.delegated_to_planner:
            from ncm_iwsp_gpt1.reply_policy import unsourced_citation_needs_search
            from ncm_iwsp_gpt1.splice_lm import _decode_ids as _decode_planned

            planned_text = _decode_planned(session.pretok, planned.reshape(-1).tolist())
            history_now = _history_text(session)
            from ncm_iwsp_gpt1.reply_policy import skill_outline_needs_search
            from ncm_iwsp_gpt1.tools.router import draft_needs_search

            skill_body_now = getattr(skill, "body", "") if skill is not None else ""
            if (
                draft_needs_search(user_text, planned_text)
                or unsourced_citation_needs_search(
                    planned_text, user_text, "", history_now
                )
                or skill_outline_needs_search(planned_text, user_text, skill_body_now, "")
            ):
                # The draft cites sources that nothing retrieved supports. Look
                # them up with the existing search tool; its own result, including
                # a configuration error, decides the visible reply.
                query = build_search_query(user_text)
                result = execute_web_search(query, search_backend, user_text=user_text)
                calls = list(outcome.calls)
                _record(calls, "web_search", {"query": result.get("query") or query, "num_results": 5}, result)
                visible, evidence = visible_from_tools(user_text, calls, history_text=history_now)
                outcome = ToolTurn(
                    calls=calls,
                    visible=visible,
                    evidence_text=evidence,
                    use_composer=True,
                )
                session.last_tool_trace = {
                    "calls": outcome.calls,
                    "delegated_to_planner": outcome.delegated_to_planner,
                    "use_composer": outcome.use_composer,
                }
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
                    history_text=history_now,
                    history_turns=list(getattr(session, "history", None) or []),
                    **planner_extra_from_tool(outcome, skill),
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
        if outcome.use_composer:
            splice_path = "decode-side-instruct-tools"
        elif skill is not None:
            splice_path = "decode-side-instruct-skills"
        else:
            splice_path = "decode-side-instruct"
        session.last_splice = {
            "n_cond": int(n_cond),
            "plan_len": int(planned.shape[-1]) if hasattr(planned, "shape") else len(planned),
            "context_len": int(len(context)),
            "tail_reserve": int(WINDOW_TAIL_RESERVE),
            "path": splice_path,
        }
        return spliced

    session._decode_ids = hooked
    session.reply = reply_with_user
    session.splice_attached = True
    session.tools_attached = bool(tools_enabled)
    try:
        from ncm_iwsp_gpt1.search_recovery import set_turn_tools_permitted
        set_turn_tools_permitted(bool(tools_enabled))
    except Exception:
        pass
    session.skills_attached = bool(skills_enabled)
    return session
