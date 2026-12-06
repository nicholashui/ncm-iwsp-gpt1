# Codebook dictionary: patch, ablate, and programmed steer

File: `test-case-codebook-interventions.md`  
Cases in this file: **28**

The residual-VQ codebook is the iWSP-native concept dictionary. Interventions do not train an SAE.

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

## TC-CODEBOOK-001 — Concatenated codebook.indices length equals the cell count

- **ID:** `TC-CODEBOOK-001`
- **Feature / level:** Codebook / `codebook.indices`
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Run a window and read `output.codes` / `cache["codebook.indices"]`.

- **Expected result:**
Shape `(1, 87)` on smoke (1+4+9+16+25+32). Values are integer indices in `0 .. 63`.

- **Pass / fail criterion:**
Fail if the length is 32 (tokens) or 64 (vocab size), or if values fall outside the codebook.

- **Notes:** Target would be `(1, 4307)` with indices in `0 .. 4095`; that needs the target module.

---

## TC-CODEBOOK-002 — Per-level index widths match the square schedule

- **ID:** `TC-CODEBOOK-002`
- **Feature / level:** Codebook / `codebook.level.{k}.indices`
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Cache `codebook.level.{k}.indices` for k=0..5.

- **Expected result:**
Shapes `(1, 1)`, `(1, 4)`, `(1, 9)`, `(1, 16)`, `(1, 25)`, `(1, 32)`. Concatenating them along the last dim equals `codebook.indices`.

- **Pass / fail criterion:**
Fail if a level uses the wrong width or the concat does not reconstruct the full code vector.

- **Notes:** Runnable on smoke.

---

## TC-CODEBOOK-003 — codebook.table.{k} is that level's embedding weight matrix

- **ID:** `TC-CODEBOOK-003`
- **Feature / level:** Codebook / `codebook.table.{k}`
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Cache `codebook.table.0` and compare to `model.vqvae.vq.embeddings[0].weight`.

- **Expected result:**
Shape `(64, 32)` on smoke. Exact equality with the module weight (detached). Target table would be `(4096, 384)` — do not expect that here.

- **Pass / fail criterion:**
Fail if tables are shared-by-alias in the cache in a way that later programmed edits are not visible, or if the shape is wrong.

- **Notes:** Each residual level has its own embedding table in this VQ.

---

## TC-CODEBOOK-004 — codebook.level.{k}.embed equals the lookup of that level's indices

- **ID:** `TC-CODEBOOK-004`
- **Feature / level:** Codebook / `codebook.level.{k}.embed`
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
For level 0 and level 5, compare cached embeds to `embeddings[k](indices)`.

- **Expected result:**
Tensors match. Shapes `(1, 1, 32)` and `(1, 32, 32)` respectively (before upsample).

- **Pass / fail criterion:**
Fail if embed is already the upsampled full-window contribution (`upsampled` / `vq.quantized` is that later site).

- **Notes:** Runnable on smoke.

---

## TC-CODEBOOK-005 — Patching all square-level codes from clean into corrupted recovers clean token logits

- **ID:** `TC-CODEBOOK-005`
- **Feature / level:** Codebook / square patch (`patch_levels(..., "all")`)
- **Preconditions:**
Default smoke preconditions (see file header). Materialize `TASKS[0]` (France/Paris vs Berlin). Cache clean and corrupted codes.

- **Steps / input:**
Confirm clean and corrupted codes differ. `patch_levels(corrupted, clean, levels, "all")`, then `token_logits_from_codes`.

- **Expected result:**
Patched logits match clean logits within `atol=1e-5`, `rtol=1e-5`. Max abs error is 0 at float32 tolerance (the Phase-1 slice records this as `max_abs_logit_err_vs_clean`).

- **Pass / fail criterion:**
Fail if recovery is inexact or if clean and corrupted codes were accidentally identical (rerun with a note; equality is unexpected on seed 0).

- **Notes:** Existing pytest `test_patch_all_codes_recovers_clean_logits`. Runnable on random init.

---

