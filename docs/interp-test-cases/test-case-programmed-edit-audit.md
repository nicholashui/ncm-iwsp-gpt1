# Interpretability audit after a programmed edit

File: `test-case-programmed-edit-audit.md`  
Cases in this file: **16**

iWSP evaluate → programmed write → evaluate → restore, with a Hong Kong–timestamped audit report.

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

## TC-AUDIT-001 — apply_programmed_edit records metrics before and after a codebook steer

- **ID:** `TC-AUDIT-001`
- **Feature / level:** Programmed-edit audit
- **Preconditions:**
Default smoke preconditions (see file header). Factual window, seed 0. Steer the used level-0 entry at scale 0.75 with `linspace(-1,1,embed_dim)`.

- **Steps / input:**
Use `apply_programmed_edit` with `evaluate_fn` returning `logit_diff` and `token_ce`, `restore=True`.

- **Expected result:**
`metrics_before` and `metrics_after` are filled. At least one of `deltas["token_ce"]` or `deltas["logit_diff"]` is nonzero. `changed[0]["parameter"]` starts with `vq.embeddings.0.weight`.

- **Pass / fail criterion:**
Fail if the audit reports a zero delta when logits actually moved, or if `edit_fn` is allowed to skip the record.

- **Notes:** Existing pytest `test_programmed_edit_writes_an_audit_report`.

---

## TC-AUDIT-002 — Weights are restored so a post-audit evaluate matches metrics_before

- **ID:** `TC-AUDIT-002`
- **Feature / level:** Programmed-edit audit / restore
- **Preconditions:**
Same as TC-AUDIT-001.

- **Steps / input:**
After `apply_programmed_edit(..., restore=True)`, call `evaluate_fn` again.

- **Expected result:**
`token_ce` matches `audit.metrics_before["token_ce"]` within `1e-6`.

- **Pass / fail criterion:**
Fail if restore is skipped when `restore_fn` was provided and `restore=True`.

- **Notes:** Existing pytest.

---

## TC-AUDIT-003 — write_audit emits interp_audit.md and interp_audit.json

- **ID:** `TC-AUDIT-003`
- **Feature / level:** Programmed-edit audit / files
- **Preconditions:**
Default smoke preconditions (see file header). A temp directory.

- **Steps / input:**
Call `write_audit(audit, tmp_path)` and read both files.

- **Expected result:**
Markdown contains the title (`toy codebook edit` or the slice title) and `token_ce`. JSON is parseable and includes `deltas`.

- **Pass / fail criterion:**
Fail if only one format is written, or if the markdown path is not returned in the dict.

- **Notes:** Existing pytest.

---

## TC-AUDIT-004 — Audit timestamp is labeled Asia/Hong_Kong (UTC+8)

- **ID:** `TC-AUDIT-004`
- **Feature / level:** Programmed-edit audit / timezone
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Read `audit.timestamp` and the `_now_hkt` helper (`timezone(timedelta(hours=8), name="Asia/Hong_Kong")`).

- **Expected result:**
The string contains `Asia/Hong_Kong` and is not a trailing `Z` UTC stamp without conversion.

- **Pass / fail criterion:**
Fail if the audit stores naive UTC or local box time without the zone label.

- **Notes:** Existing pytest checks the substring `Asia/Hong_Kong`.

---

## TC-AUDIT-005 — to_dict redacts the previous-weight tensor instead of dumping it as a huge list

- **ID:** `TC-AUDIT-005`
- **Feature / level:** Programmed-edit audit / serialization hygiene
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Steer, audit, call `audit.to_dict()`, and JSON-serialize it (as `write_audit` does).

- **Expected result:**
`changed[0]["previous"]` is the string `"tensor"` (or equivalent non-raw marker), not a 32- or 384-long float dump that blows up the report. The in-memory audit object still has the tensor for restore.

- **Pass / fail criterion:**
Fail if JSON encode crashes on the tensor or if restore is broken by the redaction (redaction is only in `to_dict`).

