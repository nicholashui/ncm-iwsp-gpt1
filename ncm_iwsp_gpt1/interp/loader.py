"""Load a hooked NCM-iWSP-GPT1 / Model N 0.2 pair from a YAML config.

Weights are optional. The smoke path instantiates the runnable config with a
seeded random init so tests run without a checkpoint. A later run can point
``checkpoint``, or the split ``tokenizer`` / ``generator`` / ``finetune``
paths, at a converted iWSP file using the same loader as ``chat.py``.

This does not load official Model N 0.1 chat artifacts unless the caller
passes those paths explicitly. It does not download weights.
"""

from __future__ import annotations

from pathlib import Path

import torch
import yaml

from ncm_iwsp_gpt1.build import build_models, lock_for_eval
from ncm_iwsp_gpt1.chat import ChatError, prepare_weights
from ncm_iwsp_gpt1.config import load_config
from ncm_iwsp_gpt1.device import resolve_device
from ncm_iwsp_gpt1.interp.hooks import hook_points_from_spec


REPO_ROOT = Path(__file__).resolve().parents[2]


class HookedNCM:
    """VQ-VAE + coarse-to-fine generator with a named hook catalog."""

    def __init__(self, pretok, vqvae, generator, cfg: dict, device, source: dict):
        self.pretok = pretok
        self.vqvae = vqvae
        self.generator = generator
        self.cfg = cfg
        self.device = torch.device(device)
        self.source = dict(source)
        self.levels = [int(width) for width in vqvae.vq.levels]
        self.n_layer = int(generator.n_layer)
        self.context_length = int(vqvae.context_length)
        self.codebook_size = int(vqvae.vq.vqvae_vocab_sizes[0])
        self.embed_dim = int(vqvae.embed_dim)

    def hook_points(self, include_deferred: bool = False) -> list[str]:
        return hook_points_from_spec(self.levels, self.n_layer, include_deferred=include_deferred)

    def to(self, device) -> "HookedNCM":
        device = resolve_device(device)
        self.vqvae.to(device)
        self.generator.to(device)
        self.device = device
        return self


def _resolve(path: str | Path | None, base: Path) -> Path | None:
    if path is None or path == "" or path is False:
        return None
    path = Path(path)
    if not path.is_absolute():
        path = base / path
    return path


def load_interp_config(path: str | Path) -> dict:
    path = Path(path)
    with path.open("r", encoding="utf-8") as handle:
        cfg = yaml.safe_load(handle)
    if not isinstance(cfg, dict):
        raise ValueError(f"interp config must be a mapping: {path}")
    cfg["_interp_path"] = path
    return cfg


def load_hooked_ncm(
    interp_config: str | Path | dict,
    *,
    device: str | None = None,
    seed: int | None = None,
    repo_root: str | Path | None = None,
) -> HookedNCM:
    """Build (and optionally weight-load) a hooked model.

    ``interp_config`` may be a path to ``configs/interp_smoke.yaml`` or a
    mapping with ``model_config`` and optional checkpoint fields.
    """
    base = Path(repo_root) if repo_root is not None else REPO_ROOT
    if isinstance(interp_config, (str, Path)):
        interp_path = Path(interp_config)
        if not interp_path.is_absolute():
            interp_path = base / interp_path
        wrapper = load_interp_config(interp_path)
        config_dir = interp_path.parent
    else:
        wrapper = dict(interp_config)
        config_dir = base

    model_config = wrapper.get("model_config")
    if not model_config:
        raise ValueError("interp config must set model_config (e.g. configs/gpt1_data.yaml)")
    model_path = Path(model_config)
    if not model_path.is_absolute():
        # Prefer the interp file's directory, then the repo root.
        candidate = config_dir / model_path
        model_path = candidate if candidate.exists() else base / model_path
    cfg = load_config(model_path)
    resolved_device = resolve_device(device or wrapper.get("device") or "cpu")
    build_seed = cfg["seed"] if seed is None else seed
    if seed is None and "seed" in wrapper:
        build_seed = wrapper["seed"]
    pretok, vqvae, generator = build_models(cfg, seed=int(build_seed))

    checkpoint = _resolve(wrapper.get("checkpoint"), base)
    tokenizer_path = _resolve(wrapper.get("tokenizer"), base)
    generator_path = _resolve(wrapper.get("generator"), base)
    finetune_path = _resolve(wrapper.get("finetune"), base)
    loaded = {
        "init": "random",
        "model_config": str(model_path),
        "seed": int(build_seed),
        "weights": None,
    }
    if any(path is not None for path in (checkpoint, tokenizer_path, generator_path, finetune_path)):
        try:
            prepared = prepare_weights(checkpoint, tokenizer_path, generator_path, finetune_path)
        except ChatError as exc:
            raise FileNotFoundError(str(exc)) from exc
        if prepared is None:
            raise FileNotFoundError("weight paths were set but no checkpoint was read")
        prepared.apply(vqvae, generator)
        loaded["init"] = "checkpoint"
        loaded["weights"] = prepared.detail
    vqvae.to(resolved_device)
    generator.to(resolved_device)
    lock_for_eval(vqvae)
    lock_for_eval(generator)
    return HookedNCM(pretok, vqvae, generator, cfg, resolved_device, loaded)
