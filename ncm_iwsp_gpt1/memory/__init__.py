"""Inference-side long-term memory for the Model N 0.2 preview.

The layer is off unless ``--memory`` is set. It does not rename the release.
``MODEL_NAME`` stays Model N 0.1. Entries are ``not_for_training``.
"""

from ncm_iwsp_gpt1.memory.chunker import WINDOW_CAP, assemble_window, chunk_document
from ncm_iwsp_gpt1.memory.orchestrator import run_memory_turn
from ncm_iwsp_gpt1.memory.paths import MemoryError, resolve_memory_dir
from ncm_iwsp_gpt1.memory.store import MemoryStore

__all__ = [
    "WINDOW_CAP",
    "MemoryError",
    "MemoryStore",
    "assemble_window",
    "chunk_document",
    "resolve_memory_dir",
    "run_memory_turn",
]
