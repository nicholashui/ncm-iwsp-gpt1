# Negative constraints for interp and official artifacts

File: `test-case-interp-constraints.md`  
Cases in this file: **8**

No backprop on the writer path; no default official N 0.1/splice10; no edits to frozen artifacts; Infini and leftover OpenWebText weights stay out.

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

## TC-CONSTR-001 — No backpropagation on the iWSP writer / programmed-edit path

- **ID:** `TC-CONSTR-001`
- **Feature / level:** Constraints / no backprop
- **Preconditions:**
Read `steer_codebook_entry` (`torch.no_grad` add_), `apply_programmed_edit` docstring, `lock_for_eval`, and the writer audit rules in `ncm_iwsp_gpt1.audit` (do not relax them).

- **Steps / input:**
Search the interp package for `backward`, optimizer classes, and SAE training loops.

- **Expected result:**
Programmed codebook writes and the interp audit do not call backward. Parameters are locked with `requires_grad=False` after load. Gradient-trained SAEs are not the primary concept mechanism.

- **Pass / fail criterion:**
Fail if a 'writer' helper fine-tunes by gradient to 'explain' a concept.

- **Notes:** Review plus smoke steer (TC-CODEBOOK-020, TC-AUDIT-014).

---

## TC-CONSTR-002 — Official Model N 0.1 / splice10 is not the default interp target

- **ID:** `TC-CONSTR-002`
- **Feature / level:** Constraints / no default official weights
- **Preconditions:**
interp_smoke.yaml comments, loader docstring, n02 interpretability doc.

- **Steps / input:**
Load default smoke. Confirm no splice7/8/9/10 path is opened.

- **Expected result:**
`init=random`. Using official N 0.1 / splice10 requires an explicit, approved experiment and a copied YAML, not a default.

- **Pass / fail criterion:**
Fail if CI interp tests require official frozen artifacts.

- **Notes:** Runnable on smoke + review.

---

## TC-CONSTR-003 — Do not modify official_chat.sh, frozen tokenizer.pt, packed_windows, or splice7/8/9/10 in this work

- **ID:** `TC-CONSTR-003`
- **Feature / level:** Constraints / frozen official artifacts
- **Preconditions:**
Project constraints from NCM iWSP GPT1 and the interp doc.

- **Steps / input:**
This SIT pack is review/run of tests; it must not instruct the Tester to edit those files or to overwrite tokenizer/packs/splices. Confirm the pack's steps never include such writes.

- **Expected result:**
No case in this 300 has a step that patches official_chat.sh or overwrites those artifacts.

- **Pass / fail criterion:**
Fail if a later edit to this pack adds such a step.

- **Notes:** Process/review of this pack.

---

## TC-CONSTR-004 — Infini-attention stays out of official N 0.2 and out of default interp

- **ID:** `TC-CONSTR-004`
- **Feature / level:** Constraints / Infini
- **Preconditions:**
See also TC-OFFICIAL-009. Transcripts: Infini is default-off on the TinyLlama planner; official_chat.sh unchanged; remaining OpenWebText training is a separate experiment.

- **Steps / input:**
Confirm official and interp defaults.

- **Expected result:**
Neither official_chat.sh nor interp_smoke enables Infini. Memory preview is not Infini.

- **Pass / fail criterion:**
Fail if official N 0.2 is described as 'the Infini model'.

- **Notes:** Review-only.

---

## TC-CONSTR-005 — Remaining OpenWebText experiment weights stay out of official N 0.2 and out of default interp

- **ID:** `TC-CONSTR-005`
- **Feature / level:** Constraints / OpenWebText experiment weights
- **Preconditions:**
Interp doc and NCM iWSP GPT1 transcript after skills merge (`2b4260e`): remaining OpenWebText work was not to be folded into official N 0.2.

- **Steps / input:**
Confirm this pack never tells testers to load those experiment weights as official or as the default hook target.

- **Expected result:**
Converted iWSP / ssunroll2-class weights for a later interp slice must live in a *new* directory and be labeled. OpenWebText leftovers are not official.

- **Pass / fail criterion:**
Fail if a case uses those weights as 'the N 0.2 checkpoint' without a label.

- **Notes:** Review-only.

---

## TC-CONSTR-006 — Do not use nicholashui/ncm-gpt1 or 2018 GPT-1 weights as the NCM-iWSP-GPT1 interp target

- **ID:** `TC-CONSTR-006`
- **Feature / level:** Constraints / repo identity
- **Preconditions:**
Founding constraints: do not mix NCM-GPT1 and NCM-iWSP-GPT1; this is not a 2018 GPT-1 port.

- **Steps / input:**
Review this pack's defaults and docs references.

- **Expected result:**
Default worktree is ncm-iwsp-gpt1. Hook names are N 0.2 VQ/square/generator names, not GPT-1 layer names.

- **Pass / fail criterion:**
Fail if a case loads OpenAI GPT-1 or ncm-gpt1 checkpoints as if they were this model's official weights.

- **Notes:** Review-only. Complements TC-OFFICIAL-011 with an explicit prohibition.

---

## TC-CONSTR-007 — Hook catalog and smoke interp tests must run without 12/768 converted weights

- **ID:** `TC-CONSTR-007`
- **Feature / level:** Constraints / CI stand-in
- **Preconditions:**
test_interp_hooks.py does not instantiate the target. Cache/intervention tests use interp_smoke / gpt1_data.

- **Steps / input:**
Run (or review CI of PR #23 / main `bbe2a6c`): `pytest tests/test_interp_hooks.py tests/test_interp_cache.py tests/test_interp_interventions.py`.

- **Expected result:**
Those tests pass on CPU with random init and no official artifacts. Target hook count 423/426 needs no weights.

- **Pass / fail criterion:**
Fail if the pytest module now requires `configs/target.yaml` instantiate or a GPU checkpoint.

- **Notes:** Runnable on the worktree venv; already green on PR #23 CI.

---

## TC-CONSTR-008 — A converted-checkpoint follow-up must use convert format, a matching target config, and a new directory

- **ID:** `TC-CONSTR-008`
- **Feature / level:** Constraints / later real-weight slice
- **Preconditions:**
Docs: copy smoke YAML, set `model_config: configs/target.yaml`, `checkpoint: /path/to/converted_iwsp.pt` (or split chat.py paths), optionally `device: cuda`. Recommended next phase: ssunroll2-class weights in a new directory, still without touching Model N 0.1.

- **Steps / input:**
This case is a checklist for when such a file exists. Until then, mark dependent quality cases (listed in INDEX) as blocked, not as failed plumbing.

- **Expected result:**
Checklist items: matching ranks (not smoke 2/32 vs 12/768), convert format, no default splice10, no official_chat.sh edits, no tokenizer.pt overwrite, no packed_windows overwrite.

- **Pass / fail criterion:**
Fail if a converted run is performed by overwriting official artifacts, or if blocked quality cases are scored as product failures of random init.

- **Notes:** Review/process. The load itself cannot be executed without a converted file.

---
