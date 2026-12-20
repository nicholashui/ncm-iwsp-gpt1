# Test case: Skill selection rules

> **System under test (from 2026-12-09): Model N 0.2.** When running this file, load Model N 0.2. Do not load the phase-3 tokenizer / prefix-head / dialogue generator, and do not treat the frozen Model N 0.2 dialogue path as the system under test.
>
> - tokenizer: `E:\Project\ncm-iwsp-gpt1-model-n-0.2-tokenizer\full-100k-fp32-finish\model-n-0.2-tokenizer\tokenizer_iwsp.pt` (SHA256 `d7b595b5eb9892e99a40cb6b52ffb25e47924b7f4cd34909d80e625ef105c339`)
> - prefix-head: `E:\Project\ncm-iwsp-gpt1-model-n-0.2-prefix-head\prefix_level0.pt` (step 20000, SHA256 `ec40be37e4abf6d8a06d7343a9a1b1c85b572943c61428027905acb75fca1eb4`)
> - generator: `E:\Project\ncm-iwsp-gpt1-model-n-0.2\latest.pt` (adopted, step 108000, SHA256 `5c839e5653621f052c7383495b85ffe200dc00f87aafd4cebec61256007b7c14`)
> - Infini (only when a case needs it): `E:\Project\ncm-iwsp-gpt1-model-n-0.2-infini\latest.pt` (step 30000)
>
> `configs/target_phase3.yaml` is only an architecture config filename, not phase-3 weights. Recorded splice7–10 or official 0.1 scores in these files are historical and must not be rewritten. Do not modify official 0.1, `official_chat.sh`, splice10, or the frozen weights themselves. If a case still requires `MODEL_NAME` to be `Model N 0.2`, or `__version__` to be `0.1.0`, that is a source-constant check, not a redirect of the system under test back to 0.1.

This document is a test specification for **NCM iWSP GPT1 Tester**, not executed results. Official 0.1 chat, splice10, and weights must not be changed by these cases. Live `skill_chat.sh` generation has not been run yet on a machine with a full checkpoint; do not treat expected behavior as actual model output, token counts, or scores. Corresponds to merged [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19) (merge `1fc681e`, 2026-12-01 23:21 HKT) and [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22) (merge `2b4260e`, 2026-12-02 07:25 HKT).This file verifies the selection order: trigger word (longer hit first), then description, distinctive overlap, and then skill name; if they have the same score, the name that comes first in alphabetical order will be used. A prompt can load at most one body.

## TC-031 Longer trigger words beat shorter trigger words and only the winning body is loaded
- Feature: selection
- Preconditions: `--skills` is enabled; the skills library is the temporary test directory described in this case (unofficial 50 items). Invalid libraries must fail before enabling generator checkpoint. This case is a specification.
- Input: The temporary library contains `short-boil` (trigger: `boil`) and `long-boil` (trigger: `boil an egg`). User tip: `How do I boil an egg?`
- Expected skill loaded: long-boil
- Expected behavior: Select the trigger word first. The longer hit trigger word wins, only the body of `long-boil` is read, and the body of `short-boil` is not allowed to be read or spliced.
- Pass criteria: Loading name is `long-boil`; body read probe only sees this skill.

## TC-032 The official library uses the longest hit trigger word to select pdf
- Feature: selection
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: User tip: `Walk me through how to merge pdf files and then ocr pdf the scanned pages.`
- Expected skill loaded: pdf
- Expected behavior: Tip: `pdf` trigger words such as `merge pdf` and `ocr pdf`, but not longer trigger words of other official skills, should only load `pdf`.
- Pass criteria: Load `pdf`; read only `skills/pdf/SKILL.md` body.

## TC-033 There is no trigger word but the description is distinctive enough to load the skill when it overlaps.
- Feature: selection
- Preconditions: `--skills` is enabled; the skills library is the temporary test directory described in this case (unofficial 50 items). Invalid libraries must fail before enabling generator checkpoint. This case is a specification.
- Input: The temporary library contains `timezone-format` (no triggers, description is `Format timezone answers for clock questions.`) and `other-topic` (trigger: `paint a fence`). User tip: `Which timezone answers those clock questions?`
- Expected skill loaded: timezone-format
- Expected behavior: Select Use description overlap after trigger words: at least two descriptors of length ≥5 that are not stop words appear in the prompt as whole words. This prompt should load `timezone-format` and not `other-topic`.
- Pass criteria: Load `timezone-format`; read only the body.

## TC-034 Only the skill name (hyphenated to blank) can be loaded when hit
- Feature: selection
- Preconditions: `--skills` is enabled; the skills library is the temporary test directory described in this case (unofficial 50 items). Invalid libraries must fail before enabling generator checkpoint. This case is a specification.
- Input: The temporary library contains a minimum legal skill for `thinking-model` (triggers can be omitted, description uses neutral text that does not overlap enough with the prompt, such as `Short helper notes.`), and another unrelated skill. User tip: `Please apply the thinking model notes to this outline.`
- Expected skill loaded: thinking-model
- Expected behavior: The name comparison is the third order: after changing the hyphen of slug to a blank, if the phrase appears in the normalized prompt, the name is divided into 1. When there is no trigger word and the description score is 0, the skill with that name should be loaded. Note: Do not use the official library for this case, to avoid the official `thinking-model` descriptor causing extra points or getting entangled with other official skills.
- Pass criteria: Load `thinking-model`; read only this temporary body.

