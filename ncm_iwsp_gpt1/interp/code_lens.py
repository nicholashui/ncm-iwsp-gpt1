"""Logit-lens analogues for residual VQ codes and square-scale reconstructions.

A transformer logit lens projects each residual-stream layer through the
token unembedding. That is the wrong object here. Model N 0.2 has two
natural projections:

1. Square decode lens — decode the cumulative residual after the first
   ``n`` VQ levels through the VQ decoder's token head. Level 0 is the
   coarsest concept; the last level is 1:1 with the token window.
2. Generator concept lens — take the generator hidden state after each
   block (then the final layer norm) and project it through the
   per-level codebook heads. Same-layer codes are predicted in parallel.
"""

from __future__ import annotations

from types import MethodType

import torch

from ncm_iwsp_gpt1.interp.cache import teacher_force_latents
from ncm_iwsp_gpt1.interp.windows import encode_text_window


@torch.no_grad()
def square_decode_lens(model, codes, top_k: int = 5) -> list[dict]:
    """Token-level readout of each coarse-to-fine cumulative latent."""
    vq = model.vqvae.vq
    rows = []
    for n_levels in range(1, len(model.levels) + 1):
        latent = vq.idx_to_z_q_upto(codes.to(model.device), n_levels)
        logits = model.vqvae.decoder(latent)
        logp = torch.log_softmax(logits, dim=-1)
        values, indices = torch.topk(logp, k=min(int(top_k), logp.shape[-1]), dim=-1)
        rows.append(
            {
                "n_levels": n_levels,
                "coarsest_included": 0,
                "finest_included": n_levels - 1,
                "width": int(model.levels[n_levels - 1]),
                "logits": logits.detach().cpu(),
                "top_ids": indices.detach().cpu(),
                "top_logprobs": values.detach().cpu(),
            }
        )
    return rows


def _project_levels(generator, hidden, levels):
    """Apply final LN and the per-level codebook heads to a generator hidden."""
    hidden = generator.transformer.ln_f(hidden)
    target = hidden[:, int(generator.prefix_len) :, :]
    pieces = []
    offset = 0
    for head, width in zip(generator.lm_heads, levels[1:]):
        width = int(width)
        pieces.append(head(target[:, offset : offset + width, :]))
        offset += width
    return torch.cat(pieces, dim=1)


@torch.no_grad()
def generator_concept_lens(model, token_ids, codes, top_k: int = 5) -> list[dict]:
    """Codebook readout of each generator block's residual, plus the final LN."""
    generator = model.generator
    _prefix, _emb, latents = teacher_force_latents(
        model, token_ids.to(model.device), codes.to(model.device)
    )
    originals = []
    snapshots = {}

    def wrap(block, index):
        original = block.forward

        def hooked(self, x, attn_mask=None, rope_cos_sin=None, segments=None):
            out = original(x, attn_mask=attn_mask, rope_cos_sin=rope_cos_sin, segments=segments)
            snapshots[index] = out.detach()
            return out

        block.forward = MethodType(hooked, block)
        originals.append((block, original))

    for index, block in enumerate(generator.transformer.blocks):
        wrap(block, index)
    try:
        final_logits = generator(latents)
    finally:
        for block, original in originals:
            block.forward = original

    rows = []
    for index in range(generator.n_layer):
        hidden = snapshots[index]
        logits = _project_levels(generator, hidden, model.levels)
        logp = torch.log_softmax(logits, dim=-1)
        values, indices = torch.topk(logp, k=min(int(top_k), logp.shape[-1]), dim=-1)
        rows.append(
            {
                "site": f"gen.blocks.{index}.resid_post",
                "block": index,
                "code_logits": logits.detach().cpu(),
                "top_ids": indices.detach().cpu(),
                "top_logprobs": values.detach().cpu(),
            }
        )
    logp = torch.log_softmax(final_logits, dim=-1)
    values, indices = torch.topk(logp, k=min(int(top_k), logp.shape[-1]), dim=-1)
    rows.append(
        {
            "site": "gen.lm_heads",
            "block": None,
            "code_logits": final_logits.detach().cpu(),
            "top_ids": indices.detach().cpu(),
            "top_logprobs": values.detach().cpu(),
        }
    )
    return rows


def format_square_lens_text(model, rows, position: int, pretok=None) -> str:
    """Human-readable top tokens at one window position, coarse-to-fine."""
    pretok = pretok or model.pretok
    lines = [f"square decode lens at position {position}"]
    for row in rows:
        ids = row["top_ids"][0, int(position)].tolist()
        pieces = []
        for token_id in ids:
            try:
                text = pretok.decode([int(token_id)])
            except Exception:
                text = ""
            pieces.append(f"{int(token_id)}:{text!r}")
        lines.append(
            f"  levels 0..{row['finest_included']} (width {row['width']}): " + ", ".join(pieces)
        )
    return "\n".join(lines)


def lens_from_text(model, text: str, position: int | None = None, top_k: int = 5) -> dict:
    from ncm_iwsp_gpt1.interp.cache import run_with_cache

    token_ids = encode_text_window(model.pretok, text, model.context_length, device=model.device)
    output, cache = run_with_cache(model, token_ids, sites=["token.ids", "codebook.indices", "token.logits"])
    square = square_decode_lens(model, output.codes, top_k=top_k)
    concept = generator_concept_lens(model, output.token_ids, output.codes, top_k=top_k)
    if position is None:
        # First non-pad token from the end, else 0.
        ids = output.token_ids[0].tolist()
        pad = int(model.pretok.pad_token_id)
        position = 0
        for index, token in enumerate(ids):
            if int(token) != pad:
                position = index
        for index, token in enumerate(ids):
            if int(token) == pad:
                position = max(0, index - 1)
                break
    return {
        "text": text,
        "position": int(position),
        "square": square,
        "concept": concept,
        "square_text": format_square_lens_text(model, square, int(position)),
        "cache": cache,
        "output": output,
    }
