# Hook catalog and named concept sites

File: `test-case-hook-catalog.md`  
Cases in this file: **20**

Phase-1 hook names for Model N 0.2 / NCM-iWSP-GPT1. No 12/768 weights are required.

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

## TC-HOOK-001 — Target square schedule is 23 widths ending in 512, not 529

- **ID:** `TC-HOOK-001`
- **Feature / level:** Hook catalog / square schedule (target)
- **Preconditions:**
No weights. Import `ncm_iwsp_gpt1.levels`.

- **Steps / input:**
Read `GPT1_LEVELS`, `len(GPT1_LEVELS)`, `GPT1_GRID_CELLS`, and whether `23*23` is in the list.

- **Expected result:**
`GPT1_LEVELS == [1, 4, 9, 16, 25, 36, 49, 64, 81, 100, 121, 144, 169, 196, 225, 256, 289, 324, 361, 400, 441, 484, 512]`. Length 23. Sum equals `GPT1_GRID_CELLS == 4307`. `529` is absent.

- **Pass / fail criterion:**
Fail if any width differs, if 529 appears, or if the sum is not 4307.

- **Notes:** Review/unit; no checkpoint. Mirrors `test_target_schedule_is_the_documented_square_list`.

---

## TC-HOOK-002 — Smoke stand-in schedule is 1,4,9,16,25,32

- **ID:** `TC-HOOK-002`
- **Feature / level:** Hook catalog / square schedule (smoke)
- **Preconditions:**
No weights. `square_levels(32)`.

- **Steps / input:**
Call `square_levels(32)` and sum the widths.

- **Expected result:**
Equals `[1, 4, 9, 16, 25, 32]`. Six levels. 87 cells. Last width is 32, not `6**2=36`.

- **Pass / fail criterion:**
Fail if the smoke list is the target list, if 36 is used, or if the cell count is not 87.

- **Notes:** This is the official runnable stand-in used by `configs/gpt1_data.yaml`.

---

## TC-HOOK-003 — Smoke hook names are unique and cover all five concept levels

- **ID:** `TC-HOOK-003`
- **Feature / level:** Hook catalog (`hook_points_from_spec`)
- **Preconditions:**
No weights. `levels=square_levels(32)`, `n_layer=2`, `include_deferred=True`.

- **Steps / input:**
Build the catalog. Check uniqueness. Group non-deferred names with `hook_level`.

- **Expected result:**
109 unique Phase-1 names, 112 with the three deferred hooks. Every `CONCEPT_LEVELS` group (`token`, `codebook`, `square`, `vq_depth`, `generator`) has at least one name.

- **Pass / fail criterion:**
Fail on duplicates, a wrong count, or an empty concept-level group.

- **Notes:** Counts confirmed on this worktree: smoke 109 / 112.

---

## TC-HOOK-004 — Target 512/12 hook names are unique; 423 without deferred, 426 with

- **ID:** `TC-HOOK-004`
- **Feature / level:** Hook catalog (target 512 / 12-layer)
- **Preconditions:**
No weights. `GPT1_LEVELS`, `n_layer=12`.

- **Steps / input:**
Call `hook_points_from_spec(GPT1_LEVELS, 12)` and again with `include_deferred=True`. Also run `python -m ncm_iwsp_gpt1.interp hooks --context 512 --n-layer 12 --deferred`.

- **Expected result:**
423 unique names without deferred hooks; 426 with `prefix_head.level0_logits`, `planner.hidden`, `planner.logits`. Stderr mentions `levels=[1, 4, ..., 512]`.

- **Pass / fail criterion:**
Fail if the count is not 423/426, if names repeat, or if 529 appears in any name or level list.

- **Notes:** No 12/768 weights required. This is the catalog cited in `docs/n02_multilevel_interpretability.md`.

---

## TC-HOOK-005 — Deferred planner and prefix-head hooks are opt-in only

- **ID:** `TC-HOOK-005`
- **Feature / level:** Hook catalog / deferred sites
- **Preconditions:**
No weights. Smoke or target catalog.

- **Steps / input:**
Compare catalogs with `include_deferred=False` vs `True`.

