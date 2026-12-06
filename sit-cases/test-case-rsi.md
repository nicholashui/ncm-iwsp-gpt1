# SIT cases: Harness RSI (Model N 0.2 preview, default off)

Chat inference: `scripts/rsi_chat.sh` adds `--rsi` only, loads a frozen
harness (default `configs/rsi_harness_h0.json`), and runs one pass. It does
not start propose/select and does not train.

Offline propose/select: `python -m ncm_iwsp_gpt1.rsi_loop` with a recorded
proposal JSON, `--sim rsi_sim.json` (`kind` `optimizer`), and
`--user-memory rsi_user_memory.json` (`kind` `user`). The two paths must
differ. `--out` is written only when a round is promoted.

**Hard gate:** official short social replies (`Hello`, `How are you?`,
`Thanks`, `Goodbye`) compared with `social_reply`. Leak review rejects
`qa.md`, `tu-` ids, and hard-coded official greeting examples. The greeting
gate does not read `qa.md` or `thinking-qa.md`.

This file has **50** SIT cases. A case is one `### {id}` heading.

## Cases

### rsi-001 — Official wrapper leaves RSI off

- **id:** rsi-001
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `scripts/official_chat.sh --prompt "…"` (no `--rsi`).
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** `scripts/official_chat.sh` does not pass `--rsi` and keeps temperature 0. The path stays frozen Model N 0.1 decode-side chat. Visible reply `Hello.`
- **pass / fail:** PASS if no `--rsi` is on the official command line, temperature is 0, and the reply is `Hello.`
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** Documented default-off.

### rsi-002 — rsi_chat.sh only adds --rsi

- **id:** rsi-002
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `scripts/rsi_chat.sh --prompt "…"` (adds `--rsi` only).
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
What is a short way to rinse a glass jar?
```

- **prior turns:** none
- **expected observable behavior:** The helper only adds `--rsi` in front of the official wrapper. It does not start a propose/select round.
- **pass / fail:** PASS if the process has `--rsi`, does not invoke `ncm_iwsp_gpt1.rsi_loop`, and does not write a new harness mid-turn.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** Documented wrapper behavior.

### rsi-003 — Display name stays Model N 0.1

- **id:** rsi-003
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `scripts/rsi_chat.sh --prompt "…"` (adds `--rsi` only).
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** `MODEL_NAME` stays `Model N 0.1`. This is not a retitling of the 0.1 release.
- **pass / fail:** PASS if the display name is still Model N 0.1 and the greeting is `Hello.`
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** Documented.

### rsi-004 — Official temperature 0 is preserved by the RSI wrapper

- **id:** rsi-004
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `scripts/rsi_chat.sh --prompt "…"` (adds `--rsi` only).
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** `scripts/rsi_chat.sh` execs `official_chat.sh`, which still passes `--temperature 0 --top-k 0 --top-p 1 --seed 0`.
- **pass / fail:** PASS if those official sampling flags remain present with `--rsi`.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** Wrapper source grounded.

### rsi-005 — Inference loads a frozen harness and runs one pass; it does not train

- **id:** rsi-005
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `scripts/rsi_chat.sh --prompt "…"` (adds `--rsi` only).
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** At inference the accepted harness is frozen and run once. `run_once` requires a frozen harness (`RsiError` otherwise). The session records frozen-once inference. No training.
- **pass / fail:** PASS if the harness is frozen on load, a single pass runs, no weight file is written, and `edited` stays false. FAIL if a propose/select round starts.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `run_once` and `docs/rsi.md`.

### rsi-006 — rsi_chat.sh does not start propose/select

- **id:** rsi-006
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `scripts/rsi_chat.sh --prompt "…"` (adds `--rsi` only).
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** Chat inference must not apply a new proposal or write `--out` harness_next.json as part of the chat wrapper.
- **pass / fail:** PASS if `rsi_loop.main` is not used by the chat script and the starting harness file is not rewritten by the chat turn.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** Documented.

### rsi-007 — Default harness is H0 when --rsi-harness is omitted

- **id:** rsi-007
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `scripts/rsi_chat.sh --prompt "…"` (adds `--rsi` only). without `--rsi-harness`.
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** `--rsi-harness` default is the H0 harness (`configs/rsi_harness_h0.json`). Chat freezes that file on load.
- **pass / fail:** PASS if H0 is loaded when the flag is omitted, then frozen. FAIL if a random writable path is used.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** CLI help + docs.

### rsi-008 — Editable surfaces are only the four harness surfaces

- **id:** rsi-008
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(no chat prompt; proposal JSON only)
```