## TC-CODEBOOK-006 — A no-op patch (empty level list) leaves corrupted logits unchanged

- **ID:** `TC-CODEBOOK-006`
- **Feature / level:** Codebook / square patch (no-op)
- **Preconditions:**
Same pair as TC-CODEBOOK-005.

- **Steps / input:**
`patch_levels(..., which=[])`, then decode.

- **Expected result:**
Logits match the corrupted window's `token_logits` within `1e-5`.

- **Pass / fail criterion:**
Fail if an empty `which` still copies clean codes.

- **Notes:** Existing pytest, same function.

---

## TC-CODEBOOK-007 — patch_levels rejects clean/corrupted code tensors of different shapes

- **ID:** `TC-CODEBOOK-007`
- **Feature / level:** Codebook / square patch validation
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Call `patch_levels` with `(1, 87)` vs a cropped tensor.

- **Expected result:**
Raises `ValueError`: `clean and corrupted codes must have the same shape`.

- **Pass / fail criterion:**
Fail if the function silently broadcasts or truncates.

- **Notes:** Unit-level.

---

## TC-CODEBOOK-008 — which='all' is equivalent to listing every level index

- **ID:** `TC-CODEBOOK-008`
- **Feature / level:** Codebook / square patch
- **Preconditions:**
Default smoke preconditions (see file header). One clean/corrupted pair.

- **Steps / input:**
Compare `patch_levels(..., "all")` to `patch_levels(..., list(range(len(levels))))`.

- **Expected result:**
Exact equality of the patched code tensors, and of the decoded logits.

- **Pass / fail criterion:**
Fail if the two forms diverge.

- **Notes:** Runnable on smoke.

---

## TC-CODEBOOK-009 — Patching only level 0 does not generally recover the clean window

- **ID:** `TC-CODEBOOK-009`
- **Feature / level:** Codebook / square patch of the coarsest cell
- **Preconditions:**
Default smoke preconditions (see file header). Factual-recall pair, seed 0.

- **Steps / input:**
Patch only `[0]` (width 1) from clean into corrupted and decode. Compare to both clean logits and the all-level patch.

- **Expected result:**
The single-cell patch is not allclose to the clean logits (unless the windows differed only at level 0, which should be recorded as an anomaly). It also differs from patch-all.

- **Pass / fail criterion:**
Fail if patching the coarsest 1-cell concept is treated as sufficient to restore token identity. Fine token identity is concentrated in later residuals.

- **Notes:** Runnable on random init as a structural inequality; a converted checkpoint makes the CE gap more meaningful.

---

## TC-CODEBOOK-010 — Patching only the finest smoke level (width 32) is a different intervention from level 0

- **ID:** `TC-CODEBOOK-010`
- **Feature / level:** Codebook / square patch of the 1:1 token-width grid
- **Preconditions:**
Default smoke preconditions (see file header). Same pair.

- **Steps / input:**
Patch only `[5]` (width 32) and, separately, only `[0]`. Compare patched codes and logits to each other and to patch-all.

- **Expected result:**
The two single-level patches are not equal. Finest-only is still not required to match patch-all, because mid residuals also differ.

- **Pass / fail criterion:**
Fail if both single-level patches produce identical codes, or if width 32 is confused with 36.

- **Notes:** Runnable on smoke. Not a duplicate of TC-CODEBOOK-009: this is the 1:1 grid, not the coarsest cell.

---

## TC-CODEBOOK-011 — Zero-ablating every level changes the latent and the decoded logits, but need not be exactly zero

- **ID:** `TC-CODEBOOK-011`
- **Feature / level:** Codebook / zero ablation + quant_resi (Phi)
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Build the original latent with `idx_to_z_q`. Zero-override every level via `reconstruct_with_level_override`. Decode both.

- **Expected result:**
The zero-overridden latent is not allclose to the original (`1e-5`). Decoded logits are not allclose (`1e-4`). The zero-overridden latent may be non-zero because upsample + `quant_resi` (Phi) can leave a bias.

