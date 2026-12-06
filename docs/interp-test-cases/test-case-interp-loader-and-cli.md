# Interp loader and CLI

File: `test-case-interp-loader-and-cli.md`  
Cases in this file: **14**

`load_hooked_ncm`, `configs/interp_smoke.yaml`, and `python -m ncm_iwsp_gpt1.interp` hooks/slice.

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

## TC-LOAD-001 — interp_smoke.yaml points at gpt1_data.yaml, null checkpoint, cpu, seed 0

- **ID:** `TC-LOAD-001`
- **Feature / level:** Interp loader / smoke config
- **Preconditions:**
Read `configs/interp_smoke.yaml`.

- **Steps / input:**
Confirm keys `name`, `model_config`, `checkpoint`, `device`, `seed`.

- **Expected result:**
`model_config: configs/gpt1_data.yaml`, `checkpoint: null`, `device: cpu`, `seed: 0`. Comments warn not to point at official splice10 unless that is an explicit experiment.

- **Pass / fail criterion:**
Fail if the committed smoke config defaults to `target.yaml` or an official N 0.1 path.

- **Notes:** Review of the committed file; then load it.

---

## TC-LOAD-002 — load_hooked_ncm requires model_config

- **ID:** `TC-LOAD-002`
- **Feature / level:** Interp loader / validation
- **Preconditions:**
No file needed; pass a dict `{}` or a YAML without `model_config`.

- **Steps / input:**
Call `load_hooked_ncm`.

- **Expected result:**
`ValueError`: interp config must set `model_config` (e.g. `configs/gpt1_data.yaml`).

- **Pass / fail criterion:**
Fail if a hook model is built with implicit target weights.

- **Notes:** Unit-level.

---

## TC-LOAD-003 — Same seed rebuilds the same random-init codes for one window

- **ID:** `TC-LOAD-003`
- **Feature / level:** Interp loader / seed
- **Preconditions:**
Load smoke twice with `seed=0`. Encode the same sentence and `vqvae.encode`.

- **Steps / input:**
Code tensors are equal. A third load with `seed=1` should differ (if it does not, record an anomaly).

- **Expected result:**
Fail if seed 0 is not deterministic on CPU.

- **Pass / fail criterion:**
Runnable on smoke.

- **Notes:** Runnable on the official smoke stand-in (`configs/interp_smoke.yaml`) with random init, unless this is a review-only script/config check.

---

## TC-LOAD-004 — lock_for_eval puts VQ-VAE and generator in eval mode with requires_grad False

- **ID:** `TC-LOAD-004`
- **Feature / level:** Interp loader / frozen eval lock
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
After `load_hooked_ncm`, inspect every parameter of `model.vqvae` and `model.generator`.

- **Expected result:**
All `requires_grad` are False. Both modules are in eval mode. This is the iWSP evaluation lock, not a training setup.

- **Pass / fail criterion:**
Fail if any parameter requests grad, which would invite accidental backprop.

- **Notes:** Runnable on smoke.

---

## TC-LOAD-005 — The loader does not download weights and does not open official paths by default

- **ID:** `TC-LOAD-005`
- **Feature / level:** Interp loader / default isolation
- **Preconditions:**
Default smoke preconditions (see file header).

- **Steps / input:**
Load with no checkpoint/tokenizer/generator/finetune keys. Watch the filesystem / `model.source`.

- **Expected result:**
`source["init"]=="random"`, `source["weights"] is None`. No HTTP download. No automatic use of `NCM_TOKENIZER` / splice10 env vars (those belong to official chat).

- **Pass / fail criterion:**
Fail if env vars for official chat leak into the default interp load.

- **Notes:** Runnable on smoke.

---

## TC-LOAD-006 — A set but missing checkpoint path raises FileNotFoundError (via ChatError)

- **ID:** `TC-LOAD-006`
- **Feature / level:** Interp loader / missing checkpoint
- **Preconditions:**
A temp interp YAML with `checkpoint: /tmp/does-not-exist-n02-iwsp.pt` and `model_config: configs/gpt1_data.yaml`.

- **Steps / input:**
Call `load_hooked_ncm`.

- **Expected result:**
`FileNotFoundError` (wrapping `ChatError` when `prepare_weights` fails). No silent fallback to random init when a path was requested.

- **Pass / fail criterion:**
Fail if a missing file is ignored and the model still reports `init=random` as if the path were optional-success.

- **Notes:** Runnable; no real checkpoint required.

---

## TC-LOAD-007 — CLI slice defaults to interp_smoke and runs/interp_smoke

- **ID:** `TC-LOAD-007`
- **Feature / level:** Interp CLI / slice defaults
- **Preconditions:**
Read `cli.py` `_parser`. Optionally run with a temp `--out`.

- **Steps / input:**
Confirm `--config` default `configs/interp_smoke.yaml`, `--out` default `runs/interp_smoke`, `--device` default None (resolved from the YAML or cpu).

- **Expected result:**
Defaults do not point at `configs/target.yaml`.

- **Pass / fail criterion:**
Fail if the CLI default would try to instantiate the heavy target in CI.

- **Notes:** Review plus an optional smoke run.

---

## TC-LOAD-008 — CLI hooks and slice are the only Phase-1 interp subcommands

