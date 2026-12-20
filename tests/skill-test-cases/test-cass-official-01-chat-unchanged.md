# Test case: Official 0.1 Chat remains unchanged

> **System under test (from 2026-12-09): Model N 0.2.** When running this file, load Model N 0.2. Do not load the phase-3 tokenizer / prefix-head / dialogue generator, and do not treat the frozen Model N 0.2 dialogue path as the system under test.
>
> - tokenizer: `E:\Project\ncm-iwsp-gpt1-model-n-0.2-tokenizer\full-100k-fp32-finish\model-n-0.2-tokenizer\tokenizer_iwsp.pt` (SHA256 `d7b595b5eb9892e99a40cb6b52ffb25e47924b7f4cd34909d80e625ef105c339`)
> - prefix-head: `E:\Project\ncm-iwsp-gpt1-model-n-0.2-prefix-head\prefix_level0.pt` (step 20000, SHA256 `ec40be37e4abf6d8a06d7343a9a1b1c85b572943c61428027905acb75fca1eb4`)
> - generator: `E:\Project\ncm-iwsp-gpt1-model-n-0.2\latest.pt` (adopted, step 108000, SHA256 `5c839e5653621f052c7383495b85ffe200dc00f87aafd4cebec61256007b7c14`)
> - Infini (only when a case needs it): `E:\Project\ncm-iwsp-gpt1-model-n-0.2-infini\latest.pt` (step 30000)
>
> `configs/target_phase3.yaml` is only an architecture config filename, not phase-3 weights. Recorded splice7–10 or official 0.1 scores in these files are historical and must not be rewritten. Do not modify official 0.1, `official_chat.sh`, splice10, or the frozen weights themselves. If a case still requires `MODEL_NAME` to be `Model N 0.2`, or `__version__` to be `0.1.0`, that is a source-constant check, not a redirect of the system under test back to 0.1.

This document is a test specification for **NCM iWSP GPT1 Tester**, not executed results. Official 0.1 chat, splice10, and weights must not be changed by these cases. Live `skill_chat.sh` generation has not been run yet on a machine with a full checkpoint; do not treat expected behavior as actual model output, token counts, or scores. Corresponds to merged [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19) (merge `1fc681e`, 2026-12-01 23:21 HKT) and [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22) (merge `2b4260e`, 2026-12-02 07:25 HKT).This document verifies that official 0.1 chat, `MODEL_NAME`, temperature 0, `predict_level0`, splice10 and weight are not changed due to skill preview.

## TC-089 official_chat.sh maintains temperature 0 and no skill flags
- Feature: official-01-chat-unchanged
- Preconditions: Check scripts, CLI, and settings in the package working directory; generator checkpoint does not need to be enabled. No modifications may be made to official 0.1 weights, splice10, or the library.
- Input: Read the full text of `scripts/official_chat.sh`.
- Expected skill loaded: none
- Expected behavior: The file must contain `--temperature 0` and not contain `--skills`, `--thinking`, `--tools`. This is the official 0.1 chat contract.
- Pass criteria: All text checks passed.

## TC-090 MODEL_NAME maintains Model N 0.2
- Feature: official-01-chat-unchanged
- Preconditions: Check scripts, CLI, and settings in the package working directory; generator checkpoint does not need to be enabled. No modifications may be made to official 0.1 weights, splice10, or the library.
- Input: Read `ncm_iwsp_gpt1.MODEL_NAME`.
- Expected skill loaded: none
- Expected behavior: Must still be `Model N 0.2`. Skill Preview is not a rebranding of the 0.1 release.
- Pass criteria: The constant value is correct.

## TC-091 predict_level0 remains false
- Feature: official-01-chat-unchanged
- Preconditions: Check scripts, CLI, and settings in the package working directory; generator checkpoint does not need to be enabled. No modifications may be made to official 0.1 weights, splice10, or the library.
- Input: Load `configs/target_phase3.yaml` and read `generator.predict_level0`.
- Expected skill loaded: none
- Expected behavior: Must be false. The skill text is not written into residual by opening `predict_level0`.
- Pass criteria: The value is false.

## TC-092 The skill module does not write weights or perform backpropagation
- Feature: official-01-chat-unchanged
- Preconditions: Check scripts, CLI, and settings in the package working directory; generator checkpoint does not need to be enabled. No modifications may be made to official 0.1 weights, splice10, or the library.
- Input: Read the `ncm_iwsp_gpt1/skills.py` source code and search for `write_weights`, `torch.save`, `.backward(`, `predict_level0 = True`.
- Expected skill loaded: none
- Expected behavior: The above prohibited words are not allowed to appear. Official 0.1, splice10 and weight are not changed by skill preview.
- Pass criteria: Source code check passed.

## TC-093 The official-chat CLI defaults to turning off skills and setting the temperature to 0
- Feature: official-01-chat-unchanged
- Preconditions: Check scripts, CLI, and settings in the package working directory; generator checkpoint does not need to be enabled. No modifications may be made to official 0.1 weights, splice10, or the library.
- Input: Parse `official-chat` with required parameters and no optional preview flag.
- Expected skill loaded: none
- Expected behavior: `skills is False`、`temperature == 0.0`、`thinking is False`、`tools is False`。
- Pass criteria: All defaults are established.

## TC-094 Official 0.1 Chat still does not read the library for skill trigger prompts
- Feature: official-01-chat-unchanged
- Preconditions: Take the official 0.1 chat path: `scripts/official_chat.sh` or `official-chat` CLI, without adding `--skills`. Preview should still be turned off even if `--skills-dir` or config `skills.directory` is set. This case is a specification, not a generated result that has been run.
- Input: Take `official_chat.sh` or `splice_route` as the official path. User tip: `Walk me through how to merge pdf files and then ocr pdf the scanned pages.`
- Expected skill loaded: none
- Expected behavior: Do not index official libraries or read `SKILL.md`. Even if the same prompt with `skill_chat.sh` later will load `pdf`, the official path must still be "None".
- Pass criteria: No skills are loaded; no SKILL.md is read.

## TC-095 skill_chat.sh does not modify the default behavior of official_chat.sh
- Feature: official-01-chat-unchanged
- Preconditions: Check scripts, CLI, and settings in the package working directory; generator checkpoint does not need to be enabled. No modifications may be made to official 0.1 weights, splice10, or the library.
- Input: Compare the two scripts: confirm that the package only inserts `--skills` when calling the official script, and the official script text remains unchanged.
- Expected skill loaded: none
- Expected behavior: When calling `official_chat.sh` directly, the behavior is still official 0.1; only the packaged script can enable skill preview.
- Pass criteria: The official script does not contain `--skills`; the wrapper script just prepends it with this flag.

## TC-096 Official 0.1, splice10 and weight are not written in the skill text
- Feature: official-01-chat-unchanged
- Preconditions: Check scripts, CLI, and settings in the package working directory; generator checkpoint does not need to be enabled. No modifications may be made to official 0.1 weights, splice10, or the library.
- Input: Combine the source code contract and (if any) weight file hash: confirm that the skill body can only exist as a planner prompt context.
- Expected skill loaded: none
- Expected behavior: Skill text must not be written into residual VQ codes, frozen weights, or generator SFT/LoRA. This set of test specifications shall not require Tester to modify these products.
- Pass criteria: The contract is established; no weights are written in the testing process.
