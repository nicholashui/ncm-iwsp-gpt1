# Square decode lens

File: `test-case-square-decode-lens.md`  
Cases in this file: **14**

Token readout of each cumulative residual via `idx_to_z_q_upto` and the VQ decoder. Not a transformer unembedding.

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

## TC-SQLENS-001 — square_decode_lens returns one row per VQ level, coarse to fine

- **ID:** `TC-SQLENS-001`
- **Feature / level:** Square decode lens
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Encode a window, get codes, call `square_decode_lens(model, codes, top_k=4)`.

- **Expected result:**
`len(rows) == 6`. `rows[0]["finest_included"] == 0`, `rows[-1]["finest_included"] == 5`. `coarsest_included` is 0 on every row. Widths are 1,4,9,16,25,32.

- **Pass / fail criterion:**
Fail if rows are generator layers (2) instead of VQ levels (6), or if fine-to-coarse order is used.

- **Notes:** Existing pytest `test_code_lens_shapes`.

---

## TC-SQLENS-002 — The last lens row matches a full decode_logits of the same codes

- **ID:** `TC-SQLENS-002`
- **Feature / level:** Square decode lens / finest readout
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Compare `rows[-1]["logits"]` to `model.vqvae.decode_logits(codes)` (or `token_logits_from_codes`).

- **Expected result:**
Allclose within `1e-5`. Shape `(1, 32, 50304)`.

- **Pass / fail criterion:**
Fail if the last row is a codebook-head tensor of shape `(1, 86, 64)`.

- **Notes:** This is the token lens, not the generator concept lens.

---

## TC-SQLENS-003 — The first lens row is a decode of only level 0's cumulative latent

- **ID:** `TC-SQLENS-003`
- **Feature / level:** Square decode lens / coarsest readout
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Compare `rows[0]["logits"]` to `decoder(vq.idx_to_z_q_upto(codes, 1))`.

- **Expected result:**
Allclose. Width field is 1. Logits are still over the token vocab and the full window length 32 (the coarse concept is upsampled before decode).

- **Pass / fail criterion:**
Fail if level 0 lens is a single-vector (1, vocab) or a codebook logit.

- **Notes:** Runnable on smoke.

---

## TC-SQLENS-004 — top_k is respected on top_ids / top_logprobs

- **ID:** `TC-SQLENS-004`
- **Feature / level:** Square decode lens / top-k
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Call with `top_k=3` and `top_k=1`.

- **Expected result:**
Last-dim of `top_ids` and `top_logprobs` equals the requested k (capped by vocab). Values are log-softmax, not raw logits.

- **Pass / fail criterion:**
Fail if top_k is ignored or if probabilities sum as if they were a full vocab distribution in that tensor.

- **Notes:** Runnable on smoke.

---

## TC-SQLENS-005 — format_square_lens_text lists levels 0..k and decodes token ids with the pretok

- **ID:** `TC-SQLENS-005`
- **Feature / level:** Square decode lens / text report
- **Preconditions:**
Default smoke preconditions (see file header). Use the factual window and `clean_position` from `materialize`.

- **Steps / input:**
Call `format_square_lens_text(model, rows, position, pretok)`.

- **Expected result:**
The text starts with `square decode lens at position {position}` and contains lines like `levels 0..k (width w):` with `id:decoded` pairs. No generator block names.

- **Pass / fail criterion:**
Fail if the formatter prints `gen.blocks` sites or omits the position.

- **Notes:** The Phase-1 slice embeds this block in `slice_report.md`.

---

## TC-SQLENS-006 — The lens is not a transformer residual unembedding

- **ID:** `TC-SQLENS-006`
- **Feature / level:** Square decode lens / workbench mapping
- **Preconditions:**
Review `code_lens.py` docstring and implementation.

- **Steps / input:**
Confirm the path is `idx_to_z_q_upto` → `vqvae.decoder`, not `ln_f` → token unembed of `gen.blocks`.

- **Expected result:**
Implementation matches the doc: this is the N 0.2 analogue of a logit lens.

- **Pass / fail criterion:**
Fail if tests or code project generator residuals through a token LM head and call that the square lens.

- **Notes:** Review plus the shape checks in TC-SQLENS-002.

---

## TC-SQLENS-007 — Level 0 is labeled as the coarsest concept, not the bottom transformer layer

- **ID:** `TC-SQLENS-007`
- **Feature / level:** Square decode lens / coarse vs 'bottom'
- **Preconditions:**
Docs `thinking.md` and `n02_multilevel_interpretability.md`, plus lens row 0.

- **Steps / input:**
Read the labels: 'top' in thinking preview means the coarse end. Lens row 0 has width 1.

- **Expected result:**
Reports must not call level 0 the 'bottom residual stream layer'.

- **Pass / fail criterion:**
Fail if naming in the slice report inverts coarse/fine.

- **Notes:** Review-oriented, with a smoke row check.

---