- **ID:** `TC-LOAD-008`
- **Feature / level:** Interp CLI / subcommands
- **Preconditions:**
Run `python -m ncm_iwsp_gpt1.interp --help` and `hooks --help`.

- **Steps / input:**
Required subparsers: `hooks` and `slice`. Flags on hooks: `--context`, `--n-layer`, `--deferred`.

- **Expected result:**
Fail if a hidden 'train-sae' or 'transformerlens' subcommand appears in Phase 1.

- **Pass / fail criterion:**
Review/CLI.

- **Notes:** Runnable on the official smoke stand-in (`configs/interp_smoke.yaml`) with random init, unless this is a review-only script/config check.

---

## TC-LOAD-009 — Target.yaml is marked heavy; CI must not need to instantiate it for hook tests

- **ID:** `TC-LOAD-009`
- **Feature / level:** Interp loader / heavy target
- **Preconditions:**
Read `configs/target.yaml` (`heavy: true`) and `tests/test_interp_hooks.py`.

- **Steps / input:**
Hook tests call `hook_points_from_spec` only. Comments say CI does not build the target.

- **Expected result:**
Pass if hook tests stay instantiation-free. Fail if a new hook test calls `build_models` on `target.yaml` in CI.

- **Pass / fail criterion:**
Review of tests and YAML.

- **Notes:** Runnable on the official smoke stand-in (`configs/interp_smoke.yaml`) with random init, unless this is a review-only script/config check.

---

## TC-LOAD-010 — Converted checkpoint loading uses prepare_weights / convert format, not a raw official splice bundle by default

- **ID:** `TC-LOAD-010`
- **Feature / level:** Interp loader / converted weights
- **Preconditions:**
Read `loader.py` and `docs/n02_multilevel_interpretability.md`. A real file is optional.

- **Steps / input:**
Confirm accepted keys: `checkpoint` (convert format) or split `tokenizer` / `generator` / `finetune` as in `chat.py`. Docs say not to use official N 0.1 / splice10 paths by default.

- **Expected result:**
The API exists. A follow-up run can point a *copy* YAML at a converted `*.pt`.

- **Pass / fail criterion:**
Fail if the only documented load path is `NCM_PLANNER_DIR` / splice10.

- **Notes:** Review. Executing a successful weight load needs a converted checkpoint.

---

## TC-LOAD-011 — HookedNCM.to(device) moves both vqvae and generator and updates model.device

- **ID:** `TC-LOAD-011`
- **Feature / level:** Interp loader / device move
- **Preconditions:**
Default smoke preconditions (see file header). Stay on cpu if no GPU is available.

- **Steps / input:**
Call `model.to("cpu")` and inspect `next(model.vqvae.parameters()).device` and the generator.

- **Expected result:**
Both modules and `model.device` agree. `resolve_device` is used.

- **Pass / fail criterion:**
Fail if only one module moves.

- **Notes:** Runnable on cpu.

---

## TC-LOAD-012 — Relative model_config is resolved from the interp file directory or the repo root

- **ID:** `TC-LOAD-012`
- **Feature / level:** Interp loader / path resolution
- **Preconditions:**
From the repo root, load `configs/interp_smoke.yaml` using a relative path.

- **Steps / input:**
`load_hooked_ncm("configs/interp_smoke.yaml")` finds `configs/gpt1_data.yaml`.

- **Expected result:**
The smoke model builds. Fail if the loader looks only at CWD and breaks when run from a subdirectory without `repo_root`.

- **Pass / fail criterion:**
Runnable. Also try passing an absolute path.

- **Notes:** Runnable on the official smoke stand-in (`configs/interp_smoke.yaml`) with random init, unless this is a review-only script/config check.

---

## TC-LOAD-013 — build_models is used; TransformerLens HookedTransformer is not

- **ID:** `TC-LOAD-013`
- **Feature / level:** Interp loader / no TransformerLens
- **Preconditions:**
Read `loader.py` imports and `docs/n02_multilevel_interpretability.md`.

- **Steps / input:**
Grep the interp package for `transformer_lens`, `HookedTransformer`, `SAELens`.

- **Expected result:**
No such imports. Models come from `ncm_iwsp_gpt1.build.build_models` and `chat.prepare_weights`.

- **Pass / fail criterion:**
Fail if Phase 1 adds a TransformerLens dependency to load N 0.2.

- **Notes:** Review-only.

---

## TC-LOAD-014 — A later converted run must set model_config to target.yaml (or a copy) rather than silently reshaping smoke weights

- **ID:** `TC-LOAD-014`
- **Feature / level:** Interp loader / config matching for checkpoints
- **Preconditions:**
Review docs: copy the smoke YAML and set `model_config: configs/target.yaml` plus `checkpoint: /path/to/converted_iwsp.pt`.

- **Steps / input:**
Confirm there is no code path that loads 12/768 weights into the 2/32 smoke modules.

- **Expected result:**
SIT documentation states that config and checkpoint rank must match. A mismatch should error inside `prepare_weights` / apply, not silently pad.

- **Pass / fail criterion:**
Fail if docs tell testers to load target weights with `gpt1_data.yaml`.

- **Notes:** Review. An actual mismatch experiment needs a converted file.

---
