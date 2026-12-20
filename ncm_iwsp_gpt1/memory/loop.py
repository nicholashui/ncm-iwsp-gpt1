"""Decode-side hook for ``--memory``.

The frozen generator still runs once. Memory text is not written into residual
VQ codes. When the reply policy short-circuits, the store is not touched.
"""

from __future__ import annotations

from ncm_iwsp_gpt1.memory.orchestrator import ExtractiveReader, run_memory_turn
from ncm_iwsp_gpt1.memory.store import MemoryStore


class _PlannerReader:
    """One budgeted window per call. Falls back to the extractive reader."""

    def __init__(self, complete):
        self.complete = complete
        self.fallback = ExtractiveReader()

    def read(self, window):
        try:
            text = self.complete(window)
        except Exception:
            return self.fallback.read(window)
        if not text:
            return self.fallback.read(window)
        if window.chunk_id not in text:
            return "[%s] %s" % (window.chunk_id, text)
        return text

    def merge(self, question, conclusions):
        useful = [part for part in conclusions if part]
        if len(useful) <= 1:
            return self.fallback.merge(question, useful)
        try:
            merged = self.complete_merge(question, useful)
        except Exception:
            return self.fallback.merge(question, useful)
        return merged or self.fallback.merge(question, useful)

    def complete_merge(self, question, conclusions):
        return self.fallback.merge(question, conclusions)