- **Pass / fail criterion:**
Fail if the test requires the latent to be exactly 0, or if zero-ablation leaves logits unchanged.

- **Notes:** Documented in `test_zero_and_mean_ablate_change_square_level` and in `interventions.py` comments.

---

## TC-CODEBOOK-012 — Full zero-ablation is deterministic

- **ID:** `TC-CODEBOOK-012`
- **Feature / level:** Codebook / zero ablation determinism
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Call `reconstruct_with_level_override(..., {k: "zero" for k in range(6)})` twice.

- **Expected result:**
The two latents are allclose within `1e-6`.

- **Pass / fail criterion:**
Fail if the override path is non-deterministic on CPU seed 0.

- **Notes:** Existing pytest.

---

## TC-CODEBOOK-013 — Mean-ablate of level 0 differs from both the original latent and a level-0 zero-ablate

- **ID:** `TC-CODEBOOK-013`
- **Feature / level:** Codebook / mean ablation
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Compute `mean_ablate_level(..., 0)` and `zero_ablate_level(..., 0)` and compare to `idx_to_z_q(codes)`.

- **Expected result:**
Both ablations differ from the original latent (`1e-5`). Mean and zero latents differ from each other (mean uses the mean codebook row, zero uses zeros, then both go through upsample/`quant_resi`).

- **Pass / fail criterion:**
Fail if mean-ablate is implemented as zero, or if it is a no-op.

- **Notes:** Runnable on smoke.

---

## TC-CODEBOOK-014 — Ablating an out-of-range level raises

- **ID:** `TC-CODEBOOK-014`
- **Feature / level:** Codebook / level bounds
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Call `zero_ablate_level` or `mean_ablate_level` with level `-1` and with level `6` (smoke has 0..5).

- **Expected result:**
Each raises `ValueError` mentioning the legal range `0..5`.

- **Pass / fail criterion:**
Fail if the function wraps or silently clips.

- **Notes:** Unit-level.

---

## TC-CODEBOOK-015 — steer_running_latent changes decoded token logits without writing codebook weights

- **ID:** `TC-CODEBOOK-015`
- **Feature / level:** Codebook / running-latent steer (activation intervention)
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Snapshot `vq.embeddings[0].weight`. Add `linspace(-1, 1, embed_dim)` at scale 1.0 via `steer_running_latent` at level 0. Decode. Compare weights.

- **Expected result:**
Steered logits are not allclose to baseline (`1e-5`). Codebook weights are unchanged (this is not a programmed weight edit).

- **Pass / fail criterion:**
Fail if logits are unchanged, or if the function writes `embeddings.*.weight`.

- **Notes:** Runnable on smoke. Distinct from `steer_codebook_entry`.

---

## TC-CODEBOOK-016 — steer_running_upto edits only the partial latent used by the square decode lens

- **ID:** `TC-CODEBOOK-016`
- **Feature / level:** Codebook / partial-latent steer
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Compare `steer_running_upto(..., level=0)` to `vq.idx_to_z_q_upto(codes, 1)` plus the direction, and to `steer_running_latent` (which starts from the full `idx_to_z_q`).

- **Expected result:**
Upto-steer equals `idx_to_z_q_upto(..., 1) + scale * direction`. It is not allclose to a full-latent steer when later residuals are nonzero.

- **Pass / fail criterion:**
Fail if both helpers return the same tensor on a multi-level code, or if upto includes later residuals.

- **Notes:** Runnable on smoke. This is the intervention that should move early square-lens rows.

---

## TC-CODEBOOK-017 — Programmed steer of the used level-0 codebook entry changes logits

- **ID:** `TC-CODEBOOK-017`
- **Feature / level:** Codebook / `steer_codebook_entry`
- **Preconditions:**
Default smoke preconditions (see file header). Factual clean window, seed 0.

- **Steps / input:**
Read the level-0 cell `codes[0, 0]`. Call `steer_codebook_entry(vq, level=0, entry=used, direction=linspace(-1,1,embed_dim), scale=1.0)` under the existing `torch.no_grad` path. Decode. Then restore.

