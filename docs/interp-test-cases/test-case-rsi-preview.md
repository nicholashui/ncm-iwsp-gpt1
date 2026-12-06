# Model N 0.2 harness RSI preview (default off)

File: `test-case-rsi-preview.md`  
Cases in this file: **8**

Offline propose/select over a frozen harness JSON. Inference does not train or start a new round.

These cases review **Model N 0.2 preview paths** on NCM-iWSP-GPT1.
Official readable chat remains **Model N 0.1**. `MODEL_NAME` in
`ncm_iwsp_gpt1/__init__.py` stays `"Model N 0.1"` and `__version__` is
`"0.1.0"`. `scripts/official_chat.sh` stays temperature 0, `--dialogue`,
`--top-k 0`, `--top-p 1`, `--seed 0`, and does not enable thinking,
tools, skills, memory, RSI, or Infini-attention.

Preview helper scripts only prepend a flag and exec that official
wrapper. The NCM backbone is still prefix-head (or packed encode),
frozen `generate` with `predict_level0` false, VQ decode of one window,
then a decode-side TinyLlama 1.1B Chat splice. Preview loops must not
rewrite residual VQ codes or train frozen weights.

Do not treat Infini-attention or remaining OpenWebText experiment
weights as official N 0.2. Do not modify official splice artifacts.

---

## TC-RSI-001 — RSI is off by default; rsi_chat.sh only prepends --rsi and does not start a propose/select round at inference

- **ID:** `TC-RSI-001`
- **Feature / level:** RSI preview / default off and inference
- **Preconditions:**
Read `docs/rsi.md` and `scripts/rsi_chat.sh`.

- **Steps / input:**
Search official_chat.sh for `--rsi`. Read the helper comments: inference loads a frozen harness and runs one pass; it does not train.

- **Expected result:**
Official script does not pass `--rsi` and stays temperature 0. Helper is a one-flag wrapper. `scripts/rsi_chat.sh --prompt ...` does not start a new propose/select round.

- **Pass / fail criterion:**
Fail if inference chat writes a new harness by default, or if official_chat.sh gained `--rsi`.

- **Notes:** Review.

---

## TC-RSI-002 — The editable surface is an outer harness JSON, not residual codes, packed windows, or 512-cell alignment

- **ID:** `TC-RSI-002`
- **Feature / level:** RSI preview / surface
- **Preconditions:**
rsi.md 'What can change': thinking clauses, tool descriptions/rules, optional user-memory rules, planner-side policy text. Starting file `configs/rsi_harness_h0.json`. The 1.1B planner is not the proposer or the critic.

- **Steps / input:**
Review `rsi_loop` docs/tests (`tests/test_rsi.py`).

- **Expected result:**
A legal proposal does not retile VQ levels or rewrite packed_windows / tokenizer.pt.

- **Pass / fail criterion:**
Fail if an RSI test requires generator weight updates as the default preview.

- **Notes:** Review / existing tests. This preview does not train, does not call an external model API, and does not write Hugging Face or the official splice path.

---

## TC-RSI-003 — Unattributed edits and evaluation-leak text are rejected

- **ID:** `TC-RSI-003`
- **Feature / level:** RSI preview / attribution and leak review
- **Preconditions:**
rsi.md: each round allows a few attributable edits (cap starts at two and decays to one). An edit without attribution is rejected. Leak review rejects pasting an evaluation filename, a `tu-` case id, or an official short-greeting example into the harness. Unused clauses are pruned.

- **Steps / input:**
Review existing rsi tests for unattributed and leak proposals.

- **Expected result:**
Those proposals do not promote. Optimizer memory is unchanged for empty/over-budget/unattributed/leak rounds.

- **Pass / fail criterion:**
Fail if a leaked `tu-` id can be promoted into H0.

- **Notes:** Existing tests.

---

## TC-RSI-004 — Promotion has a noise band and a cost constraint; utility is not a self-graded chat score

- **ID:** `TC-RSI-004`
- **Feature / level:** RSI preview / acceptance
- **Preconditions:**
rsi.md: a gain inside the band does not pay for a longer harness. A drop in structural utility outside the band is not promoted. Cost is word count of active clauses. Utility counts live tool names and clauses that name a real consumer.

- **Steps / input:**
Review tests around promotion math.

- **Expected result:**
A longer harness with only in-band 'gain' is not promoted.

- **Pass / fail criterion:**
Fail if testers treat a self-score checklist as the utility.

- **Notes:** Existing tests / review.

---

## TC-RSI-005 — The official short social reply is a hard promotion gate

- **ID:** `TC-RSI-005`
- **Feature / level:** RSI preview / greeting gate
- **Preconditions:**
rsi.md Greeting gate: the frozen executor runs the same social turns `social_reply` already recognizes and compares them. If a harness edit makes any of those replies worse, the edit is not promoted. This does not replace splice-path chat evaluation and does not read `qa.md` or `thinking-qa.md`.

- **Steps / input:**
Review tests that a harness which breaks `How are you?` is not promoted.

- **Expected result:**
The official short greeting remains the gate. `--rsi` inference uses a frozen accepted harness.

- **Pass / fail criterion:**
Fail if RSI is allowed to change the official greeting without failing promotion.

- **Notes:** Existing tests / review.

---

## TC-RSI-006 — Optimizer memory and user memory refuse to overwrite each other

- **ID:** `TC-RSI-006`
- **Feature / level:** RSI preview / memory kinds
- **Preconditions:**
rsi.md: `rsi_sim.json` has `kind: optimizer`. Optional user memory `rsi_user_memory.json` has `kind: user`. The two stores refuse to overwrite each other. Inference does not open the optimizer store. User memory holds text the user asked to keep, not root-cause records.

- **Steps / input:**
Review tests for kind-mismatch overwrites.

- **Expected result:**
A write with the wrong kind is rejected. Inference chat does not load optimizer root-cause records as user facts.

- **Pass / fail criterion:**
Fail if the two files can silently clobber each other.

- **Notes:** Existing tests.

---

## TC-RSI-007 — rsi_loop writes --out only when a harness is promoted; chat freezes the file on load

- **ID:** `TC-RSI-007`
- **Feature / level:** RSI preview / output discipline
- **Preconditions:**
rsi.md CLI example: `python -m ncm_iwsp_gpt1.rsi_loop ... --out harness_next.json`. `--out` is written only when the round promotes.

- **Steps / input:**
Review tests for a rejected proposal (no output file, or previous H0 left in place).

- **Expected result:**
Non-promotion leaves H0 in place. Chat does not edit the loaded harness.

- **Pass / fail criterion:**
Fail if a rejected round still overwrites `--out`.

- **Notes:** Existing tests.

---

## TC-RSI-008 — RSI preview does not update generator, prefix head, tokenizer, VQ tables, or planner weights

- **ID:** `TC-RSI-008`
- **Feature / level:** RSI preview / frozen weights
- **Preconditions:**
rsi.md intro. `MODEL_NAME` stays Model N 0.1.

- **Steps / input:**
Search the rsi path for checkpoint writes to those artifacts.

- **Expected result:**
None in this preview. A 0.2 copy of the planner stays frozen unless some other, separate path says otherwise.

- **Pass / fail criterion:**
Fail if `--rsi` is documented as a fine-tune switch.

- **Notes:** Review-only. Do not train.

---
