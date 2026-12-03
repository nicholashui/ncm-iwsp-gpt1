# Model N 0.2 multi-level concept interpretability

Phase 1 of a mechanistic interpretability workbench, remapped onto NCM-iWSP-GPT1
/ Model N 0.2. The attached workbench plan is transformer-centric
(TransformerLens, residual stream, attention heads, MLPs, SAEs, path patching,
circuits, a UI). Model N 0.2 is not a standard causal transformer residual-stream
model, and this slice does not drop TransformerLens or SAE-Lens onto it.

The first implementation is iWSP-compatible: hooks, caches, a code/square lens,
causal interventions, and an interpretability audit after a *programmed* weight
or feature edit. Gradient-trained SAEs are an optional later contrast, not the
primary concept mechanism.

## What Model N 0.2 actually is

Sources: NCM iWSP GPT1 transcripts (agent `33c2d705-83c8-4fab-af7c-b515a9ae4a6a`),
`ncm_iwsp_gpt1/models/`, `ncm_iwsp_gpt1/levels.py`, `configs/target.yaml`, and
the official NCM port comments (HazyResearch/ncm commit `c702742`).

Two lines must not be mixed:

- **NCM-GPT1** is the gradient-trained Next-Concept Model in `nicholashui/ncm-gpt1`.
  It is not a 2018 OpenAI GPT-1 weight port.
- **NCM-iWSP-GPT1** is this repo. Official readable chat was frozen as
  **Model N 0.1** on 2026-11-29 (decode-side splice). **Model N 0.2** is the
  default-off preview path on the same NCM backbone (thinking, tools, skills,
  RSI, memory; Infini-attention and OpenWebText weights are *not* official).

The NCM backbone, not the TinyLlama planner, is the multi-level concept model:

1. A GPT-2 BPE window of length `L` (512 on the target, 32 in the smoke config)
   is embedded (`enc_layers=0`) and optionally GroupNormed.
2. A residual VQ-VAE writes **K discrete code grids**, one per square width
   `[1, 4, 9, …, 484, 512]` (23 levels, 4307 cells; `23²=529` is *not* used).
   Same-layer cells are a spatial concept grid; later levels add a residual.
   The codebook has 4096 entries on the target (64 in smoke).
3. Level 0 (1 cell, the coarsest concept) is **not** a generator target
   (`predict_level0` stays false). It comes from a prefix head, a unigram, or
   a packed encode, depending on the chat path.
4. The generator is a 12-layer / 768 / 12-head transformer (smoke: 2 / 32 / 4)
   over a **prefix plus residual-VQ cells**, with **block-diagonal** attention:
   each square level attends to the prefix and to its own cells, in parallel,
   and not to other levels. Generation is coarse-to-fine *across* levels.
5. `VQVAE.decode_logits` turns the cumulative latent back into token logits
   for the whole window. Official readable chat then uses a *decode-side
   splice* (TinyLlama 1.1B Chat planner) to write the Assistant span. That
   planner is an additional level, deferred in Phase 1.

Readable token identity in a decoded window is concentrated in the later
residuals, especially the last level (width 512, 1:1 with tokens). Coarse
levels are not a causal token stream.

## Concept levels (inspectable and intervenable)

| Level | What it is | Hook prefix | Phase 1 |
| --- | --- | --- | --- |
| 1. Token / BPE | GPT-2 ids, `wte`/`wpe`, encoder out, pre-quant, VQ-decoder hidden, token logits | `token.*` | Yes |
| 2. Codebook entries | Discrete residual-VQ atoms (`vq.embeddings[k]`, 4096 or 64) | `codebook.*` | Yes (patch, zero/mean-ablate, steer) |
| 3. Square-scale hierarchy | Widths `1, 4, 9, …, L`; indices, upsampled contribution, running latent, pooled input to the next level | `square.level.{k}.*` | Yes |
| 4. Residual VQ depth | Residual before quantizing level `k`, the added code, the cumulative latent | `vq.residual/quantized/cumulative.{k}` | Yes |
| 5. Generator (verified extra) | Prefix + target-cell residual stream, Q/K/V, block-diagonal attention, MLP, per-level codebook heads. Level 0 has no `lm_head`. | `gen.*` | Cache and concept lens; head/MLP ablation deferred |
| Prefix head (extra) | Predicts only level 0 from a prefix | `prefix_head.level0_logits` | Named, not collected |
| Decode-side planner (extra) | TinyLlama splice used by official chat | `planner.*` | Named, not collected |
| Thinking schedule (policy) | Coarse-tight / fine-loose temperatures on residual levels | — | Documented only |

