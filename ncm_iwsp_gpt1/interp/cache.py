"""Collect a named activation / code cache for one NCM window."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from types import MethodType

import torch
import torch.nn.functional as F

from ncm_iwsp_gpt1.interp.hooks import default_sites, hook_points_from_spec
from ncm_iwsp_gpt1.prefix_protocol import batch_prefix_tokens, prefix_source_of


@dataclass
class RunOutput:
    token_ids: torch.Tensor
    codes: torch.Tensor
    token_logits: torch.Tensor
    code_logits: torch.Tensor
    decoded_ids: torch.Tensor


@dataclass
class ActivationCache:
    tensors: dict = field(default_factory=dict)
    metadata: dict = field(default_factory=dict)

    def __getitem__(self, name: str):
        return self.tensors[name]

    def __contains__(self, name: str) -> bool:
        return name in self.tensors

    def names(self) -> list[str]:
        return sorted(self.tensors)

    def shapes(self) -> dict:
        out = {}
        for name, value in self.tensors.items():
            if torch.is_tensor(value):
                out[name] = tuple(int(s) for s in value.shape)
            else:
                out[name] = type(value).__name__
        return out

    def save(self, path: str | Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "tensors": {k: (v.detach().cpu() if torch.is_tensor(v) else v) for k, v in self.tensors.items()},
            "metadata": dict(self.metadata),
        }
        torch.save(payload, path)

    @classmethod
    def load(cls, path: str | Path) -> "ActivationCache":
        payload = torch.load(Path(path), map_location="cpu", weights_only=False)
        return cls(tensors=dict(payload["tensors"]), metadata=dict(payload.get("metadata") or {}))


def _wanted(sites) -> set[str] | None:
    if sites is None:
        return None
    return set(sites)


def _keep(name: str, wanted: set[str] | None) -> bool:
    return wanted is None or name in wanted


def _store(cache: dict, name: str, value, wanted: set[str] | None) -> None:
    if not _keep(name, wanted):
        return
    if torch.is_tensor(value):
        cache[name] = value.detach()
    else:
        cache[name] = value


def level_slices(levels) -> list[tuple[int, int, int]]:
    offset = 0
    out = []
    for index, width in enumerate(levels):
        width = int(width)
        out.append((index, offset, offset + width))
        offset += width
    return out


def split_codes(codes: torch.Tensor, levels) -> dict[int, torch.Tensor]:
    pieces = {}
    for index, start, end in level_slices(levels):
        pieces[index] = codes[:, start:end]
    return pieces


def join_codes(pieces: dict[int, torch.Tensor], levels) -> torch.Tensor:
    return torch.cat([pieces[index] for index in range(len(levels))], dim=1)


def collect_vq_encode(vq, latent, cache: dict, wanted: set[str] | None, levels):
    """Faithful copy of ``z_to_idx`` that also records residual-VQ sites."""
    latent = latent.float()
    batch, length, channels = latent.shape
    if length != vq.levels[-1]:
        raise ValueError(f"latent length {length} != finest level {vq.levels[-1]}")
    residual = latent
    index_chunks = []
    last = len(levels) - 1
    for level_idx, level in enumerate(levels):
        _store(cache, f"vq.residual.{level_idx}", residual, wanted)
        if level_idx != last:
            flat = vq._down_for_quant(residual, level_idx, level).reshape(-1, channels)
        else:
            flat = residual.reshape(-1, channels)
        distances = vq._distances(flat, vq.embeddings[level_idx].weight)
        indices = torch.argmin(distances, dim=1).view(batch, level)
        index_chunks.append(indices)
        quantized = vq.embeddings[level_idx](indices)
        _store(cache, f"codebook.level.{level_idx}.indices", indices, wanted)
        _store(cache, f"codebook.level.{level_idx}.embed", quantized, wanted)
        _store(cache, f"square.level.{level_idx}.indices", indices, wanted)
        _store(cache, f"square.level.{level_idx}.width", int(level), wanted)
        if level_idx != last:
            upsampled = vq._up_to_full(quantized, level_idx, length)
        else:
            upsampled = quantized
        upsampled = vq._apply_quant_resi(upsampled, level_idx)
        _store(cache, f"square.level.{level_idx}.upsampled", upsampled, wanted)
        _store(cache, f"vq.quantized.{level_idx}", upsampled, wanted)
        residual = residual - upsampled
        # Cumulative latent after this level (full-length).
        added = latent - residual
        _store(cache, f"square.level.{level_idx}.running", added, wanted)
        _store(cache, f"vq.cumulative.{level_idx}", added, wanted)
        if level_idx != last:
            nxt = levels[level_idx + 1]
            pooled = F.interpolate(added.transpose(-1, -2), size=(int(nxt),), mode="area")
            _store(cache, f"square.level.{level_idx}.pooled_next", pooled.transpose(-1, -2).contiguous(), wanted)
        _store(cache, f"codebook.table.{level_idx}", vq.embeddings[level_idx].weight.detach(), wanted)
    codes = torch.cat(index_chunks, dim=-1)
    _store(cache, "codebook.indices", codes, wanted)
    return codes


def _install_encoder_hooks(vqvae, cache: dict, wanted, token_ids):
    originals = []
    encoder = vqvae.encoder

    def wte_fwd(mod, inputs, output):
        _store(cache, "token.embed", output, wanted)

    def wpe_fwd(mod, inputs, output):
        _store(cache, "token.pos_embed", output, wanted)

    def enc_fwd(mod, inputs, output):
        _store(cache, "token.encoder_out", output, wanted)

    handles = [
        encoder.wte.register_forward_hook(wte_fwd),
        encoder.wpe.register_forward_hook(wpe_fwd),
        encoder.register_forward_hook(enc_fwd),
    ]
    originals.append(handles)
    return handles


def _install_decoder_hooks(decoder, cache: dict, wanted):
    block = decoder.middle_block

    def block_fwd(mod, inputs, output):
        hidden = inputs[0]
        _store(cache, "token.decoder.resid_pre", hidden, wanted)
        _store(cache, "token.decoder.resid_post", output, wanted)

    def attn_fwd(mod, inputs, output):
        _store(cache, "token.decoder.attn_out", output, wanted)

    def mlp_fwd(mod, inputs, output):
        _store(cache, "token.decoder.mlp_out", output, wanted)

    def lnf_fwd(mod, inputs, output):
        _store(cache, "token.decoder.ln_f", output, wanted)

    return [
        block.register_forward_hook(block_fwd),
        block.attn.register_forward_hook(attn_fwd),
        block.mlp.register_forward_hook(mlp_fwd),
        decoder.ln_f.register_forward_hook(lnf_fwd),
    ]


def _attention_pattern(q, k, attn_mask):
    scale = q.shape[-1] ** -0.5
    scores = torch.matmul(q.float(), k.float().transpose(-2, -1)) * scale
    if attn_mask is not None:
        scores = scores + attn_mask.float()
    return torch.softmax(scores, dim=-1)


def _wrap_generator(generator, cache: dict, wanted):
    originals = []

    def wrap_block(block, index):
        original = block.forward

        def hooked(self, x, attn_mask=None, rope_cos_sin=None, segments=None):
            _store(cache, f"gen.blocks.{index}.resid_pre", x, wanted)
            ln1 = self.ln_1(x)
            _store(cache, f"gen.blocks.{index}.ln_1", ln1, wanted)
            attn_out = self.attn(ln1, attn_mask=attn_mask, rope_cos_sin=rope_cos_sin, segments=segments)
            _store(cache, f"gen.blocks.{index}.attn_out", attn_out, wanted)
            mid = x + attn_out
            _store(cache, f"gen.blocks.{index}.resid_mid", mid, wanted)
            mlp_in = self.ln_2(mid)
            _store(cache, f"gen.blocks.{index}.mlp_pre", mlp_in, wanted)
            mlp_out = self.mlp(mlp_in)
            _store(cache, f"gen.blocks.{index}.mlp_out", mlp_out, wanted)
            out = mid + mlp_out
            _store(cache, f"gen.blocks.{index}.resid_post", out, wanted)
            return out

        block.forward = MethodType(hooked, block)
        originals.append((block, "forward", original))

    def wrap_attn(attn, index):
        original = attn.forward

        def hooked(self, x, attn_mask=None, rope_cos_sin=None, segments=None):
            batch, time, channels = x.size()
            q, k, v = self.c_attn(x).split(self.n_embd, dim=2)
            head_dim = channels // self.n_head
            q = q.view(batch, time, self.n_head, head_dim).transpose(1, 2)
            k = k.view(batch, time, self.n_head, head_dim).transpose(1, 2)
            v = v.view(batch, time, self.n_head, head_dim).transpose(1, 2)
            if self.use_qk_norm:
                q = self.q_norm(q)
                k = self.k_norm(k)
            if rope_cos_sin is not None:
                from ncm_iwsp_gpt1.models.layers import apply_rotary_emb

                cos, sin = rope_cos_sin
                q = apply_rotary_emb(q, cos, sin)
                k = apply_rotary_emb(k, cos, sin)
            _store(cache, f"gen.blocks.{index}.q", q, wanted)
            _store(cache, f"gen.blocks.{index}.k", k, wanted)
            _store(cache, f"gen.blocks.{index}.v", v, wanted)
            if _keep(f"gen.blocks.{index}.attn_pattern", wanted) and segments is None:
                _store(cache, f"gen.blocks.{index}.attn_pattern", _attention_pattern(q, k, attn_mask), wanted)
            dropout_p = self.dropout if self.training else 0.0
            if segments is None:
                y = torch.nn.functional.scaled_dot_product_attention(
                    q, k, v, attn_mask=attn_mask, dropout_p=dropout_p, is_causal=False
                )
            else:
                from ncm_iwsp_gpt1.models.layers import block_diagonal_attention

                prefix_len, level_lengths = segments
                y = block_diagonal_attention(q, k, v, prefix_len, level_lengths, dropout_p=dropout_p)
            y = y.transpose(1, 2).contiguous().view(batch, time, channels)
            return self.resid_dropout(self.c_proj(y))

        attn.forward = MethodType(hooked, attn)
        originals.append((attn, "forward", original))

    for index, block in enumerate(generator.transformer.blocks):
        wrap_block(block, index)
        wrap_attn(block.attn, index)
    return originals


def _restore(originals) -> None:
    for module, name, fn in originals:
        setattr(module, name, fn)


def teacher_force_latents(model, token_ids, codes):
    vqvae = model.vqvae
    generator = model.generator
    ncm_in = vqvae.vq.idx_to_ncm_input(codes)
    prefix = batch_prefix_tokens(
        token_ids,
        int(generator.prefix_len),
        prefix_source_of(generator),
        int(model.pretok.eos_token_id),
        int(model.pretok.pad_token_id),
    )
    prefix_latent = vqvae.encoder.wte(prefix)
    latents = torch.cat([prefix_latent, ncm_in], dim=1)
    return prefix, prefix_latent, latents


@torch.no_grad()
def run_with_cache(model, token_ids, sites=None) -> tuple[RunOutput, ActivationCache]:
    """Encode a window, teacher-force the generator, and decode token logits.

    This is not causal next-token prediction. The cache covers token, codebook,
    square-scale, residual-VQ, and generator sites for one packed window.
    """
    if token_ids.ndim != 2:
        raise ValueError("token_ids must have shape (batch, context)")
    if token_ids.shape[1] != model.context_length:
        raise ValueError(
            f"expected context {model.context_length}, got {token_ids.shape[1]}"
        )
    token_ids = token_ids.to(device=model.device, dtype=torch.long)
    levels = model.levels
    if sites is None:
        wanted = set(default_sites(levels, model.n_layer))
    else:
        catalog = set(hook_points_from_spec(levels, model.n_layer, include_deferred=True))
        unknown = set(sites) - catalog
        if unknown:
            raise ValueError(f"unknown hook sites: {sorted(unknown)}")
        wanted = set(sites)

    cache: dict = {}
    _store(cache, "token.ids", token_ids, wanted)
    enc_handles = _install_encoder_hooks(model.vqvae, cache, wanted, token_ids)
    dec_handles = _install_decoder_hooks(model.vqvae.decoder, cache, wanted)
    gen_originals = _wrap_generator(model.generator, cache, wanted)
    try:
        pre_quant = model.vqvae._encode_pre_quant(token_ids)
        _store(cache, "token.pre_quant", pre_quant, wanted)
        codes = collect_vq_encode(model.vqvae.vq, pre_quant, cache, wanted, levels)
        official = model.vqvae.vq.z_to_idx(pre_quant)
        if not torch.equal(codes, official):
            raise RuntimeError("collecting encoder diverged from vq.z_to_idx")
        # Prefix lookup also uses encoder.wte; remove those hooks first so
        # token.embed stays the full-window encoding.
        for handle in enc_handles:
            handle.remove()
        enc_handles.clear()
        prefix, prefix_emb, latents = teacher_force_latents(model, token_ids, codes)
        _store(cache, "gen.prefix_tokens", prefix, wanted)
        _store(cache, "gen.prefix_emb", prefix_emb, wanted)
        _store(cache, "gen.latents", latents, wanted)

        def lnf_hook(mod, inputs, output):
            _store(cache, "gen.ln_f", output, wanted)

        lnf_handle = model.generator.transformer.ln_f.register_forward_hook(lnf_hook)
        try:
            code_logits = model.generator(latents)
        finally:
            lnf_handle.remove()
        token_logits = model.vqvae.decode_logits(codes)
        decoded = token_logits.argmax(dim=-1)
        _store(cache, "token.logits", token_logits, wanted)
        _store(cache, "token.decoded_ids", decoded, wanted)
        offset = 0
        for vq_level, width in enumerate(levels[1:], start=1):
            piece = code_logits[:, offset : offset + int(width), :]
            _store(cache, f"gen.level.{vq_level}.code_logits", piece, wanted)
            offset += int(width)
    finally:
        for handle in enc_handles + dec_handles:
            handle.remove()
        _restore(gen_originals)

    metadata = {
        "levels": list(levels),
        "n_layer": int(model.n_layer),
        "context_length": int(model.context_length),
        "codebook_size": int(model.codebook_size),
        "embed_dim": int(model.embed_dim),
        "device": str(model.device),
        "init": model.source.get("init"),
        "model_config": model.source.get("model_config"),
        "seed": model.source.get("seed"),
    }
    cpu_cache = {k: (v.detach().cpu() if torch.is_tensor(v) else v) for k, v in cache.items()}
    output = RunOutput(
        token_ids=token_ids.detach().cpu(),
        codes=codes.detach().cpu(),
        token_logits=token_logits.detach().cpu(),
        code_logits=code_logits.detach().cpu(),
        decoded_ids=decoded.detach().cpu(),
    )
    return output, ActivationCache(tensors=cpu_cache, metadata=metadata)
