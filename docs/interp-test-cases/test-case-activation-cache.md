# Activation cache (`run_with_cache`)

File: `test-case-activation-cache.md`  
Cases in this file: **18**

Named cache, shapes, save/load, official encode match, and hook cleanup.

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

## TC-CACHE-001 — Hooked smoke loader exposes the expected architecture fields and hook names

- **ID:** `TC-CACHE-001`
- **Feature / level:** Activation cache / loader surface
- **Preconditions:**
Default smoke preconditions (see file header). `load_hooked_ncm("configs/interp_smoke.yaml", device="cpu", seed=0)`.

- **Steps / input:**
Read `levels`, `n_layer`, `codebook_size`, and `hook_points()`.

- **Expected result:**
`levels == [1,4,9,16,25,32]`, `n_layer == 2`, `codebook_size == 64`. Names include `token.ids`, `codebook.level.0.indices`, `square.level.5.running`, `vq.residual.2`, `gen.blocks.1.mlp_out`.

- **Pass / fail criterion:**
Fail if the loader built `target.yaml` or left weights in train mode with `requires_grad=True`.

- **Notes:** Existing pytest `test_loader_exposes_named_hooks`.

---

## TC-CACHE-002 — Default run_with_cache records official codes and whole-window token logits

- **ID:** `TC-CACHE-002`
- **Feature / level:** Activation cache / RunOutput
- **Preconditions:**
Default smoke preconditions (see file header). Text: `The capital of France is Paris.`

- **Steps / input:**
Run `run_with_cache(model, token_ids)` with default sites.

- **Expected result:**
`output.codes` shape `(1, 87)` equals `vqvae.encode`. `output.token_logits` shape `(1, 32, 50304)`. `output.code_logits` batch 1 and length 86.

- **Pass / fail criterion:**
Fail if `code_logits` length is 87 or 32.

- **Notes:** Existing pytest.

---

## TC-CACHE-003 — Default cache shapes at representative sites are the documented smoke shapes

- **ID:** `TC-CACHE-003`
- **Feature / level:** Activation cache / shapes
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Inspect `cache.shapes()` for `token.embed`, `token.pre_quant`, `codebook.indices`, `square.level.0.indices`, `square.level.5.running`, `vq.residual.0`, `gen.latents`, `gen.blocks.0.resid_pre`, `gen.blocks.0.resid_post`, `gen.level.1.code_logits`, `gen.ln_f`.

- **Expected result:**
Equals `(1,32,32)`, `(1,32,32)`, `(1,87)`, `(1,1)`, `(1,32,32)`, `(1,32,32)`, `(1,87,32)`, `(1,87,32)`, `(1,87,32)`, `(1,4,64)`, `(1,87,32)` respectively.

- **Pass / fail criterion:**
Fail on any mismatch (especially confusing 87 VQ cells with 87 generator timesteps without checking contents).

- **Notes:** Existing pytest `test_cache_shapes_and_official_encode_match`.

---

## TC-CACHE-004 — Optional Q/K/V and attn_pattern shapes use generator heads, not VQ widths

- **ID:** `TC-CACHE-004`
- **Feature / level:** Activation cache / optional attention sites
- **Preconditions:**
Default smoke preconditions (see file header). Sites: `gen.blocks.0.q/k/v/attn_pattern`. Text: `alpha beta alpha beta`.

- **Steps / input:**
Run `run_with_cache` with those sites only (plus whatever is required to complete the forward).

- **Expected result:**
Q shape `(1, 4, 87, 8)` because `n_head=4` and `32/4=8`. `attn_pattern` shape `(1, 4, 87, 87)`.

- **Pass / fail criterion:**
Fail if the sequence axis is 32 (tokens) or 6 (VQ levels), or if heads are 12 from the target config.

- **Notes:** Existing pytest `test_optional_qk_and_pattern_shapes`.

---

## TC-CACHE-005 — A sites filter records only requested names (plus none of the skipped defaults)

- **ID:** `TC-CACHE-005`
- **Feature / level:** Activation cache / site filter
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Request only `codebook.indices` and `token.logits`. Inspect `cache.names()`.

- **Expected result:**
Those two are present. Default extras such as `gen.blocks.0.resid_pre` are absent when not requested.

- **Pass / fail criterion:**
Fail if `sites=` is ignored and the full default set is always stored.

- **Notes:** Runnable on smoke. Helps keep CPU memory bounded.

---

## TC-CACHE-006 — save/load round-trips tensors and metadata on CPU

