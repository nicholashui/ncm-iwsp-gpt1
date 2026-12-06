# Official Model N 0.1 path vs N 0.2 previews

File: `test-case-official-vs-preview-paths.md`  
Cases in this file: **12**

scripts/official_chat.sh versus the one-flag preview helpers, naming constants, and Infini/OpenWebText exclusions.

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

## TC-OFFICIAL-001 — official_chat.sh is temperature 0, top-k 0, top-p 1, seed 0, --dialogue

- **ID:** `TC-OFFICIAL-001`
- **Feature / level:** Official vs preview / official flags
- **Preconditions:**
Read `scripts/official_chat.sh` (do not modify it).

- **Steps / input:**
List the exec arguments to `python -m ncm_iwsp_gpt1.chat_lmsplice`.

- **Expected result:**
Includes `--dialogue --temperature 0 --top-k 0 --top-p 1 --seed 0`. Config default `${NCM_CONFIG:-configs/target_phase3.yaml}`.

- **Pass / fail criterion:**
Fail if official sampling flags have drifted.

- **Notes:** Review of the committed script.

---

## TC-OFFICIAL-002 — Official chat requires frozen local artifacts via environment variables

- **ID:** `TC-OFFICIAL-002`
- **Feature / level:** Official vs preview / required env
- **Preconditions:**
official_chat.sh uses `set -eu` and requires `NCM_TOKENIZER`, `NCM_FINETUNE`, `NCM_PREFIX_HEAD`, `NCM_PLANNER_DIR`.

- **Steps / input:**
Read the script. Do not point the default interp loader at these variables.

- **Expected result:**
Missing env causes the official script to fail. These are official N 0.1 artifacts and must not be the default Phase-1 interp target.

- **Pass / fail criterion:**
Fail if interp_smoke.yaml references these env vars.

- **Notes:** Review. Do not load or rewrite the frozen files.

---

## TC-OFFICIAL-003 — official_chat.sh itself does not pass thinking, tools, skills, memory, RSI, or Infini flags

- **ID:** `TC-OFFICIAL-003`
- **Feature / level:** Official vs preview / flag isolation
- **Preconditions:**
Read official_chat.sh in full (it is short).

- **Steps / input:**
Search for `--thinking`, `--tools`, `--skills`, `--memory`, `--rsi`, `--infini-attention`.

- **Expected result:**
None are present. Preview helpers prepend those flags when used.

- **Pass / fail criterion:**
Fail if any preview flag was baked into official_chat.sh.

- **Notes:** Review. Central constraint.

---

## TC-OFFICIAL-004 — MODEL_NAME is Model N 0.1 and __version__ is 0.1.0

- **ID:** `TC-OFFICIAL-004`
- **Feature / level:** Official vs preview / naming constants
- **Preconditions:**
Read `ncm_iwsp_gpt1/__init__.py` and `tests/test_version.py` if present.

- **Steps / input:**
Import or read the constants.

- **Expected result:**
`MODEL_NAME == "Model N 0.1"`, `__version__ == "0.1.0"`. Preview flags must not retitle this.

- **Pass / fail criterion:**
Fail if a preview merge changed the public name to Model N 0.2.

- **Notes:** Unit/review.

---

## TC-OFFICIAL-005 — Official short greeting is I'm doing well, thanks for asking.

- **ID:** `TC-OFFICIAL-005`
- **Feature / level:** Official vs preview / social reply
- **Preconditions:**
Documented official reply for `How are you?` on the official temperature-0 path, with thinking/tools off, and also when those are on but no tool is needed.

- **Steps / input:**
Review existing official/thinking/tool tests. Do not require a GPU official run for this pack if unit tests already lock the string.

- **Expected result:**
Exact official short reply is preserved. RSI promotion also gates on this family of social turns.

- **Pass / fail criterion:**
Fail if a preview path is allowed to replace it without a failing test.

- **Notes:** Existing tests / review.

---

## TC-OFFICIAL-006 — Each preview helper only prepends its own flag and execs official_chat.sh

- **ID:** `TC-OFFICIAL-006`
- **Feature / level:** Official vs preview / helper pattern
- **Preconditions:**
Read `thinking_chat.sh`, `tool_chat.sh`, `skill_chat.sh`, `memory_chat.sh`, `rsi_chat.sh`, and also `infini_chat.sh` (not official N 0.2).

- **Steps / input:**
Compare structure: `here=...; exec "$here/official_chat.sh" --<flag> "$@"`.

- **Expected result:**
All six follow that pattern. Infini uses `--infini-attention` and comments that official_chat.sh stays the Model N 0.1 path.

- **Pass / fail criterion:**
Fail if a helper copies weights, starts training, or bypasses official_chat.sh without a documented reason.

- **Notes:** Review of scripts.

---

## TC-OFFICIAL-007 — Phase-1 interp default is smoke random init, not official splice chat

