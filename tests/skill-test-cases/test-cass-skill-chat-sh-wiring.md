# Test case: skill_chat.sh wiring and missing checkpoint failure mode

> **System under test (from 2026-12-09): Model N 0.2.** When running this file, load Model N 0.2. Do not load the phase-3 tokenizer / prefix-head / dialogue generator, and do not treat the frozen Model N 0.2 dialogue path as the system under test.
>
> - tokenizer: `E:\Project\ncm-iwsp-gpt1-model-n-0.2-tokenizer\full-100k-fp32-finish\model-n-0.2-tokenizer\tokenizer_iwsp.pt` (SHA256 `d7b595b5eb9892e99a40cb6b52ffb25e47924b7f4cd34909d80e625ef105c339`)
> - prefix-head: `E:\Project\ncm-iwsp-gpt1-model-n-0.2-prefix-head\prefix_level0.pt` (step 20000, SHA256 `ec40be37e4abf6d8a06d7343a9a1b1c85b572943c61428027905acb75fca1eb4`)
> - generator: `E:\Project\ncm-iwsp-gpt1-model-n-0.2\latest.pt` (adopted, step 108000, SHA256 `5c839e5653621f052c7383495b85ffe200dc00f87aafd4cebec61256007b7c14`)
> - Infini (only when a case needs it): `E:\Project\ncm-iwsp-gpt1-model-n-0.2-infini\latest.pt` (step 30000)
>
> `configs/target_phase3.yaml` is only an architecture config filename, not phase-3 weights. Recorded splice7–10 or official 0.1 scores in these files are historical and must not be rewritten. Do not modify official 0.1, `official_chat.sh`, splice10, or the frozen weights themselves. If a case still requires `MODEL_NAME` to be `Model N 0.2`, or `__version__` to be `0.1.0`, that is a source-constant check, not a redirect of the system under test back to 0.1.

This document is a test specification for **NCM iWSP GPT1 Tester**, not executed results. Official 0.1 chat, splice10, and weights must not be changed by these cases. Live `skill_chat.sh` generation has not been run yet on a machine with a full checkpoint; do not treat expected behavior as actual model output, token counts, or scores. Corresponds to merged [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19) (merge `1fc681e`, 2026-12-01 23:21 HKT) and [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22) (merge `2b4260e`, 2026-12-02 07:25 HKT).This document verifies that `scripts/skill_chat.sh` only adds `--skills` to the official package, and exits with status code 2 before opening any checkpoints (a documented real failure mode) when `NCM_TOKENIZER` is not set.

## TC-097 skill_chat.sh Just add --skills on top of official_chat.sh
- Feature: skill-chat-sh-wiring
- Preconditions: Check scripts, CLI, and settings in the package working directory; generator checkpoint does not need to be enabled. No modifications may be made to official 0.1 weights, splice10, or the library.
- Input: Read `scripts/skill_chat.sh`.
- Expected skill loaded: none
- Expected behavior: The script should be executed with `set -eu` and `exec` `official_chat.sh --skills "$@"` in the same directory. It must not change the temperature by itself, enable `--thinking`/`--tools` by itself, nor change the name of the checkpoint environment variable.
- Pass criteria: The text contains an exec of `official_chat.sh` with `--skills` prepended to its arguments.

## TC-098 Exit with status code 2 before opening any checkpoint when NCM_TOKENIZER is not set
- Feature: skill-chat-sh-wiring
- Preconditions: Environment variable `NCM_TOKENIZER` is not set. There is no need to prepare a real checkpoint. This case corresponds to a documented real failure mode.
- Input: Execute in an environment with `NCM_TOKENIZER` cleared: `scripts/skill_chat.sh --skills-dir skills --prompt "How do I boil an egg?"` (Other checkpoint variables are optional; in this case, only tokenizer is not set).
- Expected skill loaded: none
- Expected behavior: `official_chat.sh` checks variables with `: "${NCM_TOKENIZER:?set NCM_TOKENIZER to the frozen tokenizer checkpoint}"`, so `skill_chat.sh` must exit with status code 2 and indicate `NCM_TOKENIZER` in the error message before opening any checkpoints. This is a real documented failure, not a fabricated result.
- Pass criteria: Exit code 2; standard error states `NCM_TOKENIZER`; no tokenizer/finetune/prefix-head/planner files were opened.

## TC-099 If other required checkpoint environment variables are missing, they will also fail before starting.
- Feature: skill-chat-sh-wiring
- Preconditions: `NCM_TOKENIZER` has been set to a path string, but `NCM_FINETUNE` has not been set, or `NCM_PREFIX_HEAD` has not been set, or `NCM_PLANNER_DIR` has not been set (in three small steps, only one is missing each time).
- Input: Execute `scripts/skill_chat.sh --skills-dir skills --prompt "How do I boil an egg?"`.
- Expected skill loaded: none
- Expected behavior: The official script also uses `${VAR:?...}` for `NCM_FINETUNE`, `NCM_PREFIX_HEAD`, `NCM_PLANNER_DIR`. If missing, you must exit with status code 2 before starting checkpoint and point out the missing variables.
- Pass criteria: The exit code for each of the three missing types is 2, and the error message indicates the corresponding variable; no subsequent checkpoints are opened.

## TC-100 This file set is not the result of executed skill_chat.sh
- Feature: skill-chat-sh-wiring
- Preconditions: The current environment may still be missing a complete checkpoint; do not pretend that it has been generated.
- Input: Check the 300 cases in this test directory and `INDEX.md` to confirm that no fictitious model output, token number or passing score has been filled in.
- Expected skill loaded: none
- Expected behavior: These cases are specifications for Tester to later execute on a machine that has a full checkpoint and does not occupy the training GPU. The correct behavior when a checkpoint is missing is to fail like TC-098 instead of inventing a reply. The passing condition of this case is that the specification document does not falsify the running results.
- Pass criteria: The expected fields in the spec file only talk about selection, whether to load the body, routing, errors, and logged constraints; there is no fictitious generated text or scores.
