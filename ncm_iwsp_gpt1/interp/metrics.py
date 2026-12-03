"""Metrics used by the Phase-1 workbench. Values are computed, not trained."""

from __future__ import annotations

import torch
import torch.nn.functional as F


def logit_diff(logits, position: int, correct_id: int, incorrect_id: int) -> torch.Tensor:
    """``correct - incorrect`` at one sequence position. Shape ``(batch,)``."""
    column = logits[:, int(position), :]
    return column[:, int(correct_id)] - column[:, int(incorrect_id)]


def token_logprob(logits, position: int, token_id: int) -> torch.Tensor:
    logp = F.log_softmax(logits[:, int(position), :], dim=-1)
    return logp[:, int(token_id)]


def cross_entropy(logits, targets, ignore_index: int | None = None) -> torch.Tensor:
    vocab = logits.shape[-1]
    flat_logits = logits.reshape(-1, vocab)
    flat_targets = targets.reshape(-1)
    kwargs = {}
    if ignore_index is not None:
        kwargs["ignore_index"] = int(ignore_index)
    return F.cross_entropy(flat_logits, flat_targets, reduction="mean", **kwargs)


def as_float(value) -> float:
    if torch.is_tensor(value):
        return float(value.detach().cpu().item()) if value.numel() == 1 else float(value.detach().cpu().mean())
    return float(value)
