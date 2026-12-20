# Test case: thinking and skills are turned on at the same time

> **System under test (from 2026-12-09): Model N 0.2.** When running this file, load Model N 0.2. Do not load the phase-3 tokenizer / prefix-head / dialogue generator, and do not treat the frozen Model N 0.2 dialogue path as the system under test.
>
> - tokenizer: `E:\Project\ncm-iwsp-gpt1-model-n-0.2-tokenizer\full-100k-fp32-finish\model-n-0.2-tokenizer\tokenizer_iwsp.pt` (SHA256 `d7b595b5eb9892e99a40cb6b52ffb25e47924b7f4cd34909d80e625ef105c339`)
> - prefix-head: `E:\Project\ncm-iwsp-gpt1-model-n-0.2-prefix-head\prefix_level0.pt` (step 20000, SHA256 `ec40be37e4abf6d8a06d7343a9a1b1c85b572943c61428027905acb75fca1eb4`)
> - generator: `E:\Project\ncm-iwsp-gpt1-model-n-0.2\latest.pt` (adopted, step 108000, SHA256 `5c839e5653621f052c7383495b85ffe200dc00f87aafd4cebec61256007b7c14`)
> - Infini (only when a case needs it): `E:\Project\ncm-iwsp-gpt1-model-n-0.2-infini\latest.pt` (step 30000)
>
> `configs/target_phase3.yaml` is only an architecture config filename, not phase-3 weights. Recorded splice7–10 or official 0.1 scores in these files are historical and must not be rewritten. Do not modify official 0.1, `official_chat.sh`, splice10, or the frozen weights themselves. If a case still requires `MODEL_NAME` to be `Model N 0.2`, or `__version__` to be `0.1.0`, that is a source-constant check, not a redirect of the system under test back to 0.1.

This document is a test specification for **NCM iWSP GPT1 Tester**, not executed results. Official 0.1 chat, splice10, and weights must not be changed by these cases. Live `skill_chat.sh` generation has not been run yet on a machine with a full checkpoint; do not treat expected behavior as actual model output, token counts, or scores. Corresponds to merged [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19) (merge `1fc681e`, 2026-12-01 23:21 HKT) and [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22) (merge `2b4260e`, 2026-12-02 07:25 HKT).This document verifies that when `--thinking` and `--skills` are turned on at the same time, a skill is selected and loaded after the thinking path and concept are expanded; and that this combination is not the second orchestrator.

## TC-053 When thinking and skills are turned on at the same time, select in the thinking path
- Feature: thinking-plus-skills
- Preconditions: Both `--thinking` and `--skills` have been enabled; the skill library is `tests/fixtures/skills/`, which is not an official package. The selection should be made after the thinking path and concept stage are expanded. This case is a specification.
- Input: Equivalent to `run_thinking_turn("How do I boil an egg?", thinking_enabled=True, skills_enabled=True, skills_dir=FIXTURE)`, and detects `selected_by` of `select_and_load`.
- Expected skill loaded: boil-egg
- Expected behavior: Skills must be selected and loaded after the thinking path and concept stage are expanded. `selected_by` should be `thinking`, and there is a corresponding skill name in stages. There is no second set of orchestrators.
- Pass criteria: `selected_by == "thinking"`; `skill_name == "boil-egg"`; The detected selection source is thinking.

## TC-054 Official portable prompts to load the corresponding skills in the thinking path
- Feature: thinking-plus-skills
- Preconditions: Both `--thinking` and `--skills` enabled; skill library is the official repo-root `skills/` (50 items). Selection should run after the thinking path expands the concept stage. This case is a specification, not a previously run generation result.
- Input: User tip: `Walk me through this unfamiliar situation that has no playbook.`
- Expected skill loaded: unknown-situation-handler
- Expected behavior: The thinking path should only load `unknown-situation-handler`. `turn.skill_body` is equal to the `SKILL.md` body, and stages record the skill.
- Pass criteria: The loading name is correct; only the body is read; the stages contain the slug.