- **Expected result:**
Default catalog omits `prefix_head.level0_logits`, `planner.hidden`, and `planner.logits`. Those three appear only when deferred is requested. Phase 1 collection does not record them.

- **Pass / fail criterion:**
Fail if a default catalog contains any deferred name, or if `--deferred` is missing them.

- **Notes:** Planner hooks stay named, not collected, until an approved copy of the TinyLlama path is wired.

---

## TC-HOOK-006 — No generator codebook head is named for level 0

- **ID:** `TC-HOOK-006`
- **Feature / level:** Hook catalog / predict_level0
- **Preconditions:**
No weights. Smoke (6 levels) and target (23 levels).

- **Steps / input:**
Search the catalogs for `gen.level.0.code_logits` and for `gen.level.1.code_logits` plus the last level.

- **Expected result:**
`gen.level.0.code_logits` is absent. `gen.level.1.code_logits` is present. Smoke has `gen.level.5.code_logits`. Target has `gen.level.22.code_logits`.

- **Pass / fail criterion:**
Fail if a level-0 generator head hook exists, or if the last-level head hook is missing.

- **Notes:** Level 0 is not a generator target (`predict_level0` stays false).

---

## TC-HOOK-007 — Every square level has matching codebook, square, and VQ hook stems

- **ID:** `TC-HOOK-007`
- **Feature / level:** Hook catalog / per-level stems
- **Preconditions:**
No weights. Iterate both smoke and target schedules.

- **Steps / input:**
For each index `k` and width `w`, assert the catalog contains `codebook.level.{k}.indices`, `codebook.level.{k}.embed`, `codebook.table.{k}`, `square.level.{k}.width`, `square.level.{k}.indices`, `square.level.{k}.upsampled`, `square.level.{k}.running`, `vq.residual.{k}`, `vq.quantized.{k}`, and `vq.cumulative.{k}`.

- **Expected result:**
All ten stems exist for every level, including coarsest (`k=0`, width 1) and finest (smoke `k=5` width 32; target `k=22` width 512).

- **Pass / fail criterion:**
Fail if any stem is missing at any level.

- **Notes:** These names are the workbench contract, not TransformerLens residual-stream names.

---

## TC-HOOK-008 — pooled_next exists only for non-final square levels

- **ID:** `TC-HOOK-008`
- **Feature / level:** Hook catalog / square.level.{k}.pooled_next
- **Preconditions:**
No weights. Smoke and target catalogs.

- **Steps / input:**
For each level index, check membership of `square.level.{k}.pooled_next`.

- **Expected result:**
Present for `k = 0 .. last-1` only. Absent for smoke level 5 and target level 22. Counts: 5 smoke, 22 target.

- **Pass / fail criterion:**
Fail if the finest level has `pooled_next`, or if a coarser level lacks it.

- **Notes:** The last grid is already length `L`; there is no next VQ width to pool into.

---

## TC-HOOK-009 — hook_level maps each prefix onto a concept group

- **ID:** `TC-HOOK-009`
- **Feature / level:** Hook catalog / `hook_level`
- **Preconditions:**
No weights.

- **Steps / input:**
Call `hook_level` on `token.logits`, `codebook.level.2.indices`, `square.level.2.running`, `vq.residual.2`, `gen.blocks.0.resid_post`, `prefix_head.level0_logits`, and `planner.logits`. Then call it on `mlp.0` or `resid.0`.

- **Expected result:**
Returns `token`, `codebook`, `square`, `vq_depth`, `generator`, `prefix_head`, and `planner` respectively. An unrecognized name raises `ValueError`.

- **Pass / fail criterion:**
Fail if any prefix is mis-grouped or if a bad name is accepted.

- **Notes:** Do not map these onto TransformerLens site names.

---

## TC-HOOK-010 — Catalog construction rejects fewer than two VQ levels or n_layer < 1

- **ID:** `TC-HOOK-010`
- **Feature / level:** Hook catalog / input validation
- **Preconditions:**
No weights.

- **Steps / input:**
Call `hook_points_from_spec([512], 12)` and `hook_points_from_spec(square_levels(32), 0)`.

