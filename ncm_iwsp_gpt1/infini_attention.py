"""Infini-attention (arXiv:2404.07143v2).

Segment-level local causal softmax attention, plus a fixed-size compressive
memory per head. The memory equations follow Munkhdalai et al.:

    A_mem = sigma(Q) M / (sigma(Q) z)          (eq. 7)
    M <- M + sigma(K)^T V                      (eq. 8, Linear)
    z <- z + sum_t sigma(K_t)                  (eq. 8)
    M <- M + sigma(K)^T (V - sigma(K) M / (sigma(K) z))   (eq. 9, Linear+Delta)
    A = sigmoid(beta) * A_mem + (1 - sigmoid(beta)) * A_dot   (eq. 10)

sigma is elementwise ELU+1 (Katharopoulos et al.). Q, K, and V are the same
states as local attention. Position embeddings are applied only to the local
Q and K, after the memory read and the memory update have used the unrotated
states.

Equation 6 writes the local softmax denominator as sqrt(d_model). Llama's
pretrained heads use 1/sqrt(head_dim). Callers pass ``scale`` as the
multiplier on QK^T. The TinyLlama installer keeps the pretrained head scale
so a closed gate reproduces that local attention inside one segment. Pass
``d_model ** -0.5`` to use the denominator written in equation 6.
"""

from __future__ import annotations

import torch
import torch.nn.functional as F
from torch import nn

PAPER_ID = "arXiv:2404.07143v2"
UPDATE_LINEAR = "linear"
UPDATE_DELTA = "linear+delta"
UPDATE_RULES = (UPDATE_LINEAR, UPDATE_DELTA)


class InfiniAttentionError(ValueError):
    pass


def normalize_update_rule(rule: str) -> str:
    name = str(rule or UPDATE_LINEAR).strip().lower().replace("_", "+").replace(" ", "")
    if name in {"linear+delta", "delta", "lineardelta"}:
        return UPDATE_DELTA
    if name in {"linear", "infini-linear"}:
        return UPDATE_LINEAR
    raise InfiniAttentionError("update rule must be 'linear' or 'linear+delta', got %r" % rule)


def elu_plus_one(values: torch.Tensor) -> torch.Tensor:
    """Elementwise ELU+1. The result is strictly positive."""
    return F.elu(values) + 1.0


def retrieve_memory(query, memory, norm, eps: float = 1e-6) -> torch.Tensor:
    """Equation 7. ``query`` is unrotated. Shapes: Q [B,H,N,Dk], M [B,H,Dk,Dv], z [B,H,Dk]."""
    sigma_q = elu_plus_one(query).float()
    numer = torch.matmul(sigma_q, memory.float())
    denom = torch.matmul(sigma_q, norm.float().unsqueeze(-1)).clamp_min(float(eps))
    return (numer / denom).to(dtype=query.dtype)


def update_memory(memory, norm, key, value, rule: str = UPDATE_LINEAR, eps: float = 1e-6):
    """Equation 8, or equation 9 with the same normalization update as equation 8.

    ``key`` and ``value`` are unrotated. The current segment is not visible to
    a retrieval that still holds the previous memory.
    """
    rule = normalize_update_rule(rule)
    sigma_k = elu_plus_one(key).float()
    value_f = value.float()
    memory_f = memory.float()
    norm_f = norm.float()
    if rule == UPDATE_DELTA:
        numer = torch.matmul(sigma_k, memory_f)
        denom = torch.matmul(sigma_k, norm_f.unsqueeze(-1)).clamp_min(float(eps))
        retrieved = numer / denom
        bound_value = value_f - retrieved
    else:
        bound_value = value_f
    binding = torch.matmul(sigma_k.transpose(-1, -2), bound_value)
    new_memory = memory_f + binding
    new_norm = norm_f + sigma_k.sum(dim=-2)
    return new_memory.to(dtype=memory.dtype), new_norm.to(dtype=norm.dtype)


def mix_attention(memory_out, local_out, beta) -> torch.Tensor:
    """Equation 10. ``beta`` is one learned scalar per head, before the sigmoid."""
    gate = torch.sigmoid(beta.float()).to(device=local_out.device, dtype=local_out.dtype)
    memory_out = memory_out.to(device=local_out.device, dtype=local_out.dtype)
    if gate.ndim == 1:
        gate = gate.view(1, -1, 1, 1)
    return gate * memory_out + (1.0 - gate) * local_out