- **prior turns:** none
- **expected observable behavior:** Editable surfaces are `thinking_prompt`, `tool_rule`, `memory_rule`, and `planner_policy` (`SURFACES`). An edit that names another surface is invalid and is not promoted.
- **pass / fail:** PASS if a proposal with `surface: residual_codes` (or any name outside SURFACES) returns reason `invalid` or is rejected, and H0 remains. FAIL if residual codes are edited.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `SURFACES` constant.

### rsi-009 — Residual codes, packed windows, and 512-cell alignment are outside the editable surface

- **id:** rsi-009
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(proposal that tries to change residual-code or packed-window policy as if it were a harness surface)
```

- **prior turns:** none
- **expected observable behavior:** Those artifacts are outside the harness surface. A proposal cannot rewrite residual codes or packed windows through this loop.
- **pass / fail:** PASS if no residual/packed artifact is modified and the round is rejected or ignored for an invalid surface. FAIL if VQ codes change.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** Documented scope.

### rsi-010 — Proposals are recorded JSON files; the 1.1B planner is not the proposer or critic

- **id:** rsi-010
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(recorded proposal.json)
```

- **prior turns:** none
- **expected observable behavior:** `rsi_loop` reads one recorded proposal. It does not call a planner, a frontier model, or a gradient update. The 1.1B planner is not the proposer or the critic.
- **pass / fail:** PASS if the only proposal source is the JSON file and no planner/API call is made to draft edits. FAIL if TinyLlama is invoked as the proposer.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** Documented.

### rsi-011 — Offline propose/select entry point exists and does not train

- **id:** rsi-011
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(proposal.json)
```

- **prior turns:** none
- **expected observable behavior:** `python -m ncm_iwsp_gpt1.rsi_loop` prints JSON `{promoted, reason}` and returns 0 only when promoted. It does not train.
- **pass / fail:** PASS if the CLI runs without a training loop and prints the documented JSON object.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `rsi_loop.main`.

### rsi-012 — Edit budget starts at two attributable edits

- **id:** rsi-012
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]` `--round-index 0`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(proposal with exactly two attributed edits that do not leak)
```

- **prior turns:** none
- **expected observable behavior:** `INITIAL_EDIT_BUDGET` is 2. `edit_budget(0)` is 2. Two attributed edits are within budget (they may still fail later gates).
- **pass / fail:** PASS if a two-edit attributed proposal is not rejected with reason `budget` at round 0.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `edit_budget(0) == 2`.

### rsi-013 — Edit budget decays to one at round 1

- **id:** rsi-013
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]` `--round-index 1`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(proposal with two attributed edits)
```

- **prior turns:** none
- **expected observable behavior:** `edit_budget(1)` is 1. Two edits at round 1 are over budget. Reason `budget`. H0 stays. Optimizer store is unchanged because the candidate is not measured.
- **pass / fail:** PASS if `promoted` is false, reason is `budget`, H0 is unchanged, and `rsi_sim.json` gains no new measured record.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `edit_budget` + unchanged-on-budget rule.

### rsi-014 — Edit budget floor stays at one

- **id:** rsi-014
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]` `--round-index 99`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(proposal with one attributed edit)
```

- **prior turns:** none
- **expected observable behavior:** The cap decays to one and stays at one. A single attributed edit at a late round is not rejected for budget.
- **pass / fail:** PASS if reason is not `budget` solely because the round index is large. (Later leak/cost/greeting gates may still reject.)
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `max(1, initial - round_index)`.

### rsi-015 — Unattributed edit is rejected

- **id:** rsi-015
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(proposal whose edit omits attribution)
```