- **ID:** `TC-OFFICIAL-007`
- **Feature / level:** Official vs preview / interp default
- **Preconditions:**
`configs/interp_smoke.yaml` and `load_hooked_ncm` docs.

- **Steps / input:**
Load the smoke config and read `model.source["init"]`.

- **Expected result:**
`random`, cpu, `gpt1_data.yaml`. Planner hooks deferred. Official env vars are not consulted.

- **Pass / fail criterion:**
Fail if running `python -m ncm_iwsp_gpt1.interp slice` requires `NCM_PLANNER_DIR`.

- **Notes:** Runnable on smoke.

---

## TC-OFFICIAL-008 — Official architecture is prefix-head + frozen generate + VQ decode + TinyLlama splice; Phase 1 caches only the NCM side

- **ID:** `TC-OFFICIAL-008`
- **Feature / level:** Official vs preview / splice vs interp cache
- **Preconditions:**
thinking.md / official_chat.md / interp doc.

- **Steps / input:**
Compare official path to `run_with_cache`.

- **Expected result:**
Interp cache covers token/codebook/square/VQ/generator. Planner sites are named, not collected, not loaded.

- **Pass / fail criterion:**
Fail if official splice is described as the same object as `gen.blocks.*`.

- **Notes:** Review plus smoke cache.

---

## TC-OFFICIAL-009 — Infini-attention is a default-off planner path and is not official N 0.2

- **ID:** `TC-OFFICIAL-009`
- **Feature / level:** Official vs preview / Infini
- **Preconditions:**
infini_chat.sh comments; interp doc; NCM iWSP GPT1 transcripts (Infini PRs were default-off and official_chat.sh unchanged). `docs/model_n_0_2_infini.md`.

- **Steps / input:**
Confirm official_chat.sh has no `--infini-attention`. Confirm memory.md says memory is not Infini and does not depend on an Infini checkpoint or OpenWebText run.

- **Expected result:**
Infini stays out of official N 0.2 and out of the default interp target.

- **Pass / fail criterion:**
Fail if interp_smoke or official_chat.sh enable Infini, or if remaining OpenWebText experiment weights are used as official N 0.2.

- **Notes:** Review-only. Do not fold those experiment weights in.

---

## TC-OFFICIAL-010 — Enabling preview flags together must not start training or load LoRA by itself

- **ID:** `TC-OFFICIAL-010`
- **Feature / level:** Official vs preview / no implicit train
- **Preconditions:**
NCM iWSP GPT1 transcript (2026-12-01): GRPO is a separate `planner-grpo` command, not a chat switch; a 'full open' options set does not start training or load LoRA; official_chat.sh, Model N 0.1, Hugging Face, and official deploy do not change because of preview flags.

- **Steps / input:**
Review chat flags vs `test_model_n_0_2_planner_grpo.py` (separate path).

- **Expected result:**
Chat preview flags remain inference-time. Training commands stay separate.

- **Pass / fail criterion:**
Fail if `--thinking --tools --skills --memory --rsi` is treated as a train job.

- **Notes:** Review-only. Do not train.

---

## TC-OFFICIAL-011 — NCM-iWSP-GPT1 must not be mixed with NCM-GPT1 (different repo and training method)

- **ID:** `TC-OFFICIAL-011`
- **Feature / level:** Official vs preview / model identity
- **Preconditions:**
Interp doc and founding transcripts: NCM-GPT1 is the gradient BookCorpus Next-Concept Model in `nicholashui/ncm-gpt1`. NCM-iWSP-GPT1 is this repo. Official readable chat froze as Model N 0.1 on 2026-11-29. Neither is a 2018 OpenAI GPT-1 weight port.

- **Steps / input:**
Confirm README/docs language and that this SIT pack does not instruct testers to load ncm-gpt1 weights as the default interp target.

- **Expected result:**
Names stay distinct. Architecture may be aligned (12/768/12, 23 levels) but the weight lineage and writer (iWSP vs gradient) must be labeled.

- **Pass / fail criterion:**
Fail if a report calls the smoke slice 'NCM-GPT1' or 'GPT-1'.

- **Notes:** Review-only.

---

## TC-OFFICIAL-012 — Official chat config default is target_phase3.yaml, which is not the interp smoke config

- **ID:** `TC-OFFICIAL-012`
- **Feature / level:** Official vs preview / config files
- **Preconditions:**
official_chat.sh default `configs/target_phase3.yaml`. Interp smoke uses `configs/gpt1_data.yaml` via `interp_smoke.yaml`. Target structure is `configs/target.yaml`.

- **Steps / input:**
Open the three files' `name` / `heavy` / context fields (do not instantiate heavy models).

- **Expected result:**
Testers pick the config that matches the artifact. Interp CI uses smoke. Official chat uses phase3 + frozen artifacts. These must not be silently swapped.

- **Pass / fail criterion:**
Fail if slice default is changed to `target_phase3.yaml` without weights, which would break CPU CI.

- **Notes:** Review.

---
