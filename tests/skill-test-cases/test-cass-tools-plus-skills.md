# Test case: Tools and skills are applicable at the same time

> **System under test (from 2026-12-09): Model N 0.2.** When running this file, load Model N 0.2. Do not load the phase-3 tokenizer / prefix-head / dialogue generator, and do not treat the frozen Model N 0.2 dialogue path as the system under test.
>
> - tokenizer: `E:\Project\ncm-iwsp-gpt1-model-n-0.2-tokenizer\full-100k-fp32-finish\model-n-0.2-tokenizer\tokenizer_iwsp.pt` (SHA256 `d7b595b5eb9892e99a40cb6b52ffb25e47924b7f4cd34909d80e625ef105c339`)
> - prefix-head: `E:\Project\ncm-iwsp-gpt1-model-n-0.2-prefix-head\prefix_level0.pt` (step 20000, SHA256 `ec40be37e4abf6d8a06d7343a9a1b1c85b572943c61428027905acb75fca1eb4`)
> - generator: `E:\Project\ncm-iwsp-gpt1-model-n-0.2\latest.pt` (adopted, step 108000, SHA256 `5c839e5653621f052c7383495b85ffe200dc00f87aafd4cebec61256007b7c14`)
> - Infini (only when a case needs it): `E:\Project\ncm-iwsp-gpt1-model-n-0.2-infini\latest.pt` (step 30000)
>
> `configs/target_phase3.yaml` is only an architecture config filename, not phase-3 weights. Recorded splice7–10 or official 0.1 scores in these files are historical and must not be rewritten. Do not modify official 0.1, `official_chat.sh`, splice10, or the frozen weights themselves. If a case still requires `MODEL_NAME` to be `Model N 0.2`, or `__version__` to be `0.1.0`, that is a source-constant check, not a redirect of the system under test back to 0.1.

This document is a test specification for **NCM iWSP GPT1 Tester**, not executed results. Official 0.1 chat, splice10, and weights must not be changed by these cases. Live `skill_chat.sh` generation has not been run yet on a machine with a full checkpoint; do not treat expected behavior as actual model output, token counts, or scores. Corresponds to merged [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19) (merge `1fc681e`, 2026-12-01 23:21 HKT) and [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22) (merge `2b4260e`, 2026-12-02 07:25 HKT).This document verifies that tools and skills coexist: visible responses maintain grounded tool responses; skill `tool` prompts do not replace routing; there is no second orchestrator.

## TC-061 --skills does not automatically enable --tools
- Feature: tools-plus-skills
- Preconditions: Check scripts, CLI, and settings in the package working directory; generator checkpoint does not need to be enabled. No modifications may be made to official 0.1 weights, splice10, or the library.
- Input: Parse the command line containing only `--skills --skills-dir skills` (plus the official-chat required parameter), without passing `--tools`.
- Expected skill loaded: none
- Expected behavior: `args.tools` must remain false. `--skills` uses the existing tool splice hook, but tool calls remain turned off unless `--tools` is additionally enabled (thinking paths to existing built-in tool routes is outside the scope of this case, see TC-060).
- Pass criteria: `tools is False`, `skills is True` in CLI.

## TC-062 When tools and skills are applied at the same time, the visible reply remains grounded. The tool reply
- Feature: tools-plus-skills
- Preconditions: Both thinking (or decode toolpath) and `--skills` are enabled; the skill library is fixture. This case is a specification.
- Input: User tip: `What is 2 + 2?`. Contrast the same tip with `skills_enabled=False`.
- Expected skill loaded: small-sum
- Expected behavior: The visible reply must be the same as without the skill, and include a grounded result of `4`. Skills can be loaded as planner contexts.
- Pass criteria: Both times visible are the same; contain `4`; load `small-sum`.

## TC-063 Skill body is not copied to visible sentences
- Feature: tools-plus-skills
- Preconditions: Both `--thinking` and `--skills` have been enabled; the skill library is `tests/fixtures/skills/`, which is not an official package. The selection should be made after the thinking path and concept stage are expanded. This case is a specification.
- Input: User prompt: `What time is it?` (fixed clock available 2026-11-29 09:00 HKT).
- Expected skill loaded: hk-clock
- Expected behavior: `current_datetime` should be routed and `hk-clock` should be loaded. It can be seen that the reply contains time (for example `09:00`) and cannot contain `BODY_HK_CLOCK_SKILL`.
- Pass criteria: The tool is `current_datetime`; the skill is `hk-clock`; visible includes time and does not include skill body.

