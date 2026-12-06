# Residual VQ depth

File: `test-case-residual-vq-depth.md`  
Cases in this file: **16**

Per-level residual, quantized contribution, and cumulative latent (`vq.residual/quantized/cumulative.{k}`).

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

## TC-VQ-001 — vq.residual.0 is the pre-quant window latent

- **ID:** `TC-VQ-001`
- **Feature / level:** Residual VQ depth / first residual
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Cache `token.pre_quant` (or the encode latent) and `vq.residual.0`.

- **Expected result:**
They allclose (`1e-5`). Shape `(1, 32, 32)`.

- **Pass / fail criterion:**
Fail if residual 0 is already after subtracting level 0, or if it is a code index tensor.

- **Notes:** Runnable on smoke.

---

## TC-VQ-002 — Each subsequent residual is previous residual minus that level's post-Phi contribution

- **ID:** `TC-VQ-002`
- **Feature / level:** Residual VQ depth / residual update
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
For k=0..4, check `vq.residual.{k+1} ≈ vq.residual.{k} - vq.quantized.{k}` (cached quantized is the post-upsample, post-Phi contribution).

- **Expected result:**
Allclose at each step. After the last level there is no `vq.residual.6`.

- **Pass / fail criterion:**
Fail if residual is updated before Phi, or if the last residual is stored as a 7th hook.

- **Notes:** Runnable on smoke. This is the definition of residual VQ depth.

---

## TC-VQ-003 — vq.quantized.{k} matches square.level.{k}.upsampled

- **ID:** `TC-VQ-003`
- **Feature / level:** Residual VQ depth / quantized hook
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Cache both names for k=0, 2, and 5.

- **Expected result:**
Exact or allclose equality at each k. Both are full-length `(1, 32, 32)`.

- **Pass / fail criterion:**
Fail if `vq.quantized` stores pre-upsample native-grid vectors.

- **Notes:** Runnable on smoke.

---

## TC-VQ-004 — vq.cumulative.{k} equals the original latent minus the leftover residual after level k

- **ID:** `TC-VQ-004`
- **Feature / level:** Residual VQ depth / cumulative
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
For several k, compare `vq.cumulative.{k}` to `vq.residual.0 - leftover` after k subtractions, and to `square.level.{k}.running`.

- **Expected result:**
Allclose. Last cumulative allcloses to `idx_to_z_q(codes)`.

- **Pass / fail criterion:**
Fail if cumulative is an un-upsampled concat of codebook rows.

- **Notes:** Runnable on smoke.

---

## TC-VQ-005 — idx_to_z_q_upto(n) matches the cumulative after n levels (indices 0..n-1)

- **ID:** `TC-VQ-005`
- **Feature / level:** Residual VQ depth / official upto helper
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
For n=1..6, compare `vq.idx_to_z_q_upto(codes, n)` to cached `vq.cumulative.{n-1}`.

- **Expected result:**
Allclose at every n. `n=6` matches full `idx_to_z_q`.

- **Pass / fail criterion:**
Fail if off-by-one (e.g. upto n compared to cumulative n).

- **Notes:** This is the exact object the square decode lens decodes.

---

## TC-VQ-006 — collect_vq_encode rejects a latent whose length is not the finest width

- **ID:** `TC-VQ-006`
- **Feature / level:** Residual VQ depth / length guard
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Call `collect_vq_encode` with a latent of length 31 or 36.

- **Expected result:**
`ValueError` saying the latent length is not the finest level (32).

- **Pass / fail criterion:**
Fail if 36 is accepted because `6**2` is on the author's mind, or if 87 is required here (codes length, not latent length).

- **Notes:** Unit-level with a tiny tensor; no need for a full cache run if the guard is hit first.

---

## TC-VQ-007 — All three VQ-depth hooks exist at every level including level 0 and the last

- **ID:** `TC-VQ-007`
- **Feature / level:** Residual VQ depth / catalog + cache
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
For k=0 and k=5, cache `vq.residual`, `vq.quantized`, and `vq.cumulative`.

- **Expected result:**
All six tensors present and shaped `(1, 32, 32)`.

- **Pass / fail criterion:**
Fail if level 0 residual is skipped because it is 'not predicted'.

- **Notes:** Runnable on smoke.

---

## TC-VQ-008 — Token CE of the square-lens decode should tighten toward the finest residual once real weights exist

- **ID:** `TC-VQ-008`
- **Feature / level:** Residual VQ depth / where token identity concentrates
- **Preconditions:**
Needs a converted iWSP checkpoint pointed at a *copy* of `configs/target.yaml` (or a converted runnable config). Do not use official N 0.1 / splice10 by default. Device may be cuda if available, else cpu if memory allows.

- **Steps / input:**
For a packed factual window, compute token CE of `decoder(idx_to_z_q_upto(codes, n))` vs the window ids for each n. Plot or table CE vs finest_included.

- **Expected result:**
With real weights, CE at the last level is lower than at level 0, and generally non-increasing enough to support the doc claim that later residuals (especially width 512) carry readable token identity. On random smoke init this case is measurement-only and must not be graded as a model-quality pass.

