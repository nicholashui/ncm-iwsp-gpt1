# Block-diagonal generator attention

File: `test-case-block-diagonal-attention.md`  
Cases in this file: **12**

Each square level attends to the prefix and to its own cells, in parallel, and not to other levels.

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

## TC-ATTN-001 — Structure configs require attn_pattern: block_diagonal

- **ID:** `TC-ATTN-001`
- **Feature / level:** Block-diagonal attention / config
- **Preconditions:**
Read `configs/gpt1_data.yaml`, `configs/target.yaml`, and `config.py`.

- **Steps / input:**
Confirm the YAML field and the validator that rejects any other pattern.

- **Expected result:**
Both YAMLs say `block_diagonal`. A config with another pattern raises `ValueError`.

- **Pass / fail criterion:**
Fail if a causal GPT-2 attention pattern is accepted as a drop-in.

- **Notes:** Review plus a negative config test if one already exists; otherwise a focused unit test.

---

## TC-ATTN-002 — NextConceptGenerator refuses a non-block-diagonal attn_pattern at init

- **ID:** `TC-ATTN-002`
- **Feature / level:** Block-diagonal attention / generator
- **Preconditions:**
Read `models/generator.py` (raises `only block_diagonal attention is implemented`).

- **Steps / input:**
Attempt to construct a generator cfg with `attn_pattern: causal` on a tiny cfg if practical.

- **Expected result:**
`ValueError`. No silent fallback to causal token attention.

- **Pass / fail criterion:**
Fail if the constructor ignores the field.

- **Notes:** Unit/review.

---

## TC-ATTN-003 — Block-diagonal attention is over prefix + per-level code cells, not over BPE tokens

- **ID:** `TC-ATTN-003`
- **Feature / level:** Block-diagonal attention / objects
- **Preconditions:**
Default smoke preconditions (see file header). Read `block_diagonal_attention` usage in `cache.py` and the generator.

- **Steps / input:**
Identify `segments = (prefix_len, level_lengths)` with `level_lengths` equal to `levels[1:]`.

- **Expected result:**
Sequence positions are 1 prefix + 4+9+16+25+32 cells on smoke, not 32 BPE tokens.

- **Pass / fail criterion:**
Fail if a test builds an attn mask of shape (32, 32) and treats it as generator attention.

- **Notes:** Review plus optional cache of the legal sequence length 87.

---

## TC-ATTN-004 — A cell in one square level must not attend to cells of another level

- **ID:** `TC-ATTN-004`
- **Feature / level:** Block-diagonal attention / cross-level isolation
- **Preconditions:**
Default smoke preconditions (see file header). Need an attention pattern or a mask from `block_diagonal_attention`. If `attn_pattern` is not stored when `segments` is set (see TC-CACHE-018), call `block_diagonal_attention` (or the mask helper) directly with `prefix_len=1` and `level_lengths=[4,9,16,25,32]`.

- **Steps / input:**
Inspect allowed positions for a query in the width-9 block (level index 2 in `levels[1:]`, i.e. VQ level 2).

- **Expected result:**
That query may attend to the prefix (index 0) and to the 9 same-level keys, not to the width-4 or width-16 blocks.

- **Pass / fail criterion:**
Fail if off-block weights (except prefix) are unrestricted ones, i.e. full mixing across levels.

- **Notes:** Runnable on smoke if the mask API is imported from `ncm_iwsp_gpt1.models.layers`. This is the defining N 0.2 attention fact.

---

## TC-ATTN-005 — Every generated cell is allowed to attend to the prefix of length 1

- **ID:** `TC-ATTN-005`
- **Feature / level:** Block-diagonal attention / prefix visibility
- **Preconditions:**
Same mask setup as TC-ATTN-004.

- **Steps / input:**
For one query in each level block, inspect the prefix key position.

- **Expected result:**
Prefix attention is allowed for all level blocks. `prefix_len` is 1, so only the first position is prefix.

- **Pass / fail criterion:**
Fail if later residual levels are isolated from the prefix as well as from other levels.

- **Notes:** Runnable on smoke via the mask helper.

---

## TC-ATTN-006 — Same-level cells may attend to each other in parallel (not a causal token arrow)

- **ID:** `TC-ATTN-006`
- **Feature / level:** Block-diagonal attention / within-level
- **Preconditions:**
Same mask setup.

- **Steps / input:**
Inside the width-32 finest block, pick two query positions and inspect keys in that block, including future-looking positions within the block.

- **Expected result:**
Within-level attention is not a causal next-token mask over BPE. Same-layer codes are predicted in parallel, so within-block visibility should be bidirectional / block-full unless a tighter mask is documented in `block_diagonal_attention`.

