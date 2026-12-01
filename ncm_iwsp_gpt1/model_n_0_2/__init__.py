"""Model N 0.2 planner-LoRA and custom GRPO.

This package is the 0.2 line only. Importing it does not turn reinforcement
learning on in official chat, and it does not change ``MODEL_NAME`` (that
stays Model N 0.1). The frozen generator is not trained here.
"""

from ncm_iwsp_gpt1.model_n_0_2.rollout import LOGPROB_HOOK

__all__ = ["LOGPROB_HOOK"]
