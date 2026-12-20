"""LoRA on a copy of the planner. The wrapped base weights stay frozen."""

from __future__ import annotations

import math

import torch
import torch.nn as nn
import torch.nn.functional as F

from ncm_iwsp_gpt1.model_n_0_2.prompts import PlannerGrpoError


class LoRALinear(nn.Module):
    """Frozen linear map plus a low-rank residual that starts at zero.

    ``B`` is initialized to zero, so the wrapped module matches the base
    planner at step 0. Only ``lora_A`` and ``lora_B`` train.
    """

    def __init__(self, base: nn.Linear, rank: int, alpha: float):
        super().__init__()
        if not isinstance(base, nn.Linear):
            raise PlannerGrpoError("LoRA wraps an nn.Linear planner projection")
        if int(rank) < 1:
            raise PlannerGrpoError("LoRA rank must be positive")
        self.base = base
        for param in self.base.parameters():
            param.requires_grad = False
        self.rank = int(rank)
        self.scale = float(alpha) / float(self.rank)
        self.lora_A = nn.Parameter(torch.zeros(self.rank, base.in_features))
        self.lora_B = nn.Parameter(torch.zeros(base.out_features, self.rank))
        nn.init.kaiming_uniform_(self.lora_A, a=math.sqrt(5))
        nn.init.zeros_(self.lora_B)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        base_out = F.linear(x, self.base.weight, self.base.bias)
        low_rank = (x @ self.lora_A.transpose(0, 1)) @ self.lora_B.transpose(0, 1)
        return base_out + low_rank * self.scale


def freeze_module(module: nn.Module) -> None:
    """Stop every parameter in ``module`` from training."""
    module.eval()
    for param in module.parameters():
        param.requires_grad = False


def install_lora(model: nn.Module, names: tuple[str, ...] | list[str], rank: int, alpha: float) -> list[str]:
    """Wrap named linear leaves. Returns the dotted names that were wrapped."""
    wanted = {str(name) for name in names}
    targets = []
    seen_wanted = False
    for module_name, module in model.named_modules():
        if not module_name:
            continue
        leaf = module_name.split(".")[-1]
        if leaf not in wanted:
            continue
        if isinstance(module, (nn.Linear, LoRALinear)):
            seen_wanted = True
            targets.append(module_name)
    if not targets:
        raise PlannerGrpoError(
            "no Linear modules named %s on this planner copy" % (sorted(wanted),)
        )
    wrapped = []
    for module_name in targets:
        parent, leaf = _parent_and_leaf(model, module_name)
        current = getattr(parent, leaf)
        if isinstance(current, LoRALinear):
            continue
        if not isinstance(current, nn.Linear):
            continue
        setattr(parent, leaf, LoRALinear(current, rank, alpha))
        wrapped.append(module_name)
    if not wrapped:
        if seen_wanted:
            raise PlannerGrpoError("LoRA targets were already wrapped")
        raise PlannerGrpoError(
            "no Linear modules named %s on this planner copy" % (sorted(wanted),)
        )
    return wrapped


def trainable_lora_parameters(model: nn.Module) -> list[nn.Parameter]:
    return [param for param in model.parameters() if param.requires_grad]


def lora_state_dict(model: nn.Module) -> dict[str, torch.Tensor]:
    """Adapter tensors only. This is not a full planner checkpoint."""
    state = {}
    for name, module in model.named_modules():
        if isinstance(module, LoRALinear):
            state[name + ".lora_A"] = module.lora_A.detach().cpu().clone()
            state[name + ".lora_B"] = module.lora_B.detach().cpu().clone()
    if not state:
        raise PlannerGrpoError("planner copy has no LoRA adapters to save")
    return state


def assert_lora_only(parameters: list[nn.Parameter], generator: nn.Module | None = None) -> None:
    """The optimizer may see LoRA tensors and must not see the generator."""
    if not parameters:
        raise PlannerGrpoError("planner LoRA has no trainable parameters")
    if generator is None:
        return
    blocked = {id(param) for param in generator.parameters()}
    for param in parameters:
        if id(param) in blocked:
            raise PlannerGrpoError(
                "refusing to train the frozen generator. GRPO updates a LoRA on a planner copy only."
            )


def _parent_and_leaf(model: nn.Module, dotted: str):
    parent = model
    parts = dotted.split(".")
    for part in parts[:-1]:
        parent = getattr(parent, part)
    return parent, parts[-1]
