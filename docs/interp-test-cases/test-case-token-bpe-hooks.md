# Token / GPT-2 BPE hooks and windowing

File: `test-case-token-bpe-hooks.md`  
Cases in this file: **16**

Token-level concept sites (`token.*`) on a packed, right-padded NCM window.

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

## TC-TOKEN-001 — encode_text_window yields a right-padded (1, context) LongTensor

- **ID:** `TC-TOKEN-001`
- **Feature / level:** Token / BPE windowing
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Call `encode_text_window(model.pretok, "The capital of France is Paris.", 32)` and inspect dtype, shape, and the tail.

- **Expected result:**
Shape `(1, 32)`, integer ids. The text tokens occupy a prefix; the tail is `pretok.pad_token_id` (50257). Padding is on the right only.

- **Pass / fail criterion:**
Fail if the tensor is left-padded, if the length is not 32, or if pad ids appear before the encoded text.

- **Notes:** Windows are packed NCM windows, not causal chat transcripts.

---

## TC-TOKEN-002 — GPT-2 BPE vocab is padded to 50304; this path does not open frozen tokenizer.pt

- **ID:** `TC-TOKEN-002`
- **Feature / level:** Token / BPE pretok
- **Preconditions:**
Default smoke preconditions (see file header). `configs/gpt1_data.yaml` has `pretok.kind: gpt2` and `pad_vocab_to: 50304`.

- **Steps / input:**
Load the hooked smoke model. Read `model.pretok.vocab_size`. Confirm `load_hooked_ncm` was not given a `tokenizer:` path to official frozen `tokenizer.pt`.

- **Expected result:**
`vocab_size == 50304`. The smoke loader uses the in-repo GPT-2 pretok, not official N 0.1 `tokenizer.pt`.

- **Pass / fail criterion:**
Fail if vocab is 50257/50258 without padding, or if the default smoke load opens a frozen official tokenizer checkpoint.

- **Notes:** Runnable on smoke random init.

---

## TC-TOKEN-003 — token.ids in the cache equals the encoded window

- **ID:** `TC-TOKEN-003`
- **Feature / level:** Token hooks / `token.ids`
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Encode a window, `run_with_cache(..., sites=["token.ids"])`, and compare to the input tensor.

- **Expected result:**
`cache["token.ids"]` matches the input `(1, 32)` ids on CPU.

- **Pass / fail criterion:**
Fail if ids are shifted, truncated without padding, or replaced by decoded ids.

- **Notes:** Runnable on smoke.

---

## TC-TOKEN-004 — token.embed and token.pos_embed are (1, 32, 32) on the smoke stand-in

- **ID:** `TC-TOKEN-004`
- **Feature / level:** Token hooks / `token.embed`, `token.pos_embed`
- **Preconditions:**
Default smoke preconditions (see file header). Cache those two sites.

- **Steps / input:**
Run a window through `run_with_cache`.

- **Expected result:**
Both shapes are `(1, 32, 32)` (`embed_dim` 32, context 32). They come from encoder `wte` / `wpe` hooks, not from a causal LM token embed named by TransformerLens.

- **Pass / fail criterion:**
Fail if the feature dim is 768 (target) on the smoke config, or if either hook is missing.

- **Notes:** Target shapes would be `(1, 512, 384)` for the tokenizer embed; that needs the target module, not this case.

---

## TC-TOKEN-005 — token.encoder_out is recorded even though enc_layers is 0

- **ID:** `TC-TOKEN-005`
- **Feature / level:** Token hooks / `token.encoder_out`
- **Preconditions:**
Default smoke preconditions (see file header). Config has `enc_layers: 0` (embedding lookup only, required by `config.py`).

- **Steps / input:**
Cache `token.encoder_out` for one window.

- **Expected result:**
A tensor of shape `(1, 32, 32)` is stored. The hook is the encoder module output, not a stack of 12 encoder blocks.

- **Pass / fail criterion:**
Fail if the hook is absent because `enc_layers==0`, or if the test assumes a deep token encoder.

- **Notes:** Runnable on smoke.

---

## TC-TOKEN-006 — token.pre_quant is a full-window latent of length context, not a code grid

- **ID:** `TC-TOKEN-006`
- **Feature / level:** Token hooks / `token.pre_quant`
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Cache `token.pre_quant` and compare its length to `vq.residual.0` (first residual is this latent).

- **Expected result:**
Shape `(1, 32, 32)`. Length equals the finest width, 32, not 87 cells.

- **Pass / fail criterion:**
Fail if `pre_quant` is stored as concatenated code indices or as a 87-wide grid.

- **Notes:** This is the continuous window entering residual VQ.

---

## TC-TOKEN-007 — VQ-decoder token hooks exist for the single decoder block (dec_layers=1)

- **ID:** `TC-TOKEN-007`
- **Feature / level:** Token hooks / `token.decoder.*`
- **Preconditions:**
Default smoke preconditions (see file header). `dec_layers` must stay 1.

- **Steps / input:**
Cache `token.decoder.resid_pre`, `.attn_out`, `.mlp_out`, `.resid_post`, and `.ln_f` on a decode.

- **Expected result:**
Each is present with sequence length 32 (the reconstructed window). There is no `token.decoder` block 2.

- **Pass / fail criterion:**
Fail if decoder hooks are named like generator blocks (`gen.blocks.*`) or if extra decoder layers appear.

- **Notes:** Runnable on smoke.

---

## TC-TOKEN-008 — token.logits are whole-window logits over the padded 50304 vocab

