"""Causal interventions at codebook and square-scale residual-VQ levels.

These operate on discrete codes and their reconstructed latents. They do not
train SAEs and they do not use backpropagation. A full path-patching / head
ablation stack is deferred.
"""

from __future__ import annotations

import torch

from ncm_iwsp_gpt1.interp.cache import join_codes, split_codes, teacher_force_latents


def _check_level(levels, level: int) -> int:
    level = int(level)
    if level < 0 or level >= len(levels):
        raise ValueError(f"level {level} is outside 0..{len(levels) - 1}")
    return level


def patch_levels(corrupted_codes, clean_codes, levels, which) -> torch.Tensor:
    """Replace selected square-scale code slices of ``corrupted`` with ``clean``."""
    if corrupted_codes.shape != clean_codes.shape:
        raise ValueError("clean and corrupted codes must have the same shape")
    dirty = split_codes(corrupted_codes, levels)
    clean = split_codes(clean_codes, levels)
    if which == "all":
        indices = range(len(levels))
    else:
        indices = which
    for level in indices:
        level = _check_level(levels, level)
        dirty[level] = clean[level]
    return join_codes(dirty, levels)


def reconstruct_with_level_override(vq, codes, levels, overrides: dict) -> torch.Tensor:
    """Build the full-length latent, optionally replacing a level's contribution.

    ``overrides[level]`` may be:

    - ``"zero"``: replace the codebook vectors with zeros, then still upsample and apply ``quant_resi`` (Phi may leave a non-zero bias)
    - ``"mean"``: use the mean codebook vector at every cell of that level
    - a tensor of shape ``(batch, width, embed)`` already on the right device
    """
    reconstructed = torch.zeros(codes.shape[0], levels[-1], vq.embed_dim, device=codes.device, dtype=torch.float)
    offset = 0
    last = len(levels) - 1
    for level_idx, width in enumerate(levels):
        width = int(width)
        chosen = vq.embeddings[level_idx](codes[:, offset : offset + width])
        action = overrides.get(level_idx)
        if action == "zero":
            chosen = torch.zeros_like(chosen)
        elif action == "mean":
            mean = vq.embeddings[level_idx].weight.float().mean(dim=0)
            chosen = mean.to(device=chosen.device, dtype=chosen.dtype).expand_as(chosen).contiguous()
        elif torch.is_tensor(action):
            chosen = action.to(device=chosen.device, dtype=chosen.dtype)
        if level_idx != last:
            chosen = vq._up_to_full(chosen, level_idx, levels[-1])
        chosen = vq._apply_quant_resi(chosen, level_idx)
        reconstructed = reconstructed + chosen
        offset += width
    return reconstructed


def zero_ablate_level(vq, codes, levels, level: int) -> torch.Tensor:
    return reconstruct_with_level_override(vq, codes, levels, {_check_level(levels, level): "zero"})


def mean_ablate_level(vq, codes, levels, level: int) -> torch.Tensor:
    return reconstruct_with_level_override(vq, codes, levels, {_check_level(levels, level): "mean"})


def patched_latent(vq, corrupted_codes, clean_codes, levels, which) -> torch.Tensor:
    patched = patch_levels(corrupted_codes, clean_codes, levels, which)
    return vq.idx_to_z_q(patched)


def steer_running_latent(vq, codes, levels, level: int, direction, scale: float = 1.0) -> torch.Tensor:
    """Add ``scale * direction`` to the cumulative latent after ``level`` is included.

    ``direction`` broadcasts over ``(batch, finest_len, embed)``. This is an
    activation intervention, not a weight edit.
    """
    level = _check_level(levels, level)
    latent = vq.idx_to_z_q_upto(codes, level + 1)
    # If later residuals exist, add them too so steering is a residual on top
    # of a full reconstruction, then the caller can also request upto-only.
    full = vq.idx_to_z_q(codes)
    steered = full + (float(scale) * direction.to(device=full.device, dtype=full.dtype))
    return steered


def steer_running_upto(vq, codes, levels, level: int, direction, scale: float = 1.0) -> torch.Tensor:
    """Steer the partial (coarse-to-this-level) latent used by the square lens."""
    level = _check_level(levels, level)
    latent = vq.idx_to_z_q_upto(codes, level + 1)
    return latent + (float(scale) * direction.to(device=latent.device, dtype=latent.dtype))


def steer_codebook_entry(vq, level: int, entry: int, direction, scale: float = 1.0) -> dict:
    """Programmed write to one codebook vector. No gradients are used.

    Returns a record of the previous row so the edit can be restored.
    """
    level = _check_level(vq.levels, level)
    weight = vq.embeddings[level].weight
    entry = int(entry)
    if entry < 0 or entry >= weight.shape[0]:
        raise ValueError(f"codebook entry {entry} is outside 0..{weight.shape[0] - 1}")
    direction = direction.to(device=weight.device, dtype=weight.dtype)
    if direction.shape != weight[entry].shape:
        direction = direction.reshape(weight[entry].shape)
    previous = weight[entry].detach().clone()
    with torch.no_grad():
        weight[entry].add_(direction, alpha=float(scale))
    return {
        "level": level,
        "entry": entry,
        "scale": float(scale),
        "previous": previous,
        "parameter": f"vq.embeddings.{level}.weight[{entry}]",
    }


def restore_codebook_entry(vq, record: dict) -> None:
    level = int(record["level"])
    entry = int(record["entry"])
    with torch.no_grad():
        vq.embeddings[level].weight[entry].copy_(record["previous"])


@torch.no_grad()
def token_logits_from_latent(model, latent) -> torch.Tensor:
    return model.vqvae.decoder(latent)


@torch.no_grad()
def token_logits_from_codes(model, codes) -> torch.Tensor:
    return model.vqvae.decode_logits(codes)


@torch.no_grad()
def code_logits_from_codes(model, token_ids, codes) -> torch.Tensor:
    _prefix, _emb, latents = teacher_force_latents(model, token_ids, codes)
    return model.generator(latents)