- **Pass / fail criterion:**
Fail if the finest block is masked like a causal LM over 32 tokens *as if they were BPE positions in the generator*.

- **Notes:** Confirm against the actual `block_diagonal_attention` implementation; do not invent a mask if the code is a full intra-block softmax.

---

## TC-ATTN-007 — is_causal is False on the SDPA fallback path

- **ID:** `TC-ATTN-007`
- **Feature / level:** Block-diagonal attention / SDPA flags
- **Preconditions:**
Read the `segments is None` branch in `_wrap_generator` / the generator attn.

- **Steps / input:**
Confirm `scaled_dot_product_attention(..., is_causal=False)` plus an explicit `attn_mask`.

- **Expected result:**
The fallback is not a causal GPT decoder. The official path should be the `segments` / `block_diagonal_attention` branch during real generate/teacher-force.

- **Pass / fail criterion:**
Fail if `is_causal=True` is introduced, which would impose a token-style causal mask.

- **Notes:** Review of source; optional runtime check.

---

## TC-ATTN-008 — use_qk_norm and RoPE are enabled in both structure configs

- **ID:** `TC-ATTN-008`
- **Feature / level:** Block-diagonal attention / QK norm and RoPE
- **Preconditions:**
YAML review + smoke `model.generator`.

- **Steps / input:**
Confirm `use_qk_norm: true`, `use_rope: true`, `rope_base: 100000` on tokenizer and/or generator as written in the YAMLs. Cache Q/K if needed to ensure the wrap path applies q_norm/k_norm and `apply_rotary_emb` when `rope_cos_sin` is provided.

- **Expected result:**
Flags match. The interp attention wrapper in `cache.py` applies QK norm and RoPE before storing Q/K.

- **Pass / fail criterion:**
Fail if interp wrapping skips RoPE while the official module applies it, so cached Q/K are the wrong objects.

- **Notes:** Review plus a smoke optional-Q cache.

---

## TC-ATTN-009 — n_head is 4 on smoke and 12 on the target YAML; head dim is embed/heads

- **ID:** `TC-ATTN-009`
- **Feature / level:** Block-diagonal attention / head geometry
- **Preconditions:**
Default smoke preconditions (see file header). target YAML review (no heavy instantiate required).

- **Steps / input:**
Smoke: `n_head=4`, `n_embd=32`, head dim 8. Target YAML: `n_head=12`, `n_embd=768`, head dim 64.

- **Expected result:**
Cached Q on smoke matches `(1, 4, seq, 8)` with `seq = 1+86`.

- **Pass / fail criterion:**
Fail if smoke attention is asserted with 12 heads.

- **Notes:** Runnable on smoke for the numeric check; target is YAML-only here.

---

## TC-ATTN-010 — Phase 1 does not compute induction-head scores; they are the wrong object

- **ID:** `TC-ATTN-010`
- **Feature / level:** Block-diagonal attention / deferred analysis
- **Preconditions:**
Doc table: attention/MLP analysis is cache-only; induction scores are deferred. Task docstring: induction heads are the wrong object because same-layer codes are parallel.

- **Steps / input:**
Search the interp package for induction score helpers.

- **Expected result:**
None are required in Phase 1. Caching `attn_pattern` is optional.

- **Pass / fail criterion:**
Fail if SIT requires an induction-head benchmark as a Phase-1 pass gate.

- **Notes:** Review-only.

---

## TC-ATTN-011 — use_level_encoding is true; level encodings are part of the generator, not the planner

- **ID:** `TC-ATTN-011`
- **Feature / level:** Block-diagonal attention / level encoding flag
- **Preconditions:**
YAML `generator.use_level_encoding: true` on smoke and target.

- **Steps / input:**
Confirm the flag on the loaded smoke generator if exposed.

- **Expected result:**
The feature is on. It must not be confused with thinking 'levels' or with TinyLlama layers.

- **Pass / fail criterion:**
Fail if tests disable it on smoke without documenting a mismatch with target.

- **Notes:** Review/smoke.

---

## TC-ATTN-012 — Attention dropout is 0.0 in structure configs and is 0 at eval time

- **ID:** `TC-ATTN-012`
- **Feature / level:** Block-diagonal attention / dropout
- **Preconditions:**
Default smoke preconditions (see file header). YAML `dropout: 0.0`. `lock_for_eval` sets eval, and the wrapper uses `dropout_p = 0.0` when not training.

- **Steps / input:**
Run two attn forwards on the same batch (via two caches with Q/K/V if the branch stores them).

- **Expected result:**
Deterministic on CPU seed 0. No residual dropout noise in eval.

- **Pass / fail criterion:**
Fail if eval still uses training dropout.

- **Notes:** Runnable on smoke.

---