- **Pass / fail criterion:**
On a converted checkpoint: fail if last-level CE is not better than coarsest CE by a recorded margin on held-out packed windows. On smoke random init: record the curve and mark the quality gate as N/A.

- **Notes:** Cannot be used as a quality gate without a converted checkpoint. Smoke may still run as a shape/plumbing check.

---

## TC-VQ-009 — Both YAML configs enable quant_resi with ratio 0.5

- **ID:** `TC-VQ-009`
- **Feature / level:** Residual VQ depth / config contract
- **Preconditions:**
Read `configs/gpt1_data.yaml` and `configs/target.yaml` (and phase2/3 if present, as review).

- **Steps / input:**
Confirm `tokenizer.quant_resi.enabled: true` and `ratio: 0.5` in the runnable and target configs used by interp.

- **Expected result:**
Both official structure configs agree. Interp interventions assume Phi may leave a non-zero bias after a zero override.

- **Pass / fail criterion:**
Fail if smoke disables Phi while target enables it without the docs saying so.

- **Notes:** Review-only.

---

## TC-VQ-010 — collect_vq_encode codes match official z_to_idx / vqvae.encode

- **ID:** `TC-VQ-010`
- **Feature / level:** Residual VQ depth / encode fidelity
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Compare `output.codes` from the hooked collector to `model.vqvae.encode` (already in cache tests) and, if exposed, `z_to_idx` on the same pre-quant latent.

- **Expected result:**
Exact index equality.

- **Pass / fail criterion:**
Fail if the 'faithful copy' of `z_to_idx` in `collect_vq_encode` drifts.

- **Notes:** Runnable on smoke.

---

## TC-VQ-011 — Steering after level 0 vs after the last level are different residual-depth interventions

- **ID:** `TC-VQ-011`
- **Feature / level:** Residual VQ depth / steer site
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Use `steer_running_upto` at level 0 and at level 5 with the same direction/scale, and also `steer_running_latent` (full reconstruction plus direction).

- **Expected result:**
Upto-0 and upto-5 tensors differ when later residuals are nonzero. Full-latent steer equals upto-last plus the direction (full already includes all levels).

- **Pass / fail criterion:**
Fail if all three helpers return one tensor.

- **Notes:** Runnable on smoke.

---

## TC-VQ-012 — Learned L1 sampling / cascade flags are on in the structure configs

- **ID:** `TC-VQ-012`
- **Feature / level:** Residual VQ depth / L1 cascade (review)
- **Preconditions:**
Read `configs/gpt1_data.yaml` and `configs/target.yaml`.

- **Steps / input:**
Confirm `learned_l1_sampling: true`, `learned_l1_cascade: true`, `learned_l1_cascade_base: 4`.

- **Expected result:**
Both configs match. This is part of the NCM VQ, not a TransformerLens feature.

- **Pass / fail criterion:**
Fail if interp tests assume uniform independent sampling that contradicts these flags without evidence.

- **Notes:** Review-only of the real config; do not invent a new cascade API.

---

## TC-VQ-013 — A leftover residual after the last level is not a named hook, but the last cumulative is complete

- **ID:** `TC-VQ-013`
- **Feature / level:** Residual VQ depth / end of the stack
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
After caching, confirm there is no `vq.residual.6`. The last cumulative reconstructs the window.

- **Expected result:**
Catalog and cache omit a post-final residual hook. `decode_logits` uses the full reconstruction, not a leftover residual.

- **Pass / fail criterion:**
Fail if a seventh residual depth is advertised for a 6-level VQ.

- **Notes:** Runnable on smoke.

---

## TC-VQ-014 — Shared integer codebook size is used at every residual depth

- **ID:** `TC-VQ-014`
- **Feature / level:** Residual VQ depth / dictionary size per level
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Read `vq.vqvae_vocab_sizes` / each `embeddings[k].weight.shape[0]`.

- **Expected result:**
Every level has 64 rows on smoke. Config forbids a list of per-level sizes.

- **Pass / fail criterion:**
Fail if later residuals silently use a different vocab size.

- **Notes:** Runnable on smoke.

---

## TC-VQ-015 — Zero override still runs _apply_quant_resi at that depth

- **ID:** `TC-VQ-015`
- **Feature / level:** Residual VQ depth / Phi on a zeroed level
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Zero-ablate only level 2. Compare the contribution added at that step to exact zeros.

- **Expected result:**
The post-override contribution may be non-zero because of Phi. The rest of the residual stack still changes the running latent relative to baseline.

- **Pass / fail criterion:**
Fail if the implementation short-circuits Phi when the chosen vectors are zero, contradicting the documented override.

- **Notes:** Runnable on smoke.

---

## TC-VQ-016 — Hook wrapping is removed after run_with_cache so a later official encode is clean

- **ID:** `TC-VQ-016`
- **Feature / level:** Residual VQ depth / hook cleanup
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Run `run_with_cache` once, then call `model.vqvae.encode` again and also a second `run_with_cache`.

- **Expected result:**
The second official encode still matches the hooked codes. No stacked wrappers accumulate (handles are removed / forwards restored in `finally`).

- **Pass / fail criterion:**
Fail if a second run errors or if encode results start to drift because hooks were left installed.

- **Notes:** Runnable on smoke.

---
