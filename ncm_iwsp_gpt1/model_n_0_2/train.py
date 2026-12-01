"""Train a LoRA on a planner copy with custom GRPO.

The frozen generator is never an optimizer parameter. A real run reads a
local planner directory and writes a new ``model-n-0.2-planner-grpo``
directory. It does not download weights, upload to Hugging Face, or edit
Model N 0.1 artifacts.

``--dry-plan`` describes the job. A later training process also passes
``--confirm``. This module does not start that process by import.
"""

from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from pathlib import Path

import torch

from ncm_iwsp_gpt1.infini_llama import OFFICIAL_TINYLLAMA_SHA256
from ncm_iwsp_gpt1.model_n_0_2.grpo import rejection_nll, sequence_logprobs
from ncm_iwsp_gpt1.model_n_0_2.grpo import grpo_token_loss
from ncm_iwsp_gpt1.model_n_0_2.lora import (
    assert_lora_only,
    freeze_module,
    install_lora,
    lora_state_dict,
    trainable_lora_parameters,
)
from ncm_iwsp_gpt1.model_n_0_2.prompts import (
    PlannerGrpoError,
    load_reward_prompts,
    refuse_reward_source,
)
from ncm_iwsp_gpt1.model_n_0_2.rewards import score_visible_reply
from ncm_iwsp_gpt1.model_n_0_2.rollout import LOGPROB_HOOK, rollout_group

OUTPUT_DIR_NAME = "model-n-0.2-planner-grpo"
DEFAULT_LORA_TARGETS = ("q_proj", "k_proj", "v_proj", "o_proj", "lm_head")
RELEASE = "Model N 0.2"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def assert_output_is_safe(source: Path | None, out_dir: Path, forbidden_sha: str = OFFICIAL_TINYLLAMA_SHA256) -> None:
    """Keep adapter writes off the source planner and off the official weight file."""
    destination = Path(out_dir).resolve()
    refuse_reward_source(str(destination))
    if source is not None:
        origin = Path(source).resolve()
        refuse_reward_source(str(origin))
        if destination == origin or origin in destination.parents or destination in origin.parents:
            raise PlannerGrpoError(
                "refusing to write planner-LoRA outputs into the source planner directory (%s). "
                "Official TinyLlama weights stay read-only." % origin
            )
    if not destination.exists():
        return
    for path in destination.rglob("*"):
        if not path.is_file():
            continue
        if path.name not in {"model.safetensors", "pytorch_model.bin"}:
            continue
        if sha256_file(path) == str(forbidden_sha):
            raise PlannerGrpoError(
                "refusing to overwrite official TinyLlama weights at %s" % path
            )


def describe_planner_grpo(options: dict | None = None) -> dict:
    """JSON plan. Does not load weights and does not step."""
    options = dict(options or {})
    prompts_path = options.get("prompts_path")
    if prompts_path:
        refuse_reward_source(str(prompts_path))
    out_dir = options.get("out_dir") or OUTPUT_DIR_NAME
    source = options.get("source")
    assert_output_is_safe(Path(source) if source else None, Path(out_dir))
    prompts = load_reward_prompts(prompts_path)
    return {
        "model_release": RELEASE,
        "system": "NCM-iWSP-GPT1",
        "method": "custom-grpo",
        "art_dependency": False,
        "trains_generator": False,
        "trains_planner_lora_copy": True,
        "logprob_hook": LOGPROB_HOOK,
        "logprob_note": (
            "Rewards are scored on the visible reply after splice and slice_reply. "
            "Logprobs are teacher-forced on the planner-tokenizer encoding of that "
            "same string. Raw planner-token logprobs are not the target when reply "
            "policy or the splice changes the text. Substituted rows are masked "
            "unless train_on_policy_substitutions is set. Official chat has no "
            "ssunroll symbol; the path is plan_post_prefix_tokens, splice_decoded_ids, "
            "and slice_reply."
        ),
        "rejection_warmup_steps": int(options.get("rejection_warmup_steps") or 0),
        "rejection_threshold": float(options.get("rejection_threshold") if options.get("rejection_threshold") is not None else 0.5),
        "group_size": int(options.get("group_size") or 4),
        "max_steps": int(options.get("max_steps") or 50),
        "planner_temperature": float(options.get("temperature") if options.get("temperature") is not None else 0.7),
        "clip_eps": float(options.get("clip_eps") or 0.2),
        "beta": float(options.get("beta") if options.get("beta") is not None else 0.04),
        "lora_rank": int(options.get("lora_rank") or 8),
        "lora_alpha": float(options.get("lora_alpha") or 16),
        "prompts": prompts,
        "prompt_ids": [item["id"] for item in prompts],
        "out_dir": str(out_dir),
        "source": None if source is None else str(source),
        "never_touch": [
            "MODEL_NAME stays Model N 0.1",
            "scripts/official_chat.sh",
            "ncm_iwsp_gpt1/splice_lm.py",
            "frozen generator, tokenizer, and prefix head",
            "official TinyLlama model.safetensors " + OFFICIAL_TINYLLAMA_SHA256,
            "qa.md, thinking-qa.md, and tool-use-qa.md",
            "Hugging Face uploads and official deploy paths",
            "nicholashui/ncm-gpt1",
        ],
    }