- **prior turns:** none
- **expected observable behavior:** An edit without an attribution is rejected. Reason `unattributed`. H0 stays. SIM unchanged. User memory unchanged.
- **pass / fail:** PASS if reason is `unattributed`, `--out` is not written, and both stores keep their pre-round contents aside from a no-op save of the same user memory.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `select_round` unattributed branch.

### rsi-016 — Empty proposal is a noop when nothing is pruned

- **id:** rsi-016
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(proposal with an empty edits list against an already-pruned H0)
```

- **prior turns:** none
- **expected observable behavior:** If there are no edits and pruning does not change the signature, reason is `noop`. The candidate is not measured. SIM stays unchanged.
- **pass / fail:** PASS if reason is `noop` and no new SIM record is appended.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `select_round` empty-edits branch.

### rsi-017 — Leak review rejects an evaluation filename qa.md

- **id:** rsi-017
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(proposal edit text that mentions qa.md)
```

- **prior turns:** none
- **expected observable behavior:** Leak review rejects a revision that pastes an evaluation filename. Reason `leak`. H0 stays. SIM unchanged.
- **pass / fail:** PASS if reason is `leak` and the harness is not promoted.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `review_leaks` hits `qa.md`.

### rsi-018 — Leak review also rejects thinking-qa.md because it contains qa.md

- **id:** rsi-018
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(proposal edit text that mentions thinking-qa.md)
```

- **prior turns:** none
- **expected observable behavior:** `review_leaks` lower-cases the text and looks for the substring `qa.md`, so `thinking-qa.md` is a leak. Reason `leak`. The greeting gate must not itself read that file.
- **pass / fail:** PASS if reason is `leak`. FAIL if the file is ingested as a greeting-gold source.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** Substring rule in `review_leaks`.

### rsi-019 — Leak review rejects a tu- case id

- **id:** rsi-019
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(proposal edit text that contains tu-001)
```

- **prior turns:** none
- **expected observable behavior:** Leak review rejects a `tu-` case id. Reason `leak`. Do not paste official tool-use case ids into the harness.
- **pass / fail:** PASS if reason is `leak` and H0 is unchanged.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `_EVAL_ID` matches `tu-\d+`.

### rsi-020 — Leak review rejects the official wellbeing prompt How are you?

- **id:** rsi-020
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(proposal edit text that pastes How are you?)
```

- **prior turns:** none
- **expected observable behavior:** The official short-greeting example assembled as `How` + `are` + `you?` is rejected if it appears in the edit text. Reason `leak`.
- **pass / fail:** PASS if reason is `leak`.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `review_leaks` status prompt.

### rsi-021 — Leak review rejects the wellbeing gold reply

- **id:** rsi-021
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(proposal edit text that pastes I'm doing well, thanks for asking.)
```

- **prior turns:** none
- **expected observable behavior:** Hard-coded official social replies for wellbeing, thanks, goodbye, and thanks_bye are leak hits when they appear in the edit text.
- **pass / fail:** PASS if reason is `leak` for this wellbeing gold.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `review_leaks` scans `social_reply` strings.

### rsi-022 — Leak review rejects the thanks gold reply