- **Notes:** Runnable on smoke.

---

## TC-AUDIT-006 — The reason string must state that the edit is programmed, not a gradient step

- **ID:** `TC-AUDIT-006`
- **Feature / level:** Programmed-edit audit / iWSP reason
- **Preconditions:**
The slice CLI reason text in `cli.py`.

- **Steps / input:**
Run the slice or read the default reason: it mentions a linspace direction on the used level-0 entry and explicitly says this is a programmed feature edit, not a gradient step.

- **Expected result:**
The written `interp_audit.md` includes that reason.

- **Pass / fail criterion:**
Fail if the audit reason claims a backprop update or an SAE train step.

- **Notes:** Runnable via the slice CLI or a focused unit test.

---

## TC-AUDIT-007 — Slice CLI audit metadata includes git commit, config, init, seed, device, and levels

- **ID:** `TC-AUDIT-007`
- **Feature / level:** Programmed-edit audit / reproducibility block
- **Preconditions:**
Default smoke preconditions (see file header). `python -m ncm_iwsp_gpt1.interp slice`.

- **Steps / input:**
Open `interp_audit.md` / the JSON `metadata`.

- **Expected result:**
Keys include `model_config`, `init` (`random` on smoke), `seed`, `device`, `levels`, `n_layer`, `context_length`, `codebook_size`, plus python/platform. `git_commit` is present when git is available (this worktree / main `bbe2a6c` lineage).

- **Pass / fail criterion:**
Fail if init or levels are missing, so a later converted run could be mistaken for random smoke.

- **Notes:** Runnable on smoke.

---

## TC-AUDIT-008 — restore=False leaves the codebook row edited until a manual restore

- **ID:** `TC-AUDIT-008`
- **Feature / level:** Programmed-edit audit / optional non-restore
- **Preconditions:**
Default smoke preconditions (see file header). Isolated model instance (do not reuse a module-scoped pytest fixture afterward without restore).

- **Steps / input:**
Call `apply_programmed_edit(..., restore=False)`. Evaluate, then manually `restore_codebook_entry`.

- **Expected result:**
Post-function metrics stay at the after-edit values until manual restore. After manual restore they match before.

- **Pass / fail criterion:**
Fail if `restore=False` still restores, or if the case pollutes later tests.

- **Notes:** Runnable on a locally constructed model, not a shared fixture without teardown.

---

## TC-AUDIT-009 — edit_fn may return a dict or a list of change records

- **ID:** `TC-AUDIT-009`
- **Feature / level:** Programmed-edit audit / record shapes
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
One run returning a single dict (current steer helper) and one returning a list of two dicts (two entries, both restored).

- **Expected result:**
Both become a list on `audit.changed`. Restore receives the same object the edit returned.

- **Pass / fail criterion:**
Fail if a list record is wrapped twice, so restore breaks.

- **Notes:** Runnable on smoke.

---

## TC-AUDIT-010 — Non-numeric evaluate fields are kept but do not have to produce deltas

- **ID:** `TC-AUDIT-010`
- **Feature / level:** Programmed-edit audit / mixed metrics
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Return `{"token_ce": float, "note": "paris-window"}` from `evaluate_fn`.

- **Expected result:**
`metrics_before["note"]` is the string. `deltas` may omit `note`. Numeric fields still get deltas.

- **Pass / fail criterion:**
Fail if a string metric crashes `_delta_maps` or `as_float`.

- **Notes:** Runnable on smoke.

---

## TC-AUDIT-011 — This audit sits beside ncm_iwsp_gpt1.audit and does not replace the writer source scanner

- **ID:** `TC-AUDIT-011`
- **Feature / level:** Programmed-edit audit / scope
- **Preconditions:**
Read `audit_report.py` module docstring and confirm `ncm_iwsp_gpt1.audit` still exists as a separate module.

- **Steps / input:**
Grep that interp audit does not delete or shadow the writer audit rules.

