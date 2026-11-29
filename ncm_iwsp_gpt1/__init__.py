"""NCM-iWSP-GPT1.

The writer loop scores weights written in Python. ``ncm_iwsp_gpt1.finetune``
is a separate gradient run of this architecture: untied heads, frozen
tokenizer, no post-upsample convolution. ``ncm_iwsp_gpt1.prefix_level0``
trains only a level-0 head on frozen tokenizer embeddings. The phase-1
command leaves ``predict_level0`` false and ``prefix_len`` at 1.
``train-prefix-level0-dialogue`` is a separate command for a phase-3
dialogue pack and does not widen that guard. Phase 2 is a separate
config (``configs/target_phase2.yaml``): a longer prefix filled with real
tokens. Phase 3 (``configs/target_phase3.yaml``) is an opt-in dialogue pack
and fine-tune. No dialogue corpus is selected. The default configs stay
phase 1. The gradient BookCorpus model with tied heads remains NCM-GPT1 in
nicholashui/ncm-gpt1.
"""

__version__ = "0.1.0"
# Release name of the official decode-side splice chat. The system name stays NCM-iWSP-GPT1.
MODEL_NAME = "Model N 0.1"
