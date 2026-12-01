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
):
    """Outer hook used only when ``--memory`` is on."""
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
    from ncm_iwsp_gpt1.tool_loop import UnconfiguredFetchBackend, UnconfiguredSearchBackend, load_fixture_backends

    store = MemoryStore(memory_dir, clock=clock)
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
    session.memory_session_id = "session"
    session.memory_turn = 0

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
        decoded = original_decode(level0, prefix)
        seq_len = int(decoded.shape[-1]) if hasattr(decoded, "shape") else len(decoded)
        extra = {}
        if outcome.visible is not None:
            extra["composed_body"] = outcome.visible
            if outcome.windows:
                extra["evidence_text"] = outcome.windows[0].text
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
    return session
