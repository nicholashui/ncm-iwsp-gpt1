"""Memory directory resolution.

The directory is never an official checkpoint, tokenizer, planner, or packed
window path. It is not chosen when memory is off.
"""

from __future__ import annotations

import os
from pathlib import Path

_FORBIDDEN = (
    "tinyllama",
    "ssunroll",
    "prefix_level0",
    "prefix-head",
    "packed_windows",
    "tokenizer.pt",
    "tokenizer_iwsp",
    "model.safetensors",
    "planners",
)


class MemoryError(ValueError):
    """The memory request cannot be stored or loaded."""


def _forbidden(path: Path) -> bool:
    lowered = str(path).replace("\\", "/").lower()
    if any(marker in lowered for marker in _FORBIDDEN):
        return True
    # Model N 0.2 uses tokenizer_iwsp.pt; tokenizer.pt is not a substring of that name.
    name_l = path.name.lower()
    if "tokenizer" in name_l and name_l.endswith(".pt"):
        return True
    names = ("model.safetensors", "pytorch_model.bin", "packed_windows.pt", "tokenizer.pt", "tokenizer_iwsp.pt", "latest.pt")
    if path.name in names:
        return True
    if path.exists():
        for name in names:
            if (path / name).is_file():
                return True
    return False


def resolve_memory_dir(explicit, *, enabled: bool, environ=None) -> Path | None:
    """Return the memory directory, or None when memory is off.

    ``environ`` replaces the process environment when a caller passes a mapping.
    A missing directory when memory is on is an error. Official weight paths
    are an error. This function does not create the directory.
    """
    if not enabled:
        return None
    env = os.environ if environ is None else environ
    raw = explicit if explicit else env.get("NCM_MEMORY_DIR")
    if not raw or not str(raw).strip():
        raise MemoryError("memory requires --memory-dir or NCM_MEMORY_DIR")
    path = Path(str(raw))
    if _forbidden(path):
        raise MemoryError(
            "memory directory must not be an official checkpoint, tokenizer, planner, or packed-window path"
        )
    return path
