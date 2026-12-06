# Coarse-to-fine generation

File: `test-case-coarse-to-fine-generation.md`  
Cases in this file: **12**

The generator produces residual codes level by level; VQ decode reconstructs the whole token window.

These cases target **NCM-iWSP-GPT1 / Model N 0.2**, not a standard causal
transformer and not NCM-GPT1. Hooks use prefixes `token.*`, `codebook.*`,
`square.level.{{k}}.*`, `vq.*`, and `gen.*`. The codebook is the iWSP-native
discrete dictionary; do not treat a gradient SAE as the primary concept
mechanism.

**Default preconditions** (override in a case if needed):

- Worktree: `/workspace/ncm-n02-multilevel-interp` (merged work is
  `nicholashui/ncm-iwsp-gpt1` main `bbe2a6c`, PR #23).
- Config: `configs/interp_smoke.yaml` → `configs/gpt1_data.yaml`.
- Structure: context 32, levels `[1, 4, 9, 16, 25, 32]`, 87 cells,
  codebook 64, generator 2/32/4, `predict_level0: false`,
  `attn_pattern: block_diagonal`, `enc_layers: 0`, `dec_layers: 1`,
  `prefix_len: 1`, GPT-2 BPE padded to vocab 50304, pad id from
  `pretok.pad_token_id` (50257).
- Init: seeded random (`seed=0`), no checkpoint. Device: `cpu`.
- Do **not** load official Model N 0.1, splice7/8/9/10, frozen
  `tokenizer.pt`, `packed_windows`, Infini-attention, remaining
  OpenWebText experiment weights, or `ncm-gpt1` as the default interp
  target. Do not modify `scripts/official_chat.sh`.

The 12-layer / 768 / 12-head target (`configs/target.yaml`) uses context
512, levels `[1, 4, …, 484, 512]` (23 levels, 4307 cells; `23²=529` is
not used), and codebook 4096. Hook catalog checks for that schedule do
not need weights. Cases that need a converted iWSP checkpoint (the
format written by `python -m ncm_iwsp_gpt1 convert`) say so in Notes.

---

## TC-C2F-001 — Generation is coarse-to-fine across square levels, not token-by-token

- **ID:** `TC-C2F-001`
- **Feature / level:** Coarse-to-fine generation / definition
- **Preconditions:**
Read `docs/n02_multilevel_interpretability.md`, `chat.py` header, and the generator sample path comment (`predict_level0` stays false; level 0 is not sampled here).

- **Steps / input:**
Describe the official generate: residual levels 1..last are produced (coarse to fine), then `decode_logits` rebuilds the whole window.

- **Expected result:**
SIT language must not describe N 0.2 generate as left-to-right BPE sampling in the generator.

- **Pass / fail criterion:**
Fail if a test scores next-token perplexity on `gen.blocks.*` as if it were GPT-2.

- **Notes:** Review-only of the real system, with hooks available to confirm there is no per-token LM head on the generator.

---

## TC-C2F-002 — The generator predicts codes for levels 1..last only

- **ID:** `TC-C2F-002`
- **Feature / level:** Coarse-to-fine generation / targets
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Inspect `output.code_logits` length and the `lm_heads` count (`len(levels)-1`).

- **Expected result:**
Five heads on smoke (for widths 4..32), 22 heads on the target YAML. No head for width 1.

- **Pass / fail criterion:**
Fail if a sixth smoke head appears for level 0.

- **Notes:** Runnable on smoke; target is a count/review.

---

## TC-C2F-003 — VQ decode emits the entire token window in one shot

- **ID:** `TC-C2F-003`
- **Feature / level:** Coarse-to-fine generation / decode
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Call `decode_logits` once and inspect the time axis.

- **Expected result:**
Logits length equals context 32 in one tensor. There is no loop over t=0..31 in this helper.

- **Pass / fail criterion:**
Fail if decode is implemented or tested as autoregressive BPE.

- **Notes:** Runnable on smoke.

---

## TC-C2F-004 — Official readable chat then splices a TinyLlama planner over the Assistant span (Phase 1 does not collect planner hooks)

- **ID:** `TC-C2F-004`
- **Feature / level:** Coarse-to-fine generation / decode-side splice
- **Preconditions:**
Review official chat docs and deferred hooks. Do not run official_chat.sh against frozen artifacts for this interp case.

- **Steps / input:**
Confirm deferred names `planner.hidden` and `planner.logits` exist only with `--deferred`, and that Phase 1 `run_with_cache` does not load TinyLlama.

- **Expected result:**
The splice is real official-chat architecture, and it is correctly deferred from the NCM hook cache.

- **Pass / fail criterion:**
Fail if Phase 1 interp tries to load `NCM_PLANNER_DIR` by default.

- **Notes:** Review-only.

---

## TC-C2F-005 — Thinking's VQ temperature schedule is documented but official sampling with thinking off is scalar 0

- **ID:** `TC-C2F-005`
- **Feature / level:** Coarse-to-fine generation / thinking schedule (policy only in Phase 1)
- **Preconditions:**
Read `docs/thinking.md` and `configs/thinking_schedule.yaml`. The interp doc lists the thinking schedule as documented only, not hooked.

- **Steps / input:**
Confirm example coarse 0.2 / fine 0.75 interpolated by level index, loaded only for `--thinking`. Official path remains temperature 0 / argmax at every level when thinking is off.

- **Expected result:**
Phase-1 interp does not claim that running the square lens changes Assistant text in official chat (the splice overwrites that body).

- **Pass / fail criterion:**
Fail if a slice report claims visible official-chat text was produced by the VQ schedule alone.

- **Notes:** Review-only. Do not enable thinking in official_chat.sh.

---

## TC-C2F-006 — The square decode lens is the Phase-1 readout of coarse-to-fine reconstruction

- **ID:** `TC-C2F-006`
- **Feature / level:** Coarse-to-fine generation / interp analogue
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Reuse `square_decode_lens` rows 0..last and compare mid vs full CE or logit tensors (structural difference only on random init).

- **Expected result:**
Each added residual level defines a new whole-window token readout. That sequence of rows is the coarse-to-fine lens.

- **Pass / fail criterion:**
Fail if coarse-to-fine is only tested as 'layer 0 to layer 11 of a GPT residual stream'.

- **Notes:** Runnable on smoke.

---

## TC-C2F-007 — Path patching across VQ levels is deferred and must not be required

- **ID:** `TC-C2F-007`
- **Feature / level:** Coarse-to-fine generation / deferred path patching
- **Preconditions:**
Doc table item 8: path patching is not the first causal primitive; paths run coarse-to-fine across VQ levels then through generator cells.

- **Steps / input:**
Search `interventions.py` for path-patch APIs.

- **Expected result:**
Only level patch / ablate / steer exist. SIT may *recommend* a later 'which levels restore a token' metric (see TC-C2F-012) but must not fail Phase 1 for lacking a path graph UI.

- **Pass / fail criterion:**
Fail if tests import a nonexistent `path_patch` Phase-1 API.

- **Notes:** Review-only.

---

## TC-C2F-008 — Smoke six-level cutoff is a faithful smaller N 0.2, not a different architecture

- **ID:** `TC-C2F-008`
- **Feature / level:** Coarse-to-fine generation / smoke fidelity
- **Preconditions:**
Compare smoke and target YAMLs: same flags (`predict_level0`, `attn_pattern`, `enc_layers`, `quant_resi`, `prefix_len`, GPT-2 pretok), different sizes.

- **Steps / input:**
List the shared flags and the scaled fields (context, levels, codebook, n_layer, n_embd, n_head, tokenizer embed_dim).

- **Expected result:**
Shared structure holds. Smoke last width equals its context (32), as target last width equals 512.

- **Pass / fail criterion:**
Fail if smoke used a causal LM or dropped residual VQ.

- **Notes:** Review.

---

## TC-C2F-009 — Planner hidden states are not written back into residual VQ codes by generate or by thinking

- **ID:** `TC-C2F-009`
- **Feature / level:** Coarse-to-fine generation / no planner-to-VQ write
- **Preconditions:**
Read thinking.md and tool_use.md: residual VQ codes are not rewritten; sketches are not written back into VQ codes.

- **Steps / input:**
Confirm interp interventions edit codebook / latents on the NCM side only.

- **Expected result:**
No Phase-1 API copies TinyLlama hidden states into `vq.embeddings`.

- **Pass / fail criterion:**
Fail if a test requires that writeback.

- **Notes:** Review-only.

---

## TC-C2F-010 — n_generate in the runnable eval config is a window generate count, not a token length

- **ID:** `TC-C2F-010`
- **Feature / level:** Coarse-to-fine generation / eval keys
- **Preconditions:**
Read `configs/gpt1_data.yaml` `eval.n_generate: 1` and `target.yaml` `eval.n_generate: 0`.

- **Steps / input:**
Interpret these as number of generated windows (NCM), not GPT-style new tokens.

- **Expected result:**
SIT language uses 'windows', not 'tokens generated'.

- **Pass / fail criterion:**
Fail if a tester changes n_generate expecting 1 new BPE token.

- **Notes:** Review-only.

---

## TC-C2F-011 — learned_l1 cascade base 4 is part of level-0 / first-level sampling, not a 4-layer transformer

- **ID:** `TC-C2F-011`
- **Feature / level:** Coarse-to-fine generation / L1 cascade naming
- **Preconditions:**
YAML `learned_l1_cascade_base: 4` on smoke and target.

- **Steps / input:**
Read the name in context of the VQ tokenizer, not `n_layer`.

- **Expected result:**
The integer 4 is the cascade base, coincidentally equal to smoke `n_head` and to the first non-zero square width. Testers must not conflate these three 4s.

- **Pass / fail criterion:**
Fail if a report says the smoke model 'has 4 layers' because of this field (`n_layer` is 2).

- **Notes:** Review-only, but a common confusion to test.

---

## TC-C2F-012 — Converted-weight metric: which square levels restore a target token when patched from a clean window

- **ID:** `TC-C2F-012`
- **Feature / level:** Coarse-to-fine generation / per-level restoration (recommended next-phase metric, runnable when weights exist)
- **Preconditions:**
Requires a converted iWSP checkpoint and a clean/corrupted packed or factual pair. Do not use official splice10 by default.

- **Steps / input:**
For each level k, `patch_levels(..., [k])`, decode, and record `logit_diff` or token accuracy at the target span. Also record the cumulative patch of levels k..last or 0..k if useful. Keep patch-all as the 0-error control.

- **Expected result:**
A table of per-level restoration is produced. Finest and mid residuals are expected to matter more for token identity than level 0 alone, but the exact ranking is a measurement, not a value to invent now.

- **Pass / fail criterion:**
Fail if patch-all is not recovered, or if the table is computed on planner text instead of VQ token logits. On smoke random init, produce the table and mark quality ranking N/A.

- **Notes:** Quality ranking needs a converted checkpoint. The per-level loop already exists in the slice CLI (`patch_level_{k}` scores).

---