## TC-055 thinking Visible reply does not contain skill text
- Feature: thinking-plus-skills
- Preconditions: Both `--thinking` and `--skills` have been enabled; the skill library is `tests/fixtures/skills/`, which is not an official package. The selection should be made after the thinking path and concept stage are expanded. This case is a specification.
- Input: User tip: `How do I boil an egg?`
- Expected skill loaded: boil-egg
- Expected behavior: The skill body is the planner context and must not appear in `turn.visible`.
- Pass criteria: `BODY_BOIL_EGG_SKILL` (or equivalent body tag) is in `skill_body`, not visible.

## TC-056 If thinking is on but skills is off, no skills are selected.
- Feature: thinking-plus-skills
- Preconditions: Only enabled with `--thinking`, `skills_enabled=False`, even if `skills_dir` is passed in. This case is a specification.
- Input: User tip: `How do I boil an egg?`
- Expected skill loaded: none
- Expected behavior: Skill selection must not be called, `skill_name` is empty, `skill_body` is empty.
- Pass criteria: No skills are loaded; the selection function is not called.

## TC-057 When skills is enabled but thinking is disabled, the decode hook is used instead.
- Feature: thinking-plus-skills
- Preconditions: Enabled `--skills`, `thinking_enabled=False`; skill library is fixture. This case is a specification.
- Input: Equivalent to `prepare_decode_turn("How do I boil an egg?", tools_enabled=False, skills_enabled=True, skills_dir=FIXTURE)`. Also use `run_thinking_turn(..., thinking_enabled=False, skills_enabled=True)` for comparison.
- Expected skill loaded: boil-egg
- Expected behavior: `run_thinking_turn` should not select skills via the thinking path when thinking is turned off (`skill_name` is empty). The decode hook `prepare_decode_turn` should load `boil-egg` with `selected_by == "decode"`. `--skills` without `--thinking` uses the existing tool splice hook.
- Pass criteria: run_thinking_turn with thinking turned off does not load the skill; prepare_decode_turn loads `boil-egg` and selected_by is decode.

## TC-058 Greetings still do not load skills when adding skills to thinking
- Feature: thinking-plus-skills
- Preconditions: Both `--thinking` and `--skills` have been enabled; the skill library is `tests/fixtures/skills/`, which is not an official package. The selection should be made after the thinking path and concept stage are expanded. This case is a specification.
- Input: User prompt: `Hello`
- Expected skill loaded: none
- Expected behavior: The greeting stop condition takes effect before the skill body is read. Even if skills and thinking are both on, the frontmatter/body cannot be called to select or read.
- Pass criteria: `skill_name` is empty; `skill_body` is empty; the visible reply is `Hello.`; the selection/read probe is empty.

## TC-059 When turned on at the same time, it is not the second set of orchestrator.
- Feature: thinking-plus-skills
- Preconditions: Both `--thinking` and `--skills` enabled; skill library is the official repo-root `skills/` (50 items). Selection should run after the thinking path expands the concept stage. This case is a specification, not a previously run generation result.
- Input: User tip: `Walk me through how to merge pdf files and then ocr pdf the scanned pages.`
- Expected skill loaded: pdf
- Expected behavior: Only existing thinking/tool ​​splices are allowed. The loaded skill is only a body in the planner context and must not start another command loop or override `predict_level0`.
- Pass criteria: Loading `pdf`; no additional orchestrator; `predict_level0` remains false.

## TC-060 After loading the skill in the thinking path, you can still use the tool according to the existing rules, and the visible reply remains grounded.
- Feature: thinking-plus-skills
- Preconditions: Both `--thinking` and `--skills` have been enabled; the skill library is `tests/fixtures/skills/`, which is not an official package. The selection should be made after the thinking path and concept stage are expanded. This case is a specification.
- Input: User tip: `What is 2 + 2?`
- Expected skill loaded: small-sum
- Expected behavior: The thinking path is still routable to the `calculator` for this prompt. The skill `small-sum` can be loaded at the same time, but the visible response must be the same as the grounded tool response without adding the skill, and include the calculated result `4`. Skill body must not appear in visible sentences.
- Pass criteria: Tool call is `calculator`; loads `small-sum`; visible is the same as skills off and contains `4`; visible does not include the skill body.
