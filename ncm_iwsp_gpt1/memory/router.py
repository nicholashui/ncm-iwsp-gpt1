"""Deterministic memory routing. The same gates as the tool router run first."""

from __future__ import annotations

import re

from ncm_iwsp_gpt1.tools.router import (
    direct_fetch_url,
    gated,
    needs_calculator,
    needs_datetime,
    needs_search,
)

_FACT = re.compile(
    r"\b(?:my name|preferred name|my preference|do you remember|what do i prefer|"
    r"what(?:'s| is) my|what .+ do i prefer|prefer)\b",
    re.IGNORECASE,
)
_DIALOGUE = re.compile(
    r"\b(?:last time|yesterday|earlier|we discuss(?:ed)?|did we talk|"
    r"previous conversation|last session|what did we)\b",
    re.IGNORECASE,
)
_DOCUMENT = re.compile(
    r"\b(?:the file|the document|according to (?:the )?(?:file|document|notes|text)|what does (?:the )?(?:file|document|notes) say|notes\.txt|\.txt|\.md)\b",
    re.IGNORECASE,
)


class MemoryRoute:
    def __init__(self, partitions, *, kind, also_tools, gated_reason):
        self.partitions = tuple(partitions)
        self.kind = kind
        self.also_tools = bool(also_tools)
        self.gated = gated_reason


def route_memory(user_text: str, history_text: str = "") -> MemoryRoute:
    reason = gated(user_text, history_text)
    if reason is not None:
        return MemoryRoute((), kind="gated", also_tools=False, gated_reason=reason)
    from ncm_iwsp_gpt1.memory.writer import extract_fact, forget_key, parse_ingest

    raw = user_text or ""
    write = parse_ingest(raw) is not None or forget_key(raw) is not None or extract_fact(raw) is not None
    question = "?" in raw or bool(
        re.match(r"^(?:what|who|when|where|why|how|did|do)\b", raw.strip(), re.IGNORECASE)
    )
    partitions = []
    if question and _DOCUMENT.search(raw):
        partitions.append("document")
    if question and _DIALOGUE.search(raw):
        partitions.append("dialogue")
    if question and _FACT.search(raw):
        partitions.append("fact")
        if "dialogue" not in partitions:
            partitions.append("dialogue")
    if question and not partitions and not write:
        kind = "none"
    elif write and question:
        kind = "mixed"
    elif write:
        kind = "write"
    elif partitions:
        kind = "question"
    else:
        kind = "none"
    also = bool(
        needs_calculator(raw) or needs_search(raw) or needs_datetime(raw) or direct_fetch_url(raw)
    )
    return MemoryRoute(partitions, kind=kind, also_tools=also, gated_reason=None)
