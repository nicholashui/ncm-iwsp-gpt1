"""Named hook points at every inspectable concept level of Model N 0.2.

These names are the workbench contract. They are not TransformerLens residual
stream names. A standard GPT residual stream, SAE site, or attention-head
index does not map 1:1 onto this architecture.

Concept levels (verified from ncm_iwsp_gpt1.models and levels.py):

1. token     — GPT-2 BPE ids, encoder embeddings, VQ-decoder token logits
2. codebook  — discrete residual-VQ atoms (4096 on the target, smaller in smoke)
3. square    — coarse-to-fine grids [1, 4, 9, ..., L] (23 levels / 4307 cells at L=512)
4. vq_depth  — residual before each quantizer step, the added code, the cumulative latent
5. generator — the 12-layer (smoke: 2-layer) concept transformer over prefix + residual cells

Deferred (named here, not collected in Phase 1): prefix-head level-0 logits,
and the TinyLlama decode-side planner used by official splice chat.
"""

from __future__ import annotations

CONCEPT_LEVELS = ("token", "codebook", "square", "vq_depth", "generator")

DEFERRED_HOOKS = (
    "prefix_head.level0_logits",
    "planner.hidden",
    "planner.logits",
)


def _gen_block_hooks(index: int) -> list[str]:
    prefix = f"gen.blocks.{index}"
    return [
        f"{prefix}.resid_pre",
        f"{prefix}.ln_1",
        f"{prefix}.q",
        f"{prefix}.k",
        f"{prefix}.v",
        f"{prefix}.attn_pattern",
        f"{prefix}.attn_out",
        f"{prefix}.resid_mid",
        f"{prefix}.mlp_pre",
        f"{prefix}.mlp_out",
        f"{prefix}.resid_post",
    ]


def hook_points_from_spec(levels, n_layer: int, include_deferred: bool = False) -> list[str]:
    """Stable hook names for a square schedule and a generator depth.

    ``levels`` is the VQ width list, e.g. ``[1, 4, ..., 512]``. ``n_layer`` is
    the generator block count. No modules are instantiated.
    """
    levels = [int(width) for width in levels]
    if len(levels) < 2:
        raise ValueError("need at least two VQ levels")
    n_layer = int(n_layer)
    if n_layer < 1:
        raise ValueError("n_layer must be >= 1")

    names = [
        "token.ids",
        "token.embed",
        "token.pos_embed",
        "token.encoder_out",
        "token.pre_quant",
        "token.decoder.resid_pre",
        "token.decoder.attn_out",
        "token.decoder.mlp_out",
        "token.decoder.resid_post",
        "token.decoder.ln_f",
        "token.logits",
        "token.decoded_ids",
        "codebook.indices",
    ]
    last = len(levels) - 1
    for index, width in enumerate(levels):
        names.extend(
            [
                f"codebook.level.{index}.indices",
                f"codebook.level.{index}.embed",
                f"codebook.table.{index}",
                f"square.level.{index}.width",
                f"square.level.{index}.indices",
                f"square.level.{index}.upsampled",
                f"square.level.{index}.running",
                f"vq.residual.{index}",
                f"vq.quantized.{index}",
                f"vq.cumulative.{index}",
            ]
        )
        if index != last:
            names.append(f"square.level.{index}.pooled_next")
    names.extend(
        [
            "gen.prefix_tokens",
            "gen.prefix_emb",
            "gen.latents",
            "gen.ln_f",
        ]
    )
    for block in range(n_layer):
        names.extend(_gen_block_hooks(block))
    for index in range(1, len(levels)):
        names.append(f"gen.level.{index}.code_logits")
    if include_deferred:
        names.extend(DEFERRED_HOOKS)
    seen = set()
    ordered = []
    for name in names:
        if name in seen:
            raise RuntimeError(f"duplicate hook name: {name}")
        seen.add(name)
        ordered.append(name)
    return ordered


def hook_level(name: str) -> str:
    """Map a hook name to one of the concept-level groups."""
    if name.startswith("token."):
        return "token"
    if name.startswith("codebook."):
        return "codebook"
    if name.startswith("square."):
        return "square"
    if name.startswith("vq."):
        return "vq_depth"
    if name.startswith("gen."):
        return "generator"
    if name.startswith("prefix_head."):
        return "prefix_head"
    if name.startswith("planner."):
        return "planner"
    raise ValueError(f"unrecognized hook name: {name}")


DEFAULT_SITES = (
    "token.ids",
    "token.embed",
    "token.encoder_out",
    "token.pre_quant",
    "token.logits",
    "token.decoded_ids",
    "codebook.indices",
    "gen.prefix_tokens",
    "gen.prefix_emb",
    "gen.latents",
    "gen.ln_f",
)


def default_sites(levels, n_layer: int) -> list[str]:
    """A compact cache used when the caller does not name sites.

    Includes every codebook / square / residual-VQ site and each generator
    residual, but skips Q/K/V and attention patterns unless requested.
    """
    wanted = set(DEFAULT_SITES)
    last = len(levels) - 1
    for index in range(len(levels)):
        wanted.update(
            {
                f"codebook.level.{index}.indices",
                f"codebook.level.{index}.embed",
                f"square.level.{index}.width",
                f"square.level.{index}.indices",
                f"square.level.{index}.upsampled",
                f"square.level.{index}.running",
                f"vq.residual.{index}",
                f"vq.quantized.{index}",
                f"vq.cumulative.{index}",
            }
        )
        if index != last:
            wanted.add(f"square.level.{index}.pooled_next")
    for block in range(int(n_layer)):
        wanted.update(
            {
                f"gen.blocks.{block}.resid_pre",
                f"gen.blocks.{block}.attn_out",
                f"gen.blocks.{block}.resid_mid",
                f"gen.blocks.{block}.mlp_out",
                f"gen.blocks.{block}.resid_post",
            }
        )
    for index in range(1, len(levels)):
        wanted.add(f"gen.level.{index}.code_logits")
    catalog = hook_points_from_spec(levels, n_layer)
    return [name for name in catalog if name in wanted]
