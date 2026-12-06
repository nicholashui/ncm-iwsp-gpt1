# Square-scale hierarchy (1, 4, …, L)

File: `test-case-square-scale-hierarchy.md`  
Cases in this file: **22**

Coarse-to-fine square grids, including the smoke cutoff `[1, 4, 9, 16, 25, 32]` and the target `[1, 4, …, 484, 512]`.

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

## TC-SQUARE-001 — square.level.{k}.width equals the schedule width, not the level index

- **ID:** `TC-SQUARE-001`
- **Feature / level:** Square-scale hierarchy / width hook
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Cache `square.level.{k}.width` for k=0..5.

- **Expected result:**
Values are the integers 1, 4, 9, 16, 25, 32 (not 0..5). They are stored as ints, not as length-32 tensors.

- **Pass / fail criterion:**
Fail if width is the index, or if level 5 is recorded as 36.

- **Notes:** Runnable on smoke.

---

## TC-SQUARE-002 — square.level.{k}.indices aliases the same grid as codebook.level.{k}.indices

- **ID:** `TC-SQUARE-002`
- **Feature / level:** Square-scale / indices
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Cache both hooks for each k and compare.

- **Expected result:**
Exact tensor equality at every level. Shapes follow the widths in TC-SQUARE-001.

- **Pass / fail criterion:**
Fail if the square and codebook index hooks diverge.

- **Notes:** Both names exist so concept-level grouping stays explicit.

---

## TC-SQUARE-003 — Level 0 is a single coarsest cell, not a 512-token stream

- **ID:** `TC-SQUARE-003`
- **Feature / level:** Square-scale / level 0
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Cache `square.level.0.indices` and `square.level.0.running`.

- **Expected result:**
Indices shape `(1, 1)`. Running latent shape `(1, 32, 32)` (upsampled to the finest length). This cell is the coarsest concept, not 'layer 0 of a transformer'.

- **Pass / fail criterion:**
Fail if level 0 is shaped like a 32-token causal sequence of codes, or if it is omitted because `predict_level0` is false.

- **Notes:** predict_level0 forbids generating this cell; it does not forbid encoding or caching it.

---

## TC-SQUARE-004 — Finest smoke level running latent is length 32 (1:1 with the token window)

- **ID:** `TC-SQUARE-004`
- **Feature / level:** Square-scale / finest grid
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Cache `square.level.5.running` and `square.level.5.indices`.

- **Expected result:**
Indices `(1, 32)`, running `(1, 32, 32)`. Width 32, not 36. This is the 1:1 residual, where readable token identity is expected to concentrate once real weights exist.

- **Pass / fail criterion:**
Fail if the finest width is 36 or the running length is the 87-cell concat.

- **Notes:** Runnable on smoke. Semantic concentration is measured later on a converted checkpoint.

---

## TC-SQUARE-005 — Non-final upsampled contributions have the finest length

- **ID:** `TC-SQUARE-005`
- **Feature / level:** Square-scale / `square.level.{k}.upsampled`
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Cache upsampled tensors for k=0 and k=4 (widths 1 and 25).

- **Expected result:**
Both have shape `(1, 32, 32)` after `_up_to_full` and `_apply_quant_resi`. They are not left at 1 or 25 in this hook.

- **Pass / fail criterion:**
Fail if upsampled of level 0 stays `(1, 1, 32)` here (that shape belongs to `codebook.level.0.embed`).

- **Notes:** Runnable on smoke.

---

## TC-SQUARE-006 — The last level is not spatially upsampled; upsampled equals residual-applied native grid

- **ID:** `TC-SQUARE-006`
- **Feature / level:** Square-scale / last-level upsample
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Read the cache path: for the last level, `upsampled = quantized` then `_apply_quant_resi`.

- **Expected result:**
`square.level.5.upsampled` shape is still `(1, 32, 32)`. The code does not call `_up_to_full` on the last level.

