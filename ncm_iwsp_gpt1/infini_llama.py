"""Install Infini-attention into a Llama planner without touching Model N 0.1.

The official chat path does not call this module. When it does run, it
reuses the loaded Q, K, V, and output projections. A new per-head gate is
the only added parameter. Compressive memory is recurrent state, not a
weight, and it is not written back to the source checkpoint.
"""

from __future__ import annotations

from pathlib import Path

import torch
from torch.utils.checkpoint import checkpoint

from ncm_iwsp_gpt1.infini_attention import (
    UPDATE_LINEAR,
    CompressiveState,
    apply_rope,
    normalize_update_rule,
    run_infini_tokens,
    zeros_state,
)

FORMAT_NAME = "ncm-iwsp-gpt1-model-n-0.2-infini"
# SHA256 of the official TinyLlama-1.1B-Chat model.safetensors. Read it if
# you must. Do not overwrite a file with this digest.
OFFICIAL_TINYLLAMA_SHA256 = "6e6001da2106d4757498752a021df6c2bdc332c650aae4bae6b0c004dcf14933"
DEFAULT_SEGMENT_LEN = 2048
DEFAULT_GATE_INIT = -5.0


class InfiniLlamaError(RuntimeError):
    pass


def _repeat_kv(hidden, n_rep: int):
    if n_rep == 1:
        return hidden
    batch, heads, length, dim = hidden.shape
    expanded = hidden[:, :, None, :, :].expand(batch, heads, n_rep, length, dim)
    return expanded.reshape(batch, heads * n_rep, length, dim).contiguous()


