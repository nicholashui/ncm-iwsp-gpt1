# Generator concept lens

File: `test-case-generator-concept-lens.md`  
Cases in this file: **14**

Codebook readout of each generator block residual plus `gen.lm_heads`. Level 0 has no generator head.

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

## TC-GENLENS-001 — Smoke concept lens sites are resid_post of both blocks plus gen.lm_heads

- **ID:** `TC-GENLENS-001`
- **Feature / level:** Generator concept lens / sites
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Call `generator_concept_lens(model, token_ids, codes, top_k=4)` after a cached encode.

- **Expected result:**
`[row["site"] for row in concept] == ["gen.blocks.0.resid_post", "gen.blocks.1.resid_post", "gen.lm_heads"]`. There is no `gen.blocks.2.*`.

- **Pass / fail criterion:**
Fail if sites are token-decoder hooks or square-level names.

- **Notes:** Existing pytest `test_code_lens_shapes`.

---

## TC-GENLENS-002 — Target catalog implies 12 resid_post snapshots plus gen.lm_heads, and no level-0 LM head

- **ID:** `TC-GENLENS-002`
- **Feature / level:** Generator concept lens / 12-layer layout (catalog + optional heavy instantiate)
- **Preconditions:**
Hook catalog for `GPT1_LEVELS`, `n_layer=12` needs no weights. Instantiating `configs/target.yaml` is heavy and is not required for the name check. A converted checkpoint is not required for the catalog assertion.

- **Steps / input:**
From the catalog, list `gen.blocks.0..11.resid_post`. From `generator.py`, `lm_heads` zip with `levels[1:]` only.

- **Expected result:**
12 residual sites would be collected by the same lens implementation. `gen.level.0.code_logits` remains absent. Do not require CI to instantiate 12/768.

- **Pass / fail criterion:**
Fail if the lens implementation hard-codes only 2 sites, or if a level-0 codebook head is added.

- **Notes:** Catalog/review unless a machine is explicitly used to instantiate the heavy target with random or converted weights.

---

## TC-GENLENS-003 — Concept-lens code_logits cover sum(levels[1:]) cells over the codebook, not the token vocab

- **ID:** `TC-GENLENS-003`
- **Feature / level:** Generator concept lens / shapes
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Read `concept[-1]["code_logits"].shape` and a mid-block row.

- **Expected result:**
Shape `(1, 86, 64)` on smoke: 86 = 4+9+16+25+32, 64 = codebook size. Not `(1, 32, 50304)` and not `(1, 87, 64)` (that would wrongly include level 0).

- **Pass / fail criterion:**
Fail if the lens projects through the token decoder or includes a level-0 slice.

- **Notes:** Runnable on smoke.

---

## TC-GENLENS-004 — _project_levels applies ln_f and per-level codebook heads to the prefix-stripped hidden

- **ID:** `TC-GENLENS-004`
- **Feature / level:** Generator concept lens / projection
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Read `_project_levels` and, if practical, compare its output on `gen.ln_f` / final hidden to `model.generator(latents)`.

- **Expected result:**
The prefix of length `prefix_len` (1) is stripped before the heads. Each head in `generator.lm_heads` reads a slice of width `levels[1:]`. The last concept-lens row (`gen.lm_heads`) allcloses to the official `generator` code logits.

- **Pass / fail criterion:**
Fail if prefix positions are scored as code cells, or if `ln_f` is skipped on intermediate blocks (the helper applies `ln_f` to each snapshot before the heads — that is the documented analogue).

- **Notes:** Runnable on smoke.

---

## TC-GENLENS-005 — teacher_force_latents is prefix embedding concatenated with idx_to_ncm_input(codes)

- **ID:** `TC-GENLENS-005`
- **Feature / level:** Generator concept lens / teacher-force layout
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Call `teacher_force_latents` and inspect `prefix`, `prefix_emb`, and `latents` shapes. Confirm `gen.prefix_tokens` length is `prefix_len`.

- **Expected result:**
`prefix_emb` is `(1, 1, 32)`. `latents` is `(1, 87, 32)` = prefix + 86 target cells. The 86 cells are NCM inputs from codes after level 0, not raw BPE.

- **Pass / fail criterion:**
Fail if codes are fed as token ids into `wte`, or if level-0 is included as a predicted position.

- **Notes:** Runnable on smoke.

---

## TC-GENLENS-006 — Cached gen.level.{k}.code_logits widths follow levels[1:]

- **ID:** `TC-GENLENS-006`
- **Feature / level:** Generator concept lens / per-level code logits hooks
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Cache `gen.level.1.code_logits` through `gen.level.5.code_logits` during `run_with_cache`.

- **Expected result:**
Shapes `(1, 4, 64)`, `(1, 9, 64)`, `(1, 16, 64)`, `(1, 25, 64)`, `(1, 32, 64)`. Concat along dim 1 equals `output.code_logits`.

- **Pass / fail criterion:**
Fail if `gen.level.0.code_logits` is produced, or if level 5 is `(1, 36, 64)`.

- **Notes:** Runnable on smoke.

---

## TC-GENLENS-007 — The concept lens is a codebook readout, not a token logit lens