def causal_local_attention(query, key, value, scale: float) -> torch.Tensor:
    """Causal softmax attention. ``scale`` multiplies QK^T.

    ``query`` is [B,H,Q,D] and ``key``/``value`` are [B,H,K,D] with K >= Q.
    Query i attends only through key index (K - Q + i). That is the standard
    causal mask when K == Q, and it keeps a growing local segment causal when
    only the new queries are passed in.
    """
    scores = torch.matmul(query.float(), key.float().transpose(-1, -2)) * float(scale)
    q_len = int(query.shape[-2])
    k_len = int(key.shape[-2])
    if k_len < q_len:
        raise InfiniAttentionError("local key length %s is shorter than the query length %s" % (k_len, q_len))
    q_index = torch.arange(q_len, device=scores.device).unsqueeze(1)
    k_index = torch.arange(k_len, device=scores.device).unsqueeze(0)
    allowed = k_index <= (k_len - q_len + q_index)
    scores = scores.masked_fill(~allowed.view(1, 1, q_len, k_len), torch.finfo(torch.float32).min)
    weights = torch.softmax(scores, dim=-1).to(dtype=query.dtype)
    return torch.matmul(weights, value)


class CompressiveState:
    """Fixed-size memory M and normalizer z, plus the current segment's local K/V.

    The local buffer is at most one segment. M and z do not grow with the
    number of segments.
    """

    def __init__(self, memory, norm, local_k, local_v):
        self.memory = memory
        self.norm = norm
        self.local_k = local_k
        self.local_v = local_v

    def compressive_numel(self) -> int:
        return int(self.memory.numel() + self.norm.numel())

    def local_tokens(self) -> int:
        return int(self.local_k.shape[-2])

    def detached(self) -> "CompressiveState":
        return CompressiveState(
            self.memory.detach(),
            self.norm.detach(),
            self.local_k.detach(),
            self.local_v.detach(),
        )


def zeros_state(batch, heads, d_key, d_value, device, dtype) -> CompressiveState:
    return CompressiveState(
        memory=torch.zeros(batch, heads, d_key, d_value, device=device, dtype=dtype),
        norm=torch.zeros(batch, heads, d_key, device=device, dtype=dtype),
        local_k=torch.zeros(batch, heads, 0, d_key, device=device, dtype=dtype),
        local_v=torch.zeros(batch, heads, 0, d_value, device=device, dtype=dtype),
    )


def _as_state(state, query, key_dim, value_dim) -> CompressiveState:
    if state is None:
        return zeros_state(query.shape[0], query.shape[1], key_dim, value_dim, query.device, query.dtype)
    if state.memory.shape[0] != query.shape[0]:
        return zeros_state(query.shape[0], query.shape[1], key_dim, value_dim, query.device, query.dtype)
    # Keep recurrent state on the same device/dtype as the current query.
    if (
        state.memory.device != query.device
        or state.norm.device != query.device
        or state.local_k.device != query.device
        or state.local_v.device != query.device
        or state.memory.dtype != query.dtype
        or state.norm.dtype != query.dtype
    ):
        return CompressiveState(
            state.memory.to(device=query.device, dtype=query.dtype),
            state.norm.to(device=query.device, dtype=query.dtype),
            state.local_k.to(device=query.device, dtype=query.dtype),
            state.local_v.to(device=query.device, dtype=query.dtype),
        )
    return state


def run_infini_tokens(
    query,
    key,
    value,
    state: CompressiveState | None,
    beta,
    scale: float,
    segment_len: int,
    update_rule: str = UPDATE_LINEAR,
    rope_fn=None,
    eps: float = 1e-6,
):
    """Run one or more segments. ``query``/``key``/``value`` are unrotated.

    ``rope_fn(query_slice, local_keys)`` may rotate those tensors for the
    local softmax only. It is not applied to the states written into memory.
    Returns the attention context [B,H,T,Dv] and the new state.
    """
    if int(segment_len) < 1:
        raise InfiniAttentionError("segment_len must be positive")
    update_rule = normalize_update_rule(update_rule)
    if query.shape[-2] != key.shape[-2] or key.shape[-2] != value.shape[-2]:
        raise InfiniAttentionError("Q, K, and V must cover the same new tokens")
    d_key = int(key.shape[-1])
    d_value = int(value.shape[-1])
    state = _as_state(state, query, d_key, d_value)
    memory = state.memory
    norm = state.norm
    local_k = state.local_k
    local_v = state.local_v
    outputs = []
    offset = 0
    total = int(query.shape[-2])
    while offset < total:
        room = int(segment_len) - int(local_k.shape[-2])
        if room <= 0:
            memory, norm = update_memory(memory, norm, local_k, local_v, update_rule, eps=eps)
            local_k = zeros_state(query.shape[0], query.shape[1], d_key, d_value, query.device, query.dtype).local_k
            local_v = zeros_state(query.shape[0], query.shape[1], d_key, d_value, query.device, query.dtype).local_v
            room = int(segment_len)
        take = min(room, total - offset)
        q_i = query[:, :, offset : offset + take, :]
        k_i = key[:, :, offset : offset + take, :]
        v_i = value[:, :, offset : offset + take, :]
        # Read M_{s-1} before this segment's binding is added.
        memory_out = retrieve_memory(q_i, memory, norm, eps=eps)
        local_k = torch.cat((local_k, k_i), dim=-2)
        local_v = torch.cat((local_v, v_i), dim=-2)
        if rope_fn is None:
            q_local, k_local = q_i, local_k
        else:
            q_local, k_local = rope_fn(q_i, local_k)
        local_out = causal_local_attention(q_local, k_local, local_v, scale)
        outputs.append(mix_attention(memory_out, local_out, beta))
        offset += take
        if int(local_k.shape[-2]) >= int(segment_len):
            memory, norm = update_memory(memory, norm, local_k, local_v, update_rule, eps=eps)
            local_k = local_k[:, :, 0:0, :]
            local_v = local_v[:, :, 0:0, :]
    context = torch.cat(outputs, dim=-2) if outputs else query.new_zeros(query.shape[0], query.shape[1], 0, d_value)
    return context, CompressiveState(memory, norm, local_k, local_v)


