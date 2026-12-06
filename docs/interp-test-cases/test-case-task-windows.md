# Phase-1 task windows

File: `test-case-task-windows.md`  
Cases in this file: **14**

Three window tasks (factual recall, local pattern, copy/alternation analogue), not causal next-token prompts.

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

## TC-TASK-001 — Phase-1 TASKS has exactly three window cases of the documented kinds

- **ID:** `TC-TASK-001`
- **Feature / level:** Task windows / registry
- **Preconditions:**
Import `TASKS` from `ncm_iwsp_gpt1.interp.tasks`. No model required for the registry check.

- **Steps / input:**
List `name` and `kind`.

- **Expected result:**
Exactly three: `factual_capitals_france` (`factual_recall`), `local_repeated_token` (`local_pattern`), `copy_alternation` (`copy_analogue`). IOI, sentiment, refusal, translation, and arithmetic are not present (deferred in the doc table).

- **Pass / fail criterion:**
Fail if casual next-token prompts are added and treated as causal LM tasks, or if the three names change without a doc update.

- **Notes:** Unit/review.

---

## TC-TASK-002 — Every task materializes to a (1, context) window with distinct correct and incorrect ids

- **ID:** `TC-TASK-002`
- **Feature / level:** Task windows / materialize
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
For each of the three cases, call `materialize(model, case)`.

- **Expected result:**
`clean_ids` shape `(1, 32)`. `clean_position >= 0`. `correct_id != incorrect_id`. Both positions are inside the window.

- **Pass / fail criterion:**
Fail if a span is missing (`ValueError`) or if correct and incorrect token ids collide.

- **Notes:** Existing pytest `test_tasks_materialize_inside_the_window`.

---

## TC-TASK-003 — Factual task contrasts Paris vs Berlin inside the same prefix

- **ID:** `TC-TASK-003`
- **Feature / level:** Task windows / factual_recall
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Materialize `factual_capitals_france`. Decode the target/contrast spans. Compare the two windows up to the capital.

- **Expected result:**
Clean text is `The capital of France is Paris.`; corrupted is `... Berlin.`. Target span `" Paris"`, contrast `" Berlin"` (leading space, GPT-2). Shared prefix ids match until the capital span. `correct_id` is the first id of ` Paris`.

- **Pass / fail criterion:**
Fail if the contrast rewrites the country or if the span omits the leading space and `find_span` fails.

- **Notes:** Runnable on smoke.

---

## TC-TASK-004 — Local-pattern task is a repeated token at the end of the window, not an induction head test

- **ID:** `TC-TASK-004`
- **Feature / level:** Task windows / local_pattern
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Materialize `local_repeated_token`. Read the module docstring and the case note.

- **Expected result:**
Clean: `red red red red red`. Corrupted last color is `blue`. The note/doc say NCM predicts same-layer codes in parallel, so a transformer induction head is the wrong object.

- **Pass / fail criterion:**
Fail if this case is scored as a causal induction-head accuracy metric.

- **Notes:** Runnable on smoke plus review.

---

## TC-TASK-005 — Copy/alternation analogue asks whether codes covering the last cycle reconstruct beta, not gamma

- **ID:** `TC-TASK-005`
- **Feature / level:** Task windows / copy_analogue
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Materialize `copy_alternation`. Inspect texts and the case note.

- **Expected result:**
Clean: `alpha beta alpha beta alpha beta`. Corrupted last token is `gamma`. Target `" beta"`, contrast `" gamma"`. The note says this is not a causal LM copy task.

- **Pass / fail criterion:**
Fail if the corrupted text breaks the alternation earlier than the last cycle, or if the case is described as IOI.

- **Notes:** Runnable on smoke.

---

## TC-TASK-006 — score_logits returns logit_diff and both log-probs at the requested position key

- **ID:** `TC-TASK-006`
- **Feature / level:** Task windows / scoring
- **Preconditions:**
Default smoke preconditions (see file header). Factual task, clean `token_logits`.

- **Steps / input:**
Call `score_logits(logits, prepared, "clean_position")` and again with `corrupted_position` on corrupted logits.

- **Expected result:**
Keys include `logit_diff`, `correct_logprob`, `incorrect_logprob`, `position`, `correct_id`, `incorrect_id`. `logit_diff` equals correct minus incorrect logit at that position (the `logit_diff` helper).

- **Pass / fail criterion:**
Fail if scoring uses a last-token causal index instead of `clean_position`.

- **Notes:** Runnable on smoke.

---

## TC-TASK-007 — Right padding does not overwrite the target span of any of the three short texts

- **ID:** `TC-TASK-007`
- **Feature / level:** Task windows / padding vs span
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
For each task, ensure `clean_position + len(target_ids) <= context` and that the slice is not pad ids.

- **Expected result:**
All three texts are shorter than 32 BPE on GPT-2, so the spans sit in the unpadded prefix.

- **Pass / fail criterion:**
Fail if a span starts on pad or is truncated.

- **Notes:** Runnable on smoke. If a future task is longer than 32, it must be marked as target-only (context 512).

---

## TC-TASK-008 — Clean and corrupted codes differ for each task on smoke seed 0

- **ID:** `TC-TASK-008`
- **Feature / level:** Task windows / distinct codes
- **Preconditions:**
Default smoke preconditions (see file header). seed 0.

- **Steps / input:**
Encode both windows of each task and compare `vqvae.encode` / cache codes.

