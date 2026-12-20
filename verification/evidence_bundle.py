"""Evidence bundle for one proposed promotion. Evaluation-only.

Required properties and case information must never enter runtime generation.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class EvidenceBundle:
    case_specification_hash: str = ""
    prompt_or_operation_provenance: str = ""
    history_and_setup: str = ""
    library_identity: str = ""
    flags: str = ""
    selected_skill: str = ""
    execution_events: tuple = ()
    visible_response: str = ""
    observations: dict = field(default_factory=dict)
    negative_observations: dict = field(default_factory=dict)
    artifacts_unchanged: bool = False
    source_revision: str = ""
    review_decision: str = ""
    input_verified: bool = False
    setup_verified: bool = False
    execution_path_verified: bool = False
    genuine_visible_reply: bool = False
    review_approved: bool = False


_REQUIRED_TEXT = (
    "case_specification_hash",
    "prompt_or_operation_provenance",
    "library_identity",
    "source_revision",
)


def missing_evidence_fields(bundle: EvidenceBundle) -> tuple[str, ...]:
    missing = []
    for name in _REQUIRED_TEXT:
        if not str(getattr(bundle, name, "") or "").strip():
            missing.append(name)
    return tuple(missing)


def bundle_complete(bundle: EvidenceBundle) -> bool:
    return not missing_evidence_fields(bundle)