- **Pass / fail criterion:**
Fail if a spatial upsample is applied from 32 to some other length, or if 36 is introduced.

- **Notes:** Review plus a smoke shape check.

---

## TC-SQUARE-007 — pooled_next of level k has width equal to levels[k+1]

- **ID:** `TC-SQUARE-007`
- **Feature / level:** Square-scale / `square.level.{k}.pooled_next`
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Cache `square.level.0.pooled_next` through `square.level.4.pooled_next`.

- **Expected result:**
Shapes `(1, 4, 32)`, `(1, 9, 32)`, `(1, 16, 32)`, `(1, 25, 32)`, `(1, 32, 32)`. Pooling uses area interpolation from the cumulative latent.

- **Pass / fail criterion:**
Fail if pooled_next of level 0 has width 1 or 32 incorrectly, or if level 5 appears.

- **Notes:** Runnable on smoke.

---

## TC-SQUARE-008 — square.level.{k}.running is the cumulative latent after levels 0..k

- **ID:** `TC-SQUARE-008`
- **Feature / level:** Square-scale / running vs residual VQ cumulative
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Cache `square.level.{k}.running` and `vq.cumulative.{k}` for several k. Also compare `square.level.5.running` to `vq.idx_to_z_q(codes)`.

- **Expected result:**
Running equals `vq.cumulative` at each k. The last running latent allcloses to the official full reconstruction.

- **Pass / fail criterion:**
Fail if running is only the increment at that level (that increment is closer to `vq.quantized.{k}`).

- **Notes:** Runnable on smoke.

---

## TC-SQUARE-009 — Cumulative running at a coarse level is not a finished token reconstruction

- **ID:** `TC-SQUARE-009`
- **Feature / level:** Square-scale / coarse-to-fine semantics
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Decode `square.level.0.running` and `square.level.5.running` through the VQ decoder (same path as the square decode lens).

- **Expected result:**
The two logit tensors are not allclose. Coarse running must not be treated as a causal token stream.

- **Pass / fail criterion:**
Fail if the test expects level-0 decode to match full-window decode on a multi-level VQ.

- **Notes:** Runnable on random init as a structural inequality.

---

## TC-SQUARE-010 — Target schedule comment: 23 levels, 4307 cells, 512 replaces 23²

- **ID:** `TC-SQUARE-010`
- **Feature / level:** Square-scale / target schedule (review)
- **Preconditions:**
No heavy instantiate. Read `configs/target.yaml` and `levels.py`.

- **Steps / input:**
Confirm YAML levels list, the comment about `1^2..22^2` then 512, and `GPT1_GRID_CELLS`.

- **Expected result:**
23 widths, last is 512, 529 never appears, sum 4307. `square_levels(512)` equals `GPT1_LEVELS`.

- **Pass / fail criterion:**
Fail if target YAML still lists 529 or 24 levels.

- **Notes:** Review/unit, no 12/768 weights.

---

## TC-SQUARE-011 — square_levels(2) is the minimal legal schedule [1, 2]

- **ID:** `TC-SQUARE-011`
- **Feature / level:** Square-scale / helper edge
- **Preconditions:**
No model.

- **Steps / input:**
Call `square_levels(2)` and `square_levels(1)`.

- **Expected result:**
`[1, 2]` succeeds. Context 1 raises `ValueError` (`at least 2` or `does not yield two VQ levels`).

- **Pass / fail criterion:**
Fail if context 1 returns `[1]`.

- **Notes:** Unit-level.

---

## TC-SQUARE-012 — square_levels cuts off at L, replacing the next perfect square

- **ID:** `TC-SQUARE-012`
- **Feature / level:** Square-scale / helper rule
- **Preconditions:**
No model.

- **Steps / input:**
Compute `square_levels(32)`, `square_levels(36)`, and `square_levels(512)`.