- **ID:** `TC-TOKEN-008`
- **Feature / level:** Token hooks / `token.logits`
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Run `run_with_cache` and read `output.token_logits` and `cache["token.logits"]` if requested.

- **Expected result:**
Shape `(1, 32, 50304)`. This is `VQVAE.decode_logits` / decoder output for the whole window, not a next-token causal head over 50257.

- **Pass / fail criterion:**
Fail if the vocab axis is 64 (codebook) or if only a single next-token vector is returned.

- **Notes:** Runnable on smoke random init; do not require the top token to be a factual answer.

---

## TC-TOKEN-009 — token.decoded_ids is the argmax of token.logits

- **ID:** `TC-TOKEN-009`
- **Feature / level:** Token hooks / `token.decoded_ids`
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Cache `token.logits` and `token.decoded_ids`. Compare to `token_logits.argmax(dim=-1)`.

- **Expected result:**
Exact equality. Shape `(1, 32)`.

- **Pass / fail criterion:**
Fail if decoded ids are VQ codes (range 0..63) or a text string.

- **Notes:** On random init the decoded text is not a quality claim.

---

## TC-TOKEN-010 — A window longer than context is truncated to the first context tokens

- **ID:** `TC-TOKEN-010`
- **Feature / level:** Token / BPE windowing / truncation
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Encode a string whose GPT-2 tokenization is longer than 32 ids. Inspect `pad_window` / `encode_text_window`.

- **Expected result:**
The result has length 32 and equals the first 32 token ids. No wrap-around, no left crop from the end unless the implementation is documented otherwise: the code keeps `list(token_ids)[:context]`.

- **Pass / fail criterion:**
Fail if the window is longer than 32 or if truncation keeps the tail instead of the prefix.

- **Notes:** Runnable on smoke. This is the interp helper, not the official packer for training packs.

---

## TC-TOKEN-011 — find_span locates the leading-space GPT-2 span ' Paris' in the factual window

- **ID:** `TC-TOKEN-011`
- **Feature / level:** Token / BPE span location
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Encode `The capital of France is Paris.` and `pretok.encode(" Paris")`. Call `find_span`.

- **Expected result:**
A non-negative start index is returned. The slice of the window equals those ids. A missing span returns `None`.

- **Pass / fail criterion:**
Fail if the span is searched without the leading space (GPT-2 BPE) and silently mismatches, or if padding is searched as the hit.

- **Notes:** Used by `tasks.materialize` for logit_diff positions.

---

## TC-TOKEN-012 — token.logits from run_with_cache match decode_logits on the same codes

- **ID:** `TC-TOKEN-012`
- **Feature / level:** Token hooks / consistency with official decode
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Encode a window, run the cache, then call `model.vqvae.decode_logits(output.codes.to(device))`.

- **Expected result:**
Logits match within `atol=1e-5`, `rtol=1e-5`.

- **Pass / fail criterion:**
Fail if the hooked decode path diverges from `decode_logits`.

- **Notes:** Runnable on smoke. Strengthens the existing encode-match test with a decode-match.

---

## TC-TOKEN-013 — Cached token.ids are not a causal token stream with a shifting BOS

- **ID:** `TC-TOKEN-013`
- **Feature / level:** Token hooks / NCM window semantics
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Encode a short sentence, cache `token.ids`, and inspect whether a growing prefix would change earlier positions (it must not: the window is fixed and right-padded).

- **Expected result:**
Position 0 is the first BPE of the text, not a chat BOS growing leftward. Pads are only on the right.

- **Pass / fail criterion:**
Fail if the case is written or implemented as autoregressive next-token ids.

- **Notes:** Review plus a smoke encode.

---

## TC-TOKEN-014 — Two different texts produce different token.ids (and typically different codes)

- **ID:** `TC-TOKEN-014`
- **Feature / level:** Token hooks / text identity
- **Preconditions:**
Default smoke preconditions (see file header). Use the factual clean vs corrupted strings.

- **Steps / input:**
Encode `The capital of France is Paris.` and `The capital of France is Berlin.` Cache or encode both.

- **Expected result:**
`token.ids` tensors differ. The first mismatch is in the capital span, not in the shared prefix.

- **Pass / fail criterion:**
Fail if both windows are identical or if the whole window is re-tokenized into unrelated ids.

- **Notes:** Runnable on smoke.

---

## TC-TOKEN-015 — Smoke tokenizer embed dim is 32, not the 384/768 target pair

- **ID:** `TC-TOKEN-015`
- **Feature / level:** Token hooks / smoke vs target dims
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Read `model.embed_dim`, `model.context_length`, and `token.embed` shape. Compare to comments in `configs/target.yaml` (tokenizer embed 384, generator 768) without instantiating the heavy target.

- **Expected result:**
Smoke `embed_dim == 32`. Target YAML lists tokenizer `embed_dim: 384` and generator `n_embd: 768`. Do not silently run smoke asserts with 768.

- **Pass / fail criterion:**
Fail if the smoke model reports 768 or 384.

- **Notes:** Hook-catalog checks for 512/12 do not instantiate these modules.

---

## TC-TOKEN-016 — Official vqvae.encode token path is not skipped by the hook wrapper

- **ID:** `TC-TOKEN-016`
- **Feature / level:** Token / encode fidelity
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
After `run_with_cache`, compare `output.codes` to `model.vqvae.encode(token_ids).cpu()` as in `test_cache_shapes_and_official_encode_match`.

- **Expected result:**
Exact equality of code index tensors.

- **Pass / fail criterion:**
Fail if hook wrapping of encoder/VQ changes the official codes.

- **Notes:** Existing pytest; include it in this SIT pack because later interventions assume this equality.

---
