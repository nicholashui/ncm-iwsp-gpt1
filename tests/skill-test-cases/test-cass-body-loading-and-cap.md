# Test case: text loading, 1500 character limit and generator isolation

> **System under test (from 2026-12-09): Model N 0.2.** When running this file, load Model N 0.2. Do not load the phase-3 tokenizer / prefix-head / dialogue generator, and do not treat the frozen Model N 0.2 dialogue path as the system under test.
>
> - tokenizer: `E:\Project\ncm-iwsp-gpt1-model-n-0.2-tokenizer\full-100k-fp32-finish\model-n-0.2-tokenizer\tokenizer_iwsp.pt` (SHA256 `d7b595b5eb9892e99a40cb6b52ffb25e47924b7f4cd34909d80e625ef105c339`)
> - prefix-head: `E:\Project\ncm-iwsp-gpt1-model-n-0.2-prefix-head\prefix_level0.pt` (step 20000, SHA256 `ec40be37e4abf6d8a06d7343a9a1b1c85b572943c61428027905acb75fca1eb4`)
> - generator: `E:\Project\ncm-iwsp-gpt1-model-n-0.2\latest.pt` (adopted, step 108000, SHA256 `5c839e5653621f052c7383495b85ffe200dc00f87aafd4cebec61256007b7c14`)
> - Infini (only when a case needs it): `E:\Project\ncm-iwsp-gpt1-model-n-0.2-infini\latest.pt` (step 30000)
>
> `configs/target_phase3.yaml` is only an architecture config filename, not phase-3 weights. Recorded splice7–10 or official 0.1 scores in these files are historical and must not be rewritten. Do not modify official 0.1, `official_chat.sh`, splice10, or the frozen weights themselves. If a case still requires `MODEL_NAME` to be `Model N 0.2`, or `__version__` to be `0.1.0`, that is a source-constant check, not a redirect of the system under test back to 0.1.

This document is a test specification for **NCM iWSP GPT1 Tester**, not executed results. Official 0.1 chat, splice10, and weights must not be changed by these cases. Live `skill_chat.sh` generation has not been run yet on a machine with a full checkpoint; do not treat expected behavior as actual model output, token counts, or scores. Corresponds to merged [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19) (merge `1fc681e`, 2026-12-01 23:21 HKT) and [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22) (merge `2b4260e`, 2026-12-02 07:25 HKT).This file verifies that only one body, 1500 characters/UTF-8 cap, isolation of planner and generator are loaded, and skill text cannot be written into residual codes or weights.

## TC-043 Only one SKILL.md body is loaded after a hit
- Feature: body-loading-and-cap
- Preconditions: `--skills` enabled; skill library is the unit-test fixture `tests/fixtures/skills/` (`boil-egg`, `hk-clock`, `small-sum`), not the official 50-item pack. This case is a specification, not a previously run generation result.
- Input: User tip: `How do I boil an egg?`; Install read probe on `read_skill_body`.
- Expected skill loaded: boil-egg
- Expected behavior: Only read the body of `boil-egg`. The body must appear in the load result and must not contain `hk-clock` or `small-sum` body tags.
- Pass criteria: The detected read list is exactly `[boil-egg]`; loading body belongs only to this skill.

## TC-044 The official 50-item text UTF-8 length does not exceed 1500 and is not truncated when loading.
- Feature: body-loading-and-cap
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: After calculating the frontmatter for each `SKILL.md` of the official library, remove the text `len(body.encode("utf-8"))` with the newline at the beginning, and call `select_and_load` on a prompt that will hit (such as the official portable prompt of pdf).
- Expected skill loaded: pdf
- Expected behavior: The official package declares min 538, max 1498 UTF-8 bytes, cap 1500. `truncated` should be false when loading official items. The program's character cap is `MAX_SKILL_BODY_CHARS = 1500`; the planner's window of about 2048 tokens only accepts a capped text.
- Pass criteria: All 50 items are ≤1500 UTF-8 bytes; when loading `pdf`, `truncated is False`, and body is equal to the file body.

## TC-045 Body longer than 1500 characters will be truncated
- Feature: body-loading-and-cap
- Preconditions: `--skills` is enabled; the skills library is the temporary test directory described in this case (unofficial 50 items). Invalid libraries must fail before enabling generator checkpoint. This case is a specification.
- Input: The body of the temporary library skill `long-note` starts with `HEAD_SKILL`, is heavily padded in the middle, and ends with `TAIL_NOT_IN_CONTEXT`, with a total number of characters > 1500. User tip: `Show the long note` (trigger set to `long note`).
- Expected skill loaded: long-note
- Expected behavior: Load the result `truncated is True`, the text ends with the ellipse mark `…`, and the length is limited by cap (implemented to keep the first 1500 characters and add `\n…`).
- Pass criteria: `truncated is True`; the length does not exceed the cap rule; the end contains an omission mark.

