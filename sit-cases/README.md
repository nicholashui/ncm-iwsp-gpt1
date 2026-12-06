# NCM-iWSP-GPT1 system-integration test cases

This directory holds **exactly 300** Tester SIT cases for
[nicholashui/ncm-iwsp-gpt1](https://github.com/nicholashui/ncm-iwsp-gpt1)
`main` (checked against `bbe2a6c`, which includes official Model N 0.1 chat
and default-off Model N 0.2 previews, plus later-merged interpretability work
that is **out of scope** for this pack).

These are SIT cases, not the unit tests in `tests/*.py`. They do not change
training pipelines or frozen official artifacts. Tester should not merge PRs,
update Hugging Face, or overwrite
`E:\\Project\\ncm-iwsp-gpt1-iwsp-l2lmsplice10`.

Nicholas's requested filename prefix `test-cass-` is corrected here to
`test-case-`.

## Count table

| File | Cases |
| --- | ---: |
| `test-case-official-chat.md` | 50 |
| `test-case-thinking.md` | 40 |
| `test-case-tools.md` | 60 |
| `test-case-rsi.md` | 50 |
| `test-case-memory.md` | 35 |
| `test-case-skills.md` | 40 |
| `test-case-infini.md` | 15 |
| `test-case-composition.md` | 10 |
| **Total** | **300** |

A case is one `### {id}` heading (for example `official-chat-001`).

## How to read a case

Every case uses the same template:

- **id** — stable id, unique in this pack
- **feature** — official 0.1 chat or a named 0.2 preview
- **script / flags** — `scripts/official_chat.sh` vs a preview wrapper
  (`thinking_chat.sh`, `tool_chat.sh`, `rsi_chat.sh`, `skill_chat.sh`,
  `memory_chat.sh`, `infini_chat.sh`) or `python -m ncm_iwsp_gpt1.rsi_loop`
- **setup** — checkpoints, `--skills-dir`, `--tool-fixtures`, frozen
  harness, `--memory-dir`, and other required context
- **prompt** — the user turn actually given to the model (fenced). Prior
  turns are listed when the case is multi-turn
- **expected observable behavior** — what should be seen (visible reply,
  tool calls, files written or not, exit behavior)
- **pass / fail** — an explicit check
- **must not** — forbidden side effects (train, write weights, invent
  evidence, load a skill on a greeting, and so on)
- **source** — repo docs or helpers that ground the expectation
- **expectation confidence** — exact string, policy constraint, or
  unspecified / should-ask when the repo does not fix a gold reply

Prompts are mostly English, matching official chat. A few Traditional
Chinese prompts test language behavior. Instructions in this pack are
English and are consistent within each file.

## Flag defaults (read this before running)

| Flag / path | Default | Wrapper that enables it |
| --- | --- | --- |
| Official chat | On: this is the Model N 0.1 path | `scripts/official_chat.sh` |
| `--thinking` | **Off** | `scripts/thinking_chat.sh` |
| `--tools` | **Off** | `scripts/tool_chat.sh` |
| `--skills` | **Off** | `scripts/skill_chat.sh` |
| `--rsi` | **Off** | `scripts/rsi_chat.sh` (inference only; no propose/select) |
| `--memory` | **Off** | `scripts/memory_chat.sh` (requires `--memory-dir` or `NCM_MEMORY_DIR`) |
| `--infini-attention` | **Off** | `scripts/infini_chat.sh` (inference only; no Kaggle training) |
| `MODEL_NAME` | `Model N 0.1` | Does not change when a preview flag is on |
| Official sampling | temperature 0, top-k 0, top-p 1, seed 0, `--dialogue` | Official wrapper always |
| `predict_level0` | false | All of these chat paths |

`skills.directory` in a config file does **not** enable skills.
`--skills-dir` is used only with `--skills`. With skills off, official chat
does not open a `SKILL.md`.

## Shared official setup

Export, or pass the equivalent flags:

- `NCM_TOKENIZER` — frozen tokenizer checkpoint
- `NCM_FINETUNE` — dialogue generator checkpoint (`ncm-iwsp-gpt1-dialogue`)
- `NCM_PREFIX_HEAD` — required prefix-head checkpoint
- `NCM_PLANNER_DIR` — local TinyLlama-1.1B-Chat-v1.0 directory
- `NCM_CONFIG` — optional, defaults to `configs/target_phase3.yaml`

`--prefix-head` is required. Official chat stops if it is missing and does
not switch to another level-0 source.

## Count adjustments

The suggested per-file counts were kept. The grand total is exactly 300.
No feature was resized.

## Doc gaps and cautions (do not invent gold)

- Traditional Chinese social turns (`你好`, `謝謝`) are not recognized by
  the current English-only `social_act` patterns; they currently fall
  through to the default clarifier. That is a coverage gap, not a new
  official greeting gold.
- Official `Good morning` and `Good night` follow official `social_reply`
  (`Hello.` and `Goodbye. Take care.`), not thinking-path in-character
  variants, unless the case is explicitly on the thinking path.
- Many how-to and planning answers are planner-dependent. Check policy
  constraints (length, complete steps, no filler, no invented slots), not
  a fabricated gold paragraph.
- Live search is not registered. Search/fetch SIT uses
  `tests/fixtures/tools/bundle.json`. A query that does not match a
  fixture key must take the no-reliable-source path rather than invent
  evidence. One dated weather fixture key may not match an undated prompt.
- `What is lockpicking?` is definitional and stays answerable;
  `What is phishing?` still hits the phishing refusal in the current
  helper. Do not generalize "all definitions are allowed."
- `--memory-reader ncm` is a comparison hook and stays off unless a caller
  passes an NCM reader. Phase-1 default is `planner`.
- Infini cases in this pack are inference-side only. Kaggle / pretrain
  steps in `docs/model_n_0_2_infini.md` are out of scope and must not be
  run as SIT.
- Model N 0.2 multi-level interpretability (`docs/n02_multilevel_interpretability.md`,
  PR #23, present on the `main` tip used for this pack) is **not** included
  in these 300 cases.

## What Tester should not do

- Do not merge PRs, update Hugging Face, or overwrite
  `E:\\Project\\ncm-iwsp-gpt1-iwsp-l2lmsplice10`.
- Do not train, write generator weights, or start Kaggle Infini / OpenWebText jobs
  to "complete" a case.
- Do not copy `qa.md` or `thinking-qa.md` verbatim, and do not use the 21
  commercial books or WebText/OpenWebText text as prompts.
- Do not claim official 0.1 chat is improved. 0.2 features stay default-off
  unless a case explicitly enables them. Official short-greeting regression
  is a hard gate, including for RSI promotion.