- **ID:** `TC-GENLENS-007`
- **Feature / level:** Generator concept lens / workbench mapping
- **Preconditions:**
Read `code_lens.py` and compare to `square_decode_lens`.

- **Steps / input:**
Confirm the two lenses return different objects (token logits vs code logits) and different site names.

- **Expected result:**
A passing SIT run keeps both: square lens for tokens-from-cumulative-VQ, concept lens for codes-from-generator-residuals.

- **Pass / fail criterion:**
Fail if one function is used as a drop-in for the other in reports.

- **Notes:** Review plus TC-SQLENS-002 and TC-GENLENS-003.

---

## TC-GENLENS-008 — Block forwards used by the lens are restored after the call

- **ID:** `TC-GENLENS-008`
- **Feature / level:** Generator concept lens / hook hygiene
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Capture `id(block.forward)` or the unbound original before `generator_concept_lens`, run it, then compare. Run a second official `generator(latents)` after the lens.

- **Expected result:**
Forwards are restored in `finally`. A second generator call succeeds and matches a pre-lens teacher-force forward.

- **Pass / fail criterion:**
Fail if wrappers stay installed or outputs start to stack.

- **Notes:** Runnable on smoke.

---

## TC-GENLENS-009 — Concept lens does not require Q/K/V cache sites

- **ID:** `TC-GENLENS-009`
- **Feature / level:** Generator concept lens / optional attention sites
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Run the lens without requesting `gen.blocks.*.q` in `run_with_cache`.

- **Expected result:**
The lens still returns three smoke rows. Phase 1 analysis of heads is cache-optional and ablation is deferred.

- **Pass / fail criterion:**
Fail if the lens errors when Q/K/V were not cached.

- **Notes:** Runnable on smoke.

---

## TC-GENLENS-010 — top_k on concept-lens code ids is capped by codebook size, not token vocab

- **ID:** `TC-GENLENS-010`
- **Feature / level:** Generator concept lens / top-k
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Call with `top_k=4` and `top_k=128` (codebook is only 64).

- **Expected result:**
top_ids last dim is 4, then 64 (capped). Indices lie in `0..63`.

- **Pass / fail criterion:**
Fail if top-k is capped at 50304 or if ids exceed 63.

- **Notes:** Runnable on smoke.

---

## TC-GENLENS-011 — The same (token_ids, codes) pair yields a deterministic concept lens on CPU seed 0

- **ID:** `TC-GENLENS-011`
- **Feature / level:** Generator concept lens / determinism
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Call the lens twice on the same tensors in eval mode.

- **Expected result:**
code_logits allclose (`1e-6`). top_ids match exactly.

- **Pass / fail criterion:**
Fail if dropout is left on (`lock_for_eval` should have set eval; generator dropout is 0.0 in configs anyway).

- **Notes:** Runnable on smoke.

---

## TC-GENLENS-012 — Phase 1 does not perform generator head or MLP ablation

- **ID:** `TC-GENLENS-012`
- **Feature / level:** Generator concept lens / deferred work
- **Preconditions:**
Read the interpretability doc Phase-1 table and `interventions.py` docstring.

- **Steps / input:**
Confirm implemented interventions are codebook/square/VQ (patch, zero/mean ablate, steer). Head/MLP/residual-stream patching is listed as deferred.

- **Expected result:**
The SIT pack must not require a head-ablation API that does not exist yet.

- **Pass / fail criterion:**
Fail if a case in this pack invents a TransformerLens `head_ablation` runner as if it were Phase 1.

- **Notes:** Review-only.

---

## TC-GENLENS-013 — prefix_len is 1 in both structure configs and in the smoke model

- **ID:** `TC-GENLENS-013`
- **Feature / level:** Generator concept lens / prefix length
- **Preconditions:**
Default smoke preconditions (see file header). YAML review of `gpt1_data.yaml` and `target.yaml`.

- **Steps / input:**
Read `model.generator.prefix_len` and the YAML `generator.prefix_len` fields.

- **Expected result:**
All are 1. Concept-lens sequence math uses this value.

- **Pass / fail criterion:**
Fail if smoke used 0 or 512, which would desynchronize prefix stripping.

- **Notes:** Runnable/review.

---

## TC-GENLENS-014 — On a converted checkpoint, later-block concept-lens top codes should agree more with encoded codes than block 0

- **ID:** `TC-GENLENS-014`
- **Feature / level:** Generator concept lens / real-weight agreement
- **Preconditions:**
Requires a converted iWSP checkpoint loaded through `load_hooked_ncm` (not official splice10 by default).

- **Steps / input:**
Teacher-force a packed window. For each concept-lens row, measure argmax agreement with the true `codes` slices for levels 1..last. Compare block 0 vs final `gen.lm_heads`.

- **Expected result:**
Record per-level accuracies. With real weights, `gen.lm_heads` (and typically later `resid_post`) should beat block 0 overall. Smoke random init: record only, do not gate.

- **Pass / fail criterion:**
Fail on a converted run if the final head is not above chance (1/4096 target, 1/64 smoke-sized converted) on packed windows, or if agreement is computed against token ids by mistake.

- **Notes:** Cannot be a quality gate without a converted checkpoint.

---
