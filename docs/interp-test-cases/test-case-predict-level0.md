# predict_level0 stays false

File: `test-case-predict-level0.md`  
Cases in this file: **10**

Level 0 is not a generator target. It is still encoded. A separate prefix head may supply it on official chat.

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

## TC-L0-001 — gpt1_data.yaml and target.yaml set predict_level0: false

- **ID:** `TC-L0-001`
- **Feature / level:** predict_level0 / committed configs
- **Preconditions:**
Read `configs/gpt1_data.yaml` and `configs/target.yaml` `generator.predict_level0`. Also skim phase2/3 target configs if present.

- **Steps / input:**
Confirm the field is false on the structure configs used by interp and official models.

- **Expected result:**
All listed structure configs have `predict_level0: false`.

- **Pass / fail criterion:**
Fail if a committed official structure config flips it to true.

- **Notes:** Review of YAML.

---

## TC-L0-002 — load_config rejects predict_level0 true with an NCM-GPT1-aligned message

- **ID:** `TC-L0-002`
- **Feature / level:** predict_level0 / config validator
- **Preconditions:**
Read `ncm_iwsp_gpt1/config.py` (raises `predict_level0 must stay false, as in NCM-GPT1`).

- **Steps / input:**
Load a copied YAML with `predict_level0: true`.

- **Expected result:**
`ValueError` is raised. No model is built.

- **Pass / fail criterion:**
Fail if the validator only warns.

- **Notes:** Unit-level; do not commit the flipped YAML.

---

## TC-L0-003 — NextConceptGenerator also refuses predict_level0 true at construction

- **ID:** `TC-L0-003`
- **Feature / level:** predict_level0 / generator
- **Preconditions:**
Read `models/generator.py` (raises `predict_level0 must stay false`).

- **Steps / input:**
Construct with a tiny cfg that otherwise matches smoke but sets the flag true, if practical.

- **Expected result:**
`ValueError`. A second defense in addition to `load_config`.

- **Pass / fail criterion:**
Fail if only the YAML validator exists and the class would accept the flag.

- **Notes:** Unit/review.

---

## TC-L0-004 — prefix-head modules also refuse predict_level0 true on the frozen generator

- **ID:** `TC-L0-004`
- **Feature / level:** predict_level0 / prefix_level0.py
- **Preconditions:**
Read `prefix_level0.py` error strings: the prefix head is a separate module; `predict_level0` must stay false on the frozen generator.

- **Steps / input:**
Confirm metadata written by prefix-head / finetune / convert paths includes `predict_level0: False`.

- **Expected result:**
Those writers record false and reject true in loaded metadata.

- **Pass / fail criterion:**
Fail if a prefix-head checkpoint is allowed to flip the generator flag.

- **Notes:** Review of source (do not train a head in this case).

---

## TC-L0-005 — Hook catalog omits gen.level.0.code_logits because level 0 is not a generator target

- **ID:** `TC-L0-005`
- **Feature / level:** predict_level0 / hooks
- **Preconditions:**
No weights. Smoke and target catalogs.

- **Steps / input:**
Search for `gen.level.0.code_logits`.

- **Expected result:**
Absent in both. This is the hook-level consequence of the flag, already listed as TC-HOOK-006 and re-checked here as a predict_level0 contract.

- **Pass / fail criterion:**
Fail if a level-0 generator head hook is added while the flag stays false.

- **Notes:** Unit; overlaps TC-HOOK-006 on purpose as a cross-feature constraint, with this ID owned by the predict_level0 file.

---

## TC-L0-006 — Level 0 still has codebook/square/VQ hooks and is encoded

- **ID:** `TC-L0-006`
- **Feature / level:** predict_level0 / encode vs generate
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Cache `codebook.level.0.indices` (shape `(1, 1)`) and include it in `output.codes[:, 0:1]`.

- **Expected result:**
The coarsest cell is present in the residual VQ encode. `predict_level0 false` does not delete level 0 from the tokenizer.

- **Pass / fail criterion:**
Fail if testers drop level-0 codes from `patch_levels` because the generator does not predict them.

- **Notes:** Runnable on smoke. Complements TC-SQUARE-003.

---

## TC-L0-007 — prefix_len stays 1; the prefix head is not merged into the generator

- **ID:** `TC-L0-007`
- **Feature / level:** predict_level0 / prefix head vs generator
- **Preconditions:**
Read `prefix_level0.py` header and `ncm_iwsp_gpt1/__init__.py` notes. Smoke `prefix_len==1`.

- **Steps / input:**
Confirm the prefix head is a separate module that emits logits over the level-0 codebook (4096 on the target) from a prefix of the window. Deferred hook: `prefix_head.level0_logits` is named but not collected in Phase 1.

- **Expected result:**
Phase 1 interp does not load or train the prefix head. Official chat may use it; that is out of the default smoke load.

- **Pass / fail criterion:**
Fail if Phase 1 starts collecting prefix-head logits by loading official prefix-head checkpoints by default.

- **Notes:** Review; wiring prefix-head hooks is a documented next phase.

---

## TC-L0-008 — Level 0 can come from a prefix head, a unigram, or a packed encode, depending on the chat path

- **ID:** `TC-L0-008`
- **Feature / level:** predict_level0 / sources of the coarsest cell
- **Preconditions:**
Read the interpretability doc bullet on level 0 sources.

- **Steps / input:**
List the three documented sources. Confirm smoke `run_with_cache` uses packed/encoded level 0 from `vqvae.encode` of the window, not a trained prefix head.

- **Expected result:**
Smoke interp uses encode-from-window. Official dialogue uses a prefix head when that path is configured. SIT must name which source was used.

- **Pass / fail criterion:**
Fail if a report says smoke random init used the official trained prefix head when it did not.

- **Notes:** Review plus a smoke encode (codes come from `vqvae.encode`).

---

## TC-L0-009 — CLI and finetune help text keep predict_level0 false and the tokenizer frozen

- **ID:** `TC-L0-009`
- **Feature / level:** predict_level0 / command language
- **Preconditions:**
Grep `cli.py` / `finetune.py` for the sentences that the tokenizer and generator stay frozen and `predict_level0` stays false.

- **Steps / input:**
Those strings exist on the relevant commands.

- **Expected result:**
A tester must not start a command that claims to lift the flag.

- **Pass / fail criterion:**
Fail if a preview flag (thinking/tools/etc.) is documented as changing `predict_level0`.

- **Notes:** Review-only.

---

## TC-L0-010 — enc_layers must stay 0 and dec_layers must stay 1; these are sibling constraints

- **ID:** `TC-L0-010`
- **Feature / level:** predict_level0 / related tokenizer constraints
- **Preconditions:**
Read `config.py` validators and both structure YAMLs.

- **Steps / input:**
Confirm `enc_layers: 0`, `dec_layers: 1`, and that flipping them raises.

- **Expected result:**
The tokenizer remains an embedding lookup plus a single VQ decoder block, consistent with the token hook layout.

- **Pass / fail criterion:**
Fail if interp assumes a deep token encoder because `predict_level0` is false.

- **Notes:** Review plus optional negative config tests.

---
