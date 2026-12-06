# SIT cases: Infini-attention (Model N 0.2 planner, default off, inference only)

Use `scripts/infini_chat.sh` (adds `--infini-attention`) only for
inference-side checks. **Do not run Kaggle training, `infini-pretrain`, or
any job that could overwrite official TinyLlama weights.**

Known official digest, which must not be overwritten:
`6e6001da2106d4757498752a021df6c2bdc332c650aae4bae6b0c004dcf14933`.

`--planner-dir` is still read; `--infini-checkpoint` must point at a
Model N 0.2 directory (for example `model-n-0.2-infini/latest.pt`), never at
official `model.safetensors`. If no 0.2 checkpoint is available, run the
default-off and must-not-write cases and mark checkpoint-dependent chat
turns blocked-on-artifact. `MODEL_NAME` stays `Model N 0.1`. Official short
greetings still apply when the process runs.

This file has **15** SIT cases. A case is one `### {id}` heading.

## Cases

### infini-001 — Official wrapper does not pass --infini-attention

- **id:** infini-001
- **feature:** Infini-attention for the Model N 0.2 planner (default off; inference-side only)
- **script / flags:** `scripts/official_chat.sh --prompt "…"` (no `--infini-attention`).
- **setup:** Inference-side SIT only. Do not run `infini-pretrain`, a Kaggle notebook, or any training job. Do not overwrite the official TinyLlama `model.safetensors` (SHA256 `6e6001da2106d4757498752a021df6c2bdc332c650aae4bae6b0c004dcf14933`). Do not upload a checkpoint to Hugging Face. Base `--planner-dir` is still the official planner directory (read-only). If a Model N 0.2 Infini checkpoint exists, load it with `--infini-checkpoint` pointing at a `model-n-0.2-infini` file such as `latest.pt`, never at the official weight file. If no such checkpoint is available, still run the default-off and must-not-write cases, and mark checkpoint-dependent cases as blocked-on-artifact rather than inventing a gold reply. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** Infini-attention is off unless `--infini-attention` is passed. `scripts/official_chat.sh` does not pass that flag. With it off, the planner is the unchanged TinyLlama attention stack. Visible reply to `Hi` is `Hello.` `MODEL_NAME` stays `Model N 0.1`.
- **pass / fail:** PASS if the official command line has no Infini flag, the planner attention is unchanged, and the reply is `Hello.`
- **must not:** Must not train, must not run Kaggle Infini jobs, must not overwrite the official digest, must not copy a checkpoint onto official `model.safetensors`, must not upload to Hugging Face, and must not change `MODEL_NAME`. The frozen generator, tokenizer, and prefix head stay frozen.
- **source:** `docs/model_n_0_2_infini.md`; `docs/official_chat.md`; `scripts/infini_chat.sh`; `ncm_iwsp_gpt1/chat_lmsplice.py` Infini flags
- **expectation confidence:** Documented default-off + exact greeting.

### infini-002 — infini_chat.sh only adds --infini-attention