## TC-SQLENS-008 — lens_from_text picks a non-pad position at the end of the encoded text

- **ID:** `TC-SQLENS-008`
- **Feature / level:** Square decode lens / lens_from_text
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Call `lens_from_text(model, "The capital of France is Paris.")` with `position=None`.

- **Expected result:**
Returned position is the last non-pad index of the right-padded window, not 0 unless the text is a single token, and not a pad index.

- **Pass / fail criterion:**
Fail if the default position lands on pad 50257.

- **Notes:** Runnable on smoke.

---

## TC-SQLENS-009 — On random init, do not require Paris to be the top-1 token of the finest lens

- **ID:** `TC-SQLENS-009`
- **Feature / level:** Square decode lens / smoke quality gate (negative)
- **Preconditions:**
Default smoke preconditions (see file header). seed 0, factual window, no checkpoint (`init=random`).

- **Steps / input:**
Read top-1 at the Paris position from the last lens row. Compute `logit_diff` for Paris vs Berlin.

- **Expected result:**
The row has the right shape. The case **passes** if shapes and recovery vs `decode_logits` hold, even if top-1 is not ' Paris' and even if logit_diff is negative. Record the numbers; do not fail the stand-in for lacking facts.

- **Pass / fail criterion:**
Fail only if someone gates smoke random init on factual top-1 accuracy.

- **Notes:** Protects against misreading the Phase-1 slice numbers (e.g. logit_diff −1.349 on seed 0).

---

## TC-SQLENS-010 — On a converted checkpoint, compare coarsest vs finest logit_diff on a factual window

- **ID:** `TC-SQLENS-010`
- **Feature / level:** Square decode lens / real-weight readout
- **Preconditions:**
Requires a converted iWSP checkpoint (convert format or split tokenizer/generator/finetune accepted by `chat.py`). New directory; do not default to official N 0.1 / splice10 / frozen tokenizer.pt.

- **Steps / input:**
Materialize the France/Paris vs Berlin window. Compute `logit_diff` at the capital position from lens row 0 and from the last row.

- **Expected result:**
Report both values. With real weights, the finest readout should be the one used as the reconstruction score; coarsest should be weaker or less token-specific. Do not invent a hard numeric margin until a first converted run exists — then lock a margin in a follow-up.

- **Pass / fail criterion:**
Fail if the checkpoint cannot be loaded through `load_hooked_ncm` without pointing at splice10, or if finest logits do not match `decode_logits`.

- **Notes:** Cannot be fully graded without a converted checkpoint.

---

## TC-SQLENS-011 — steer_running_upto at level 0 moves the first lens row

- **ID:** `TC-SQLENS-011`
- **Feature / level:** Square decode lens / causal move of a coarse readout
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Build the level-0 cumulative, add a direction via `steer_running_upto`, decode, and compare to `rows[0]["logits"]`.

- **Expected result:**
The steered decode is not allclose to the original first row. A full-latent steer is a different object and should not be required to equal this.

- **Pass / fail criterion:**
Fail if the first lens row is immutable under an upto-0 activation steer.

- **Notes:** Runnable on smoke.

---

## TC-SQLENS-012 — Each row's width field equals levels[finest_included]

- **ID:** `TC-SQLENS-012`
- **Feature / level:** Square decode lens / width metadata
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Compare `row["width"]` to `model.levels[row["finest_included"]]` for every row.

- **Expected result:**
Exact equality for all six rows, including last width 32.

- **Pass / fail criterion:**
Fail on an off-by-one width (e.g. reporting 36 or the next level).

- **Notes:** Runnable on smoke.

---

## TC-SQLENS-013 — The slice CLI embeds the square lens text for all three tasks

- **ID:** `TC-SQLENS-013`
- **Feature / level:** Square decode lens / slice report
- **Preconditions:**
Default smoke preconditions (see file header). Write to a temp `--out` directory. `python -m ncm_iwsp_gpt1.interp slice --config configs/interp_smoke.yaml --device cpu`.

- **Steps / input:**
Open `slice_report.md` and `slice_report.json`.

- **Expected result:**
Each of `factual_capitals_france`, `local_repeated_token`, and `copy_alternation` has a fenced square-lens block and a `square_lens` string in JSON.

- **Pass / fail criterion:**
Fail if only one task is reported or if the lens block is empty.

- **Notes:** Runnable on smoke CPU; this is the end-to-end slice.

---

## TC-SQLENS-014 — Intermediate lens row n uses idx_to_z_q_upto(n+1) only

- **ID:** `TC-SQLENS-014`
- **Feature / level:** Square decode lens / mid row isolation
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
For finest_included=2 (width 9), compare logits to `decoder(idx_to_z_q_upto(codes, 3))` and show they differ from upto(2) and upto(4).

- **Expected result:**
Match at n_levels=3 only.

- **Pass / fail criterion:**
Fail if mid rows accidentally always decode the full latent.

- **Notes:** Runnable on smoke.

---