def _project_qkv(attn, hidden):
    batch, length, _ = hidden.shape
    head_dim = int(attn.head_dim)
    n_heads = int(attn.q_proj.out_features // head_dim)
    n_kv = int(attn.k_proj.out_features // head_dim)
    query = attn.q_proj(hidden).view(batch, length, n_heads, head_dim).transpose(1, 2)
    key = attn.k_proj(hidden).view(batch, length, n_kv, head_dim).transpose(1, 2)
    value = attn.v_proj(hidden).view(batch, length, n_kv, head_dim).transpose(1, 2)
    n_rep = n_heads // n_kv
    if n_rep > 1:
        key = _repeat_kv(key, n_rep)
        value = _repeat_kv(value, n_rep)
    return query, key, value


def _rope_pair(rotary, query, local_keys):
    key_len = int(local_keys.shape[-2])
    query_len = int(query.shape[-2])
    positions = torch.arange(key_len, device=query.device).unsqueeze(0).expand(query.shape[0], -1)
    cos, sin = rotary(query, positions)
    rotated_keys = apply_rope(local_keys, cos, sin)
    rotated_query = apply_rope(query, cos[:, -query_len:, :], sin[:, -query_len:, :])
    return rotated_query, rotated_keys


def _segment_closure(attn, scale, update_rule):
    segment_len = int(attn.infini_segment_len)

    def run(query, key, value, memory, norm, beta):
        blank = zeros_state(query.shape[0], query.shape[1], query.shape[-1], value.shape[-1], query.device, query.dtype)
        state = CompressiveState(memory, norm, blank.local_k, blank.local_v)
        context, new_state = run_infini_tokens(
            query,
            key,
            value,
            state,
            beta,
            scale,
            segment_len,
            update_rule,
            rope_fn=lambda q_i, k_local: _rope_pair(attn.infini_rotary, q_i, k_local),
        )
        return context, new_state.memory, new_state.norm

    return run


def infini_llama_forward(
    self,
    hidden_states,
    position_embeddings=None,
    attention_mask=None,
    cache=None,
    past_key_value=None,
    **kwargs,
):
    """Drop-in Llama attention forward. The HF cache is not the memory.

    Position embeddings passed by the decoder are absolute. Local attention
    recomputes rotary positions inside the current segment. Memory Q/K stay
    unrotated. ``position_embeddings``, ``attention_mask``, and ``cache`` are
    accepted so the surrounding Llama block can keep its call signature.
    """
    del position_embeddings, attention_mask, cache, past_key_value, kwargs
    query, key, value = _project_qkv(self, hidden_states)
    scale = float(self.scaling)
    update_rule = self.infini_update_rule
    beta = self.infini_beta
    if self.training:
        state = None
    else:
        state = self._infini_state
        if state is not None and state.memory.shape[0] != query.shape[0]:
            state = None
    use_ckpt = bool(self.training and self.infini_checkpoint_segments and torch.is_grad_enabled())
    if use_ckpt:
        run = _segment_closure(self, scale, update_rule)
        outputs = []
        memory = None
        norm = None
        offset = 0
        total = int(query.shape[-2])
        while offset < total:
            end = min(offset + int(self.infini_segment_len), total)
            if memory is None:
                blank = zeros_state(
                    query.shape[0], query.shape[1], query.shape[-1], value.shape[-1], query.device, query.dtype
                )
                memory = blank.memory
                norm = blank.norm
            context, memory, norm = checkpoint(
                run,
                query[:, :, offset:end, :],
                key[:, :, offset:end, :],
                value[:, :, offset:end, :],
                memory,
                norm,
                beta,
                use_reentrant=False,
            )
            outputs.append(context)
            offset = end
        context = torch.cat(outputs, dim=-2)
        # The training step consumes the whole sequence. Leave no decode state.
        self._infini_state = None
    else:
        context, state = run_infini_tokens(
            query,
            key,
            value,
            state,
            beta,
            scale,
            int(self.infini_segment_len),
            update_rule,
            rope_fn=lambda q_i, k_local: _rope_pair(self.infini_rotary, q_i, k_local),
        )
        self._infini_state = None if self.training else state.detached()
    merged = context.transpose(1, 2).contiguous().view(hidden_states.shape[0], hidden_states.shape[1], -1)
    return self.o_proj(merged), None


def reset_infini_state(model) -> None:
    for module in model.modules():
        if getattr(module, "infini_installed", False):
            module._infini_state = None


def _wrap_model_forward(model) -> None:
    if getattr(model, "_infini_forward_wrapped", False):
        return
    original = model.forward

    def wrapped(*args, **kwargs):
        past = kwargs.get("past_key_values", kwargs.get("cache"))
        if past is None and len(args) > 3:
            past = args[3]
        if past is None:
            reset_infini_state(model)
        if "past_key_values" in kwargs and "cache" not in kwargs:
            kwargs["cache"] = kwargs.pop("past_key_values")
        return original(*args, **kwargs)

    model.forward = wrapped
    model._infini_forward_wrapped = True


def install_infini_attention(
    model,
    segment_len: int = DEFAULT_SEGMENT_LEN,
    update_rule: str = UPDATE_LINEAR,
    gate_init: float = DEFAULT_GATE_INIT,
    checkpoint_segments: bool = True,
):
    """Replace each Llama attention forward. Existing projection weights stay.

    The gate starts negative so sigmoid(beta) is near 0 and the pretrained
    local attention still dominates until continual pre-training moves it.
    """
    if int(segment_len) < 1:
        raise InfiniLlamaError("segment_len must be positive")
    update_rule = normalize_update_rule(update_rule)
    rotary = model.model.rotary_emb
    layers = model.model.layers
    for layer in layers:
        attn = layer.self_attn
        if not hasattr(attn, "q_proj") or not hasattr(attn, "head_dim"):
            raise InfiniLlamaError("planner attention is not a Llama-style QKV module")
        n_heads = int(attn.q_proj.out_features // int(attn.head_dim))
        if not getattr(attn, "infini_installed", False):
            # Match the planner device; a bare Parameter() would stay on CPU.
            device = next(attn.parameters()).device
            beta = torch.nn.Parameter(
                torch.full((n_heads,), float(gate_init), device=device, dtype=torch.float32)
            )
            attn.register_parameter("infini_beta", beta)
            attn.infini_installed = True
            attn.forward = infini_llama_forward.__get__(attn, attn.__class__)
        attn.infini_segment_len = int(segment_len)
        attn.infini_update_rule = update_rule
        attn.infini_rotary = rotary
        attn.infini_checkpoint_segments = bool(checkpoint_segments)
        attn._infini_state = None
    _wrap_model_forward(model)
    # Ensure every Infini gate follows the planner device after install.
    try:
        model_device = next(model.parameters()).device
    except StopIteration:
        model_device = torch.device("cpu")
    for module in model.modules():
        if getattr(module, "infini_installed", False) and hasattr(module, "infini_beta"):
            if module.infini_beta.device != model_device:
                module.infini_beta.data = module.infini_beta.data.to(model_device)
    model.infini_attention = True
    model.infini_segment_len = int(segment_len)
    model.infini_update_rule = update_rule
    return model


def configure_planner_infini(model, enabled: bool = False, **kwargs):
    """Leave the planner untouched when ``enabled`` is false."""
    if not enabled:
        return model
    return install_infini_attention(model, **kwargs)


def infini_parameter_names(model) -> list[str]:
    return [name for name, _ in model.named_parameters() if name.endswith("infini_beta")]


def load_infini_weights(model, checkpoint, strict: bool = True):
    """Load a Model N 0.2 state dict. Does not write the source file."""
    path = Path(checkpoint)
    try:
        payload = torch.load(path, map_location="cpu", weights_only=False)
    except TypeError:
        payload = torch.load(path, map_location="cpu")
    if isinstance(payload, dict) and "state_dict" in payload:
        if payload.get("format") not in (None, FORMAT_NAME):
            raise InfiniLlamaError("not a Model N 0.2 Infini checkpoint: %s" % path)
        state = payload["state_dict"]
        if "segment_len" in payload:
            for module in model.modules():
                if getattr(module, "infini_installed", False):
                    module.infini_segment_len = int(payload["segment_len"])
        if payload.get("update_rule"):
            rule = normalize_update_rule(payload["update_rule"])
            for module in model.modules():
                if getattr(module, "infini_installed", False):
                    module.infini_update_rule = rule
    elif isinstance(payload, dict):
        state = payload
    else:
        raise InfiniLlamaError("unreadable Infini checkpoint: %s" % path)
    missing, unexpected = model.load_state_dict(state, strict=strict)
    if strict and (missing or unexpected):
        raise InfiniLlamaError("checkpoint mismatch missing=%s unexpected=%s" % (missing, unexpected))
    return model


def attach_infini_planner(model, segment_len: int = DEFAULT_SEGMENT_LEN, update_rule: str = UPDATE_LINEAR, checkpoint=None, gate_init: float = DEFAULT_GATE_INIT):
    """Enable Infini-attention on an already loaded planner. Optional weight load is read-only."""
    install_infini_attention(model, segment_len=segment_len, update_rule=update_rule, gate_init=gate_init, checkpoint_segments=False)
    if checkpoint:
        load_infini_weights(model, checkpoint, strict=True)
    # load_infini_weights maps the file through CPU; move gates back onto the planner.
    try:
        model_device = next(model.parameters()).device
    except StopIteration:
        model_device = torch.device("cpu")
    for module in model.modules():
        if getattr(module, "infini_installed", False) and hasattr(module, "infini_beta"):
            if module.infini_beta.device != model_device:
                module.infini_beta.data = module.infini_beta.data.to(model_device)
    model.eval()
    for param in model.parameters():
        param.requires_grad = False
    return model