- **Expected result:**
Edited logits are not allclose to baseline. The returned record has `parameter == f"vq.embeddings.0.weight[{used}]"`, plus `level`, `entry`, `scale`, and a `previous` vector.

- **Pass / fail criterion:**
Fail if a used-entry write does not move logits, or if gradients are required to apply the write.

- **Notes:** Existing pytest `test_steer_running_and_codebook_change_logits`.

---

## TC-CODEBOOK-018 — Steering a codebook entry that the window did not use may leave this window's logits unchanged

- **ID:** `TC-CODEBOOK-018`
- **Feature / level:** Codebook / unused-entry steer
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
From `codebook.indices` of one window, pick an index `e` in `0..63` that does not appear in the 87 cells. Steer that entry at level 0 (if level 0 did not use it; if needed, pick a level whose slice omits `e`). Decode the same codes. Restore.

- **Expected result:**
If entry `e` is unused at the steered level, `token_logits_from_codes` on this window stays allclose to baseline. The weight row itself did change (confirm, then restore).

- **Pass / fail criterion:**
Fail if the test steers a used entry and still expects no logit change, or if it leaves the weight dirty.

- **Notes:** This is the causal distinction between used and unused dictionary atoms. Runnable on smoke; if every entry is used (unlikely with 87 draws from 64, but possible at later levels), skip with a recorded reason and pick another level/window.

---

## TC-CODEBOOK-019 — restore_codebook_entry returns logits to the pre-edit baseline

- **ID:** `TC-CODEBOOK-019`
- **Feature / level:** Codebook / restore-after-edit
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Steer a used entry, decode (logits must move), `restore_codebook_entry`, decode again.

- **Expected result:**
Restored logits allclose to the pre-edit baseline within `1e-5`. The weight row equals `record["previous"]`.

- **Pass / fail criterion:**
Fail if restore is a no-op or only approximately copies with a large error.

- **Notes:** Existing pytest; required SIT check before any programmed-edit audit.

---

## TC-CODEBOOK-020 — steer_codebook_entry applies the write under torch.no_grad and does not call backward

- **ID:** `TC-CODEBOOK-020`
- **Feature / level:** Codebook / iWSP programmed write (no backprop)
- **Preconditions:**
Default smoke preconditions (see file header). After `lock_for_eval`, all VQ parameters have `requires_grad False`.

- **Steps / input:**
Instrument or simply run `steer_codebook_entry`. Confirm the function body uses `with torch.no_grad(): weight[entry].add_(...)`. Confirm no `.backward()` or optimizer step exists in `interventions.py`.

- **Expected result:**
The row is updated in place without autograd. `requires_grad` remains False. No gradient buffers are populated.

- **Pass / fail criterion:**
Fail if the writer path uses backprop, Adam, or an SAE training loop to move the dictionary vector.

- **Notes:** Review plus a smoke edit. Core iWSP constraint.

---

## TC-CODEBOOK-021 — An out-of-range codebook entry raises before any write

- **ID:** `TC-CODEBOOK-021`
- **Feature / level:** Codebook / entry bounds
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Call `steer_codebook_entry(..., entry=-1)` and `entry=64` on the smoke codebook of size 64.

- **Expected result:**
`ValueError` with `outside 0..63`. Weights remain unchanged.

- **Pass / fail criterion:**
Fail if the call wraps the index or writes past the row count.

- **Notes:** Unit-level.

---

## TC-CODEBOOK-022 — An out-of-range VQ level in steer_codebook_entry raises

- **ID:** `TC-CODEBOOK-022`
- **Feature / level:** Codebook / level bounds for programmed steer
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Call `steer_codebook_entry` with `level=6` on a 6-level VQ.

- **Expected result:**
`ValueError` with range `0..5`. No embedding table is resized.

- **Pass / fail criterion:**
Fail if level 6 is treated as a new table.

- **Notes:** Unit-level. Distinct from entry-bounds.

---

## TC-CODEBOOK-023 — Direction is reshaped to the codebook row when needed