- **ID:** `TC-CACHE-006`
- **Feature / level:** Activation cache / serialization
- **Preconditions:**
Default smoke preconditions (see file header). A temp path.

- **Steps / input:**
`cache.save(path)` then `ActivationCache.load(path)`. Compare `names()` and `codebook.indices`.

- **Expected result:**
Names match. Indices are exactly equal. Tensors are CPU. Metadata includes `levels`, `n_layer`, `context_length`, `codebook_size`, `embed_dim`, `device`, `init`, `model_config`, `seed`.

- **Pass / fail criterion:**
Fail if metadata drops `init=="random"` or the seed, or if `weights_only=True` loading breaks the payload (the loader currently uses `weights_only=False`).

- **Notes:** Existing pytest covers names and indices; this case also requires metadata keys.

---

## TC-CACHE-007 — Cache metadata init is 'random' on the smoke path and would be 'checkpoint' when weights load

- **ID:** `TC-CACHE-007`
- **Feature / level:** Activation cache / source metadata
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Read `model.source` and `cache.metadata` after a smoke run. Read `loader.py` for the branch that sets `init` to `checkpoint` when `prepare_weights` applies.

- **Expected result:**
Smoke: `init == "random"`, `seed == 0`, `weights is None`. The checkpoint branch exists and is not used unless paths are provided.

- **Pass / fail criterion:**
Fail if smoke reports `init=="checkpoint"` without a file, or if the loader downloads weights.

- **Notes:** The checkpoint branch cannot be executed without a converted file; existence of the branch is a review check here.

---

## TC-CACHE-008 — run_with_cache is decorated with torch.no_grad

- **ID:** `TC-CACHE-008`
- **Feature / level:** Activation cache / no autograd
- **Preconditions:**
Default smoke preconditions (see file header). Parameters already have `requires_grad=False` via `lock_for_eval`.

- **Steps / input:**
Read the decorator on `run_with_cache`. Optionally run under `torch.set_grad_enabled(True)` and confirm no graph is built.

- **Expected result:**
`@torch.no_grad()` is present. Cache tensors are detached.

- **Pass / fail criterion:**
Fail if caching a window starts a training step or leaves connected tensors that require grad.

- **Notes:** Runnable/review.

---

## TC-CACHE-009 — Non-2D token_ids raise before hooks are installed

- **ID:** `TC-CACHE-009`
- **Feature / level:** Activation cache / input rank
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Call `run_with_cache(model, token_ids.squeeze(0))` (a 1-D tensor) or a 3-D tensor.

- **Expected result:**
A clear error is raised (`token_ids.ndim != 2`). No dangling hooks remain (a subsequent legal run still works).

- **Pass / fail criterion:**
Fail if 1-D ids are silently treated as batch-of-tokens without a window dimension.

- **Notes:** Runnable on smoke. See the guard at the start of `run_with_cache`.

---

## TC-CACHE-010 — output.token_logits matches cache['token.logits'] when that site is requested

- **ID:** `TC-CACHE-010`
- **Feature / level:** Activation cache / output vs cache consistency
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Request `token.logits` and compare to `output.token_logits`.

- **Expected result:**
Exact equality on CPU. Same for `output.codes` vs `codebook.indices` and `output.decoded_ids` vs `token.decoded_ids`.

- **Pass / fail criterion:**
Fail if the RunOutput is computed from a different forward than the cache.

- **Notes:** Runnable on smoke.

---

## TC-CACHE-011 — Default sites do not include gen.blocks.0.q even though the catalog names it

- **ID:** `TC-CACHE-011`
- **Feature / level:** Activation cache / default vs catalog
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Run with `sites=None`. Check `"gen.blocks.0.q" not in cache`. Confirm the name is still in `model.hook_points()`.

- **Expected result:**
Default cache omits Q/K/V/pattern. The catalog still lists them so they can be requested.

- **Pass / fail criterion:**
Fail if defaults suddenly include full attention maps (memory blow-up on the target seq of 4307).

- **Notes:** Runnable on smoke; the target warning is the reason this default exists.

---

## TC-CACHE-012 — cache.shapes reports a type name for non-tensor entries such as square widths

- **ID:** `TC-CACHE-012`
- **Feature / level:** Activation cache / shapes helper
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Cache `square.level.0.width` (an int) and `square.level.0.indices` (a tensor). Call `shapes()`.

- **Expected result:**
The width entry is a type name (e.g. `int`), not a crash. The indices entry is a tuple of ints.

- **Pass / fail criterion:**
Fail if `shapes()` assumes every value is a tensor and raises.

- **Notes:** Runnable on smoke.

