# Model N 0.2 planner-LoRA GRPO

This directory is the Model N 0.2 reinforcement-learning line for **NCM-iWSP-GPT1**. It is not NCM-GPT1. It does not change Model N 0.1.

Official chat is not a causal next-token language model. One turn is:

1. The prefix head predicts level 0.
2. The frozen generator samples later residual VQ levels and VQ decode reconstructs one window.
3. `plan_post_prefix_tokens` asks a TinyLlama planner for an Assistant body. Reply policy may replace that text.
4. `splice_decoded_ids` writes the official Assistant opening and that body into the window.
5. `slice_reply` keeps the visible reply. The reward sees that string.

There is no `ssunroll` symbol in this repository. The 0.2 rollout calls those three functions. Do not treat the planner sample as the thing the reward scored.

## Logprob hook

`teacher_force_planner_tokens_of_spliced_visible_reply`

GRPO logprobs are teacher-forced on the planner-tokenizer encoding of the **spliced visible reply**, with the same banned-id mask the official sampler uses. They are not the raw planner-token logprobs when those tokens decode to a different string.

| Status | Meaning | Loss |
| --- | --- | --- |
| `aligned` | Sampled planner text matches the visible reply, and the planner tokenizer round-trips it. | Train. |
| `policy_substituted` | Reply policy or the slice changed the text, or the planner was not called (greetings, refusals). Logprobs still describe the visible reply. | Masked, unless `train_on_policy_substitutions` is set. |
| `unaligned` | The planner tokenizer cannot round-trip the visible reply. | Masked. |

Residual risk: official window ids are GPT-2 BPE. GRPO ids are the planner tokenizer's ids of the same visible string. Those sequences differ. A policy rewrite is not a sample from the planner, so the importance ratio would be wrong if those rows were trained. They are masked by default. Sampling uses the official loop (temperature, stop, n-gram, and reply-policy token actions). The stored training logprobs are recomputed in one teacher-forced pass. On a tokenwise model those match the sampling logprobs when the row is aligned; a planner with cache or a different mask would not, and the tests lock the mask and the visible-text ids.

## What a step trains

Only LoRA on a **copy** of the TinyLlama planner. `lora_B` starts at zero, so step 0 matches the copy. The frozen generator, the tokenizer, the prefix head, and the official TinyLlama file are not optimizer parameters. Optional rejection-finetuning warmup is NLL on aligned visible replies whose reward is at least the threshold, then GRPO. OpenPipe ART is not a dependency and is not imported.

The reward prompts shipped here are synthetic (`split: reward-train-synthetic`). They are not `qa.md`, `thinking-qa.md`, or `tool-use-qa.md`.

## Tests

From the repository root, with the CPU virtualenv:

```bash
.venv/bin/python -m pytest tests/test_model_n_0_2_planner_grpo.py
.venv/bin/python -m pytest
```

The tests use a tiny tokenwise planner and a character tokenizer. They do not download weights and do not start a GPU run.

## A later training job

This environment must not launch that job. On a machine that already has a **copy** of the planner (not the official `model.safetensors`):

```bash
python -m ncm_iwsp_gpt1 planner-grpo \
  --source /path/to/tinyllama-copy \
  --out model-n-0.2-planner-grpo \
  --dry-plan
```

Check the printed source, output directory, prompt ids, and the logprob hook. Then, only if that output directory is a new Model N 0.2 path:

```bash
python -m ncm_iwsp_gpt1 planner-grpo \
  --source /path/to/tinyllama-copy \
  --out model-n-0.2-planner-grpo \
  --confirm \
  --max-steps 50
```

`--confirm` reads the local directory with `local_files_only`. It does not download and does not upload to Hugging Face. The default canvas is a blank window of `--seq-len` (512, the official target length). The splice still writes the Assistant span, and the reward is the sliced reply.

To score splices on the real frozen generator, pass the read-only checkpoints together. The session is opened **without** the splice hook, and each prompt's window comes from prefix-head decode:

```bash
python -m ncm_iwsp_gpt1 planner-grpo \
  --source /path/to/tinyllama-copy \
  --tokenizer /path/to/tokenizer.pt \
  --finetune /path/to/dialogue-latest.pt \
  --prefix-head /path/to/prefix_level0.pt \
  --out model-n-0.2-planner-grpo \
  --confirm
```

The Python entry point is `run_planner_grpo`. Pass `window_fn` or `decoded_ids` from `pre_splice_decoded_ids` when the caller already holds a session. Adapter weights go to `adapter.pt` in the output directory. That file is LoRA tensors only.

Rejection warmup, if you want it before GRPO:

```bash
python -m ncm_iwsp_gpt1 planner-grpo \
  --source /path/to/tinyllama-copy \
  --out model-n-0.2-planner-grpo \
  --confirm \
  --rejection-warmup-steps 10 \
  --rejection-threshold 0.5
```

## What must never be touched

- `MODEL_NAME` stays `Model N 0.1`. Do not retitle the release.
- `scripts/official_chat.sh` stays the Model N 0.1 chat path. It must not pass a GRPO flag or turn RL on.
- `ncm_iwsp_gpt1/splice_lm.py`, the reply policy, the tokenizer, archived packed windows, and the prefix-head artifact stay as they are.
- Do not train the frozen generator. Earlier generator-side REINFORCE did not make `generate` readable.
- Do not overwrite official TinyLlama `model.safetensors` (`6e6001da2106d4757498752a021df6c2bdc332c650aae4bae6b0c004dcf14933`). Write a new `model-n-0.2-planner-grpo` directory.
- Do not train on `qa.md`, `thinking-qa.md`, or `tool-use-qa.md`.
- Do not upload checkpoints to Hugging Face or change official deploy paths.
- Do not edit nicholashui/ncm-gpt1. That repository is a different project.
