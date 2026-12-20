"""Response provenance and last-writer tracing (suggestion-4 F11 / F6)."""
from __future__ import annotations

import hashlib
import sys
import threading
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Callable, Iterator


@dataclass
class ProvenanceEvent:
    function_name: str
    caller_function: str
    policy_mode: str
    generation_stop_reason: str
    origin: str  # PLANNER | RECOVERY_PLANNER | POLICY_FALLBACK | OTHER
    reply_digest: str
    reply_chars: int
    allocated_horizon: int | None = None
    genuine_content_chars: int | None = None
    run_key: str = ""
    turn_number: int | None = None
    attempt_number: int | None = None
    event_sequence: int | None = None
    caller_line: int | None = None
    input_digest: str = ""
    output_digest: str = ""
    clarification_decision: str = ""
    rejection_reason: str = ""


_LOCAL = threading.local()
_SEQ = 0


def _stack() -> list[ProvenanceEvent]:
    if not hasattr(_LOCAL, "events"):
        _LOCAL.events = []
    return _LOCAL.events


def clear_provenance() -> None:
    _LOCAL.events = []


def provenance_events() -> list[ProvenanceEvent]:
    return list(_stack())


def digest_text(text: str) -> str:
    data = (text or "").encode("utf-8", errors="surrogatepass")
    return hashlib.sha256(data).hexdigest()


def record_event(
    *,
    function_name: str,
    caller_function: str = "",
    policy_mode: str = "",
    generation_stop_reason: str = "",
    origin: str = "OTHER",
    reply: str = "",
    allocated_horizon: int | None = None,
    genuine_content_chars: int | None = None,
    run_key: str = "",
    turn_number: int | None = None,
    attempt_number: int | None = None,
    caller_line: int | None = None,
    input_digest: str = "",
    output_digest: str = "",
    clarification_decision: str = "",
    rejection_reason: str = "",
) -> ProvenanceEvent:
    global _SEQ
    _SEQ += 1
    ev = ProvenanceEvent(
        function_name=function_name,
        caller_function=caller_function or "",
        policy_mode=policy_mode or "",
        generation_stop_reason=generation_stop_reason or "",
        origin=origin or "OTHER",
        reply_digest=digest_text(reply),
        reply_chars=len(reply or ""),
        allocated_horizon=allocated_horizon,
        genuine_content_chars=genuine_content_chars,
        run_key=run_key or "",
        turn_number=turn_number,
        attempt_number=attempt_number,
        event_sequence=_SEQ,
        caller_line=caller_line,
        input_digest=input_digest or "",
        output_digest=output_digest or digest_text(reply),
        clarification_decision=clarification_decision or "",
        rejection_reason=rejection_reason or "",
    )
    _stack().append(ev)
    # Also mirror into POLICY_TRACE if present
    try:
        from ncm_iwsp_gpt1 import reply_policy as rp

        trace = getattr(rp, "POLICY_TRACE", None)
        if isinstance(trace, list):
            trace.append(
                {
                    "type": "provenance",
                    "function": ev.function_name,
                    "caller": ev.caller_function,
                    "policy_mode": ev.policy_mode,
                    "stop_reason": ev.generation_stop_reason,
                    "origin": ev.origin,
                    "reply_digest": ev.reply_digest,
                    "reply_chars": ev.reply_chars,
                    "allocated_horizon": ev.allocated_horizon,
                    "genuine_content_chars": ev.genuine_content_chars,
                }
            )
    except Exception:
        pass
    return ev


def last_writer() -> ProvenanceEvent | None:
    evs = _stack()
    return evs[-1] if evs else None


@contextmanager
def watch_reply_functions(*functions: Callable[..., Any]) -> Iterator[list[ProvenanceEvent]]:
    """Observe call/return of reply-related functions without replacing return values."""
    clear_provenance()
    watched = {getattr(fn, "__code__", None) for fn in functions}
    watched.discard(None)
    if sys.getprofile() is not None:
        raise RuntimeError("Existing profiler is active")

    def observe(frame, event, arg):  # noqa: ANN001
        if event not in ("call", "return"):
            return observe
        code = frame.f_code
        if code not in watched:
            return observe
        if event == "return":
            reply = ""
            if isinstance(arg, str):
                reply = arg
            elif isinstance(arg, dict) and "reply" in arg:
                reply = str(arg.get("reply") or "")
            record_event(
                function_name=code.co_name,
                caller_function=frame.f_back.f_code.co_name if frame.f_back else "",
                reply=reply,
                origin="OTHER",
            )
        return observe

    sys.setprofile(observe)
    try:
        yield _stack()
    finally:
        sys.setprofile(None)

def note_observed_call(function_name: str, input_text: str = "") -> None:
    """Record one invocation. Does not change the observed function's return value."""
    caller_function = ""
    caller_line = None
    try:
        frame = sys._getframe(1)
        caller_line = int(frame.f_lineno)
        if frame.f_back is not None:
            caller_function = frame.f_back.f_code.co_name
    except Exception:
        pass
    try:
        record_event(
            function_name=function_name,
            caller_function=caller_function,
            caller_line=caller_line,
            input_digest=digest_text(input_text or ""),
            origin="OTHER",
        )
    except Exception:
        pass