Hook names are listed by `python -m ncm_iwsp_gpt1.interp hooks` (target 512 / 12 layers) or `hooks --context 32 --n-layer 2`.

## Mapping the attached workbench onto N 0.2

| Workbench requirement | N 0.2 mapping | Phase 1 | Deferred |
| --- | --- | --- | --- |
| 1. Model loading, named hooks | `load_hooked_ncm` + `hook_points_from_spec`. Reuses `build_models` and `chat.prepare_weights`. No TransformerLens. | Implemented | Full-weight default; prefix-head / planner load |
| 2. Prompt / task sets | Window tasks, not causal next-token prompts: factual recall, a local repeated token, a copy/alternation analogue | Implemented (`tasks.py`) | IOI, sentiment, refusal, translation, arithmetic |
| 3. Activation cache | `run_with_cache` records token, codebook, square, VQ-depth, and generator sites; save/load | Implemented | Sharded stores, mixed precision, streaming |
| 4. Logit lens | **Square decode lens**: `idx_to_z_q_upto(n)` → VQ decoder token logits. **Generator concept lens**: each block residual, plus final LN, through per-level codebook heads | Implemented | Plots / heatmaps |
| 5. Attention / MLP analysis | Q/K/V and patterns are optional cache sites. Attention is block-diagonal over *code cells*, not tokens | Cache only | Head entropy, induction scores, neuron browsers |
| 6. MLP / neuron analysis | `gen.blocks.{i}.mlp_*` cached | Cache only | Top-activating examples, clustering |
| 7. Activation patching | Patch square-level **codes** from a clean window into a corrupted one; measure token logits or generator code logits | Implemented at codebook / square levels | Residual-stream / head / MLP site patching |
| 8. Path patching | Not the first causal primitive here (paths run coarse-to-fine across VQ levels, then through generator cells) | — | Path patching, circuit graphs |
| 9–10. SAEs / feature steering | The codebook *is* already a discrete concept dictionary. Programmed codebook steering is the iWSP-native mechanism | Codebook / running-latent steer | Optional SAE contrast on generator residuals |
| 11. Circuits / attribution | — | — | Phase later |
| 12. Reports | `slice_report.md` / `.json` plus `interp_audit.md` after a programmed edit (what changed, why, eval delta) | Implemented | HTML/PDF UI, circuit diagrams |
| UI (Phase 7 of the plan) | — | — | Streamlit / Gradio |

## How to run

From this repo, with a venv that has CPU PyTorch, PyYAML, pytest, and tiktoken
(see the root README for the official install). Then:

```bash
# Named hook catalog for the 512 / 23-level / 12-layer target (no weights needed)
python -m ncm_iwsp_gpt1.interp hooks --context 512 --n-layer 12 --deferred

# Tests (runnable config, random init, no checkpoint)
python -m pytest tests/test_interp_hooks.py tests/test_interp_cache.py tests/test_interp_interventions.py

# End-to-end slice: tasks, patch/ablate/steer, square lens, audit report
python -m ncm_iwsp_gpt1.interp slice --config configs/interp_smoke.yaml --out runs/interp_smoke --device cpu
```

The smoke config uses `configs/gpt1_data.yaml`: context 32, levels
`[1, 4, 9, 16, 25, 32]`, codebook 64, 2 generator layers. That is a faithful
smaller N-0.2-structured stand-in. Full target weights are not required and
are not loaded by default.

To point the same slice at converted NCM-iWSP-GPT1 weights later, copy the
smoke YAML and set:

```yaml
model_config: configs/target.yaml
checkpoint: /path/to/converted_iwsp.pt   # format written by `python -m ncm_iwsp_gpt1 convert`
# or the split tokenizer / generator / finetune paths accepted by chat.py
device: cuda   # if you have a GPU; do not use official N 0.1 / splice10 paths by default
```

Do not fold Infini-attention or OpenWebText experiment weights into official
N 0.2, and do not modify `scripts/official_chat.sh`, frozen tokenizer.pt,
packed_windows, or splice7/8/9/10.

## Recommended next phase

1. Wire a converted or ssunroll2-class checkpoint (in a *new* directory) and
   rerun the slice on real codes, still without touching Model N 0.1.
2. Add prefix-head level-0 hooks and, only if approved, read-only planner hooks
   on a *copy* of the decode-side TinyLlama path.
3. Generator-site patching (block residual, head, MLP) and a coarse-to-fine
   path metric (which square levels restore a target token).
4. Optional SAE contrast on `gen.ln_f` or `square.level.{k}.running`, clearly
   labeled as a contrast, not as the primary iWSP concept mechanism.