- **Expected result:**
For each of the three pairs, the code tensors are not equal. If one pair collided (unexpected), record it and fail because patch tests would be vacuous.

- **Pass / fail criterion:**
Fail on any equal pair at seed 0 (the existing intervention test already assumes this for task 0).

- **Notes:** Runnable on smoke random init.

---

## TC-TASK-009 — logit_diff on random init is recorded, not gated, for the factual task

- **ID:** `TC-TASK-009`
- **Feature / level:** Task windows / smoke metric discipline
- **Preconditions:**
Default smoke preconditions (see file header). seed 0 factual window (known earlier slice example: token CE ~10.475, capital logit_diff ~−1.349 on a prior CPU run — do not hard-require those exact floats).

- **Steps / input:**
Compute clean and corrupted `logit_diff`. Write them to the slice report.

- **Expected result:**
Both numbers are finite floats. The case passes if they are computed from the correct ids/positions. Sign is not a pass gate on random init.

- **Pass / fail criterion:**
Fail if NaN/Inf, or if the gate requires logit_diff > 0 on random weights.

- **Notes:** Runnable on smoke.

---

## TC-TASK-010 — On a converted checkpoint, factual logit_diff should be reported as a real-weight metric

- **ID:** `TC-TASK-010`
- **Feature / level:** Task windows / converted-weight factual gate
- **Preconditions:**
Requires a converted iWSP checkpoint; do not default to official N 0.1 / splice10. Prefer a packed-window or the same France/Paris text if it sits in a 512 window.

- **Steps / input:**
Materialize the factual task (or a packed BookCorpus-style window that contains a known factual span). Compute clean `logit_diff` and patch-all recovery.

- **Expected result:**
Patch-all error remains ~0 (plumbing). Report factual logit_diff. A first converted run should record a baseline; a later lock can require the correct capital to beat the contrast. Smoke numbers must not be copied in as the baseline.

- **Pass / fail criterion:**
Fail if someone uses splice10 official chat weights as this baseline without labeling it as a non-default experiment, or if patch-all recovery breaks on the converted file.

- **Notes:** Cannot complete the quality gate without a converted checkpoint.

---

## TC-TASK-011 — Local-pattern scoring position is the last ' red' / ' blue', not the first token

- **ID:** `TC-TASK-011`
- **Feature / level:** Task windows / local_pattern position
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Materialize and `find_span` the last occurrence if multiple ` red` exist: `find_span` returns the first match, while the case note says the pattern is at the end.

- **Expected result:**
Document and test the actual behavior: current `find_span` returns the first start index. For `red red red red red`, the first `" red"` may not be the final token. SIT must record this and either (a) assert the current first-match behavior explicitly, or (b) flag a gap if the intended position was the last repeat.

- **Pass / fail criterion:**
Pass if the report states the implemented position rule and the scored id is still `red` vs `blue`. Fail if the case silently scores the wrong contrast because the first ` red` is compared at a position that is also `red` in the corrupted window (corrupted only changes the last color).

- **Notes:** This is an important gap relative to the case note. If first-match is used, `clean_position` may point at an early ` red` that is still ` red` in the corrupted text, making logit_diff uninformative for the intended edit. Tester should confirm and file a product bug if so.

---

## TC-TASK-012 — Copy-analogue first-match of ' beta' may also precede the last cycle; record the position rule

- **ID:** `TC-TASK-012`
- **Feature / level:** Task windows / copy_analogue position
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Same `find_span` first-match issue as TC-TASK-011, now with multiple ` beta` spans. The corrupted text only replaces the last `beta` with `gamma`.

- **Expected result:**
SIT records `clean_position` and `corrupted_position`. If `clean_position` is the first ` beta`, the contrast at that index is still `beta` in the corrupted window, so a position-wise logit_diff vs `gamma` is not about the actual substitution site.

- **Pass / fail criterion:**
Pass if this is explicitly checked: either the implementation is updated to the last match (then this case should require last-cycle indices) or the current first-match is documented and a follow-up is recommended. Fail if the slice claims to score the last cycle but uses the first match without notice.

- **Notes:** Gap analysis, runnable on smoke. Not a duplicate of TC-TASK-011: different pattern and substitution.

---

## TC-TASK-013 — Corrupted_position for the factual task lines up with the Berlin span

- **ID:** `TC-TASK-013`
- **Feature / level:** Task windows / factual corrupted position
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Compare `corrupted_ids[0, corrupted_position:...]` to `contrast_ids`. Compare `clean_ids[0, clean_position:...]` to `target_ids`.

- **Expected result:**
Both slices match. For this pair, the capital is a single substitution at the same offset, so the two positions should be equal.

- **Pass / fail criterion:**
Fail if Berlin is not found or if positions drift because of tokenization differences (they should not, for this pair).

- **Notes:** Runnable on smoke. This task does not have the repeated-span issue.

---

## TC-TASK-014 — Tasks are window tasks scored on VQ decode logits, not planner text

- **ID:** `TC-TASK-014`
- **Feature / level:** Task windows / where scores are computed
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Trace `score_logits` callers in the slice: they use `token_logits_from_codes` / `output.token_logits`.

- **Expected result:**
No TinyLlama planner string is required. Official 'How are you?' policy is irrelevant to these three tasks.

- **Pass / fail criterion:**
Fail if a tester runs these tasks only through `scripts/official_chat.sh` and treats the splice text as the Phase-1 interp score.

- **Notes:** Review plus a smoke slice.

---