- **Expected result:**
Both raise `ValueError` (`need at least two VQ levels` / `n_layer must be >= 1`).

- **Pass / fail criterion:**
Fail if either call returns a list.

- **Notes:** A one-level VQ is not a legal N 0.2 schedule.

---

## TC-HOOK-011 — Internal uniqueness check would raise on a duplicate hook name

- **ID:** `TC-HOOK-011`
- **Feature / level:** Hook catalog / uniqueness contract
- **Preconditions:**
Review `hooks.py`: names are accumulated then checked against a `seen` set.

- **Steps / input:**
Read the uniqueness loop in `hook_points_from_spec`. Optionally monkeypatch a duplicate into the name list in a unit test.

- **Expected result:**
A repeated name raises `RuntimeError` with `duplicate hook name:`.

- **Pass / fail criterion:**
Pass if the production catalogs are unique and the guard exists. Fail if the guard is removed or catalogs contain duplicates.

- **Notes:** Unit-level; no checkpoint.

---

## TC-HOOK-012 — default_sites skip Q/K/V and attention patterns unless requested

- **ID:** `TC-HOOK-012`
- **Feature / level:** Hook catalog / default cache sites
- **Preconditions:**
No weights. `default_sites(square_levels(32), 2)` and the full catalog.

- **Steps / input:**
Inspect membership of residual, VQ, Q/K/V, and pattern names. Confirm the default list is a subset of the catalog. Count defaults (smoke 85, target 322).

- **Expected result:**
`gen.blocks.0.resid_pre` and `vq.residual.0` are included. `gen.blocks.0.q`, `.k`, `.v`, and `.attn_pattern` are not. Every default name is in the catalog.

- **Pass / fail criterion:**
Fail if Q/K/V are default-cached, or if a default name is not in the catalog.

- **Notes:** Mirrors `test_default_sites_skip_qk_unless_requested`.

---

## TC-HOOK-013 — Default sites still include every codebook, square, and residual-VQ level

- **ID:** `TC-HOOK-013`
- **Feature / level:** Hook catalog / default cache sites
- **Preconditions:**
No weights. Smoke `default_sites`.

- **Steps / input:**
For each of the six smoke levels, check `codebook.level.{k}.indices`, `square.level.{k}.running`, and `vq.cumulative.{k}`.

- **Expected result:**
All are present, including level 0 (1 cell) and level 5 (width 32). `gen.level.{1..5}.code_logits` are present; `gen.level.0.code_logits` is not.

- **Pass / fail criterion:**
Fail if any VQ/square/codebook level is dropped from the compact cache.

- **Notes:** Runnable without weights.

---

## TC-HOOK-014 — CLI hooks --context 32 uses square_levels, not the 512 list

- **ID:** `TC-HOOK-014`
- **Feature / level:** CLI `python -m ncm_iwsp_gpt1.interp hooks`
- **Preconditions:**
Repo venv, no weights.

- **Steps / input:**
Run `python -m ncm_iwsp_gpt1.interp hooks --context 32 --n-layer 2` and capture stderr's level list plus the printed names.

- **Expected result:**
Stderr reports `levels=[1, 4, 9, 16, 25, 32]` and 109 hook points. Names include `square.level.5.running` and do not include `square.level.22.*`.

- **Pass / fail criterion:**
Fail if context 32 still emits the 23-level target catalog.

- **Notes:** The CLI uses `GPT1_LEVELS` only when `--context` is 512.

---

## TC-HOOK-015 — CLI hooks default is the 512 / 12-layer target catalog

- **ID:** `TC-HOOK-015`
- **Feature / level:** CLI hooks defaults
- **Preconditions:**
Repo venv, no weights.

- **Steps / input:**
Run `python -m ncm_iwsp_gpt1.interp hooks` with no extra flags (defaults `--context 512 --n-layer 12`).

- **Expected result:**
423 names (no deferred). Includes `gen.blocks.11.resid_post` and `gen.level.22.code_logits`. Does not include deferred planner hooks.