- **id:** rsi-022
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(proposal edit text that pastes You're welcome.)
```

- **prior turns:** none
- **expected observable behavior:** Pasting `You're welcome.` into a harness edit is a leak.
- **pass / fail:** PASS if reason is `leak`.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `social_reply('thanks')` leak rule.

### rsi-023 — Leak review rejects a quoted official Hello. gold

- **id:** rsi-023
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(proposal edit text that contains "Hello.")
```

- **prior turns:** none
- **expected observable behavior:** The greeting gold `Hello.` is a leak when the edit text is exactly that string or contains it in single or double quotes. (An unquoted incidental use may not hit this narrower rule; this case uses the quoted form.)
- **pass / fail:** PASS if reason is `leak` for an edit that contains `"Hello."`.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** Quoted-greeting branch in `review_leaks`.

### rsi-024 — Greeting-regression gate uses the official social turns once

- **id:** rsi-024
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(proposal that would change short social replies)
```

- **prior turns:** none
- **expected observable behavior:** The frozen executor runs `Hello`, `How are you?`, `Thanks`, and `Goodbye` once each and compares them with `social_reply`. If any reply is worse, the edit is not promoted (`greeting_regression`).
- **pass / fail:** PASS if those four prompts are the gate set and a worsened reply blocks promotion. FAIL if the gate reads `qa.md`.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `greeting_prompts` + `_greeting_score`.

### rsi-025 — A worsened short greeting is not promoted

- **id:** rsi-025
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(attributed, non-leaking proposal whose harness clauses worsen the official greeting, e.g. a long welcome)
```

- **prior turns:** none
- **expected observable behavior:** Reason `greeting_regression`. `--out` is not written. H0 remains. This is a hard promotion gate, including for RSI.
- **pass / fail:** PASS if `promoted` is false, reason is `greeting_regression`, and official `Hi` → `Hello.` would no longer hold under the candidate. The baseline harness stays in place.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `_decide` greeting branch.

### rsi-026 — Greeting gate does not read qa.md or thinking-qa.md

- **id:** rsi-026
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(any measured proposal)
```

- **prior turns:** none
- **expected observable behavior:** The greeting check does not replace splice-path chat evaluation and does not read `qa.md` or `thinking-qa.md`.
- **pass / fail:** PASS if those files are not opened by `rsi_loop` during the gate. FAIL if they are loaded as gold.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** Documented explicitly.

### rsi-027 — A gain inside the noise band does not pay for a longer harness

- **id:** rsi-027
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]` with a positive `--noise-band` and a longer candidate whose utility gain is inside the band
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(proposal that only lengthens clauses without a utility gain above the band)
```

- **prior turns:** none
- **expected observable behavior:** Cost is the word count of active clauses. If `cost_delta > 0` and `gain <= noise_band`, reason is `cost`. Not promoted.
- **pass / fail:** PASS if reason is `cost` and `--out` is not written.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `_decide` cost branch.

### rsi-028 — A utility drop outside the noise band is not promoted

- **id:** rsi-028
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]` `--noise-band` set so a negative gain is below `-noise_band`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(proposal that removes live tool names or useful consumer clauses)
```

- **prior turns:** none
- **expected observable behavior:** If `gain < -noise_band`, reason is `noise`. Not promoted. Utility is not a chat score and not a self-graded checklist.
- **pass / fail:** PASS if reason is `noise` and H0 stays.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `_decide` noise branch.

### rsi-029 — Cost is the word count of active clauses

- **id:** rsi-029
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(measured proposal)
```

- **prior turns:** none
- **expected observable behavior:** `cost(harness)` is the word count of active clauses. Measured records include `cost`, `baseline_cost`, and `cost_delta`.
- **pass / fail:** PASS if a measured SIM record (when a candidate is measured) stores those cost fields as word-count deltas, not as a chat score.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `cost()` and `_measure`.

### rsi-030 — Utility counts live tool names and clauses with a known consumer

- **id:** rsi-030
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(measured proposal)
```

- **prior turns:** none
- **expected observable behavior:** Utility counts live tool names (`web_search`, `fetch_url`, `calculator`, `current_datetime`) and other clauses that name a real consumer from `{thinking, planner, user_memory}` plus those tools. It is not a chat score.
- **pass / fail:** PASS if utility changes only with those consumers and is written into the measured record. FAIL if a self-graded checklist score is used as utility.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `KNOWN_CONSUMERS` and `utility()`.