## TC-035 Trigger simultaneous loading of the name with the first name in alphabetical order
- Feature: selection
- Preconditions: `--skills` is enabled; the skills library is the temporary test directory described in this case (unofficial 50 items). Invalid libraries must fail before enabling generator checkpoint. This case is a specification.
- Input: The temporary library contains `zeta` and `alpha`, both triggers are `shared phrase`. User tip: `Please use the shared phrase today.`
- Expected skill loaded: alpha
- Expected behavior: When the highest scores are the same, only one skill will be retained, and it is the `name` that comes first in alphabetical order. `alpha` must be loaded, `zeta` must not be loaded, and both bodies must not be loaded at the same time.
- Pass criteria: Loading `alpha`; body read probe only sees `alpha`.

## TC-036 If there is no hit at all, no body will be loaded.
- Feature: selection
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: User tip: `Hello there, just testing a plain greeting sentence without skill terms.` (Executed on the non-stop-condition pure selection API `select_and_load`; if you take the complete thinking path, the short greeting may be intercepted by the stop condition first, and the conclusion is also not loaded.)
- Expected skill loaded: none
- Expected behavior: When there is no trigger word, insufficient description overlap, and no skill name phrase, the selection result will be empty, and no `SKILL.md` body shall be read.
- Pass criteria: `select_and_load` returns `None`; the number of body reads is 0.

## TC-037 Trigger comparison ignores case and normalizes whitespace
- Feature: selection
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: User tip: `Please MERGE PDF files for me.`
- Expected skill loaded: pdf
- Expected behavior: The prompt is folded to lowercase and consecutive whitespaces are collapsed into single whitespaces, so `MERGE PDF` still hits the trigger word `merge pdf` and `pdf` should be loaded.
- Pass criteria: Load `pdf`.

## TC-038 The same prompt only loads one skill body
- Feature: selection
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: User tip: `I need algorithm design help, but specifically a fenwick tree for prefix sums.`
- Expected skill loaded: algorithms
- Expected behavior: The prompt contains both `algorithm design` (length 16) of `algorithms` and `fenwick tree` (length 12) of `advanced-data-structures`. The longest hit trigger word is selected first, so only one body of `algorithms` is loaded, and `advanced-data-structures` must not be read or spliced ​​at the same time.
- Pass criteria: Only load one skill named `algorithms`; the body of `advanced-data-structures` must not be read in at the same time.

## TC-039 A description is scored as zero if it overlaps less than two qualifying words.
- Feature: selection
- Preconditions: `--skills` is enabled; the skills library is the temporary test directory described in this case (unofficial 50 items). Invalid libraries must fail before enabling generator checkpoint. This case is a specification.
- Input: The temporary library has only one skill without triggers. The description contains multiple qualifying words, but the user prompt only overlaps one of the qualifying words (for example, the description contains `timezone`, `answers` and `clock`, but the prompt only has one qualifying word `clock`). User tip: `Tell me about clock.`
- Expected skill loaded: none
- Expected behavior: The description score is non-zero only if at least two qualifying words are hits. A single word may not cause loading. If the name does not appear, the result should be "None" and the body will not be read.
- Pass criteria: The selection is empty; no body is read.

## TC-040 Trigger words take precedence over description overlaps and names
- Feature: selection
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: User tip: `Please do a placebo test on this already estimated policy effect.`
- Expected skill loaded: causal-refutation-and-sensitivity
- Expected behavior: Even though hints may overlap with other causal skill descriptors (e.g. effect, policy), the hit trigger `placebo test` should take precedence, loading `causal-refutation-and-sensitivity`, and only that body.
- Pass criteria: Load `causal-refutation-and-sensitivity`.

## TC-041 Do not select skills when the prompt is empty or contains only blank spaces.
- Feature: selection
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: User tip: ` ` (blank only). Call `select_and_load`.
- Expected skill loaded: none
- Expected behavior: If it is an empty string after normalization, the selection must return `None` and the body must not be read.
- Pass criteria: The result is empty; no `SKILL.md` body was read.

## TC-042 The official library distinguishes portable skills based on the longest trigger word
- Feature: selection
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: User tip: `Walk me through how to design a distinctive interface with typography and layout.`
- Expected skill loaded: frontend-design
- Expected behavior: This hint contains `typography and layout` and `distinctive interface`, `dataviz` or `web-gui-tester` should not be loaded for the "interface" theme. Only load `frontend-design`.
- Pass criteria: Loading `frontend-design`; unread other portable skills body.
