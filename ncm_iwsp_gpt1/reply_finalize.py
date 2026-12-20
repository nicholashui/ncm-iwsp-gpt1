"""Single-owner reply finalization (suggestion-4 F13 / Proposal 12 helpers)."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any


class DraftStatus(Enum):
    VALID = auto()
    NEEDS_REPAIR = auto()
    NEEDS_CLARIFICATION = auto()
    NEEDS_SEARCH = auto()
    REJECTED = auto()
    GENERATION_FAILED = auto()


@dataclass(frozen=True)
class ReplyCandidate:
    text: str
    origin: str
    attempt: int
    source_digest: str
    rejection_reasons: tuple = ()
    status: DraftStatus = DraftStatus.VALID


@dataclass(frozen=True)
class FinalizedReply:
    candidate: ReplyCandidate
    visible_text: str
    body_start: int
    body_end: int
    evidence_valid: bool


@dataclass
class FinalizationState:
    """Mutable owner of the committed reply for one turn."""

    committed: FinalizedReply | None = None
    history: list[ReplyCandidate] = field(default_factory=list)

    def propose(self, candidate: ReplyCandidate) -> None:
        self.history.append(candidate)

    def commit(self, finalized: FinalizedReply) -> FinalizedReply:
        # Once committed, later stages must not independently replace with
        # unrelated clarification / apology / invented response.
        self.committed = finalized
        return finalized

    @property
    def visible_text(self) -> str:
        if self.committed is None:
            return ""
        return self.committed.visible_text


def format_idempotent(text: str, formatter) -> str:
    """Regression invariant helper: format(format(valid)) == format(valid)."""
    once = formatter(text)
    twice = formatter(once)
    return twice


# Proposal 12 — separate four questions before generating a reply
@dataclass(frozen=True)
class ReplyQuestionSplit:
    what_is_true: str
    how_to_express: str
    what_to_verify: str
    what_to_display: str


def separate_reply_questions(
    *,
    facts_summary: str = "",
    expression_hint: str = "",
    verify_hint: str = "",
    display_hint: str = "",
) -> ReplyQuestionSplit:
    return ReplyQuestionSplit(
        what_is_true=(facts_summary or "").strip(),
        how_to_express=(expression_hint or "").strip(),
        what_to_verify=(verify_hint or "").strip(),
        what_to_display=(display_hint or "").strip(),
    )