def attach_memory_splice(
    session,
    planner,
    planner_tok,
    *,
    memory_dir,
    fixture_path=None,
    clock=None,
    reader_backend="planner",
    thinking=False,
    tools=False,
    selection_planner=None,
):
    """Outer hook used when --memory is on.

    Thinking and tools can be passed in. Skills and RSI stay on the session
    so this signature does not take rsi or skills_dir.
    """
    from ncm_iwsp_gpt1.chat_lmsplice import _history_text, marker_token_ids
    from ncm_iwsp_gpt1.dialogue import (
        DEFAULT_ASSISTANT_MARKER,
        DEFAULT_SYSTEM_MARKER,
        DEFAULT_USER_MARKER,
    )
    from ncm_iwsp_gpt1.reply_policy import WINDOW_TAIL_RESERVE, set_n02_no_hardcode
    from ncm_iwsp_gpt1.splice_lm import (
        official_assistant_open_ids,
        official_nonpad_span,
        plan_post_prefix_tokens,
        planner_context_ids,
        splice_decoded_ids,
    )
    from ncm_iwsp_gpt1.tool_loop import UnconfiguredFetchBackend, UnconfiguredSearchBackend, load_fixture_backends

    store = MemoryStore(memory_dir, clock=clock)
    skills = bool(getattr(session, "memory_skills_enabled", False))
    skills_dir = getattr(session, "memory_skills_dir", None)
    rsi = bool(getattr(session, "memory_rsi_enabled", False))
    rsi_harness_path = getattr(session, "memory_rsi_harness_path", None)
    planner._n02_restore_full_user = bool(getattr(session, "allow_finetune_dialogue_preview", False))
    set_n02_no_hardcode(planner._n02_restore_full_user)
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
    session.memory_session_id = "session"
    # Catalog skill selection must use a pristine TinyLlama. attach_infini_planner
    # load_state_dict-overwrites the full base weights from the Infini checkpoint,
    # which changes first-token logits and collapses selection into
    # answer-check-then-search. Skill-conditioned answer generation also uses the
    # pristine planner: the Infini-overwritten weights ignore loaded SKILL.md.
    # Non-skill turns still use the Infini planner for long-context attention.
    selection_planner_ref = selection_planner if selection_planner is not None else planner
    selection_planner_ref._n02_restore_full_user = bool(
        getattr(session, "allow_finetune_dialogue_preview", False)
    )
    session.memory_turn = 0
    rsi_harness = None
    if rsi:
        from ncm_iwsp_gpt1.rsi_harness import freeze, load_harness

        rsi_harness = freeze(load_harness(rsi_harness_path))
        session.rsi_harness = rsi_harness
        session.rsi_attached = True
        session.rsi_inference = "frozen-once"

    def complete(window):
        planned = plan_post_prefix_tokens(
            prefix_holder[0],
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
            user_text=getattr(session, "pending_user_text", None) or "",
            seq_len=512,
            evidence_text=window.text,
            policy_mode="thinking" if bool(thinking) else "official",
        )
        if hasattr(planned, "tolist"):
            ids = [int(item) for item in planned[0].tolist()]
        else:
            ids = [int(item) for item in planned]
        body = [item for item in ids if item != eos_id and item != pad_id]
        return session.pretok.decode(body, skip_special_tokens=True)

    prefix_holder = [None]
    reader = _PlannerReader(complete) if reader_backend != "ncm" else None

    def reply_with_user(text):
        session.pending_user_text = text
        return original_reply(text)

    def hooked(level0, prefix):
        prefix_holder[0] = prefix
        user_text = getattr(session, "pending_user_text", None) or ""
        turn_index = int(getattr(session, "memory_turn", 0))
        session.memory_turn = turn_index + 1
        outcome = run_memory_turn(
            user_text,
            store,
            history_text=_history_text(session),
            session_id=session.memory_session_id,
            turn_index=turn_index,
            reader=reader,
            reader_backend=reader_backend,
            thinking_enabled=bool(thinking),
            tools_enabled=bool(tools),
            skills_enabled=bool(skills),
            skills_dir=skills_dir,
            search_backend=search_backend,
            fetch_backend=fetch_backend,
            clock=clock,
        )
        session.last_memory_trace = {
            "gated": outcome.gated,
            "read": outcome.read,
            "wrote": outcome.wrote,
            "citations": list(outcome.citations),
            "also_tools": outcome.also_tools,
            "reader_backend": outcome.reader_backend,
            "ncm_reader_used": outcome.ncm_reader_used,
        }
        session.last_thinking = {
            "thinking_enabled": bool(thinking),
            "thinking_move": getattr(outcome, "thinking_move", "off"),
            "stages": list(getattr(outcome, "thinking_stages", []) or []),
            "skill": getattr(outcome, "skill_name", None),
            "calls": [call.get("name") for call in (outcome.tool_calls or []) if isinstance(call, dict)],
        }
        session.last_skill = {
            "loaded": bool(getattr(outcome, "skill_body", "")),
            "name": getattr(outcome, "skill_name", None),
            "path": getattr(outcome, "skill_path", "") or "",
            "body_chars": len(getattr(outcome, "skill_body", "") or ""),
        }
        session.last_tool_trace = {
            "calls": list(outcome.tool_calls or []),
            "also_tools": bool(outcome.also_tools),
        }
        if rsi_harness is not None:
            from ncm_iwsp_gpt1.rsi_harness import run_once

            rsi_turn = run_once(user_text, rsi_harness)
            session.last_rsi_trace = {
                "attached": True,
                "delegated": bool(rsi_turn.delegated),
                "edited": bool(rsi_turn.edited),
                "reply": rsi_turn.reply,
            }
        else:
            session.last_rsi_trace = {"attached": False}
        import sys
        rsi_trace = session.last_rsi_trace
        print(
            "FEATURE_TURN thinking=%s move=%s tools=%s skill=%s rsi=%s rsi_delegated=%s memory_gated=%s"
            % (
                "on" if bool(thinking) else "off",
                getattr(outcome, "thinking_move", "off"),
                ",".join(session.last_thinking.get("calls") or []) or "none",
                getattr(outcome, "skill_name", None) or "none",
                "on" if rsi_trace.get("attached") else "off",
                rsi_trace.get("delegated"),
                outcome.gated or "none",
            ),
            file=sys.stderr,
            flush=True,
        )
        decoded = original_decode(level0, prefix)
        seq_len = int(decoded.shape[-1]) if hasattr(decoded, "shape") else len(decoded)
        extra = {}
        use_composer = bool(getattr(outcome, "use_composer", True))
        delegated_planner = bool(getattr(outcome, "delegated_to_planner", False))
        clarifying = bool(getattr(outcome, "clarifying", False))
        refused = bool(getattr(outcome, "refused", False))
        # P0: tool/date paths keep composer off so clock/search is not final.
        # Clarify / refuse / social stops still need composed_body.
        if (
            outcome.visible is not None
            and str(outcome.visible).strip()
            and not delegated_planner
            and (use_composer or clarifying or refused)
        ):
            extra["composed_body"] = outcome.visible
            if outcome.windows:
                extra["evidence_text"] = outcome.windows[0].text
        elif outcome.windows and "evidence_text" not in extra:
            extra["evidence_text"] = outcome.windows[0].text
        if bool(thinking):
            extra.setdefault("policy_mode", "thinking")
        # Progressive disclosure: planner sees Level-1 catalog, names a skill, then body loads.
        if bool(skills) and skills_dir and not (getattr(outcome, "skill_body", "") or ""):
            from ncm_iwsp_gpt1.splice_lm import planner_select_and_load
            skill, sel_meta = planner_select_and_load(
                user_text,
                skills_dir,
                planner=selection_planner_ref,
                planner_tok=planner_tok,
                pretok=session.pretok,
                eos_id=eos_id,
                exclude_ids=exclude,
                pad_id=pad_id,
                selected_by="planner",
            )
            session.last_skill_selection = sel_meta
            if skill is not None:
                outcome.skill_name = skill.name
                outcome.skill_body = skill.body
                outcome.skill_path = skill.path
                outcome.skill_truncated = bool(skill.truncated)
                outcome.selected_by = skill.selected_by or "planner"
            session.last_skill = {
                "loaded": bool(getattr(outcome, "skill_body", "")),
                "name": getattr(outcome, "skill_name", None),
                "path": getattr(outcome, "skill_path", "") or "",
                "body_chars": len(getattr(outcome, "skill_body", "") or ""),
                "selected_by": getattr(outcome, "selected_by", "") or "",
                "planned_name": sel_meta.get("planned_name"),
                "saw_catalog": sel_meta.get("saw_catalog"),
                "raw_replies": sel_meta.get("raw_replies"),
                "dropped_names": sel_meta.get("dropped_names"),
                "chunk_count": sel_meta.get("chunk_count"),
                "truncated_descriptions": sel_meta.get("truncated_descriptions"),
                "parse_status": sel_meta.get("parse_status"),
                "selection_method": sel_meta.get("selection_method"),
            }
            session.last_thinking["skill"] = getattr(outcome, "skill_name", None)
        skill_body = getattr(outcome, "skill_body", "") or ""
        if skill_body:
            extra["skill_text"] = skill_body
            extra["skill_name"] = getattr(outcome, "skill_name", None) or ""
        thinking_evidence = getattr(outcome, "thinking_evidence", "") or ""
        if thinking_evidence and "evidence_text" not in extra:
            extra["evidence_text"] = thinking_evidence
        if thinking_evidence and (use_composer is False or delegated_planner):
            extra["tool_evidence"] = thinking_evidence
        rsi_trace = getattr(session, "last_rsi_trace", None) or {}
        if (
            rsi_trace.get("reply")
            and not rsi_trace.get("delegated")
            and "composed_body" not in extra
        ):
            extra["composed_body"] = rsi_trace["reply"]
        # Skill-loaded turns: pristine planner follows SKILL.md; Infini ignores it.
        answer_planner = selection_planner_ref if skill_body else planner
        planned = plan_post_prefix_tokens(
            prefix,
            pad_id,
            session.pretok,
            answer_planner,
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
            **extra,
        )
        if outcome.gated is None and not outcome.dialogue_written:
            from ncm_iwsp_gpt1.memory.writer import record_dialogue

            if hasattr(planned, "tolist"):
                planned_ids = [int(item) for item in planned[0].tolist()]
            else:
                planned_ids = [int(item) for item in planned]
            body_ids = [item for item in planned_ids if item != eos_id and item != pad_id]
            reply = session.pretok.decode(body_ids, skip_special_tokens=True).strip()
            if reply:
                record_dialogue(
                    store,
                    user_text,
                    reply,
                    session_id=session.memory_session_id,
                    turn_index=turn_index,
                )
                outcome.wrote = True
                outcome.dialogue_written = True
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
            "path": "decode-side-instruct-memory" if outcome.visible else "decode-side-instruct",
        }
        return spliced

    session._decode_ids = hooked
    session.reply = reply_with_user
    session.splice_attached = True
    session.memory_attached = True
    session.memory_store = store
    session.thinking_attached = bool(thinking)
    session.tools_attached = bool(tools)
    try:
        from ncm_iwsp_gpt1.search_recovery import set_turn_tools_permitted
        # F18: all-features preview attaches memory first, so record --tools here.
        # Search stays off when this session did not enable tools.
        set_turn_tools_permitted(bool(tools))
    except Exception:
        pass
    session.skills_attached = bool(skills)
    if rsi:
        session.rsi_attached = True
    return session
