"""Execution unit descriptors for evaluation-only compilation (F10)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ExecutionUnit:
    unit_id: str
    kind: str
    prompt: str = ""
    operation: str = ""
    requires_fresh_session: bool = False
    library_override: str = ""
    forbidden: bool = False
    notes: tuple = ()