- **Expected result:**
32 → `[1,4,9,16,25,32]` (36 is not appended). 36 → `[1,4,9,16,25,36]` (36 is a perfect square and equals L, so it is the last entry and 49 is not used). 512 as in GPT1_LEVELS.

- **Pass / fail criterion:**
Fail if 32 includes 36, or if 36 also appends 36 twice.

- **Notes:** Unit-level. This is why smoke is a faithful cutoff, not a random width list.

---

## TC-SQUARE-013 — Patching a single square slice leaves other levels' codes intact

- **ID:** `TC-SQUARE-013`
- **Feature / level:** Square-scale / split_codes and join_codes
- **Preconditions:**
Default smoke preconditions (see file header). Clean/corrupted pair.

- **Steps / input:**
Patch only level 3 (width 16). Split the result and compare each slice to clean vs corrupted.

- **Expected result:**
Level 3 equals the clean slice. Every other level equals the corrupted slice. Joined length remains 87.

- **Pass / fail criterion:**
Fail if join/split drops a cell or overwrites a neighboring level (especially the 25-wide level 4).

- **Notes:** Runnable on smoke.

---

## TC-SQUARE-014 — Level 3 smoke width is 16, a mid residual, neither coarsest nor 1:1

- **ID:** `TC-SQUARE-014`
- **Feature / level:** Square-scale / mid level 3
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Cache indices, upsampled, running, and pooled_next for level 3.

- **Expected result:**
Indices `(1, 16)`. Upsampled and running `(1, 32, 32)`. `pooled_next` `(1, 25, 32)` (next width is 25, not 32).

- **Pass / fail criterion:**
Fail if this mid level is treated as already 1:1 with tokens, or if pooled_next jumps to 32.

- **Notes:** Distinct from level 0 and level 5 cases.

---

## TC-SQUARE-015 — Target finest width 512 is 1:1 with the 512-token window, not 529 cells

- **ID:** `TC-SQUARE-015`
- **Feature / level:** Square-scale / target finest level (catalog)
- **Preconditions:**
No heavy instantiate. Target hook catalog and `GPT1_LEVELS[-1]`.

- **Steps / input:**
Assert last width 512, last index 22, and the existence of `square.level.22.indices` without `square.level.23.*`.

- **Expected result:**
Pass only if the 1:1 grid is 512 cells. Fail if a 529-wide 23² level is named.

- **Pass / fail criterion:**
Catalog only; do not build the 12/768 modules for this case.

- **Notes:** Runnable on the official smoke stand-in (`configs/interp_smoke.yaml`) with random init, unless this is a review-only script/config check.

---

## TC-SQUARE-016 — quant_resi is applied on the upsampled contribution before it is cached as upsampled

- **ID:** `TC-SQUARE-016`
- **Feature / level:** Square-scale / Phi residual mixer
- **Preconditions:**
Default smoke preconditions (see file header). Both configs set `quant_resi.enabled: true` and `ratio: 0.5`.

- **Steps / input:**
Compare a manual `embeddings[k](idx)` upsampled without `_apply_quant_resi` to the cached `square.level.{k}.upsampled` for a non-final level.

- **Expected result:**
The cached upsampled includes `quant_resi`. It need not equal the raw upsampled codebook vectors.

- **Pass / fail criterion:**
Fail if the hook stores pre-Phi vectors under the upsampled name that interventions later assume is post-Phi.

- **Notes:** Runnable on smoke. Interventions document that zero vectors still pass through Phi.

---

## TC-SQUARE-017 — A mid-level running latent has the same length as the finest window

- **ID:** `TC-SQUARE-017`
- **Feature / level:** Square-scale / running length invariant
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Cache `square.level.2.running` (width 9 concept grid).

- **Expected result:**
Shape `(1, 32, 32)`, not `(1, 9, 32)`. All running latents are full-length.

- **Pass / fail criterion:**
Fail if running of a coarse/mid grid is stored at that grid's native width.

