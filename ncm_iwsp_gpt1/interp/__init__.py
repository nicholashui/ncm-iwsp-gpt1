"""Phase-1 multi-level concept interpretability for Model N 0.2 / NCM-iWSP-GPT1.

This package remaps a transformer-centric mechanistic-interpretability
workbench onto residual VQ codes, square-scale grids, and the coarse-to-fine
generator. It does not use TransformerLens or gradient-trained SAEs.
"""

from ncm_iwsp_gpt1.interp.audit_report import InterpAudit, apply_programmed_edit, write_audit
from ncm_iwsp_gpt1.interp.cache import ActivationCache, RunOutput
from ncm_iwsp_gpt1.interp.code_lens import generator_concept_lens, square_decode_lens
from ncm_iwsp_gpt1.interp.hooks import CONCEPT_LEVELS, hook_points_from_spec
from ncm_iwsp_gpt1.interp.interventions import (
    mean_ablate_level,
    patch_levels,
    steer_codebook_entry,
    steer_running_latent,
    zero_ablate_level,
)
from ncm_iwsp_gpt1.interp.loader import HookedNCM, load_hooked_ncm

__all__ = [
    "ActivationCache",
    "CONCEPT_LEVELS",
    "HookedNCM",
    "InterpAudit",
    "RunOutput",
    "apply_programmed_edit",
    "generator_concept_lens",
    "hook_points_from_spec",
    "load_hooked_ncm",
    "mean_ablate_level",
    "patch_levels",
    "square_decode_lens",
    "steer_codebook_entry",
    "steer_running_latent",
    "write_audit",
    "zero_ablate_level",
]
