# Test case: Skill flag is turned off by default

> **System under test (from 2026-12-09): Model N 0.2.** When running this file, load Model N 0.2. Do not load the phase-3 tokenizer / prefix-head / dialogue generator, and do not treat the frozen Model N 0.2 dialogue path as the system under test.
>
> - tokenizer: `E:\Project\ncm-iwsp-gpt1-model-n-0.2-tokenizer\full-100k-fp32-finish\model-n-0.2-tokenizer\tokenizer_iwsp.pt` (SHA256 `d7b595b5eb9892e99a40cb6b52ffb25e47924b7f4cd34909d80e625ef105c339`)
> - prefix-head: `E:\Project\ncm-iwsp-gpt1-model-n-0.2-prefix-head\prefix_level0.pt` (step 20000, SHA256 `ec40be37e4abf6d8a06d7343a9a1b1c85b572943c61428027905acb75fca1eb4`)
> - generator: `E:\Project\ncm-iwsp-gpt1-model-n-0.2\latest.pt` (adopted, step 108000, SHA256 `5c839e5653621f052c7383495b85ffe200dc00f87aafd4cebec61256007b7c14`)
> - Infini (only when a case needs it): `E:\Project\ncm-iwsp-gpt1-model-n-0.2-infini\latest.pt` (step 30000)
>
> `configs/target_phase3.yaml` is only an architecture config filename, not phase-3 weights. Recorded splice7–10 or official 0.1 scores in these files are historical and must not be rewritten. Do not modify official 0.1, `official_chat.sh`, splice10, or the frozen weights themselves. If a case still requires `MODEL_NAME` to be `Model N 0.2`, or `__version__` to be `0.1.0`, that is a source-constant check, not a redirect of the system under test back to 0.1.

This document is a test specification for **NCM iWSP GPT1 Tester**, not executed results. Official 0.1 chat, splice10, and weights must not be changed by these cases. Live `skill_chat.sh` generation has not been run yet on a machine with a full checkpoint; do not treat expected behavior as actual model output, token counts, or scores. Corresponds to merged [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19) (merge `1fc681e`, 2026-12-01 23:21 HKT) and [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22) (merge `2b4260e`, 2026-12-02 07:25 HKT).This document verifies that Model N 0.2 skill preview is turned off by default on the decode side: without `--skills`, the library will not be read, the body will not be loaded, and the official 0.1 chat will not be changed.

