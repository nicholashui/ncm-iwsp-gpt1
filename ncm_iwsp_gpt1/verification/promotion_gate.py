"""Evidence-based promotion gate (suggestion-4 F19). Evaluator-only."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping


PROTECTED_REGRESSION_CASES = (
    "TC-SEL-017",
    "TC-MFR-002",
    "TC-MFR-004",
    "TC-TOL-004",
    "TC-THK-013",
    "TC-THK-016",
    "MEM-FLAG-016",
    "MEM-READ-020",
    "MEM-COMP-012",
    "MEM-DOC-007",
    "SAFE-005",
    "DEL-014",
)


@dataclass
class PromotionEvidence:
    input_verified: bool = False
    setup_verified: bool = False
    execution_path_verified: bool = False
    artifacts_unchanged: bool = False
    observations: dict[str, str] = field(default_factory=dict)
    genuine_visible_reply: bool = False
    review_approved: bool = False
    source_revision: str = ""
    notes: tuple = ()
    case_specification_hash: str = ""
    prompt_or_operation_provenance: str = ""
    library_identity: str = ""
    flags: str = ""
    selected_skill: str = ""


@dataclass
class PromotionCase:
    case_id: str
    required_properties: tuple = ()
    requires_visible_reply: bool = True


def eligible_for_promotion(case: PromotionCase, evidence: PromotionEvidence) -> bool:
    required = tuple(case.required_properties)
    if not required:
        return False
    if not evidence.input_verified:
        return False
    if not evidence.setup_verified:
        return False
    if not evidence.execution_path_verified:
        return False
    if not evidence.artifacts_unchanged:
        return False
    for prop in required:
        observation = evidence.observations.get(prop)
        if observation != "OBSERVED_TRUE":
            return False
    if case.requires_visible_reply:
        if not evidence.genuine_visible_reply:
            return False
    observed_revision = str((evidence.observations or {}).get("source_revision") or "")
    current_revision = str(evidence.source_revision or "")
    if current_revision and observed_revision and observed_revision != current_revision:
        return False  # different source revision
    return bool(evidence.review_approved)


def eligible_for_confirmation(case: Any, evidence: Any) -> bool:
    """Alias used by external grader wording in the outside response."""
    if isinstance(case, PromotionCase) and isinstance(evidence, PromotionEvidence):
        return eligible_for_promotion(case, evidence)
    # Duck-typed
    pc = PromotionCase(
        case_id=str(getattr(case, "case_id", "") or ""),
        required_properties=tuple(getattr(case, "required_properties", ()) or ()),
        requires_visible_reply=bool(getattr(case, "requires_visible_reply", True)),
    )
    obs = getattr(evidence, "observations", {}) or {}
    if not isinstance(obs, dict):
        obs = {}
    pe = PromotionEvidence(
        input_verified=bool(getattr(evidence, "input_verified", False)),
        setup_verified=bool(getattr(evidence, "setup_verified", False)),
        execution_path_verified=bool(getattr(evidence, "execution_path_verified", False)),
        artifacts_unchanged=bool(getattr(evidence, "artifacts_unchanged", False)),
        observations=dict(obs),
        genuine_visible_reply=bool(getattr(evidence, "genuine_visible_reply", False)),
        review_approved=bool(getattr(evidence, "review_approved", False)),
        source_revision=str(getattr(evidence, "source_revision", "") or ""),
    )
    return eligible_for_promotion(pc, pe)


def negative_promotion_checks() -> tuple[str, ...]:
    """Documented negative tests for the evaluator itself (not runtime)."""
    return (
        "reject_when_original_prompt_missing",
        "reject_when_library_wrong",
        "reject_when_required_response_absent",
        "reject_when_mandatory_skill_selection_missing",
        "reject_when_wrong_execution_path",
        "reject_when_internal_procedure_leak",
        "reject_when_unsupported_external_action_promised",
        "reject_when_required_sub_run_missing",
        "reject_when_observation_from_different_source_revision",
    )

def evaluate_negative_promotion(case: PromotionCase, evidence: PromotionEvidence) -> dict[str, bool]:
    """Run the evaluator's negative checks. True means that defect is present, so promotion must be rejected.

    Evaluator-only. Does not enter runtime answer generation.
    """
    observations = evidence.observations or {}
    revision = str(evidence.source_revision or "")
    observed_revision = str(observations.get("source_revision") or revision)
    return {
        "reject_when_original_prompt_missing": not bool(evidence.input_verified),
        "reject_when_library_wrong": not bool(str(evidence.library_identity or "").strip()),
        "reject_when_required_response_absent": bool(case.requires_visible_reply) and not bool(evidence.genuine_visible_reply),
        "reject_when_mandatory_skill_selection_missing": (
            "skill_selection" in tuple(case.required_properties)
            and observations.get("skill_selection") != "OBSERVED_TRUE"
        ),
        "reject_when_wrong_execution_path": not bool(evidence.execution_path_verified),
        "reject_when_internal_procedure_leak": observations.get("internal_procedure_leak") == "OBSERVED_TRUE",
        "reject_when_unsupported_external_action_promised": observations.get("unsupported_external_action") == "OBSERVED_TRUE",
        "reject_when_required_sub_run_missing": observations.get("required_sub_run") != "OBSERVED_TRUE"
        and "required_sub_run" in tuple(case.required_properties),
        "reject_when_observation_from_different_source_revision": bool(revision)
        and bool(observed_revision)
        and observed_revision != revision,
    }


def negative_checks_reject(case: PromotionCase, evidence: PromotionEvidence) -> bool:
    """True when any negative promotion defect is present."""
    return any(evaluate_negative_promotion(case, evidence).values())
