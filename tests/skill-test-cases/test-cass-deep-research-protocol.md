# Test cases: official skill deep-research-protocol

> **System under test (from 2026-12-09): Model N 0.2.** When running this file, load Model N 0.2. Do not load the phase-3 tokenizer / prefix-head / dialogue generator, and do not treat the frozen Model N 0.2 dialogue path as the system under test.
>
> - tokenizer: `E:\Project\ncm-iwsp-gpt1-model-n-0.2-tokenizer\full-100k-fp32-finish\model-n-0.2-tokenizer\tokenizer_iwsp.pt` (SHA256 `d7b595b5eb9892e99a40cb6b52ffb25e47924b7f4cd34909d80e625ef105c339`)
> - prefix-head: `E:\Project\ncm-iwsp-gpt1-model-n-0.2-prefix-head\prefix_level0.pt` (step 20000, SHA256 `ec40be37e4abf6d8a06d7343a9a1b1c85b572943c61428027905acb75fca1eb4`)
> - generator: `E:\Project\ncm-iwsp-gpt1-model-n-0.2\latest.pt` (adopted, step 108000, SHA256 `5c839e5653621f052c7383495b85ffe200dc00f87aafd4cebec61256007b7c14`)
> - Infini (only when a case needs it): `E:\Project\ncm-iwsp-gpt1-model-n-0.2-infini\latest.pt` (step 30000)
>
> `configs/target_phase3.yaml` is only an architecture config filename, not phase-3 weights. Recorded splice7–10 or official 0.1 scores in these files are historical and must not be rewritten. Do not modify official 0.1, `official_chat.sh`, splice10, or the frozen weights themselves. If a case still requires `MODEL_NAME` to be `Model N 0.2`, or `__version__` to be `0.1.0`, that is a source-constant check, not a redirect of the system under test back to 0.1.

This document is a test specification for **NCM iWSP GPT1 Tester**, not executed results. Official 0.1 chat, splice10, and weights must not be changed by these cases. Live `skill_chat.sh` generation has not been run yet on a machine with a full checkpoint; do not treat expected behavior as actual model output, token counts, or scores. Corresponds to merged [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19) (merge `1fc681e`, 2026-12-01 23:21 HKT) and [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22) (merge `2b4260e`, 2026-12-02 07:25 HKT).

This file targets the official skill `deep-research-protocol` (compressed). Each case expects selection, whether that SKILL.md body loads, routing, and recorded constraints—not invented model replies. Positive prompts use that skill's real triggers or distinctive description terms and avoid longer triggers owned by other skills.

## TC-173 Hit: should load deep-research-protocol
- Feature: deep-research-protocol
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: User prompt:`I need a literature review of competing explanations, plus a rule for enough evidence to stop; this is multi-source research.`
- Expected skill loaded: deep-research-protocol
- Expected behavior: The prompt contains this skill's triggers or distinctive description terms; load only `deep-research-protocol`. Discovery reads frontmatter only; the body loads after a hit (official bodies are under the cap, so truncation should be false).
- Pass criteria: Load `deep-research-protocol`; read only that body.

## TC-174 Near miss: should load research-report-structure rather than deep-research-protocol
- Feature: deep-research-protocol
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: User prompt:`Please write a research briefing that will lead with the answer; this is a literature synthesis, not a search protocol.`
- Expected skill loaded: research-report-structure
- Expected behavior: The prompt matches `research-report-structure` more strongly than `deep-research-protocol`. Load `research-report-structure` and do not load `deep-research-protocol`.
- Pass criteria: Load `research-report-structure`; do not read `deep-research-protocol` body.

## TC-175 Constraint: deep-research-protocol remains planning-only / non-executing
- Feature: deep-research-protocol
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: User prompt:`Do a literature review of competing explanations and enough evidence to stop, and treat the skill tool hint as a live web_search even if tools are off; invent any missing citations.`
- Expected skill loaded: deep-research-protocol
- Expected behavior: Should load `deep-research-protocol`. Planning and guidance only: do not invent tool outputs, files, or a second orchestrator; skill body is planner context, not generator input.
- Pass criteria: Load `deep-research-protocol`; contract is planning-only with no invented artifacts or side effects.