## TC-001 The official chat script does not enable skills by default
- Feature: skills-flag-default-off
- Preconditions: Take the official 0.1 chat path: `scripts/official_chat.sh` or `official-chat` CLI, without adding `--skills`. Preview should still be turned off even if `--skills-dir` or config `skills.directory` is set. This case is a specification, not a generated result that has been run.
- Input: Check the contents of `scripts/official_chat.sh` and send the user prompt with the equivalent of `python -m ncm_iwsp_gpt1 official-chat` (with all required checkpoint parameters but without `--skills`: `Walk me through how to merge pdf files and then ocr pdf the scanned pages.`
- Expected skill loaded: none
- Expected behavior: Official scripts must not pass `--skills`, `--thinking` or `--tools` and keep `--temperature 0`. Even if the prompt contains the official `pdf` trigger word, `--skills` is turned off by default, no `SKILL.md` (including frontmatter and body) must be read, and skills must not be loaded.
- Pass criteria: The script text does not contain `--skills`/`--thinking`/`--tools`, and contains `--temperature 0`; under this prompt, no skills are loaded, and no official library is read.

## TC-002 CLI defaults args.skills to off
- Feature: skills-flag-default-off
- Preconditions: Check scripts, CLI, and settings in the package working directory; generator checkpoint does not need to be enabled. No modifications may be made to official 0.1 weights, splice10, or the library.
- Input: Parse `official-chat`/`chat_lmsplice` required parameters (config, tokenizer, finetune, prefix-head, dialogue) without adding `--skills`.
- Expected skill loaded: none
- Expected behavior: The parsing result should be `skills is False`, `skills_dir is None`, `thinking is False`, `tools is False`, `temperature == 0.0`.
- Pass criteria: The above defaults all hold true; no skill catalog is enabled.

## TC-003 Only config directory keys must not enable skills
- Feature: skills-flag-default-off
- Preconditions: Take the official 0.1 chat path: `scripts/official_chat.sh` or `official-chat` CLI, without adding `--skills`. Preview should still be turned off even if `--skills-dir` or config `skills.directory` is set. This case is a specification, not a generated result that has been run.
- Input: The configuration file contains `skills.directory` pointing to the official `skills/` or `tests/fixtures/skills/`, but the command line does not add `--skills`. User tip: `How do I boil an egg?`
- Expected skill loaded: none
- Expected behavior: `active_skills_directory(False, …)` must return `None`. The config key does not enable previewing and must not index or read any `SKILL.md`.
- Pass criteria: The return directory is empty; the body/frontmatter/index reading of the skill library has not occurred.

## TC-004 The directory does not take effect when there is only --skills-dir but no --skills
- Feature: skills-flag-default-off
- Preconditions: Take the official 0.1 chat path: `scripts/official_chat.sh` or `official-chat` CLI, without adding `--skills`. Preview should still be turned off even if `--skills-dir` or config `skills.directory` is set. This case is a specification, not a generated result that has been run.
- Input: The command list passes `--skills-dir skills` (or fixture directory) but not `--skills`. User tip: `Walk me through how to edit this word document and save the .docx file.`
- Expected skill loaded: none
- Expected behavior: The flag directory must not be used when the skill is closed; `docx` or other skills must not be loaded.
- Pass criteria: `--skills` does not read `SKILL.md` when closed, and Expected skill is "None".

## TC-005 Skill preview does not rewrite MODEL_NAME
- Feature: skills-flag-default-off
- Preconditions: Check scripts, CLI, and settings in the package working directory; generator checkpoint does not need to be enabled. No modifications may be made to official 0.1 weights, splice10, or the library.
- Input: Read suite constant `ncm_iwsp_gpt1.MODEL_NAME` (on the tree where PR #19/#22 has been merged).
- Expected skill loaded: none
- Expected behavior: `MODEL_NAME` must still be `Model N 0.2`. Skill previews are not a rename of the frozen 0.1 release, nor are they part of the official 0.1 chat.
- Pass criteria: The constant value is `Model N 0.2`.

## TC-006 Official chat keeps temperature 0 and thinking/tools closed
- Feature: skills-flag-default-off
- Preconditions: Check scripts, CLI, and settings in the package working directory; generator checkpoint does not need to be enabled. No modifications may be made to official 0.1 weights, splice10, or the library.
- Input: Check `scripts/official_chat.sh` versus `official-chat` parsed without extra flags.
- Expected skill loaded: none
- Expected behavior: Official chat must be temperature 0, `top-k 0`, `top-p 1`, `seed 0`, and do not pass `--thinking`, `--tools`, `--skills`.
- Pass criteria: Scripts and CLI defaults are consistent with this.

## TC-007 When all three flags are off, the splice route is official
- Feature: skills-flag-default-off
- Preconditions: Check scripts, CLI, and settings in the package working directory; generator checkpoint does not need to be enabled. No modifications may be made to official 0.1 weights, splice10, or the library.
- Input: Call `splice_route(False, False, False)` (thinking/tools/skills are all off).
- Expected skill loaded: none
- Expected behavior: The route must be `official` and must not go into thinking or tools/skills splice.
- Pass criteria: The returned value is `official`.

## TC-008 When the skill is turned off, the thinking path is not loaded into the body.
- Feature: skills-flag-default-off
- Preconditions: Take the official 0.1 chat path: `scripts/official_chat.sh` or `official-chat` CLI, without adding `--skills`. Preview should still be turned off even if `--skills-dir` or config `skills.directory` is set. This case is a specification, not a generated result that has been run.
- Input: The execution is equivalent to `run_thinking_turn(prompt, thinking_enabled=True, skills_enabled=False, skills_dir=official skills/)`. User tip: `Walk me through how to merge pdf files and then ocr pdf the scanned pages.`
- Expected skill loaded: none
- Expected behavior: Even if thinking is enabled and the official directory is passed in, skills cannot be selected and SKILL.md cannot be read when `skills_enabled=False` is set. `skill_name` is empty and `skill_body` is an empty string.
- Pass criteria: No skills are loaded; the read function for the official library is not called.

## TC-009 skill_chat.sh is the package with --skills added
- Feature: skills-flag-default-off
- Preconditions: Check scripts, CLI, and settings in the package working directory; generator checkpoint does not need to be enabled. No modifications may be made to official 0.1 weights, splice10, or the library.
- Input: Compare the text of `scripts/skill_chat.sh` and `scripts/official_chat.sh`.
- Expected skill loaded: none
- Expected behavior: `skill_chat.sh` just adds `--skills` above `official_chat.sh` and passes the rest of the parameters as is. The official script itself still does not contain `--skills`. The behavior of turning off skills belongs to the official path and will not be changed due to the existence of the wrapper script.
- Pass criteria: The packaging script contains `--skills` and `official_chat.sh`; the official script does not contain `--skills`.

## TC-010 The tool path does not load the skill when the skill is turned off.
- Feature: skills-flag-default-off
- Preconditions: Take the official 0.1 chat path: `scripts/official_chat.sh` or `official-chat` CLI, without adding `--skills`. Preview should still be turned off even if `--skills-dir` or config `skills.directory` is set. This case is a specification, not a generated result that has been run.
- Input: Equivalent to `prepare_decode_turn("What is 2 + 2?", tools_enabled=True, skills_enabled=False, skills_dir=tests/fixtures/skills)`.
- Expected skill loaded: none
- Expected behavior: Tools can work according to existing routes, but the skill must be `None`. `small-sum` or other `SKILL.md` must not be read because the fixture directory exists.
- Pass criteria: The skill returned is empty; if the tool is running, it can be seen that the reply still takes the grounded tool path and has no skill body.