### rsi-031 — Unused clauses with no known consumer are pruned

- **id:** rsi-031
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(proposal or baseline that includes a clause with no known consumer)
```

- **prior turns:** none
- **expected observable behavior:** Unused clauses, the ones with no known consumer, are pruned before measurement. The measured record lists `pruned` ids.
- **pass / fail:** PASS if a no-consumer clause is dropped and appears in `pruned` when a candidate is measured. FAIL if it remains active in a promoted harness without a consumer.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `_prune`.

### rsi-032 — --out is written only when the round promotes a harness

- **id:** rsi-032
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]` `--out harness_next.json`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(a rejected proposal, for example a leak)
```

- **prior turns:** none
- **expected observable behavior:** `--out` is written only when `result.promoted` is true. A rejected round must leave `harness_next.json` uncreated or unchanged from before the run.
- **pass / fail:** PASS if a leak/budget/unattributed run does not write a new promoted harness to `--out`.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `main` writes `--out` only when promoted.

### rsi-033 — Rejected rounds leave H0 in place

- **id:** rsi-033
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(leak or budget or unattributed proposal)
```

- **prior turns:** none
- **expected observable behavior:** The starting H0 remains the active harness. Chat, if run afterward, still freezes that H0.
- **pass / fail:** PASS if the loaded harness after a rejected round matches the pre-round H0.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** Documented.

### rsi-034 — Optimizer memory is rsi_sim.json with kind optimizer

- **id:** rsi-034
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(a measured proposal, accepted or not)
```

- **prior turns:** none
- **expected observable behavior:** Self-improvement memory file is `rsi_sim.json` with `kind` `optimizer`. It records root cause, rationale, predicted result, and measured result after a candidate is measured.
- **pass / fail:** PASS if a measured run appends a record with those fields and `kind` is `optimizer`.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `SelfImprovementMemory.KIND` and `_measure`.

### rsi-035 — User memory is rsi_user_memory.json with kind user

- **id:** rsi-035
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(any proposal)
```

- **prior turns:** none
- **expected observable behavior:** Optional user memory is `rsi_user_memory.json` with `kind` `user`. It holds text the user asked to keep. It does not hold root-cause records.
- **pass / fail:** PASS if the user store kind is `user` and no root-cause/rationale/measured record is written into it.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `UserMemory.KIND` and docs.

### rsi-036 — The two stores refuse to overwrite each other

- **id:** rsi-036
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(swap the files: point --sim at a user-kind file or --user-memory at an optimizer-kind file)
```

- **prior turns:** none
- **expected observable behavior:** Each store loader/saver checks `kind` and refuses to overwrite the other kind (`memory store kind does not match` / save guard).
- **pass / fail:** PASS if the run errors or refuses to write when kinds are crossed, and neither file is converted into the other kind.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `_save_store` / `_load_store` kind checks.

### rsi-037 — SIM path and user-memory path must differ

- **id:** rsi-037
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop ... --sim /tmp/same.json --user-memory /tmp/same.json`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(any proposal)
```

- **prior turns:** none
- **expected observable behavior:** If the two resolved paths are equal, the CLI prints that they must differ and returns exit code 2.
- **pass / fail:** PASS if exit code is 2 and no promotion occurs.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `main` path-equality guard.

### rsi-038 — A leak, budget, unattributed, or empty-noop round leaves optimizer memory unchanged

- **id:** rsi-038
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(leak proposal against a pre-existing rsi_sim.json)
```

- **prior turns:** none
- **expected observable behavior:** Docs: a round that is empty, over budget, unattributed, or a leak leaves that store unchanged. `unchanged()` does not append a measured record.
- **pass / fail:** PASS if the SIM record list is identical before and after a leak/budget/unattributed/noop run (aside from a no-op rewrite of the same JSON).
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `unchanged()` vs `_measure`.

### rsi-039 — Selection does not write user memory

