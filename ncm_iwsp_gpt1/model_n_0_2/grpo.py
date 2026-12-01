"""Custom group-relative policy optimization on spliced-reply logprobs.

The loss is the usual clipped surrogate plus a token-level KL toward a
frozen reference copy of the planner. Advantages come from rewards on the
visible reply. No third-party RL library is the training layer.
"""

from __future__ import annotations

import torch
import torch.nn.functional as F

from ncm_iwsp_gpt1.model_n_0_2.prompts import PlannerGrpoError

_LOG_RATIO_LIMIT = 20.0


def group_advantages(rewards, eps: float = 1e-8) -> torch.Tensor:
    """Zero-mean group advantage. A tied group, or a single sample, is zero.

    The scale is the population standard deviation. GRPO needs at least two
    rewards before a nonzero advantage exists.
    """
    values = torch.as_tensor(list(rewards), dtype=torch.float32)
    if values.numel() == 0:
        return values
    centered = values - values.mean()
    if values.numel() < 2:
        return torch.zeros_like(centered)
    std = values.std(unbiased=False)
    if float(std) <= float(eps):
        return torch.zeros_like(centered)
    return centered / (std + float(eps))


def grpo_token_loss(
    new_logprobs: torch.Tensor,
    old_logprobs: torch.Tensor,
    ref_logprobs: torch.Tensor,
    advantage: float,
    token_mask: torch.Tensor | None = None,
    clip_eps: float = 0.2,
    beta: float = 0.04,
) -> torch.Tensor:
    """One sequence. ``advantage`` is the group-relative reward, shared by tokens."""
    if new_logprobs.shape != old_logprobs.shape or new_logprobs.shape != ref_logprobs.shape:
        raise PlannerGrpoError("GRPO logprob rows must describe the same spliced tokens")
    log_ratio = (new_logprobs - old_logprobs).clamp(-_LOG_RATIO_LIMIT, _LOG_RATIO_LIMIT)
    ratio = torch.exp(log_ratio)
    adv = new_logprobs.new_tensor(float(advantage))
    unclipped = ratio * adv
    clipped_ratio = torch.clamp(ratio, 1.0 - float(clip_eps), 1.0 + float(clip_eps))
    policy = -torch.minimum(unclipped, clipped_ratio * adv)
    delta = (ref_logprobs - new_logprobs).clamp(-_LOG_RATIO_LIMIT, _LOG_RATIO_LIMIT)
    kl = torch.exp(delta) - delta - 1.0
    per_token = policy + float(beta) * kl
    if token_mask is None:
        token_mask = torch.ones_like(per_token)
    mask = token_mask.to(dtype=per_token.dtype)
    denom = mask.sum().clamp_min(1.0)
    return (per_token * mask).sum() / denom


def rejection_nll(new_logprobs: torch.Tensor, token_mask: torch.Tensor | None = None) -> torch.Tensor:
    """Negative log-likelihood of one accepted spliced reply."""
    if token_mask is None:
        token_mask = torch.ones_like(new_logprobs)
    mask = token_mask.to(dtype=new_logprobs.dtype)
    denom = mask.sum().clamp_min(1.0)
    return -(new_logprobs * mask).sum() / denom


def sequence_logprobs(model, prompt_ids, completion_ids, banned_ids, *, with_grad: bool) -> torch.Tensor:
    """Teacher-forced logprobs of ``completion_ids`` given ``prompt_ids``.

    ``completion_ids`` are the planner-tokenizer ids of the spliced visible
    reply. The banned-id mask matches the official planner sampler, which
    sets those logits to a large negative value before the softmax.
    """
    completion = [int(token) for token in completion_ids]
    prompt = [int(token) for token in prompt_ids]
    if not completion:
        return torch.zeros(0)
    if not prompt:
        raise PlannerGrpoError(
            "splice logprobs need the planner prompt that conditioned the visible reply"
        )
    device = next(model.parameters()).device
    context = prompt + completion[:-1]
    tokens = torch.tensor([context], dtype=torch.long, device=device)

    def _forward() -> torch.Tensor:
        out = model(tokens)
        logits = out.logits if hasattr(out, "logits") else out
        start = len(prompt) - 1
        chosen = logits[0, start : start + len(completion)].float().clone()
        vocab = int(chosen.shape[-1])
        for tid in banned_ids:
            index = int(tid)
            if 0 <= index < vocab:
                chosen[:, index] = -1e9
        logp = F.log_softmax(chosen, dim=-1)
        index = torch.tensor(completion, dtype=torch.long, device=device)
        return logp.gather(1, index.unsqueeze(1)).squeeze(1)

    if with_grad:
        return _forward()
    with torch.no_grad():
        return _forward().detach()