def apply_update(
    planner,
    trajectories: list[dict],
    *,
    generator=None,
    kind: str = "grpo",
    lr: float = 1e-4,
    clip_eps: float = 0.2,
    beta: float = 0.04,
    rejection_threshold: float = 0.5,
) -> dict:
    """One optimizer step on LoRA parameters. ``kind`` is ``grpo`` or ``rejection``."""
    if generator is not None:
        freeze_module(generator)
    parameters = trainable_lora_parameters(planner)
    assert_lora_only(parameters, generator)
    loss = _loss(
        planner,
        trajectories,
        kind=kind,
        clip_eps=clip_eps,
        beta=beta,
        rejection_threshold=rejection_threshold,
    )
    optimizer = torch.optim.AdamW(parameters, lr=float(lr))
    optimizer.zero_grad(set_to_none=True)
    loss.backward()
    optimizer.step()
    return {"kind": str(kind), "loss": float(loss.detach().cpu())}


def run_planner_grpo(
    *,
    out_dir,
    confirm: bool = False,
    dry_plan: bool = False,
    source=None,
    planner=None,
    planner_tokenizer=None,
    pretok=None,
    reference_planner=None,
    generator=None,
    prompts=None,
    prompts_path=None,
    reward_fn=None,
    decoded_ids=None,
    window_fn=None,
    seq_len: int = 128,
    group_size: int = 4,
    max_steps: int = 50,
    temperature: float = 0.7,
    lr: float = 1e-4,
    clip_eps: float = 0.2,
    beta: float = 0.04,
    lora_rank: int = 8,
    lora_alpha: float = 16.0,
    lora_targets: tuple[str, ...] | list[str] | None = None,
    rejection_warmup_steps: int = 0,
    rejection_threshold: float = 0.5,
    train_on_policy_substitutions: bool = False,
    plan_horizon: int | None = None,
    seed: int = 0,
) -> dict:
    """Dry-plan, or train an injected tiny planner, or load a local planner copy.

    Passing a ``planner`` skips the local load. That is the CPU fixture path.
    The loader uses ``local_files_only`` and does not download.
    """
    plan = describe_planner_grpo(
        {
            "out_dir": out_dir,
            "source": source,
            "prompts_path": prompts_path,
            "group_size": group_size,
            "max_steps": max_steps,
            "temperature": temperature,
            "clip_eps": clip_eps,
            "beta": beta,
            "lora_rank": lora_rank,
            "lora_alpha": lora_alpha,
            "rejection_warmup_steps": rejection_warmup_steps,
            "rejection_threshold": rejection_threshold,
        }
    )
    if dry_plan:
        plan["dry_plan"] = True
        return plan
    if not confirm:
        raise PlannerGrpoError(
            "Pass confirm after checking that the output directory is a new Model N 0.2 path. "
            "This command does not modify Model N 0.1 and does not publish weights."
        )
    if int(group_size) < 2:
        raise PlannerGrpoError("GRPO needs a group of at least 2 spliced replies")
    destination = Path(out_dir)
    assert_output_is_safe(Path(source) if source else None, destination)
    destination.mkdir(parents=True, exist_ok=True)
    prompts = list(prompts) if prompts is not None else load_reward_prompts(prompts_path)
    if planner is None:
        planner, planner_tokenizer = load_local_planner(source)
    if pretok is None:
        pretok = planner_tokenizer
    if planner_tokenizer is None or pretok is None:
        raise PlannerGrpoError("a planner tokenizer and the official pretok are required")
    generator_before = _snapshot(generator) if generator is not None else None
    if reference_planner is None:
        reference_planner = deepcopy(planner)
    freeze_module(reference_planner)
    freeze_module(planner)
    if generator is not None:
        freeze_module(generator)
    targets = tuple(lora_targets) if lora_targets is not None else DEFAULT_LORA_TARGETS
    wrapped = install_lora(planner, targets, int(lora_rank), float(lora_alpha))
    reward = reward_fn or score_visible_reply
    updates = []
    for step in range(int(max_steps)):
        batch = []
        for prompt_index, prompt in enumerate(prompts):
            if window_fn is not None:
                canvas = window_fn(prompt)
            elif decoded_ids is not None:
                canvas = decoded_ids
            else:
                canvas = torch.full((int(seq_len),), int(pretok.pad_token_id), dtype=torch.long)
            batch.extend(
                rollout_group(
                    group_size=int(group_size),
                    base_seed=int(seed) + step * 1000 + prompt_index * 17,
                    planner=planner,
                    reference_planner=reference_planner,
                    planner_tokenizer=planner_tokenizer,
                    pretok=pretok,
                    user_text=prompt["user"],
                    prompt_record=prompt,
                    decoded_ids=canvas,
                    reward_fn=reward,
                    temperature=float(temperature),
                    train_on_policy_substitutions=bool(train_on_policy_substitutions),
                    plan_horizon=plan_horizon,
                    seq_len=int(seq_len),
                )
            )
        kind = "rejection" if step < int(rejection_warmup_steps) else "grpo"
        updates.append(
            apply_update(
                planner,
                batch,
                generator=generator,
                kind=kind,
                lr=float(lr),
                clip_eps=float(clip_eps),
                beta=float(beta),
                rejection_threshold=float(rejection_threshold),
            )
        )
        updates[-1]["step"] = step
    adapter = lora_state_dict(planner)
    adapter_path = destination / "adapter.pt"
    torch.save(
        {
            "format": "ncm-iwsp-gpt1-model-n-0.2-planner-lora",
            "model_release": RELEASE,
            "logprob_hook": LOGPROB_HOOK,
            "wrapped": wrapped,
            "lora": adapter,
        },
        adapter_path,
    )
    generator_changed = False
    if generator is not None:
        generator_changed = not _same_snapshot(generator, generator_before)
        if generator_changed:
            raise PlannerGrpoError("frozen generator weights changed during planner GRPO")
    report = {
        "model_release": RELEASE,
        "method": "custom-grpo",
        "logprob_hook": LOGPROB_HOOK,
        "trains_generator": False,
        "generator_changed": generator_changed,
        "wrapped": wrapped,
        "updates": updates,
        "adapter": str(adapter_path),
        "prompt_ids": [item["id"] for item in prompts],
        "art_dependency": False,
        "generator_window": "caller-supplied" if (decoded_ids is not None or window_fn is not None) else "blank",
    }
    (destination / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def load_local_planner(source):
    """Read a local planner directory. Does not download and does not write the source."""
    if not source:
        raise PlannerGrpoError(
            "a real run needs source set to a local copy of the TinyLlama planner. "
            "This command does not download weights."
        )
    origin = Path(source)
    if not origin.is_dir():
        raise PlannerGrpoError("planner source is not a local directory: %s" % origin)
    try:
        from transformers import AutoModelForCausalLM, AutoTokenizer
    except ImportError as exc:
        raise PlannerGrpoError("transformers is required to load a local planner copy") from exc
    tokenizer = AutoTokenizer.from_pretrained(str(origin), local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(str(origin), local_files_only=True)
    model.eval()
    freeze_module(model)
    return model, tokenizer


def _loss(planner, trajectories, *, kind, clip_eps, beta, rejection_threshold) -> torch.Tensor:
    losses = []
    for row in trajectories:
        if not row.get("loss_mask"):
            continue
        if kind == "rejection" and float(row["reward"]) < float(rejection_threshold):
            continue
        new_logprobs = sequence_logprobs(
            planner,
            row["prompt_token_ids"],
            row["loss_token_ids"],
            row["banned_ids"],
            with_grad=True,
        )
        if new_logprobs.numel() == 0:
            continue
        if kind == "rejection":
            losses.append(rejection_nll(new_logprobs))
            continue
        old = row["old_logprobs"].to(device=new_logprobs.device, dtype=new_logprobs.dtype)
        ref = row["ref_logprobs"].to(device=new_logprobs.device, dtype=new_logprobs.dtype)
        losses.append(
            grpo_token_loss(
                new_logprobs,
                old,
                ref,
                float(row["advantage"]),
                clip_eps=clip_eps,
                beta=beta,
            )
        )
    parameters = trainable_lora_parameters(planner)
    if not losses:
        return sum((param * 0).sum() for param in parameters)
    return torch.stack(losses).mean()


def _snapshot(module):
    return {name: param.detach().cpu().clone() for name, param in module.named_parameters()}


def _same_snapshot(module, snapshot) -> bool:
    for name, param in module.named_parameters():
        if not torch.equal(param.detach().cpu(), snapshot[name]):
            return False
    return True