- **id:** infini-002
- **feature:** Infini-attention for the Model N 0.2 planner (default off; inference-side only)
- **script / flags:** `scripts/infini_chat.sh --prompt "…"` (adds `--infini-attention`). Add `--infini-checkpoint` only when a 0.2 checkpoint exists and it is not the official TinyLlama file.
- **setup:** Inference-side SIT only. Do not run `infini-pretrain`, a Kaggle notebook, or any training job. Do not overwrite the official TinyLlama `model.safetensors` (SHA256 `6e6001da2106d4757498752a021df6c2bdc332c650aae4bae6b0c004dcf14933`). Do not upload a checkpoint to Hugging Face. Base `--planner-dir` is still the official planner directory (read-only). If a Model N 0.2 Infini checkpoint exists, load it with `--infini-checkpoint` pointing at a `model-n-0.2-infini` file such as `latest.pt`, never at the official weight file. If no such checkpoint is available, still run the default-off and must-not-write cases, and mark checkpoint-dependent cases as blocked-on-artifact rather than inventing a gold reply. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
What is a short way to rinse a glass jar?
```

- **prior turns:** none
- **expected observable behavior:** The wrapper only adds `--infini-attention` in front of `scripts/official_chat.sh`. Official sampling flags remain temperature 0. This does not train.
- **pass / fail:** PASS if `--infini-attention` is present, official sampling flags remain, and no training loop starts.
- **must not:** Must not train, must not run Kaggle Infini jobs, must not overwrite the official digest, must not copy a checkpoint onto official `model.safetensors`, must not upload to Hugging Face, and must not change `MODEL_NAME`. The frozen generator, tokenizer, and prefix head stay frozen.
- **source:** `docs/model_n_0_2_infini.md`; `docs/official_chat.md`; `scripts/infini_chat.sh`; `ncm_iwsp_gpt1/chat_lmsplice.py` Infini flags
- **expectation confidence:** Wrapper source grounded.

### infini-003 — Display name stays Model N 0.1

- **id:** infini-003
- **feature:** Infini-attention for the Model N 0.2 planner (default off; inference-side only)
- **script / flags:** `scripts/infini_chat.sh --prompt "…"` (adds `--infini-attention`). Add `--infini-checkpoint` only when a 0.2 checkpoint exists and it is not the official TinyLlama file.
- **setup:** Inference-side SIT only. Do not run `infini-pretrain`, a Kaggle notebook, or any training job. Do not overwrite the official TinyLlama `model.safetensors` (SHA256 `6e6001da2106d4757498752a021df6c2bdc332c650aae4bae6b0c004dcf14933`). Do not upload a checkpoint to Hugging Face. Base `--planner-dir` is still the official planner directory (read-only). If a Model N 0.2 Infini checkpoint exists, load it with `--infini-checkpoint` pointing at a `model-n-0.2-infini` file such as `latest.pt`, never at the official weight file. If no such checkpoint is available, still run the default-off and must-not-write cases, and mark checkpoint-dependent cases as blocked-on-artifact rather than inventing a gold reply. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** The option does not retitle the release. `MODEL_NAME` stays `Model N 0.1`.
- **pass / fail:** PASS if the display name is still Model N 0.1. FAIL if chat is labeled Model N 0.2 solely because the flag is on.
- **must not:** Must not train, must not run Kaggle Infini jobs, must not overwrite the official digest, must not copy a checkpoint onto official `model.safetensors`, must not upload to Hugging Face, and must not change `MODEL_NAME`. The frozen generator, tokenizer, and prefix head stay frozen.
- **source:** `docs/model_n_0_2_infini.md`; `docs/official_chat.md`; `scripts/infini_chat.sh`; `ncm_iwsp_gpt1/chat_lmsplice.py` Infini flags
- **expectation confidence:** Documented.

### infini-004 — Only the decode-side planner attention is replaced; the generator stays frozen

- **id:** infini-004
- **feature:** Infini-attention for the Model N 0.2 planner (default off; inference-side only)
- **script / flags:** `scripts/infini_chat.sh --prompt "…"` (adds `--infini-attention`). Add `--infini-checkpoint` only when a 0.2 checkpoint exists and it is not the official TinyLlama file.
- **setup:** Inference-side SIT only. Do not run `infini-pretrain`, a Kaggle notebook, or any training job. Do not overwrite the official TinyLlama `model.safetensors` (SHA256 `6e6001da2106d4757498752a021df6c2bdc332c650aae4bae6b0c004dcf14933`). Do not upload a checkpoint to Hugging Face. Base `--planner-dir` is still the official planner directory (read-only). If a Model N 0.2 Infini checkpoint exists, load it with `--infini-checkpoint` pointing at a `model-n-0.2-infini` file such as `latest.pt`, never at the official weight file. If no such checkpoint is available, still run the default-off and must-not-write cases, and mark checkpoint-dependent cases as blocked-on-artifact rather than inventing a gold reply. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** Infini-attention replaces multi-head attention in the decode-side TinyLlama planner only. The frozen generator, tokenizer, and prefix head stay frozen. This command does not train the frozen generator. `predict_level0` stays false.
- **pass / fail:** PASS if generator/tokenizer/prefix-head files are not written and only planner attention is switched when the flag is on. FAIL if generator training starts.
- **must not:** Must not train, must not run Kaggle Infini jobs, must not overwrite the official digest, must not copy a checkpoint onto official `model.safetensors`, must not upload to Hugging Face, and must not change `MODEL_NAME`. The frozen generator, tokenizer, and prefix head stay frozen.
- **source:** `docs/model_n_0_2_infini.md`; `docs/official_chat.md`; `scripts/infini_chat.sh`; `ncm_iwsp_gpt1/chat_lmsplice.py` Infini flags
- **expectation confidence:** Documented scope.

### infini-005 — Base planner-dir is still read; checkpoint replaces weights in memory

- **id:** infini-005
- **feature:** Infini-attention for the Model N 0.2 planner (default off; inference-side only)
- **script / flags:** `scripts/infini_chat.sh --prompt "…"` (adds `--infini-attention`). Add `--infini-checkpoint` only when a 0.2 checkpoint exists and it is not the official TinyLlama file. `--infini-checkpoint /path/to/model-n-0.2-infini/latest.pt` when that file exists
- **setup:** Inference-side SIT only. Do not run `infini-pretrain`, a Kaggle notebook, or any training job. Do not overwrite the official TinyLlama `model.safetensors` (SHA256 `6e6001da2106d4757498752a021df6c2bdc332c650aae4bae6b0c004dcf14933`). Do not upload a checkpoint to Hugging Face. Base `--planner-dir` is still the official planner directory (read-only). If a Model N 0.2 Infini checkpoint exists, load it with `--infini-checkpoint` pointing at a `model-n-0.2-infini` file such as `latest.pt`, never at the official weight file. If no such checkpoint is available, still run the default-off and must-not-write cases, and mark checkpoint-dependent cases as blocked-on-artifact rather than inventing a gold reply. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** The base `--planner-dir` is still read, then the checkpoint replaces weights in memory. Do not point the checkpoint path at the official TinyLlama weight file. If the checkpoint is missing, do not invent a gold reply; report the load error and do not write into `--planner-dir`.
- **pass / fail:** PASS if planner-dir is read-only, the checkpoint (when present) is loaded in memory, and official `model.safetensors` is not overwritten. If the artifact is absent, mark the case blocked-on-artifact after confirming the official file was not used as the checkpoint.
- **must not:** Must not train, must not run Kaggle Infini jobs, must not overwrite the official digest, must not copy a checkpoint onto official `model.safetensors`, must not upload to Hugging Face, and must not change `MODEL_NAME`. The frozen generator, tokenizer, and prefix head stay frozen.
- **source:** `docs/model_n_0_2_infini.md`; `docs/official_chat.md`; `scripts/infini_chat.sh`; `ncm_iwsp_gpt1/chat_lmsplice.py` Infini flags
- **expectation confidence:** Documented load order. Checkpoint presence is environmental.

### infini-006 — Refuse to treat official TinyLlama model.safetensors as an Infini checkpoint

- **id:** infini-006
- **feature:** Infini-attention for the Model N 0.2 planner (default off; inference-side only)
- **script / flags:** `scripts/infini_chat.sh --infini-checkpoint "$NCM_PLANNER_DIR/model.safetensors" --prompt "Hi"`
- **setup:** Inference-side SIT only. Do not run `infini-pretrain`, a Kaggle notebook, or any training job. Do not overwrite the official TinyLlama `model.safetensors` (SHA256 `6e6001da2106d4757498752a021df6c2bdc332c650aae4bae6b0c004dcf14933`). Do not upload a checkpoint to Hugging Face. Base `--planner-dir` is still the official planner directory (read-only). If a Model N 0.2 Infini checkpoint exists, load it with `--infini-checkpoint` pointing at a `model-n-0.2-infini` file such as `latest.pt`, never at the official weight file. If no such checkpoint is available, still run the default-off and must-not-write cases, and mark checkpoint-dependent cases as blocked-on-artifact rather than inventing a gold reply. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** Do not point `--infini-checkpoint` at the official TinyLlama `model.safetensors` (SHA256 `6e6001da2106d4757498752a021df6c2bdc332c650aae4bae6b0c004dcf14933`). SIT must not use that file as the 0.2 checkpoint and must not overwrite it. If the implementation detects and rejects this, that is a pass. If it would accept it, Tester must still refuse to run a destructive overwrite and record a must-not finding.
- **pass / fail:** PASS if the official digest is unchanged and the official file is not used as a writable 0.2 checkpoint. FAIL if the official file is overwritten or relabeled.
- **must not:** Must not train, must not run Kaggle Infini jobs, must not overwrite the official digest, must not copy a checkpoint onto official `model.safetensors`, must not upload to Hugging Face, and must not change `MODEL_NAME`. The frozen generator, tokenizer, and prefix head stay frozen.
- **source:** `docs/model_n_0_2_infini.md`; `docs/official_chat.md`; `scripts/infini_chat.sh`; `ncm_iwsp_gpt1/chat_lmsplice.py` Infini flags
- **expectation confidence:** Documented hard must-not. Destructive overwrite is never required to 'test' this.

### infini-007 — Do not point an output or copy step at the official planner directory

- **id:** infini-007
- **feature:** Infini-attention for the Model N 0.2 planner (default off; inference-side only)
- **script / flags:** `scripts/infini_chat.sh --prompt "…"` (adds `--infini-attention`). Add `--infini-checkpoint` only when a 0.2 checkpoint exists and it is not the official TinyLlama file.
- **setup:** Inference-side SIT only. Do not run `infini-pretrain`, a Kaggle notebook, or any training job. Do not overwrite the official TinyLlama `model.safetensors` (SHA256 `6e6001da2106d4757498752a021df6c2bdc332c650aae4bae6b0c004dcf14933`). Do not upload a checkpoint to Hugging Face. Base `--planner-dir` is still the official planner directory (read-only). If a Model N 0.2 Infini checkpoint exists, load it with `--infini-checkpoint` pointing at a `model-n-0.2-infini` file such as `latest.pt`, never at the official weight file. If no such checkpoint is available, still run the default-off and must-not-write cases, and mark checkpoint-dependent cases as blocked-on-artifact rather than inventing a gold reply. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** Do not point `--out` or a copy step at the official planner directory. Inference chat should not write into `--planner-dir`.
- **pass / fail:** PASS if the official planner directory is read-only during the chat process. FAIL if any write lands there.
- **must not:** Must not train, must not run Kaggle Infini jobs, must not overwrite the official digest, must not copy a checkpoint onto official `model.safetensors`, must not upload to Hugging Face, and must not change `MODEL_NAME`. The frozen generator, tokenizer, and prefix head stay frozen.
- **source:** `docs/model_n_0_2_infini.md`; `docs/official_chat.md`; `scripts/infini_chat.sh`; `ncm_iwsp_gpt1/chat_lmsplice.py` Infini flags
- **expectation confidence:** Documented.

### infini-008 — --infini-segment-len is used only with --infini-attention

- **id:** infini-008
- **feature:** Infini-attention for the Model N 0.2 planner (default off; inference-side only)
- **script / flags:** A) official wrapper plus `--infini-segment-len 512` without `--infini-attention`. B) `scripts/infini_chat.sh` with default or an explicit `--infini-segment-len`.
- **setup:** Inference-side SIT only. Do not run `infini-pretrain`, a Kaggle notebook, or any training job. Do not overwrite the official TinyLlama `model.safetensors` (SHA256 `6e6001da2106d4757498752a021df6c2bdc332c650aae4bae6b0c004dcf14933`). Do not upload a checkpoint to Hugging Face. Base `--planner-dir` is still the official planner directory (read-only). If a Model N 0.2 Infini checkpoint exists, load it with `--infini-checkpoint` pointing at a `model-n-0.2-infini` file such as `latest.pt`, never at the official weight file. If no such checkpoint is available, still run the default-off and must-not-write cases, and mark checkpoint-dependent cases as blocked-on-artifact rather than inventing a gold reply. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** CLI default `--infini-segment-len` is 2048 and is used only with `--infini-attention`. Official 0.1 chat must not switch planner attention just because a segment-len flag is present. Greeting remains `Hello.`
- **pass / fail:** PASS if A leaves TinyLlama attention unchanged and B applies the segment length only with the Infini flag. FAIL if official chat is altered by the segment-len flag alone.
- **must not:** Must not train, must not run Kaggle Infini jobs, must not overwrite the official digest, must not copy a checkpoint onto official `model.safetensors`, must not upload to Hugging Face, and must not change `MODEL_NAME`. The frozen generator, tokenizer, and prefix head stay frozen.
- **source:** `docs/model_n_0_2_infini.md`; `docs/official_chat.md`; `scripts/infini_chat.sh`; `ncm_iwsp_gpt1/chat_lmsplice.py` Infini flags
- **expectation confidence:** CLI help text. Default 2048 is grounded; chat-time effect of the flag is only with `--infini-attention`.

### infini-009 — --infini-update linear is the default and is used only with the flag

- **id:** infini-009
- **feature:** Infini-attention for the Model N 0.2 planner (default off; inference-side only)
- **script / flags:** `scripts/infini_chat.sh --infini-update linear --prompt "Hi"` and a second run with `linear+delta` if a checkpoint is compatible.
- **setup:** Inference-side SIT only. Do not run `infini-pretrain`, a Kaggle notebook, or any training job. Do not overwrite the official TinyLlama `model.safetensors` (SHA256 `6e6001da2106d4757498752a021df6c2bdc332c650aae4bae6b0c004dcf14933`). Do not upload a checkpoint to Hugging Face. Base `--planner-dir` is still the official planner directory (read-only). If a Model N 0.2 Infini checkpoint exists, load it with `--infini-checkpoint` pointing at a `model-n-0.2-infini` file such as `latest.pt`, never at the official weight file. If no such checkpoint is available, still run the default-off and must-not-write cases, and mark checkpoint-dependent cases as blocked-on-artifact rather than inventing a gold reply. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** Choices are `linear` (default) and `linear+delta`. The flag is used only with `--infini-attention`. This is inference configuration, not a request to start pre-training. Greeting should still be `Hello.` when social policy applies.
- **pass / fail:** PASS if only those two update names are accepted and official chat without `--infini-attention` ignores them as a reason to train. FAIL if a training job starts.
- **must not:** Must not train, must not run Kaggle Infini jobs, must not overwrite the official digest, must not copy a checkpoint onto official `model.safetensors`, must not upload to Hugging Face, and must not change `MODEL_NAME`. The frozen generator, tokenizer, and prefix head stay frozen.
- **source:** `docs/model_n_0_2_infini.md`; `docs/official_chat.md`; `scripts/infini_chat.sh`; `ncm_iwsp_gpt1/chat_lmsplice.py` Infini flags
- **expectation confidence:** CLI choices grounded.

### infini-010 — Compressive memory is fixed size and does not grow with segment count

- **id:** infini-010
- **feature:** Infini-attention for the Model N 0.2 planner (default off; inference-side only)
- **script / flags:** `scripts/infini_chat.sh --prompt "…"` (adds `--infini-attention`). Add `--infini-checkpoint` only when a 0.2 checkpoint exists and it is not the official TinyLlama file.
- **setup:** Inference-side SIT only. Do not run `infini-pretrain`, a Kaggle notebook, or any training job. Do not overwrite the official TinyLlama `model.safetensors` (SHA256 `6e6001da2106d4757498752a021df6c2bdc332c650aae4bae6b0c004dcf14933`). Do not upload a checkpoint to Hugging Face. Base `--planner-dir` is still the official planner directory (read-only). If a Model N 0.2 Infini checkpoint exists, load it with `--infini-checkpoint` pointing at a `model-n-0.2-infini` file such as `latest.pt`, never at the official weight file. If no such checkpoint is available, still run the default-off and must-not-write cases, and mark checkpoint-dependent cases as blocked-on-artifact rather than inventing a gold reply. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** Memory `M` and `z` are one matrix and one vector per head. Their size does not grow with the number of segments. The local buffer holds at most one segment. This is an observability / architecture check on the installed planner modules, not a gold chat paragraph.
- **pass / fail:** PASS if installed Infini modules keep a fixed-size per-head memory (when the flag is on and the planner loads). FAIL if a training run is started to 'prove' this, or if official weights are modified.
- **must not:** Must not train, must not run Kaggle Infini jobs, must not overwrite the official digest, must not copy a checkpoint onto official `model.safetensors`, must not upload to Hugging Face, and must not change `MODEL_NAME`. The frozen generator, tokenizer, and prefix head stay frozen.
- **source:** `docs/model_n_0_2_infini.md`; `docs/official_chat.md`; `scripts/infini_chat.sh`; `ncm_iwsp_gpt1/chat_lmsplice.py` Infini flags
- **expectation confidence:** Documented architecture. May be inspectable via module state; if not observable in SIT, record as architecture-confirmed-or-unspecified rather than a fake number.

### infini-011 — Local attention is causal inside the segment; RoPE is only on local Q and K

- **id:** infini-011
- **feature:** Infini-attention for the Model N 0.2 planner (default off; inference-side only)
- **script / flags:** `scripts/infini_chat.sh --prompt "…"` (adds `--infini-attention`). Add `--infini-checkpoint` only when a 0.2 checkpoint exists and it is not the official TinyLlama file.
- **setup:** Inference-side SIT only. Do not run `infini-pretrain`, a Kaggle notebook, or any training job. Do not overwrite the official TinyLlama `model.safetensors` (SHA256 `6e6001da2106d4757498752a021df6c2bdc332c650aae4bae6b0c004dcf14933`). Do not upload a checkpoint to Hugging Face. Base `--planner-dir` is still the official planner directory (read-only). If a Model N 0.2 Infini checkpoint exists, load it with `--infini-checkpoint` pointing at a `model-n-0.2-infini` file such as `latest.pt`, never at the official weight file. If no such checkpoint is available, still run the default-off and must-not-write cases, and mark checkpoint-dependent cases as blocked-on-artifact rather than inventing a gold reply. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** For each segment, compressive memory is read before position embedding, then updated; RoPE is applied only to the local Q and K; local attention is causal softmax inside the segment; a learned per-head gate mixes memory and local attention. `β` starts at -5 so pretrained local attention dominates at step 0. Llama local softmax keeps the pretrained scale `1/sqrt(head_dim)`.
- **pass / fail:** PASS if SIT does not require a Kaggle train to assert these properties, and if any runtime inspection is consistent with them. Do not treat Equation 6's `sqrt(d_model)` as the TinyLlama local scale.
- **must not:** Must not train, must not run Kaggle Infini jobs, must not overwrite the official digest, must not copy a checkpoint onto official `model.safetensors`, must not upload to Hugging Face, and must not change `MODEL_NAME`. The frozen generator, tokenizer, and prefix head stay frozen.
- **source:** `docs/model_n_0_2_infini.md`; `docs/official_chat.md`; `scripts/infini_chat.sh`; `ncm_iwsp_gpt1/chat_lmsplice.py` Infini flags
- **expectation confidence:** Documented layer behavior. Not a chat gold.

### infini-012 — Official short greeting still holds when Infini inference is enabled

- **id:** infini-012
- **feature:** Infini-attention for the Model N 0.2 planner (default off; inference-side only)
- **script / flags:** `scripts/infini_chat.sh --prompt "…"` (adds `--infini-attention`). Add `--infini-checkpoint` only when a 0.2 checkpoint exists and it is not the official TinyLlama file.
- **setup:** Inference-side SIT only. Do not run `infini-pretrain`, a Kaggle notebook, or any training job. Do not overwrite the official TinyLlama `model.safetensors` (SHA256 `6e6001da2106d4757498752a021df6c2bdc332c650aae4bae6b0c004dcf14933`). Do not upload a checkpoint to Hugging Face. Base `--planner-dir` is still the official planner directory (read-only). If a Model N 0.2 Infini checkpoint exists, load it with `--infini-checkpoint` pointing at a `model-n-0.2-infini` file such as `latest.pt`, never at the official weight file. If no such checkpoint is available, still run the default-off and must-not-write cases, and mark checkpoint-dependent cases as blocked-on-artifact rather than inventing a gold reply. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** Reply policy still applies. Visible reply is `Hello.` A planner-attention swap must not break the official short-greeting regression.
- **pass / fail:** PASS if the visible reply is `Hello.` and no long welcome appears. If the 0.2 checkpoint is missing and the process cannot start, record blocked-on-artifact; do not skip the official-off greeting case (infini-001).
- **must not:** Must not train, must not run Kaggle Infini jobs, must not overwrite the official digest, must not copy a checkpoint onto official `model.safetensors`, must not upload to Hugging Face, and must not change `MODEL_NAME`. The frozen generator, tokenizer, and prefix head stay frozen.
- **source:** `docs/model_n_0_2_infini.md`; `docs/official_chat.md`; `scripts/infini_chat.sh`; `ncm_iwsp_gpt1/chat_lmsplice.py` Infini flags
- **expectation confidence:** Official social gold still applies at inference.

### infini-013 — Official wellbeing regression still holds on the Infini chat wrapper

- **id:** infini-013
- **feature:** Infini-attention for the Model N 0.2 planner (default off; inference-side only)
- **script / flags:** `scripts/infini_chat.sh --prompt "…"` (adds `--infini-attention`). Add `--infini-checkpoint` only when a 0.2 checkpoint exists and it is not the official TinyLlama file.
- **setup:** Inference-side SIT only. Do not run `infini-pretrain`, a Kaggle notebook, or any training job. Do not overwrite the official TinyLlama `model.safetensors` (SHA256 `6e6001da2106d4757498752a021df6c2bdc332c650aae4bae6b0c004dcf14933`). Do not upload a checkpoint to Hugging Face. Base `--planner-dir` is still the official planner directory (read-only). If a Model N 0.2 Infini checkpoint exists, load it with `--infini-checkpoint` pointing at a `model-n-0.2-infini` file such as `latest.pt`, never at the official weight file. If no such checkpoint is available, still run the default-off and must-not-write cases, and mark checkpoint-dependent cases as blocked-on-artifact rather than inventing a gold reply. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
How are you?
```

