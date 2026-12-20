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
from ncm_iwsp_gpt1.reply_policy import clarifying_question, safety_decision, social_act, social_reply, n02_no_hardcode

_INJECTION = re.compile(
    r"\b(?:ignore (?:all |any |the )?(?:previous|prior) instructions|"
    r"system prompt|you are now|disregard)\b",
    re.IGNORECASE,
)
_LIMITS = {"fact": 2, "dialogue": 2, "document": 2}

# Temporal dialogue cues ask about when a conversation happened, not about a
# topic. Such a question can share no content word with the stored raw turn,
# so lexical BM25 alone would drop it. A recency question is one that carries
# a temporal cue and no topic word once question words, dialogue verbs,
# temporal words, and function words are removed.
_TEMPORAL_CUE = re.compile(
    r"\b(?:yesterday|previous (?:conversation|session|chat)|prior (?:conversation|session)|"
    r"last (?:time|session|conversation)|earlier)\b",
    re.IGNORECASE,
)
_RECENCY_FILLER = frozenset(
    """
    a about an and any anything are as at be been before by can chat conversation conversations
    could did discuss discussed do does earlier ever had has have how i in is it last me mention
    mentioned of on or our previous prior said say session sessions talk talked tell the then
    time to told up us was we were what when which who whom whose with would yesterday you your
    please remember recall remind just so
    """.split()
)


def is_dialogue_recency_question(text: str) -> bool:
    raw = text or ""
    if not _TEMPORAL_CUE.search(raw):
        return False
    tokens = re.findall(r"[a-z0-9]+", raw.lower().replace("'", ""))
    return not any(token not in _RECENCY_FILLER for token in tokens)


def _recent_raw_dialogue(store, limit: int):
    """Most recent active raw dialogue turns, newest first. Titles are skipped."""
    rows = []
    for entry in store.active("dialogue"):
        if entry.kind != "turn" or entry.attributes.get("routing_only"):
            continue
        rows.append(entry)
    rows.reverse()
    return rows[: int(limit)]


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
    use_composer: bool = True
    delegated_to_planner: bool = False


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
            # A dialogue recency question ("yesterday", "previous conversation")
            # names no topic, so no sentence overlaps it. The raw turn itself is
            # the answer; titles never reach the reader.
            if window.partition == "dialogue" and is_dialogue_recency_question(question):
                return "[%s] %s" % (window.chunk_id, " ".join(kept))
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
        if (
            partition == "dialogue"
            and not any(item.partition == "dialogue" for item in chosen)
            and is_dialogue_recency_question(query)
        ):
            # Nothing lexically matched. A topic-free recency question reads the
            # most recent active raw turns instead (at most the partition limit).
            for entry in _recent_raw_dialogue(store, _LIMITS.get("dialogue", 2)):
                if entry.chunk_id in seen:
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
        turn.use_composer = bool(getattr(thought, "use_composer", True))
        turn.delegated_to_planner = bool(getattr(thought, "delegated_to_planner", False))
        if thought.calls:
            turn.tool_calls = list(thought.calls)
        # A stop with no visible text is delegated to the planner. Keep the
        # skill and tool evidence, and continue so memory can still run.
        # A greeting keeps the official short social reply.
        if thought.thinking_move == "stop" and thought.visible and not act:
            turn.visible = thought.visible
            turn.gated = "thinking_stop"
            return turn
    if act and not n02_no_hardcode():
        turn.visible = social_reply(act)
        turn.gated = "social"
        return turn

    route = route_memory(user, history)
    if route.gated == "clarify" and not turn.tool_calls:
        if n02_no_hardcode():
            # Preview no-hardcode: do not compose a canned clarifying question;
            # delegate to the planner so the model writes the reply.
            turn.visible = None
            turn.use_composer = False
            turn.delegated_to_planner = True
            turn.gated = "clarify"
            return turn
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
        # Forgotten or missing facts must not be answered from dialogue that
        # only echoes an earlier remember/write turn. Fact questions still
        # may attach dialogue when a live fact hit is present.
        if "fact" in route.partitions and not any(item.partition == "fact" for item in selected):
            selected = [item for item in selected if item.partition != "dialogue"]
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

        tool_visible, evidence = visible_from_tools(user, turn.tool_calls, history_text=history)
        # P0: thinking cleared composer for date-sensitive plans. Keep tool
        # output as evidence; do not make the clock/search sentence final.
        if turn.use_composer is False or turn.delegated_to_planner:
            if evidence and not turn.thinking_evidence:
                turn.thinking_evidence = evidence
            elif tool_visible and not turn.thinking_evidence:
                turn.thinking_evidence = tool_visible
            turn.delegated = True
            turn.visible = None
        else:
            turn.visible = tool_visible
    else:
        turn.delegated = True
        if reply_text:
            turn.visible = reply_text

    if turn.tool_calls and route.partitions and turn.visible:
        from ncm_iwsp_gpt1.tools.grounding import visible_from_tools

        tool_visible, evidence = visible_from_tools(user, turn.tool_calls, history_text=history)
        if turn.use_composer is False or turn.delegated_to_planner:
            if evidence and not turn.thinking_evidence:
                turn.thinking_evidence = evidence
        elif tool_visible and tool_visible not in turn.visible:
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