## TC-046 Truncate to keep the beginning and not include the cut off end
- Feature: body-loading-and-cap
- Preconditions: `--skills` is enabled; the skills library is the temporary test directory described in this case (unofficial 50 items). Invalid libraries must fail before enabling generator checkpoint. This case is a specification.
- Input: Inherited TC-045's `long-note` library and prompt: `Show the long note`.
- Expected skill loaded: long-note
- Expected behavior: The load body must still contain `HEAD_SKILL` and must not contain `TAIL_NOT_IN_CONTEXT`.
- Pass criteria: The opening tag exists, the ending tag does not exist.

## TC-047 The capped text enters the planner prompt instead of the residual text
- Feature: body-loading-and-cap
- Preconditions: `--skills` enabled; skill library is the unit-test fixture `tests/fixtures/skills/` (`boil-egg`, `hk-clock`, `small-sum`), not the official 50-item pack. This case is a specification, not a previously run generation result.
- Input: After loading the skill with `How do I boil an egg?`, call `planner_messages`/`build_planner_prompt` and set skill_text to the body.
- Expected skill loaded: boil-egg
- Expected behavior: The planner prompt must contain `boil-egg` body (the body tag in the test fixture) and no other skill body. Skill literals are planner context and must not be written to residual VQ codes.
- Pass criteria: The planner prompt contains the body tag and no other skill tags; there is no writing of weights or residual.

## TC-048 512-token generator does not receive skill body
- Feature: body-loading-and-cap
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: User tip: `Walk me through how to merge pdf files and then ocr pdf the scanned pages.` Use the decode or thinking path with `--skills` turned on (if the checkpoint is not complete, only verify the assembled generator input contract/unit test equivalent).
- Expected skill loaded: pdf
- Expected behavior: The skill body can enter the planner prompt of about 2048-token, but the 512-token generator window must not be filled in the `SKILL.md` body. It can be seen that the reply string cannot copy the entire skill body into it.
- Pass criteria: In the assembly result, the generator input does not contain the skill body; the visible does not contain the body.

## TC-049 Skill text does not write frozen weight or generator SFT/LoRA
- Feature: body-loading-and-cap
- Preconditions: Check scripts, CLI, and settings in the package working directory; generator checkpoint does not need to be enabled. No modifications may be made to official 0.1 weights, splice10, or the library.
- Input: Check the `ncm_iwsp_gpt1/skills.py` source code and do a hash comparison of the test weight files before and after loading a skill (such as fixture `boil-egg`) (if the test uses temporary files to simulate generator weights).
- Expected skill loaded: none
- Expected behavior: Skill mods must not contain `write_weights`, `torch.save`, `.backward(` or `predict_level0 = True`. Loading skills must not overwrite frozen weights or generator SFT/LoRA.
- Pass criteria: The source code does not contain forbidden words; the weight hash remains unchanged.

## TC-050 No body is loaded on miss
- Feature: body-loading-and-cap
- Preconditions: `--skills` enabled; skill library is the unit-test fixture `tests/fixtures/skills/` (`boil-egg`, `hk-clock`, `small-sum`), not the official 50-item pack. This case is a specification, not a previously run generation result.
- Input: User tip: `Hello there`; call `select_and_load` after installing the probe for `read_skill_body`.
- Expected skill loaded: none
- Expected behavior: If there is no hit, no body will be read.
- Pass criteria: Returns `None`; the probe list is empty.

## TC-051 The official package body size falls within the recorded min/max interval
- Feature: body-loading-and-cap
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: Calculate the UTF-8 byte length for each text in `/workspace/ncm-n02-skills-migration/skills/` (or repo-root `skills/`) and compare it to `counts.txt`/manifest.
- Expected skill loaded: none
- Expected behavior: The minimum should be 538, the maximum should be 1498, all ≤1500. This case does not involve selection.
- Pass criteria: Statistics are consistent with manifest/counts, and all do not exceed cap.

## TC-052 planner extra puts skill in skill_text instead of composed_body
- Feature: body-loading-and-cap
- Preconditions: Both `--thinking` and `--skills` have been enabled; the skill library is `tests/fixtures/skills/`, which is not an official package. The selection should be made after the thinking path and concept stage are expanded. This case is a specification.
- Input: User tip: `What is 2 + 2?` (fixture will hit `small-sum`, thinking path may also route calculator). Check `planner_extra_from_turn`/`planner_extra_from_tool`.
- Expected skill loaded: small-sum
- Expected behavior: Skill text should appear in `skill_text`, may not be copied into `composed_body` or `evidence_text`, and may not appear in visible replies.
- Pass criteria: `skill_text` contains the body tag; `composed_body`, `evidence_text` and visible do not contain this tag.