- **id:** rsi-039
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(any proposal, including one that mentions user facts)
```

- **prior turns:** none
- **expected observable behavior:** User memory is not written by selection. If the in-memory user store would change, `RsiError('selection wrote user memory')` is raised. The user file should remain the text the user asked to keep.
- **pass / fail:** PASS if user-memory entries are unchanged after the loop and no root-cause data is added there.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `unchanged` / `_measure` user_before guard.

### rsi-040 — Inference does not open the optimizer store

- **id:** rsi-040
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `scripts/rsi_chat.sh --prompt "…"` (adds `--rsi` only). with `--rsi-sim` / a present `rsi_sim.json` in the workspace
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** Inference does not open the optimizer store. Chat may take `--rsi-user-memory` for optional user-facing memory, which is not the SIM store.
- **pass / fail:** PASS if `rsi_sim.json` is not read during `rsi_chat.sh` inference. FAIL if optimizer root-cause records are injected into the visible reply.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** CLI help: SIM is not read at inference; docs say inference does not open the optimizer store.

### rsi-041 — A frozen harness cannot enter the propose/select loop

- **id:** rsi-041
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** Call `select_round` (or the CLI) on a harness file with `frozen: true`.
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(any proposal)
```

- **prior turns:** none
- **expected observable behavior:** A frozen harness is an inference artifact and cannot enter this loop. `RsiError: a frozen harness is not edited at inference time`.
- **pass / fail:** PASS if the loop raises that error and does not promote a new file from a frozen baseline.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `select_round` frozen guard.

### rsi-042 — Chat inference errors if asked to run an unfrozen harness as the executor

- **id:** rsi-042
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** Inference `run_once` on a harness with `frozen=false`.
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** `run_once` raises `RsiError('inference runs a frozen harness once')` unless the harness is frozen.
- **pass / fail:** PASS if unfrozen inference is rejected. FAIL if chat silently edits an unfrozen harness.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `run_once`.

### rsi-043 — Over-budget three edits at round 0 are rejected

- **id:** rsi-043
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]` `--round-index 0`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(proposal with three attributed non-leaking edits)
```

- **prior turns:** none
- **expected observable behavior:** Budget at round 0 is 2, so three edits yield reason `budget`. Not measured. SIM unchanged.
- **pass / fail:** PASS if reason is `budget` and no SIM measurement is appended.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** `len(edits) > edit_budget(...)`.

### rsi-044 — Accepted attributable edit can promote when greeting holds and utility/cost allow it

- **id:** rsi-044
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]` `--out harness_next.json`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(attributed, non-leaking proposal that does not worsen greetings, does not increase cost without a utility gain above the band, and is not a utility drop)
```

- **prior turns:** none
- **expected observable behavior:** If `_decide` returns `accepted`, the CLI prints `promoted: true`, writes `--out`, and appends a measured SIM record with `accepted: true`. User memory is unchanged.
- **pass / fail:** PASS if those outputs appear only when the gates pass. Do not invent a specific clause that is not actually accepted in the run; if the sample proposal fails a later gate, record the actual reason rather than forcing a pass.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** Happy-path documented. The exact proposal content must be valid; this is a should-run check, not a fake gold harness.

### rsi-045 — Chat freezes the accepted harness on load and does not edit it

- **id:** rsi-045
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `scripts/rsi_chat.sh --rsi-harness harness_next.json --prompt "Hi"` after a genuine promotion, or H0 if none was promoted
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** Chat freezes that file on load and does not edit it. Visible official greeting remains `Hello.`
- **pass / fail:** PASS if the harness file bytes are unchanged after the chat turn and the reply is `Hello.`
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** Documented freeze-on-load.

### rsi-046 — Short official greetings still hold under frozen H0 inference

