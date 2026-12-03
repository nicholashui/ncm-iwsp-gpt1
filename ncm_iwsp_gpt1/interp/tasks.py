"""Small structured prompt/task set for the Phase-1 slice.

These are window tasks, not causal next-token prompts. Each item is padded
to the model context. The target is a token span inside that window. The
induction analogue is a repeated local pattern: NCM predicts same-layer
codes in parallel, so a transformer induction head is not the right object.
"""

from __future__ import annotations

from dataclasses import dataclass

import torch

from ncm_iwsp_gpt1.interp.metrics import as_float, logit_diff, token_logprob
from ncm_iwsp_gpt1.interp.windows import encode_text_window, find_span


@dataclass(frozen=True)
class TaskCase:
    name: str
    kind: str
    clean_text: str
    corrupted_text: str
    target_span: str
    contrast_span: str
    note: str


TASKS = [
    TaskCase(
        name="factual_capitals_france",
        kind="factual_recall",
        clean_text="The capital of France is Paris.",
        corrupted_text="The capital of France is Berlin.",
        target_span=" Paris",
        contrast_span=" Berlin",
        note="Factual recall inside a packed window. Contrast substitutes the capital.",
    ),
    TaskCase(
        name="local_repeated_token",
        kind="local_pattern",
        clean_text="red red red red red",
        corrupted_text="red red red red blue",
        target_span=" red",
        contrast_span=" blue",
        note="A local repeated-token pattern at the end of the window.",
    ),
    TaskCase(
        name="copy_alternation",
        kind="copy_analogue",
        clean_text="alpha beta alpha beta alpha beta",
        corrupted_text="alpha beta alpha beta alpha gamma",
        target_span=" beta",
        contrast_span=" gamma",
        note=(
            "Copy / alternation analogue. The model is not a causal LM, so this "
            "asks whether square-scale codes that cover the last cycle reconstruct "
            "the repeated token rather than a substituted one."
        ),
    ),
]


def materialize(model, case: TaskCase) -> dict:
    """Tokenize a case and locate the target / contrast spans in each window."""
    clean = encode_text_window(model.pretok, case.clean_text, model.context_length, device=model.device)
    corrupted = encode_text_window(
        model.pretok, case.corrupted_text, model.context_length, device=model.device
    )
    target_ids = model.pretok.encode(case.target_span)
    contrast_ids = model.pretok.encode(case.contrast_span)
    if not target_ids or not contrast_ids:
        raise ValueError(f"{case.name}: empty span encoding")
    clean_at = find_span(clean[0].tolist(), target_ids)
    corrupted_at = find_span(corrupted[0].tolist(), contrast_ids)
    if clean_at is None:
        raise ValueError(f"{case.name}: target span {case.target_span!r} not found in the clean window")
    if corrupted_at is None:
        raise ValueError(
            f"{case.name}: contrast span {case.contrast_span!r} not found in the corrupted window"
        )
    return {
        "case": case,
        "clean_ids": clean,
        "corrupted_ids": corrupted,
        "target_ids": target_ids,
        "contrast_ids": contrast_ids,
        "clean_position": int(clean_at),
        "corrupted_position": int(corrupted_at),
        "correct_id": int(target_ids[0]),
        "incorrect_id": int(contrast_ids[0]),
    }


def score_logits(logits: torch.Tensor, prepared: dict, position_key="clean_position") -> dict:
    position = int(prepared[position_key])
    correct = int(prepared["correct_id"])
    incorrect = int(prepared["incorrect_id"])
    diff = logit_diff(logits, position, correct, incorrect)
    return {
        "logit_diff": as_float(diff),
        "correct_logprob": as_float(token_logprob(logits, position, correct)),
        "incorrect_logprob": as_float(token_logprob(logits, position, incorrect)),
        "position": position,
        "correct_id": correct,
        "incorrect_id": incorrect,
    }
