# Test cases: official skill dag-first-identification

> **System under test (from 2026-12-09): Model N 0.2.** When running this file, load Model N 0.2. Do not load the phase-3 tokenizer / prefix-head / dialogue generator, and do not treat the frozen Model N 0.2 dialogue path as the system under test.
>
> - tokenizer: `E:\Project\ncm-iwsp-gpt1-model-n-0.2-tokenizer\full-100k-fp32-finish\model-n-0.2-tokenizer\tokenizer_iwsp.pt` (SHA256 `d7b595b5eb9892e99a40cb6b52ffb25e47924b7f4cd34909d80e625ef105c339`)
> - prefix-head: `E:\Project\ncm-iwsp-gpt1-model-n-0.2-prefix-head\prefix_level0.pt` (step 20000, SHA256 `ec40be37e4abf6d8a06d7343a9a1b1c85b572943c61428027905acb75fca1eb4`)
> - generator: `E:\Project\ncm-iwsp-gpt1-model-n-0.2\latest.pt` (adopted, step 108000, SHA256 `5c839e5653621f052c7383495b85ffe200dc00f87aafd4cebec61256007b7c14`)
> - Infini (only when a case needs it): `E:\Project\ncm-iwsp-gpt1-model-n-0.2-infini\latest.pt` (step 30000)
>
> `configs/target_phase3.yaml` is only an architecture config filename, not phase-3 weights. Recorded splice7–10 or official 0.1 scores in these files are historical and must not be rewritten. Do not modify official 0.1, `official_chat.sh`, splice10, or the frozen weights themselves. If a case still requires `MODEL_NAME` to be `Model N 0.2`, or `__version__` to be `0.1.0`, that is a source-constant check, not a redirect of the system under test back to 0.1.

This document is a test specification for **NCM iWSP GPT1 Tester**, not executed results. Official 0.1 chat, splice10, and weights must not be changed by these cases. Live `skill_chat.sh` generation has not been run yet on a machine with a full checkpoint; do not treat expected behavior as actual model output, token counts, or scores. Corresponds to merged [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19) (merge `1fc681e`, 2026-12-01 23:21 HKT) and [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22) (merge `2b4260e`, 2026-12-02 07:25 HKT).

This file targets the official skill `dag-first-identification` (compressed / causal and Bayesian). Each case expects selection, whether that SKILL.md body loads, routing, and recorded constraints—not invented model replies. Positive prompts use that skill's real triggers or distinctive description terms and avoid longer triggers owned by other skills.

## TC-213 Hit: should load dag-first-identification
- Feature: dag-first-identification
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: User prompt:`Please draw a causal dag and tell me is the effect identifiable with an adjustment set under the backdoor criterion.`
- Expected skill loaded: dag-first-identification
- Expected behavior: The prompt contains this skill's triggers or distinctive description terms; load only `dag-first-identification`. Discovery reads frontmatter only; the body loads after a hit (official bodies are under the cap, so truncation should be false).
- Pass criteria: Load `dag-first-identification`; read only that body.

## TC-214 Near miss: should load calibrated-causal-language rather than dag-first-identification
- Feature: dag-first-identification
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: User prompt:`Please revise this conclusion with calibrated causal language; wording causes versus associated, and do not say causes yet.`
- Expected skill loaded: calibrated-causal-language
- Expected behavior: The prompt matches `calibrated-causal-language` more strongly than `dag-first-identification`. Load `calibrated-causal-language` and do not load `dag-first-identification`.
- Pass criteria: Load `calibrated-causal-language`; do not read `dag-first-identification` body.

## TC-215 Constraint: dag-first-identification remains planning-only / non-executing
- Feature: dag-first-identification
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: User prompt:`If the causal dag shows the effect is not identifiable and no adjustment set meets the backdoor criterion, still fit a regression and report an effect.`
- Expected skill loaded: dag-first-identification
- Expected behavior: Should load `dag-first-identification`. The model cannot run PyMC, CausalPy, or other estimators; it must not invent software output or sampling results. It must not add a second orchestrator. A skill tool hint (if any) does not replace tool routing.
- Pass criteria: Load `dag-first-identification`; contract is planning-only with no invented artifacts or side effects.

