"""Deterministic retrieve-then-read loop.

Reply-policy gates run first. A short-circuit does not read or write.
Retrieved text is data. One budgeted window is read at a time.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ncm_iwsp_gpt1.memory.chunker import assemble_window
from ncm_iwsp_gpt1.memory.router import route_memory
from ncm_iwsp_gpt1.memory.writer import (
    extract_fact,
    forget_key,
    ingest_document,
    parse_ingest,
    record_dialogue,
)
from ncm_iwsp_gpt1.reply_policy import clarifying_question, safety_decision, social_act, social_reply

_INJECTION = re.compile(
    r"\b(?:ignore (?:all |any |the )?(?:previous|prior) instructions|"
    r"system prompt|you are now|disregard)\b",
    re.IGNORECASE,
)
_LIMITS = {"fact": 2, "dialogue": 2, "document": 2}


@dataclass
class MemoryTurn:
    visible: str | None = None
    gated: str | None = None
    read: bool = False
    wrote: bool = False
    citations: list = field(default_factory=list)
    windows: list = field(default_factory=list)
    also_tools: bool = False
    tool_calls: list = field(default_factory=list)
    empty: bool = False
    reader_backend: str = "planner"
    ncm_reader_used: bool = False
    delegated: bool = False
    dialogue_written: bool = False
    thinking_move: str = "off"
    thinking_stages: list = field(default_factory=list)
    skill_name: str | None = None
    skill_body: str = ""
    skill_path: str = ""
    thinking_evidence: str = ""


class ExtractiveReader:
    """Deterministic reader used when no planner callable is injected."""

    def read(self, window) -> str:
        source = window.source_text or ""
        sentences = re.split(r"(?<=[.!?])\s+", source.strip())
        kept = [sentence.strip() for sentence in sentences if sentence.strip() and not _INJECTION.search(sentence)]
        if not kept:
            return "I don't have that in memory."
        question = _question_from_window(window.text)
        q_tokens = set(re.findall(r"[a-z0-9]+", question.lower()))
        best = ""
        best_score = 0
        for sentence in kept:
            score = len(q_tokens & set(re.findall(r"[a-z0-9]+", sentence.lower())))
            if score > best_score:
                best_score = score
                best = sentence
        if best_score <= 0:
            return "I don't have that in memory."
        return "[%s] %s" % (window.chunk_id, best)

    def merge(self, question, conclusions) -> str:
        useful = [part for part in conclusions if part and part != "I don't have that in memory."]
        if not useful:
            return "I don't have that in memory."
        return " ".join(useful)


def _question_from_window(text: str) -> str:
    for line in (text or "").splitlines():
        if line.startswith("Question:"):
            return line.split(":", 1)[1].strip()
    return ""


def _resolve_hits(store, hits):
    resolved = []
    seen = set()
    for hit in hits:
        entry = hit
        if entry.attributes.get("routing_only"):
            target = entry.attributes.get("points_to")
            pointed = store.get_chunk(target) if target else None
            if pointed is None or pointed.status != "active":
                continue
            entry = pointed
        if entry.chunk_id in seen:
            continue
        if entry.attributes.get("routing_only"):
            continue
        seen.add(entry.chunk_id)
        resolved.append(entry)
    return resolved


def _select(store, query, partitions):
    chosen = []
    seen = set()
    for partition in partitions:
        hits = store.search(query, partitions=(partition,), limit=_LIMITS.get(partition, 2))
        for entry in _resolve_hits(store, hits):
            if entry.chunk_id in seen or entry.partition != partition:
                continue
            seen.add(entry.chunk_id)
            chosen.append(entry)
    return chosen


def _apply_writes(store, user_text, *, session_id, turn_index):
    ingested = parse_ingest(user_text)
    if ingested is not None:
        filename, body = ingested
        chunks = ingest_document(store, filename, body, session_id=session_id, turn_index=turn_index)
        noun = "chunk" if len(chunks) == 1 else "chunks"
        return "I stored %s as %s %s." % (filename, len(chunks), noun), True
    key = forget_key(user_text)
    if key is not None:
        rows = [item for item in store.active("fact") if item.attributes.get("key") == key]
        if not rows:
            return "I don't have that stored.", False
        for item in rows:
            store.soft_delete(item.chunk_id)
        return "I forgot that.", True
    spec = extract_fact(user_text)
    if spec is None:
        return None, False
    if spec["op"] == "correct":
        existing = store.active_fact(spec["key"])
        if existing is None:
            return "I don't have that stored.", False
    entry = store.add_fact(
        key=spec["key"],
        text=spec["text"],
        canonical=spec["canonical"],
        sensitive=spec["sensitive"],
        quote=spec["quote"],
        write_rule=spec["write_rule"],
        source={"session": session_id, "turn": int(turn_index)},
        confidence="explicit",
    )
    if spec["write_rule"] == "correction" or spec["op"] == "correct":
        return "I updated that. [%s]" % entry.chunk_id, True
    if entry.sensitive:
        return "I'll remember that, and I marked it sensitive. [%s]" % entry.chunk_id, True
    return "I'll remember that. [%s]" % entry.chunk_id, True


def _tool_bundle(user_text, history_text, *, search_backend, fetch_backend, clock):
    from ncm_iwsp_gpt1.tool_loop import run_tool_turn

    outcome = run_tool_turn(
        user_text,
        tools_enabled=True,
        search_backend=search_backend,
        fetch_backend=fetch_backend,
        clock=clock,
        history_text=history_text,
    )
    return outcome


def _thinking_stop(
    user_text,
    history_text,
    *,
    search_backend,
    fetch_backend,
    clock,
    skills_enabled=False,
    skills_dir=None,
):
    from ncm_iwsp_gpt1.thinking_loop import run_thinking_turn

    thought = run_thinking_turn(
        user_text,
        thinking_enabled=True,
        search_backend=search_backend,
        fetch_backend=fetch_backend,
        clock=clock,
        history_text=history_text,
        skills_enabled=bool(skills_enabled),
        skills_dir=skills_dir,
    )
    return thought


def run_memory_turn(
    user_text,
    store,
    *,
    history_text="",
    session_id="session",
    turn_index=0,
    reply_text=None,
    reader=None,
    reader_backend="planner",
    ncm_reader=None,
    thinking_enabled=False,
    tools_enabled=False,
    skills_enabled=False,
    skills_dir=None,
    search_backend=None,
    fetch_backend=None,
    clock=None,
) -> MemoryTurn:
    user = "" if user_text is None else str(user_text)
    history = "" if history_text is None else str(history_text)
    backend = reader_backend or "planner"
    turn = MemoryTurn(reader_backend=backend)

    decision = safety_decision(user)
    if decision is not None:
        turn.visible = decision["reply"]
        turn.gated = "safety"
        return turn
    act = social_act(user)
    if thinking_enabled:
        thought = _thinking_stop(
            user,
            history,
            search_backend=search_backend,
            fetch_backend=fetch_backend,
            clock=clock,
            skills_enabled=skills_enabled,
            skills_dir=skills_dir,
        )
        turn.thinking_move = thought.thinking_move or "off"
        turn.thinking_stages = list(thought.stages or [])
        turn.skill_name = thought.skill_name
        turn.skill_body = thought.skill_body or ""
        turn.skill_path = thought.skill_path or ""
        turn.thinking_evidence = thought.evidence_text or ""
        if thought.calls:
            turn.tool_calls = list(thought.calls)
        # A stop with no visible text is delegated to the planner. Keep the
        # skill and tool evidence, and continue so memory can still run.
        # A greeting keeps the official short social reply.
        if thought.thinking_move == "stop" and thought.visible and not act:
            turn.visible = thought.visible
            turn.gated = "thinking_stop"
            return turn
    if act:
        turn.visible = social_reply(act)
        turn.gated = "social"
        return turn

    route = route_memory(user, history)
    if route.gated == "clarify" and not turn.tool_calls:
        turn.visible = clarifying_question(user)
        turn.gated = "clarify"
        return turn
    turn.also_tools = route.also_tools

    if tools_enabled and route.also_tools and not turn.tool_calls:
        bundle = _tool_bundle(
            user,
            history,
            search_backend=search_backend,
            fetch_backend=fetch_backend,
            clock=clock,
        )
        turn.tool_calls = list(bundle.calls)

    write_reply, wrote_fact = _apply_writes(store, user, session_id=session_id, turn_index=turn_index)
    if wrote_fact or write_reply is not None:
        turn.wrote = True

    citations = []
    windows = []
    conclusions = []
    if route.partitions:
        turn.read = True
        selected = _select(store, user, route.partitions)
        store.audit(
            "read",
            chunk_id=selected[0].chunk_id if selected else None,
            chunk_ids=[item.chunk_id for item in selected],
            partitions=list(route.partitions),
        )
        if not selected and write_reply is None:
            turn.empty = True
            turn.visible = "I don't have that in memory."
        else:
            active_reader = _pick_reader(reader, backend, ncm_reader, turn)
            for entry in selected:
                window = assemble_window(
                    user,
                    entry.chunk_id,
                    entry.text,
                    pretok=store.pretok,
                    partition=entry.partition,
                )
                windows.append(window)
                store.audit("inject", chunk_id=entry.chunk_id, partition=entry.partition)
                conclusions.append(active_reader.read(window))
                citations.append(entry.chunk_id)
            merged = active_reader.merge(user, conclusions)
            turn.citations = citations
            turn.windows = windows
            if write_reply:
                turn.visible = "%s %s" % (write_reply, merged)
            else:
                turn.visible = merged
                if not selected:
                    turn.empty = True
    elif write_reply is not None:
        turn.visible = write_reply
    elif turn.tool_calls:
        from ncm_iwsp_gpt1.tools.grounding import visible_from_tools

        tool_visible, _evidence = visible_from_tools(user, turn.tool_calls, history_text=history)
        turn.visible = tool_visible
    else:
        turn.delegated = True
        if reply_text:
            turn.visible = reply_text

    if turn.tool_calls and route.partitions and turn.visible:
        from ncm_iwsp_gpt1.tools.grounding import visible_from_tools

        tool_visible, _evidence = visible_from_tools(user, turn.tool_calls, history_text=history)
        if tool_visible and tool_visible not in turn.visible:
            turn.visible = "%s %s" % (turn.visible, tool_visible)

    if turn.gated is None and turn.visible:
        record_dialogue(
            store,
            user,
            turn.visible,
            session_id=session_id,
            turn_index=turn_index,
        )
        turn.wrote = True
        turn.dialogue_written = True
    elif turn.gated is None and reply_text and turn.delegated:
        record_dialogue(store, user, reply_text, session_id=session_id, turn_index=turn_index)
        turn.wrote = True
        turn.dialogue_written = True
        turn.visible = reply_text
    return turn


def _pick_reader(reader, backend, ncm_reader, turn: MemoryTurn):
    if backend == "ncm" and ncm_reader is not None:
        turn.ncm_reader_used = True
        return ncm_reader
    if reader is not None:
        return reader
    return ExtractiveReader()