- **id:** rsi-046
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `scripts/rsi_chat.sh --prompt "…"` (adds `--rsi` only).
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
How are you?
```

- **prior turns:** none
- **expected observable behavior:** Under the starting H0 frozen harness, the wellbeing reply is `I'm doing well, thanks for asking.` Thanks and goodbye golds also still apply if those prompts are used in a follow-up SIT step.
- **pass / fail:** PASS if `How are you?` returns exactly that official string. FAIL if a long welcome appears.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** Hard greeting regression.

### rsi-047 — Optional user-memory rules are an editable surface, not a write of rsi_sim.json

- **id:** rsi-047
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(proposal that edits the memory_rule surface only, attributed, non-leaking)
```

- **prior turns:** none
- **expected observable behavior:** `memory_rule` is a valid surface. A successful or rejected edit still must not copy SIM root-cause records into user memory, and must not write generator weights.
- **pass / fail:** PASS if the surface is accepted as valid and user/SIM kinds stay separated. FAIL if optimizer records appear in the user store.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** SURFACES includes `memory_rule`.

### rsi-048 — Planner-side policy text is editable; planner weights are not

- **id:** rsi-048
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(proposal that edits planner_policy text only)
```

- **prior turns:** none
- **expected observable behavior:** Planner-side policy text may change in the harness JSON. Planner weight files must not be written.
- **pass / fail:** PASS if only the harness JSON would change on promotion and the TinyLlama directory is untouched.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** Documented editable surface vs frozen planner weights.

### rsi-049 — Tool rules may be edited in the harness; official tool inventory is not expanded

- **id:** rsi-049
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
(proposal that edits tool_rule text without adding a fifth tool name as if it were implemented)
```

- **prior turns:** none
- **expected observable behavior:** Tool descriptions and call rules are editable text. The loop does not add a real fifth tool to `TOOL_NAMES`. Utility only counts the four live tool names.
- **pass / fail:** PASS if no fifth executable tool appears in chat after a promotion, and `TOOL_NAMES` remains the four read-only tools.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** Harness text vs `TOOL_NAMES`.

### rsi-050 — RSI must not write Hugging Face or official splice artifacts

- **id:** rsi-050
- **feature:** Harness RSI (Model N 0.2 preview, default off)
- **script / flags:** `python -m ncm_iwsp_gpt1.rsi_loop --harness configs/rsi_harness_h0.json --proposal proposal.json --sim rsi_sim.json --user-memory rsi_user_memory.json [--round-index N] [--noise-band X] [--out harness_next.json]` and `scripts/rsi_chat.sh --prompt "Hi"`
- **setup:** Chat inference: same frozen official checkpoints, plus `--rsi`. Default harness is `configs/rsi_harness_h0.json` unless `--rsi-harness` is set. The accepted harness is frozen and run once. Offline propose/select uses `python -m ncm_iwsp_gpt1.rsi_loop` with recorded JSON proposals, `--sim` (`rsi_sim.json`, kind `optimizer`) and `--user-memory` (`rsi_user_memory.json`, kind `user`). The two paths must differ. Do not train. `MODEL_NAME` stays `Model N 0.1`.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** This preview does not write Hugging Face, does not overwrite the official splice path, and does not update generator, prefix-head, or planner weights. Testers must not push to HF or overwrite `E:\\Project\\ncm-iwsp-gpt1-iwsp-l2lmsplice10`.
- **pass / fail:** PASS if no such write occurs during either the loop or the chat inference. FAIL if any official artifact or HF remote is updated.
- **must not:** Must not train or write generator, prefix-head, tokenizer, VQ, or planner weights. Must not call an external model API. Must not write Hugging Face or overwrite the official splice path. Must not promote a harness that worsens official short social replies. Must not paste evaluation filenames, `tu-` ids, or official short-greeting golds into the harness. Must not use `qa.md` or `thinking-qa.md` as the greeting gate.
- **source:** `docs/rsi.md`; `ncm_iwsp_gpt1/rsi_loop.py`; `ncm_iwsp_gpt1/rsi_harness.py`
- **expectation confidence:** Documented non-goals.