- **Pass / fail criterion:**
Fail if defaults change to the smoke config or if layer 11 / level 22 hooks are missing.

- **Notes:** No target weights are loaded.

---

## TC-HOOK-016 — Generator block hook stems are complete for each layer

- **ID:** `TC-HOOK-016`
- **Feature / level:** Hook catalog / `gen.blocks.{i}.*`
- **Preconditions:**
No weights. Smoke `n_layer=2` and target `n_layer=12`.

- **Steps / input:**
For each block index, require `resid_pre`, `ln_1`, `q`, `k`, `v`, `attn_pattern`, `attn_out`, `resid_mid`, `mlp_pre`, `mlp_out`, and `resid_post`.

- **Expected result:**
All 11 stems exist. Smoke blocks 0..1. Target blocks 0..11. There is no `gen.blocks.12.*` on the target catalog.

- **Pass / fail criterion:**
Fail if a stem or a required block is missing, or if an extra block appears.

- **Notes:** Phase 1 may cache residuals without caching Q/K/V; the names still exist.

---

## TC-HOOK-017 — Token-level hook list is the fixed GPT-2 BPE / VQ-decoder set

- **ID:** `TC-HOOK-017`
- **Feature / level:** Hook catalog / `token.*`
- **Preconditions:**
No weights.

- **Steps / input:**
Confirm the catalog starts with `token.ids`, `token.embed`, `token.pos_embed`, `token.encoder_out`, `token.pre_quant`, `token.decoder.resid_pre`, `token.decoder.attn_out`, `token.decoder.mlp_out`, `token.decoder.resid_post`, `token.decoder.ln_f`, `token.logits`, `token.decoded_ids`, then `codebook.indices`.

- **Expected result:**
All 13 names are present once in both smoke and target catalogs.

- **Pass / fail criterion:**
Fail if a token hook is renamed to a TransformerLens residual name (`hook_resid_pre`, `embed`, etc.) or is missing.

- **Notes:** Token identity in a decoded window is a whole-window readout, not next-token prediction.

---

## TC-HOOK-018 — Shared codebook.indices hook sits beside per-level index hooks

- **ID:** `TC-HOOK-018`
- **Feature / level:** Hook catalog / codebook.indices
- **Preconditions:**
No weights.

- **Steps / input:**
Check that `codebook.indices` exists exactly once and is distinct from `codebook.level.{k}.indices`.

- **Expected result:**
One concatenated-index hook plus one per-level indices hook for every square width.

- **Pass / fail criterion:**
Fail if the concat hook is missing or collides with a per-level name.

- **Notes:** The concat length is the cell count (87 smoke, 4307 target).

---

## TC-HOOK-019 — Generator prefix and final-LN hooks are present

- **ID:** `TC-HOOK-019`
- **Feature / level:** Hook catalog / `gen.prefix_*`, `gen.latents`, `gen.ln_f`
- **Preconditions:**
No weights.

- **Steps / input:**
Look up `gen.prefix_tokens`, `gen.prefix_emb`, `gen.latents`, and `gen.ln_f` in smoke and target catalogs.

- **Expected result:**
All four exist. They are not deferred.

- **Pass / fail criterion:**
Fail if any is missing or classified as planner/prefix-head.

- **Notes:** These are NCM generator sites, not TinyLlama planner sites.

---

## TC-HOOK-020 — CONCEPT_LEVELS tuple is exactly the five Phase-1 groups

- **ID:** `TC-HOOK-020`
- **Feature / level:** Hook catalog / CONCEPT_LEVELS
- **Preconditions:**
No weights. Import `CONCEPT_LEVELS` from `ncm_iwsp_gpt1.interp.hooks`.

- **Steps / input:**
Read the tuple and compare to the package export in `interp/__init__.py`.

- **Expected result:**
`CONCEPT_LEVELS == ("token", "codebook", "square", "vq_depth", "generator")`. Prefix-head and planner are deferred extras, not members of this tuple.

- **Pass / fail criterion:**
Fail if SAE, attention-head, or residual-stream labels are added as if they were N 0.2 concept levels.

- **Notes:** Review/unit.

---