- **Expected result:**
Both modules exist. Interp audit is the human-readable programmed-edit report.

- **Pass / fail criterion:**
Fail if SIT treats interp audit as a replacement that relaxes writer no-backprop rules.

- **Notes:** Review-only.

---

## TC-AUDIT-012 — Slice report records patch-all max abs logit error versus clean for each task

- **ID:** `TC-AUDIT-012`
- **Feature / level:** Programmed-edit audit / slice interventions section
- **Preconditions:**
Default smoke preconditions (see file header). Slice CLI output.

- **Steps / input:**
Read each task in `slice_report.json` → `interventions.patch_all_levels.max_abs_logit_err_vs_clean`.

- **Expected result:**
The value is ~0 (on the order of 1e-5 or smaller) for all three tasks.

- **Pass / fail criterion:**
Fail if any task's patch-all recovery error is large, which would mean the intervention stack is broken even on random init.

- **Notes:** Runnable on smoke; this is a plumbing gate, not a knowledge gate.

---

## TC-AUDIT-013 — Deltas are after minus before, not the other way around

- **ID:** `TC-AUDIT-013`
- **Feature / level:** Programmed-edit audit / delta sign
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Use a deterministic evaluate_fn that returns `{"x": 1}` before and, after a dummy edit, `{"x": 4}` (or use real CE if it moved).

- **Expected result:**
`deltas["x"] == 3.0`. The markdown table shows before, after, delta in that order.

- **Pass / fail criterion:**
Fail if delta is before-after.

- **Notes:** Unit-level; can be done with a tiny fake edit_fn.

---

## TC-AUDIT-014 — Programmed edits must not call backward or an optimizer; the audit does not either

- **ID:** `TC-AUDIT-014`
- **Feature / level:** Programmed-edit audit / no-backprop contract
- **Preconditions:**
Read `apply_programmed_edit` docstring and the interp package. Search `audit_report.py` and `interventions.py` for `backward`, `Adam`, `optimizer`, `loss.backward`.

- **Steps / input:**
No such calls. Docstring: edit_fn must write with a program and must not call backward or an optimizer.

- **Expected result:**
Fail if a new 'audit' helper trains an SAE or fine-tunes the generator to produce the delta.

- **Pass / fail criterion:**
Review plus the smoke steer path.

- **Notes:** Runnable on the official smoke stand-in (`configs/interp_smoke.yaml`) with random init, unless this is a review-only script/config check.

---

## TC-AUDIT-015 — Slice markdown lists clean and corrupted logit_diff without claiming they are trained-model facts

- **ID:** `TC-AUDIT-015`
- **Feature / level:** Programmed-edit audit / reporting discipline
- **Preconditions:**
Default smoke preconditions (see file header). `slice_report.md`.

- **Steps / input:**
Read the factual task section. Confirm it prints the measured `Clean logit_diff` and `Corrupted logit_diff` and the patch-all error.

- **Expected result:**
Numbers are present. The report header states `Init: random` (on smoke). It must not headline those numbers as Model N 0.2 knowledge results.

- **Pass / fail criterion:**
Fail if a smoke run is described as a converted-weight evaluation.

- **Notes:** Runnable on smoke. Matches the earlier conversation's seed-0 numbers only as an example, not as a gate.

---

## TC-AUDIT-016 — Interp audit title for the CLI slice is the Phase-1 codebook steer audit

- **ID:** `TC-AUDIT-016`
- **Feature / level:** Programmed-edit audit / slice title
- **Preconditions:**
Default smoke preconditions (see file header). Slice CLI.

- **Steps / input:**
Read `interp_audit.md` heading.

- **Expected result:**
Title is `Phase-1 codebook steer audit`. Body mentions scale 0.5 and the used level-0 entry of the factual probe window.

- **Pass / fail criterion:**
Fail if the CLI silently skips the audit file.

- **Notes:** Runnable on smoke.

---