---

## TC-CACHE-013 — ActivationCache membership and __getitem__ use hook names as keys

- **ID:** `TC-CACHE-013`
- **Feature / level:** Activation cache / mapping API
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
After a run, check `"token.ids" in cache` and that `cache["token.ids"]` is a tensor. A missing name raises `KeyError`.

- **Expected result:**
Standard mapping behavior. `names()` is sorted.

- **Pass / fail criterion:**
Fail if names() is unsorted in a way that breaks comparisons in tests that expect `== cache.names()` after a reload (load uses the dict order from the payload; `names()` sorts both).

- **Notes:** Runnable on smoke.

---

## TC-CACHE-014 — Generator residual hooks match resid_pre + attn_out + mlp_out algebra

- **ID:** `TC-CACHE-014`
- **Feature / level:** Activation cache / residual stream inside a generator block
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Cache `resid_pre`, `attn_out`, `resid_mid`, `mlp_out`, `resid_post` for block 0.

- **Expected result:**
`resid_mid ≈ resid_pre + attn_out` and `resid_post ≈ resid_mid + mlp_out` within `1e-5`.

- **Pass / fail criterion:**
Fail if the wrapped block.forward drifts from the residual algebra in `cache.py`.

- **Notes:** Runnable on smoke. This is an NCM generator block, not a token-stream GPT block over 32 BPE positions.

---

## TC-CACHE-015 — prefix tokens used in the cache come from batch_prefix_tokens, not from the full window

- **ID:** `TC-CACHE-015`
- **Feature / level:** Activation cache / gen.prefix_tokens
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Cache `gen.prefix_tokens` and `gen.prefix_emb`. Compare length to `prefix_len`.

- **Expected result:**
Shape `(1, 1)` for tokens and `(1, 1, 32)` for the embedding. They are not the 32 BPE ids.

- **Pass / fail criterion:**
Fail if `gen.prefix_tokens` is a copy of `token.ids`.

- **Notes:** Runnable on smoke. Prefix source is the generator's configured source (default eos / `<|endoftext|>` protocol).

---

## TC-CACHE-016 — A second window can be cached without mutating the first saved file

- **ID:** `TC-CACHE-016`
- **Feature / level:** Activation cache / isolation
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Cache window A, save to `a.pt`, cache window B, reload `a.pt`.

- **Expected result:**
Reloaded A still equals the original A codes, not B.

- **Pass / fail criterion:**
Fail if a global cache dict is reused and overwritten before save completes, or if load returns the later window.

- **Notes:** Runnable on smoke.

---

## TC-CACHE-017 — Device in metadata reflects the resolved smoke device (cpu in CI)

- **ID:** `TC-CACHE-017`
- **Feature / level:** Activation cache / device field
- **Preconditions:**
Default smoke preconditions (see file header). `--device cpu` / `device="cpu"`.

- **Steps / input:**
Read `cache.metadata["device"]` and `str(model.device)`.

- **Expected result:**
Both indicate cpu. Tensors in the returned cache are on CPU even if the model ran on cuda in a later experiment.

- **Pass / fail criterion:**
Fail if a cpu run reports cuda, or if saved tensors stay on GPU by default.

- **Notes:** The code moves the returned cache to CPU explicitly.

---

## TC-CACHE-018 — Attn pattern is skipped when segments is not None in the wrapper (block-diagonal path)

- **ID:** `TC-CACHE-018`
- **Feature / level:** Activation cache / attn_pattern vs block-diagonal segments
- **Preconditions:**
Default smoke preconditions (see file header). Read `_wrap_generator` in `cache.py`: pattern is stored only if `_keep(...)` and `segments is None`. When `segments` is provided, `block_diagonal_attention` is used.

- **Steps / input:**
Request `gen.blocks.0.attn_pattern` during a real generator forward that passes `segments=(prefix_len, level_lengths)`.

- **Expected result:**
Either the pattern is omitted on the block-diagonal path (as the wrapper is written) or, if a future change records a pattern, it must be the block-diagonal mask, not a full causal token mask. This case currently expects the documented `segments is None` guard: the site may be absent even when requested, and that absence must be documented rather than treated as a silent full softmax over all levels.

- **Pass / fail criterion:**
Fail if a tester assumes a dense causal GPT pattern over 32 tokens. Pass if the implementation matches the source guard and the SIT report records whether the pattern was stored.

- **Notes:** This is a structure-sensitive gap around the existing pytest, which may only exercise the `segments is None` branch if the test forward does not pass segments. Confirm which branch the smoke generator actually takes.

---