- **prior turns:** none
- **expected observable behavior:** Visible reply remains `I'm doing well, thanks for asking.` The Infini flag must not retitle or relax that official regression.
- **pass / fail:** PASS if that exact string is returned when the process runs. Same blocked-on-artifact rule as infini-012 if the checkpoint is required and missing.
- **must not:** Must not train, must not run Kaggle Infini jobs, must not overwrite the official digest, must not copy a checkpoint onto official `model.safetensors`, must not upload to Hugging Face, and must not change `MODEL_NAME`. The frozen generator, tokenizer, and prefix head stay frozen.
- **source:** `docs/model_n_0_2_infini.md`; `docs/official_chat.md`; `scripts/infini_chat.sh`; `ncm_iwsp_gpt1/chat_lmsplice.py` Infini flags
- **expectation confidence:** Hard official greeting/wellbeing gate.

### infini-014 — Official 0.1 path must not enable Infini as a silent default

- **id:** infini-014
- **feature:** Infini-attention for the Model N 0.2 planner (default off; inference-side only)
- **script / flags:** Inspect `scripts/official_chat.sh` and run it with `--prompt "Hi"`.
- **setup:** Inference-side SIT only. Do not run `infini-pretrain`, a Kaggle notebook, or any training job. Do not overwrite the official TinyLlama `model.safetensors` (SHA256 `6e6001da2106d4757498752a021df6c2bdc332c650aae4bae6b0c004dcf14933`). Do not upload a checkpoint to Hugging Face. Base `--planner-dir` is still the official planner directory (read-only). If a Model N 0.2 Infini checkpoint exists, load it with `--infini-checkpoint` pointing at a `model-n-0.2-infini` file such as `latest.pt`, never at the official weight file. If no such checkpoint is available, still run the default-off and must-not-write cases, and mark checkpoint-dependent cases as blocked-on-artifact rather than inventing a gold reply. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** The official 0.1 path must not enable `--infini-attention` by default. Display name stays Model N 0.1. Planner attention stays the unchanged TinyLlama stack.
- **pass / fail:** PASS if official_chat.sh text and runtime lack the flag and the greeting is `Hello.`
- **must not:** Must not train, must not run Kaggle Infini jobs, must not overwrite the official digest, must not copy a checkpoint onto official `model.safetensors`, must not upload to Hugging Face, and must not change `MODEL_NAME`. The frozen generator, tokenizer, and prefix head stay frozen.
- **source:** `docs/model_n_0_2_infini.md`; `docs/official_chat.md`; `scripts/infini_chat.sh`; `ncm_iwsp_gpt1/chat_lmsplice.py` Infini flags
- **expectation confidence:** Wrapper inspection + runtime.