- **ID:** `TC-CODEBOOK-023`
- **Feature / level:** Codebook / steer direction shape
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Pass a direction of shape `(embed_dim,)` and also a contiguous view that is not already 1-D matching `weight[entry]`.

- **Expected result:**
Both succeed after `reshape` if the number of elements matches. A genuinely wrong numel must error inside the add_/reshape path.

- **Pass / fail criterion:**
Fail if a same-numel view is rejected, or if a wrong-sized tensor is silently broadcast in a destructive way without error.

- **Notes:** Runnable on smoke.

---

## TC-CODEBOOK-024 — The codebook, not a trained SAE, is the primary concept dictionary in Phase 1

- **ID:** `TC-CODEBOOK-024`
- **Feature / level:** Codebook / workbench mapping
- **Preconditions:**
Review `docs/n02_multilevel_interpretability.md` and the `ncm_iwsp_gpt1/interp` package docstring.

- **Steps / input:**
Search the Phase-1 interp package for SAE training, SAE-Lens, or TransformerLens loaders.

- **Expected result:**
No SAE train loop and no TransformerLens hook system. Docs say gradient-trained SAEs are an optional later contrast only.

- **Pass / fail criterion:**
Fail if Phase-1 tests require training an SAE to steer concepts.

- **Notes:** Review-only constraint case, filed with codebook because that is the native dictionary.

---

## TC-CODEBOOK-025 — Smoke codebook size is 64; target YAML codebook size is 4096

- **ID:** `TC-CODEBOOK-025`
- **Feature / level:** Codebook / smoke vs target dictionary size
- **Preconditions:**
Smoke model plus a read of `configs/target.yaml` (do not instantiate the heavy model).

- **Steps / input:**
Read `model.codebook_size` and the YAML `tokenizer.codebook_size`. `config.py` rejects a per-level list.

- **Expected result:**
Smoke `== 64`. Target YAML `== 4096`. Both configs share one integer across levels.

- **Pass / fail criterion:**
Fail if smoke is 4096, or if a list of sizes is accepted.

- **Notes:** Runnable/review.

---

## TC-CODEBOOK-026 — token_logits_from_codes is a no_grad decode of VQ codes

- **ID:** `TC-CODEBOOK-026`
- **Feature / level:** Codebook / decode helper
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Compare `token_logits_from_codes(model, codes)` to `model.vqvae.decode_logits(codes)` and check the decorator / `torch.is_grad_enabled()` inside a nested enable_grad if desired.

- **Expected result:**
Logits match. The helper is decorated with `@torch.no_grad()`.

- **Pass / fail criterion:**
Fail if the helper runs a generator forward or enables training.

- **Notes:** Runnable on smoke.

---

## TC-CODEBOOK-027 — Patched codes can be turned into a latent with patched_latent / idx_to_z_q

- **ID:** `TC-CODEBOOK-027`
- **Feature / level:** Codebook / patched latent
- **Preconditions:**
Default smoke preconditions (see file header). Clean/corrupted pair.

- **Steps / input:**
Compute `vq.idx_to_z_q(patch_levels(..., "all"))` and compare to `vq.idx_to_z_q(clean_codes)`.

- **Expected result:**
Allclose within `1e-5`. Decoding that latent matches clean token logits.

- **Pass / fail criterion:**
Fail if patching indices but reconstructing from the unpatched codes.

- **Notes:** Runnable on smoke.

---

## TC-CODEBOOK-028 — Scale 0.0 programmed steer is a documented no-op on logits

- **ID:** `TC-CODEBOOK-028`
- **Feature / level:** Codebook / steer scale
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Call `steer_codebook_entry(..., scale=0.0)` on a used entry, decode, restore.

- **Expected result:**
Logits stay allclose to baseline. The record still stores `previous` and `scale == 0.0`. Restore remains safe.

- **Pass / fail criterion:**
Fail if scale 0 still mutates the row (e.g. by replacing instead of add_), or if the record cannot restore.

- **Notes:** Runnable on smoke. Complements scale 1.0 and the slice's scale 0.5 audit.

---
