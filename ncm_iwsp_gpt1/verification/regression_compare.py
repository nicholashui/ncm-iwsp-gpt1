"""Compare protected regression cases against fresh evidence. Evaluation-only.

Previous PASS labels are not copied forward as fresh evidence.
"""
from __future__ import annotations

from ncm_iwsp_gpt1.verification.promotion_gate import (
    PROTECTED_REGRESSION_CASES,
    PromotionCase,
    PromotionEvidence,
    eligible_for_promotion,
)


def compare_protected(fresh_by_case: dict) -> dict:
    """Return one row per protected case from fresh evidence only."""
    report = {}
    fresh = fresh_by_case or {}
    for case_id in PROTECTED_REGRESSION_CASES:
        item = fresh.get(case_id)
        if not isinstance(item, dict):
            report[case_id] = {
                "eligible": False,
                "reason": "fresh_evidence_missing",
            }
            continue
        if item.get("copied_previous_pass"):
            report[case_id] = {
                "eligible": False,
                "reason": "previous_pass_is_not_fresh_evidence",
            }
            continue
        case = PromotionCase(
            case_id=case_id,
            required_properties=tuple(item.get("required_properties") or ()),
            requires_visible_reply=bool(item.get("requires_visible_reply", True)),
        )
        evidence = PromotionEvidence(
            input_verified=bool(item.get("input_verified", False)),
            setup_verified=bool(item.get("setup_verified", False)),
            execution_path_verified=bool(item.get("execution_path_verified", False)),
            artifacts_unchanged=bool(item.get("artifacts_unchanged", False)),
            observations=dict(item.get("observations") or {}),
            genuine_visible_reply=bool(item.get("genuine_visible_reply", False)),
            review_approved=bool(item.get("review_approved", False)),
            source_revision=str(item.get("source_revision") or ""),
        )
        ok = eligible_for_promotion(case, evidence)
        report[case_id] = {
            "eligible": bool(ok),
            "reason": "fresh_evidence_eligible" if ok else "fresh_evidence_not_eligible",
        }
    return report