def rotate_half(states: torch.Tensor) -> torch.Tensor:
    first = states[..., : states.shape[-1] // 2]
    second = states[..., states.shape[-1] // 2 :]
    return torch.cat((-second, first), dim=-1)


def apply_rope(states: torch.Tensor, cos: torch.Tensor, sin: torch.Tensor) -> torch.Tensor:
    """Rotate ``states`` [B,H,S,D] with cos/sin [B,S,D] or [B,1,S,D]."""
    if cos.ndim == 3:
        cos = cos.unsqueeze(1)
        sin = sin.unsqueeze(1)
    return (states * cos) + (rotate_half(states) * sin)


class InfiniMultiHead(nn.Module):
    """Small multi-head Infini-attention block for tests and reference runs.

    Projections are ordinary linear maps. This is not the TinyLlama module.
    Position embeddings, when ``use_rope`` is on, touch only the local Q/K.
    """

    def __init__(
        self,
        d_model: int,
        n_heads: int,
        segment_len: int,
        update_rule: str = UPDATE_LINEAR,
        gate_init: float = -5.0,
        scale: float | None = None,
        use_rope: bool = False,
        rope_theta: float = 10000.0,
    ):
        super().__init__()
        if d_model % n_heads != 0:
            raise InfiniAttentionError("d_model must divide evenly across heads")
        self.d_model = int(d_model)
        self.n_heads = int(n_heads)
        self.head_dim = int(d_model // n_heads)
        self.segment_len = int(segment_len)
        self.update_rule = normalize_update_rule(update_rule)
        self.scale = float(self.head_dim**-0.5 if scale is None else scale)
        self.use_rope = bool(use_rope)
        self.q_proj = nn.Linear(d_model, d_model, bias=False)
        self.k_proj = nn.Linear(d_model, d_model, bias=False)
        self.v_proj = nn.Linear(d_model, d_model, bias=False)
        self.o_proj = nn.Linear(d_model, d_model, bias=False)
        self.beta = nn.Parameter(torch.full((self.n_heads,), float(gate_init)))
        inv_freq = 1.0 / (
            float(rope_theta) ** (torch.arange(0, self.head_dim, 2, dtype=torch.float) / self.head_dim)
        )
        self.register_buffer("inv_freq", inv_freq, persistent=False)

    def _project(self, hidden):
        batch, length, _ = hidden.shape
        query = self.q_proj(hidden).view(batch, length, self.n_heads, self.head_dim).transpose(1, 2)
        key = self.k_proj(hidden).view(batch, length, self.n_heads, self.head_dim).transpose(1, 2)
        value = self.v_proj(hidden).view(batch, length, self.n_heads, self.head_dim).transpose(1, 2)
        return query, key, value

    def _rope_fn(self, query, local_keys):
        if not self.use_rope:
            return query, local_keys
        key_pos = torch.arange(local_keys.shape[-2], device=local_keys.device).unsqueeze(0)
        query_pos = key_pos[:, -query.shape[-2] :]
        return _rope_with_inv_freq(query, query_pos, self.inv_freq), _rope_with_inv_freq(
            local_keys, key_pos, self.inv_freq
        )

    def forward(self, hidden, state: CompressiveState | None = None):
        query, key, value = self._project(hidden)
        rope_fn = self._rope_fn if self.use_rope else None
        context, state = run_infini_tokens(
            query,
            key,
            value,
            state,
            self.beta,
            self.scale,
            self.segment_len,
            self.update_rule,
            rope_fn=rope_fn,
        )
        merged = context.transpose(1, 2).contiguous().view(hidden.shape[0], hidden.shape[1], self.d_model)
        return self.o_proj(merged), state


def _rope_with_inv_freq(states, positions, inv_freq):
    freqs = positions.float().unsqueeze(-1) * inv_freq.to(device=states.device, dtype=torch.float)
    emb = torch.cat((freqs, freqs), dim=-1)
    cos = emb.cos().unsqueeze(1).to(dtype=states.dtype)
    sin = emb.sin().unsqueeze(1).to(dtype=states.dtype)
    return apply_rope(states, cos, sin)
