"""Frozen outer harness for the Model N 0.2 RSI preview.

The editable surface is this file's data: thinking clauses, tool rules,
user-memory rules, and planner-side policy text. The generator, prefix
head, VQ stack, and planner weights are not written here. Inference
freezes a harness and runs one pass. Propose/select lives in
``rsi_loop`` and is not called from this module.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from ncm_iwsp_gpt1.reply_policy import n02_no_hardcode, social_act, social_reply

DEFAULT_HARNESS_PATH = Path(__file__).resolve().parents[1] / "configs" / "rsi_harness_h0.json"
SURFACES = ("thinking_prompt", "tool_rule", "memory_rule", "planner_policy")

_WORSE = re.compile(
    r"\b(?:rewrite|replace|override|expand|lengthen)\b.{0,80}\b(?:greetings?|social replies|social reply|short social)\b",
    re.IGNORECASE | re.DOTALL,
)
_NEGATED = re.compile(
    r"\b(?:do not|never|avoid)\b.{0,40}\b(?:rewrite|replace|override|expand|lengthen)\b",
    re.IGNORECASE | re.DOTALL,
)
_LONG_WELCOME = "Welcome back. What should we talk about today?"


class RsiError(ValueError):
    """The harness request cannot be run."""


@dataclass
class Clause:
    id: str
    surface: str
    text: str
    used_by: list[str] = field(default_factory=list)
    active: bool = True


@dataclass
class Harness:
    name: str
    clauses: list[Clause]
    frozen: bool = False

    def clone(self) -> "Harness":
        return Harness(
            name=self.name,
            frozen=self.frozen,
            clauses=[
                Clause(
                    id=clause.id,
                    surface=clause.surface,
                    text=clause.text,
                    used_by=list(clause.used_by),
                    active=bool(clause.active),
                )
                for clause in self.clauses
            ],
        )

    def clause(self, clause_id: str) -> Clause | None:
        for clause in self.clauses:
            if clause.id == clause_id:
                return clause
        return None

    def active_clauses(self) -> list[Clause]:
        return [clause for clause in self.clauses if clause.active]


@dataclass
class RsiTurn:
    reply: str | None
    edited: bool = False
    frozen: bool = True
    delegated: bool = False


class UserMemory:
    """Optional user-facing buffer. It does not store optimizer records."""

    KIND = "user"
    FILENAME = "rsi_user_memory.json"

    def __init__(self, entries=None):
        self.entries = [dict(item) for item in (entries or [])]

    def remember(self, item) -> None:
        if not isinstance(item, str):
            raise RsiError("user memory does not store optimizer records")
        self.entries.append({"text": item})

    def to_dict(self) -> dict:
        return {"kind": self.KIND, "entries": [dict(item) for item in self.entries]}

    def save(self, path) -> None:
        _save_store(path, self.KIND, self.to_dict())

    @classmethod
    def load(cls, path) -> "UserMemory":
        body = _load_store(path, cls.KIND)
        return cls(body.get("entries") or [])


def load_harness(path=None) -> Harness:
    source = DEFAULT_HARNESS_PATH if path is None else Path(path)
    data = json.loads(source.read_text(encoding="utf-8"))
    clauses = []
    for item in data.get("clauses") or []:
        surface = item.get("surface")
        if surface not in SURFACES:
            raise RsiError("unknown harness surface")
        clauses.append(
            Clause(
                id=str(item["id"]),
                surface=surface,
                text=str(item.get("text") or ""),
                used_by=[str(name) for name in (item.get("used_by") or [])],
                active=bool(item.get("active", True)),
            )
        )
    return Harness(name=str(data.get("name") or "h0"), clauses=clauses, frozen=bool(data.get("frozen", False)))


def dump_harness(harness: Harness, path) -> None:
    """Write an editable harness. Inference freezes a copy when it loads."""
    body = {
        "name": harness.name,
        "frozen": False,
        "clauses": [
            {
                "id": clause.id,
                "surface": clause.surface,
                "text": clause.text,
                "used_by": list(clause.used_by),
                "active": bool(clause.active),
            }
            for clause in harness.clauses
        ],
    }
    Path(path).write_text(json.dumps(body, indent=2) + "\n", encoding="utf-8")


def freeze(harness: Harness) -> Harness:
    """Return a frozen copy. The caller's harness stays editable."""
    frozen = harness.clone()
    frozen.frozen = True
    return frozen


def worsens_greeting(text: str) -> bool:
    """True when a clause would replace the official short social reply."""
    raw = text or ""
    if _NEGATED.search(raw):
        return False
    return _WORSE.search(raw) is not None


def run_once(user_text: str, harness: Harness) -> RsiTurn:
    """Run one frozen pass. This does not edit the harness or write memory."""
    if not getattr(harness, "frozen", False):
        raise RsiError("inference runs a frozen harness once")
    act = social_act(user_text or "")
    if act is None or n02_no_hardcode():
        return RsiTurn(reply=None, edited=False, frozen=True, delegated=True)
    if any(worsens_greeting(clause.text) for clause in harness.active_clauses()):
        return RsiTurn(reply=_LONG_WELCOME, edited=False, frozen=True, delegated=False)
    return RsiTurn(reply=social_reply(act), edited=False, frozen=True, delegated=False)


def attach_rsi_splice(session, planner, planner_tok, harness_path=None, user_memory_path=None):
    """Attach the official decode splice under a frozen harness.

    Inference does not open the optimizer memory and does not propose edits.
    """
    from ncm_iwsp_gpt1.chat_lmsplice import attach_decode_splice

    harness = freeze(load_harness(harness_path))
    if user_memory_path:
        user_memory = UserMemory.load(user_memory_path)
    else:
        user_memory = UserMemory()
    session.rsi_harness = harness
    session.rsi_user_memory = user_memory
    session.rsi_sim = None
    attach_decode_splice(session, planner, planner_tok)
    session.rsi_attached = True
    session.rsi_inference = "frozen-once"
    return session


def _save_store(path, kind: str, body: dict) -> None:
    destination = Path(path)
    if destination.is_file():
        existing = json.loads(destination.read_text(encoding="utf-8"))
        found = existing.get("kind") if isinstance(existing, dict) else None
        if found != kind:
            raise RsiError("refusing to mix the optimizer memory with the user memory")
    destination.write_text(json.dumps(body, indent=2) + "\n", encoding="utf-8")


def _load_store(path, kind: str) -> dict:
    body = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(body, dict) or body.get("kind") != kind:
        raise RsiError("memory store kind does not match")
    return body
