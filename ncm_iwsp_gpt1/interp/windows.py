"""Pad a prompt into a fixed NCM window. Only the tail is padded."""

from __future__ import annotations

import torch


def pad_window(token_ids, context_length: int, pad_id: int, device=None) -> torch.Tensor:
    """Return a ``(1, context_length)`` long tensor, truncated or right-padded."""
    context = int(context_length)
    if context < 1:
        raise ValueError("context_length must be >= 1")
    ids = [int(i) for i in list(token_ids)[:context]]
    if len(ids) < context:
        ids.extend([int(pad_id)] * (context - len(ids)))
    tensor = torch.tensor(ids, dtype=torch.long)
    if device is not None:
        tensor = tensor.to(device)
    return tensor.unsqueeze(0)


def encode_text_window(pretok, text: str, context_length: int, device=None) -> torch.Tensor:
    return pad_window(pretok.encode(text), context_length, pretok.pad_token_id, device=device)


def find_span(window_ids, span_ids) -> int | None:
    """Return the start index of ``span_ids`` in a 1-D window, or None."""
    hay = [int(i) for i in list(window_ids)]
    needle = [int(i) for i in list(span_ids)]
    if not needle:
        return None
    last = len(hay) - len(needle)
    for start in range(last + 1):
        if hay[start : start + len(needle)] == needle:
            return start
    return None