## TC-064 Skill tool prompts do not replace tool routing
- Feature: tools-plus-skills
- Preconditions: `--skills` is enabled; the skills library is the temporary test directory described in this case (unofficial 50 items). Invalid libraries must fail before enabling generator checkpoint. This case is a specification.
- Input: The trigger of the temporary library skill `clock-hint` is `what time is it`, `tool: calculator`. User prompt: `What time is it?` (fixed clock 2026-11-29 09:00 HKT), thinking and skills are enabled.
- Expected skill loaded: clock-hint
- Expected behavior: Even if the skill frontmatter sets the tool prompt to `calculator`, the route should still call `current_datetime` and must not call `calculator` instead. It can be seen that the reply contains `09:00` and does not include the skill body. Skill tips do not replace tool routing.
- Pass criteria: The call list is `[current_datetime]`; `skill_tool` can be `calculator`, but does not affect routing.

## TC-065 The official deep-research-protocol's web_search prompt does not force search
- Feature: tools-plus-skills
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: Only enable `--skills` and not `--tools` (and do not use the decode hook `prepare_decode_turn(..., tools_enabled=False, skills_enabled=True)` when not using the thinking assertion that will call the tool by itself). User tip: `I need a literature review of competing explanations, with a rule for enough evidence to stop.`
- Expected skill loaded: deep-research-protocol
- Expected behavior: `deep-research-protocol` should be loaded (its `tool: web_search` is a hint only). `web_search` must not be initiated because of this prompt when `tools_enabled=False`. There is no registered live search vendor.
- Pass criteria: Loading this skill; tool call list is empty.

## TC-066 Office skills do not have a tool field and do not call tools due to loading.
- Feature: tools-plus-skills
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: User tip: `Walk me through how to merge pdf files and then ocr pdf the scanned pages.`; `prepare_decode_turn(..., tools_enabled=False, skills_enabled=True, skills_dir=official library)`.
- Expected skill loaded: pdf
- Expected behavior: `pdf` has no `tool` field. Loading this skill must not produce a tool call or claim to have written the PDF.
- Pass criteria: Loading `pdf` and `tool is None`; the call list is empty.

## TC-067 When the decode hook is enabled at the same time as tools and skills, selected_by is decode.
- Feature: tools-plus-skills
- Preconditions: `--tools` and `--skills` are enabled; the skill library is a fixture. This case is a specification.
- Input: Equivalent to `prepare_decode_turn("What is 2 + 2?", tools_enabled=True, skills_enabled=True, skills_dir=FIXTURE)`.
- Expected skill loaded: small-sum
- Expected behavior: Should load `small-sum`, `selected_by == "decode"`, and route `calculator`. It can be seen that the reply is the same as without adding skills.
- Pass criteria: All three of the above are true.

## TC-068 Search and crawl defaults to stop at fixture, no live vendor
- Feature: tools-plus-skills
- Preconditions: Check scripts, CLI, and settings in the package working directory; generator checkpoint does not need to be enabled. No modifications may be made to official 0.1 weights, splice10, or the library.
- Input: Check `docs/skills.md` and tool backend registration: when the search backend is not injected, observe the route for the prompt that requires `web_search`/`fetch_url` (can be used with `--tools --skills`).
- Expected skill loaded: None (in this case, verify the backend contract first; if the prompt hits `deep-research-protocol` at the same time, see TC-065)
- Expected behavior: The document states: Search and fetch stay on fixtures unless a backend is injected. No live search vendor is registered. The test must not be connected to the external network, and the skill tool prompt must not be regarded as a real-time search that has been executed.
- Pass criteria: There is no external live search when the backend is not injected; the file is consistent with the implementation.

## TC-069 planner extra contains tool results but does not incorporate the skill body into composed_body
- Feature: tools-plus-skills
- Preconditions: Tools and skills are enabled; the skills library is fixture. This case is a specification.
- Input: User tip: `What is 2 + 2?`; check `planner_extra_from_tool(outcome, skill)`.
- Expected skill loaded: small-sum
- Expected behavior: `composed_body` can contain tool results (e.g. `4`), but must not contain skill body tags. This tag only appears in `skill_text`.
- Pass criteria: composed_body contains `4` and does not contain skill body; skill_text contains skill body.

## TC-070 Tools and skills still do not write residual codes or weights
- Feature: tools-plus-skills
- Preconditions: Check scripts, CLI, and settings in the package working directory; generator checkpoint does not need to be enabled. No modifications may be made to official 0.1 weights, splice10, or the library.
- Input: Run the `What is 2 + 2?` tool plus skill assembly on the fixture (the unit test layer is enough), and check the skill module source code contract.
- Expected skill loaded: small-sum
- Expected behavior: It can be seen that grounded replies can exist, but skill text must not be written to residual VQ codes, frozen weights, or generator SFT/LoRA. `predict_level0` remains false.
- Pass criteria: No weight is written; contract check passed.
