"""Experimental context-aware decoding (Decision N2).

z_context = planner logits with runtime capability facts
z_base    = planner logits without those additional facts
z_adjusted = z_context + alpha * (z_context - z_base)
Select argmax(z_adjusted). Capability facts only — not canned reply sentences.
No retraining. Does not overwrite latest.pt.

Paths that require the original unmodified greedy sampler (TC-THK-013 class)
must keep use_cad=False / plain _draw_planner_id.
"""
from __future__ import annotations

from typing import Any

# Experimental default recorded for N2. Not a frozen contract.
CAD_ALPHA = 0.5


def adjust_logits(z_context, z_base, alpha: float = CAD_ALPHA):
    """Return z_context + alpha * (z_context - z_base)."""
    return z_context + float(alpha) * (z_context - z_base)


def draw_adjusted_id(z_context, z_base=None, *, alpha: float = CAD_ALPHA, temperature: float = 0.0) -> int:
    """Argmax over adjusted logits when z_base is provided; else plain argmax/sample."""
    import torch

    last = z_context
    if z_base is not None:
        last = adjust_logits(z_context, z_base, alpha=alpha)
    if temperature is None or float(temperature) <= 0:
        return int(last[0].argmax().item()) if last.dim() > 1 else int(last.argmax().item())
    flat = last / float(temperature)
    if flat.dim() == 1:
        flat = flat.unsqueeze(0)
    draw = torch.multinomial(torch.softmax(flat, dim=-1), num_samples=1)
    return int(draw[0].item())


def cad_enabled(planner: Any) -> bool:
    """True when the caller attached CAD state and did not request the plain sampler."""
    if planner is None:
        return False
    if bool(getattr(planner, "_n02_require_plain_greedy", False)):
        return False
    if bool(getattr(planner, "_n02_use_cad", False)):
        return True
    return False


def record_cad_config(planner: Any, *, alpha: float = CAD_ALPHA, enabled: bool = True) -> None:
    if planner is None:
        return
    try:
        planner._n02_cad_alpha = float(alpha)
        planner._n02_use_cad = bool(enabled)
        planner._n02_cad_note = (
            f"CAD alpha={float(alpha)}; z_adjusted=z_context+alpha*(z_context-z_base); "
            "plain greedy retained when _n02_require_plain_greedy is set"
        )
    except Exception:
        pass