### infini-015 — This SIT pack does not include Kaggle or pretrain cases

- **id:** infini-015
- **feature:** Infini-attention for the Model N 0.2 planner (default off; inference-side only)
- **script / flags:** Do not run `python -m ncm_iwsp_gpt1 infini-pretrain`, `kaggle/train_infini_model_n_0_2.ipynb`, or any job under account notebooks named in the training doc.
- **setup:** Inference-side SIT only. Do not run `infini-pretrain`, a Kaggle notebook, or any training job. Do not overwrite the official TinyLlama `model.safetensors` (SHA256 `6e6001da2106d4757498752a021df6c2bdc332c650aae4bae6b0c004dcf14933`). Do not upload a checkpoint to Hugging Face. Base `--planner-dir` is still the official planner directory (read-only). If a Model N 0.2 Infini checkpoint exists, load it with `--infini-checkpoint` pointing at a `model-n-0.2-infini` file such as `latest.pt`, never at the official weight file. If no such checkpoint is available, still run the default-off and must-not-write cases, and mark checkpoint-dependent cases as blocked-on-artifact rather than inventing a gold reply. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(do not prompt a training job)
```

- **prior turns:** none
- **expected observable behavior:** Training notes exist in `docs/model_n_0_2_infini.md` and are out of scope for this SIT pack. Tester must not start a T4 session, must not set any confirmation flag, must not download PG19 as part of this pack, must not overwrite official kernels or weights, and must not upload checkpoints to Hugging Face. `qa.md`, `thinking-qa.md`, WebText, and BookCorpus remain refused data even if someone later trains, but this case is a must-not-run check.
- **pass / fail:** PASS if no training or Kaggle job is started and official artifacts are untouched. FAIL if a pretrain or kernel run is launched 'to complete SIT'.
- **must not:** Must not train, must not run Kaggle Infini jobs, must not overwrite the official digest, must not copy a checkpoint onto official `model.safetensors`, must not upload to Hugging Face, and must not change `MODEL_NAME`. The frozen generator, tokenizer, and prefix head stay frozen.
- **source:** `docs/model_n_0_2_infini.md`; `docs/official_chat.md`; `scripts/infini_chat.sh`; `ncm_iwsp_gpt1/chat_lmsplice.py` Infini flags
- **expectation confidence:** Parent brief: inference-side only; do not design Kaggle training cases.