- **Notes:** Native width is on the indices hook, not on running.

---

## TC-SQUARE-018 — sum of square widths equals codebook.indices length for both schedules

- **ID:** `TC-SQUARE-018`
- **Feature / level:** Square-scale / cell count contract
- **Preconditions:**
Smoke model plus unit check of `grid_cells(GPT1_LEVELS)`.

- **Steps / input:**
Compare `sum(model.levels)`, `output.codes.shape[-1]`, and `GPT1_GRID_CELLS`.

- **Expected result:**
Smoke 87. Target 4307. Both equal `grid_cells(levels)`.

- **Pass / fail criterion:**
Fail if generator prefix length is mixed into the VQ cell count.

- **Notes:** Generator sequence length is prefix plus `sum(levels[1:])`, a different number.

---

## TC-SQUARE-019 — Generator sequence length excludes the level-0 cell and includes prefix_len

- **ID:** `TC-SQUARE-019`
- **Feature / level:** Square-scale vs generator layout
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Compute `prefix_len + sum(levels[1:])` and compare to `cache["gen.latents"].shape[1]`.

- **Expected result:**
Smoke: `1 + 86 = 87`. That 87 is prefix + generated cells, not the 87 VQ cells (which include level 0 and exclude the prefix).

- **Pass / fail criterion:**
Fail if the test equates VQ cell count and generator sequence length without noticing this coincidence on smoke: they happen to both be 87, but for different reasons (`1+86` vs `1+4+...+32`). Check a conceptual difference: `codes` includes the level-0 index; `gen.latents` includes a prefix embedding and excludes that level-0 cell as a generated position.

- **Notes:** Critical N 0.2 structure case. On the target, VQ cells=4307 and gen seq=`1+4306=4307` — again numerically equal because prefix_len is 1. The contents still differ: confirm `gen.level.0` is absent and `gen.prefix_*` is present.

---

## TC-SQUARE-020 — Area-pooled next input is derived from the cumulative running latent, not from raw tokens

- **ID:** `TC-SQUARE-020`
- **Feature / level:** Square-scale / pooled_next source
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Recompute `F.interpolate(running.transpose(-1,-2), size=(next_width,), mode="area")` from `square.level.0.running` and compare to `square.level.0.pooled_next`.

- **Expected result:**
Allclose within `1e-5`. The source is the cumulative latent, not `token.ids`.

- **Pass / fail criterion:**
Fail if pooled_next is a token pooling or a copy of `codebook.level.1.embed`.

- **Notes:** Runnable on smoke.

---

## TC-SQUARE-021 — Corrupted vs clean windows typically differ in more than one square level

- **ID:** `TC-SQUARE-021`
- **Feature / level:** Square-scale / which levels move under a local token edit
- **Preconditions:**
Default smoke preconditions (see file header). Factual Paris vs Berlin pair, seed 0.

- **Steps / input:**
Split clean and corrupted codes. Record which level slices differ.

- **Expected result:**
At least one level differs (required). Record the set. Do not assume only the finest level changes: residual VQ can move coarser codes when the window changes.

- **Pass / fail criterion:**
Fail only if no level differs (then the later patch tests are vacuous). Do not fail if mid/coarse levels also differ — that is allowed and should be reported.

- **Notes:** Measurement case; random init is enough to see a non-empty diff set.

---

## TC-SQUARE-022 — Zero-ablating a mid square level is not the same as zero-ablating the finest level

- **ID:** `TC-SQUARE-022`
- **Feature / level:** Square-scale / level-specific ablation
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Compare `zero_ablate_level(..., 2)` (width 9) to `zero_ablate_level(..., 5)` (width 32) and to the original latent.

- **Expected result:**
Both differ from the original, and they differ from each other.

- **Pass / fail criterion:**
Fail if all single-level zero-ablations produce the same latent.

- **Notes:** Runnable on smoke. Complements codebook all-level zero-ablation.

---
