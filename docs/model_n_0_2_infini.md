# Model N 0.2 Infini-attention

This path is optional and **off by default**. It does not retitle the release. `MODEL_NAME` stays `Model N 0.1`. `scripts/official_chat.sh` does not pass `--infini-attention`.

Infini-attention (Munkhdalai et al., [arXiv:2404.07143](https://arxiv.org/abs/2404.07143) v2) replaces multi-head attention in the **decode-side TinyLlama planner** only. The frozen generator, tokenizer, and prefix head stay frozen. The official TinyLlama file stays read-only.

Known official weight digest, which this training run must not overwrite:

`6e6001da2106d4757498752a021df6c2bdc332c650aae4bae6b0c004dcf14933`

## What the layer does

Inside each planner attention layer, for every segment:

1. Q, K, and V come from the existing projections.
2. Compressive memory is read with ELU+1, before any position embedding: `A_mem = σ(Q) M / (σ(Q) z)`.
3. Memory is updated after that read. `linear` adds `σ(K)^T V`. `linear+delta` subtracts the values already stored under those keys, then adds the residual. Both rules add `σ(K)` into the normalizer `z`.
4. Rotary position embeddings are applied only to the local Q and K.
5. Local attention is causal softmax inside the segment.
6. A learned per-head gate mixes them: `sigmoid(β) * A_mem + (1 - sigmoid(β)) * A_dot`.

`β` starts at -5, so the pretrained local attention still dominates at step 0. The Llama local softmax keeps the pretrained scale `1/sqrt(head_dim)`. Equation 6 writes `sqrt(d_model)`; using that scale on TinyLlama would change the local head even with the gate closed. The standalone math accepts either scale.

Memory `M` and `z` are one matrix and one vector per head. Their size does not grow with the number of segments. The local buffer holds at most one segment.

## Chat

```bash
scripts/infini_chat.sh --prompt "What is a short way to boil an egg?"
```

That wrapper only adds `--infini-attention` in front of `scripts/official_chat.sh`. Load a Model N 0.2 checkpoint with `--infini-checkpoint /path/to/model-n-0.2-infini/latest.pt`. The base `--planner-dir` is still read, then the checkpoint replaces weights in memory. Do not point `--out` or a copy step at the official planner directory.

## Continual pre-training

The paper's 1B run is 30,000 steps at batch 64. That does not fit one Kaggle T4 session. The first-session budget is:

| Knob | Default | Why |
| --- | ---: | --- |
| GPU | one T4 (16GB) or T4×2, using one GPU | T4×2 leaves the second GPU idle in this script |
| Batch | 1 | room for the 1.1B weights |
| Gradient accumulation | 4 | effective batch 4 |
| Sequence | 2048 | four segments, so memory is trained |
| Segment | 512 | local attention stays inside TinyLlama's position range and fits the card |
| Optimizer | Adafactor | the paper's optimizer; lower state than Adam |
| Learning rate | 1e-4, 20-step warmup, cosine to 1e-5 | the paper's continual-pretrain learning rate |
| Steps | 200 | target, not a guarantee |
| Clock | 9 hours, stop 20 minutes early | one Kaggle GPU session is about 9–12 hours |
| Precision | bf16 if the GPU has it, else fp16 | T4 runs fp16 |
| Data | `emozilla/pg19` | PG19 books are Project Gutenberg (public domain). This mirror's dataset card is Apache-2.0 and is not gated. |
| Update | `linear` (`linear+delta` is available) | both rules are implemented |

Tokens per optimizer step: `1 * 4 * 2048 = 8192`. At 200 steps that is about 1.6M tokens. Expect on the order of one to a few minutes per optimizer step on a T4. A fast card can finish 200 steps inside 9 hours. A slower step rate hits the clock first, writes `latest.pt`, and the next session resumes with `--resume auto`.

`qa.md`, `thinking-qa.md`, WebText, and BookCorpus are refused. Do not re-download BookCorpus Open.

```bash
python -m ncm_iwsp_gpt1 infini-pretrain --dry-plan --out model-n-0.2-infini
```

A real run also needs `--confirm`, a read-only `--source` (or `--model-id TinyLlama/TinyLlama-1.1B-Chat-v1.0`), and an `--out` directory that is not the source.

## Submitting the notebook on Kaggle

Account: **nicholashuihk**.

1. Create a new notebook. Do not edit `nicholashuihk/ncm-gpt-1-train` or any official Model N 0.1 kernel.
2. Accelerator: GPU T4 or T4×2. Turn Internet on if the TinyLlama weights and PG19 are not already attached as inputs.
3. Add this repository as an input. Do not attach a dataset you still need as the untouched official planner if the notebook would write into it. A read-only input is fine. Outputs go to `/kaggle/working/model-n-0.2-infini`.
4. Open `kaggle/train_infini_model_n_0_2.ipynb` (or paste `kaggle/train_infini_model_n_0_2.py`). Leave `NICHOLAS_CONFIRMED = False` until the printed source and output paths are a new Model N 0.2 directory.
5. Set `NICHOLAS_CONFIRMED = True` and Run All. The script logs `train_log.jsonl`, writes `latest.pt`, and writes `report.json` when it stops.
6. To continue, start a later session with the same working files (or upload `latest.pt`) and leave resume on `auto`.
7. Do not upload the checkpoint to Hugging Face. Do not copy it onto the official `model.safetensors`.

Paper segment length 2048 and sequence 4096 are `--segment-len 2048 --seq-len 4096` if a session has headroom. If the first session runs out of memory, keep batch 1 and shorten the segment before raising the batch.
