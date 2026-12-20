# Test case: discovery and frontmatter verification

> **System under test (from 2026-12-09): Model N 0.2.** When running this file, load Model N 0.2. Do not load the phase-3 tokenizer / prefix-head / dialogue generator, and do not treat the frozen Model N 0.2 dialogue path as the system under test.
>
> - tokenizer: `E:\Project\ncm-iwsp-gpt1-model-n-0.2-tokenizer\full-100k-fp32-finish\model-n-0.2-tokenizer\tokenizer_iwsp.pt` (SHA256 `d7b595b5eb9892e99a40cb6b52ffb25e47924b7f4cd34909d80e625ef105c339`)
> - prefix-head: `E:\Project\ncm-iwsp-gpt1-model-n-0.2-prefix-head\prefix_level0.pt` (step 20000, SHA256 `ec40be37e4abf6d8a06d7343a9a1b1c85b572943c61428027905acb75fca1eb4`)
> - generator: `E:\Project\ncm-iwsp-gpt1-model-n-0.2\latest.pt` (adopted, step 108000, SHA256 `5c839e5653621f052c7383495b85ffe200dc00f87aafd4cebec61256007b7c14`)
> - Infini (only when a case needs it): `E:\Project\ncm-iwsp-gpt1-model-n-0.2-infini\latest.pt` (step 30000)
>
> `configs/target_phase3.yaml` is only an architecture config filename, not phase-3 weights. Recorded splice7–10 or official 0.1 scores in these files are historical and must not be rewritten. Do not modify official 0.1, `official_chat.sh`, splice10, or the frozen weights themselves. If a case still requires `MODEL_NAME` to be `Model N 0.2`, or `__version__` to be `0.1.0`, that is a source-constant check, not a redirect of the system under test back to 0.1.

This document is a test specification for **NCM iWSP GPT1 Tester**, not executed results. Official 0.1 chat, splice10, and weights must not be changed by these cases. Live `skill_chat.sh` generation has not been run yet on a machine with a full checkpoint; do not treat expected behavior as actual model output, token counts, or scores. Corresponds to merged [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19) (merge `1fc681e`, 2026-12-01 23:21 HKT) and [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22) (merge `2b4260e`, 2026-12-02 07:25 HKT).This document verifies that only the frontmatter, official library metadata contract, and name/description/triggers/tool ​​rules are read during the discovery phase.

## TC-021 Index read-only frontmatter, do not load body
- Feature: discovery-and-frontmatter
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: Call `index_skills` on the official `skills/` and replace `read_skill_body` in tests with a probe that fails if called.
- Expected skill loaded: none
- Expected behavior: The discovery phase only scans the closing YAML frontmatter of each `SKILL.md` (and checks to confirm that the body is not empty, but does not leave the full text of the body for the selection result). The indexing process must not provide any skill body to the planner or generator.
- Pass criteria: The index successfully obtained 50 pieces of metadata; if the body detection is only for "loading the body as the selection result", it will not be triggered, or there will only be a non-null check without passing the body to the generator. The selection has not yet occurred, so the Expected skill is None.

## TC-022 The official library is indexed with 50 unique lowercase slugs and sorted by name
- Feature: discovery-and-frontmatter
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: Call `index_skills(Path("skills"))` and collect `name`.
- Expected skill loaded: none
- Expected behavior: There must be exactly 50 items, unique names, equal to the directory slug in which they are located, and sorted alphabetically. Must contain 9 portable slugs; `boil-egg`, `hk-clock`, `small-sum` of the test fixture must not be included.
- Pass criteria: Quantity, uniqueness, ordering and name/directory consistency all hold true.

## TC-023 Each copy of SKILL.md must have a closing --- YAML
- Feature: discovery-and-frontmatter
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: Read the beginning of each `skills/<slug>/SKILL.md` in the official library and separate it with frontmatter.
- Expected skill loaded: none
- Expected behavior: Each file must start with `---`, have a second `---` to close the frontmatter, and be followed by non-empty text. Those that are not closed shall not be regarded as legal libraries.
- Pass criteria: All 50 copies passed the closed frontmatter and non-empty body checks.

## TC-024 description is required
- Feature: discovery-and-frontmatter
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: Confirm that all 50 official items have non-empty `description`; also use a temporary library to write a `SKILL.md` that lacks `description` and call `index_skills`.
- Expected skill loaded: none
- Expected behavior: All official items have descriptions. Temporary libraries lacking description must fail with `SkillError` (description is required) before opening checkpoint.
- Pass criteria: The official library passes; the library index that lacks description fails.

## TC-025 triggers are optional; all 50 official items are available and there is no identical trigger string conflict.
- Feature: discovery-and-frontmatter
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: Collect the official list of 50 frontmatter `triggers` and check whether the string set has exactly the same trigger words across skills.
- Expected skill loaded: none
- Expected behavior: `triggers` can be omitted; if present it must be a list of strings. Migration records and unit testing requirements: There are no exact-string trigger conflicts between these 50 items. This fact should be restated and verified in this kit.
- Pass criteria: No two different skills share the same trigger string; each trigger is of legal length (no less than 3 characters).

## TC-026 tool can only have four allowed values; the official setting is only deep-research-protocol
- Feature: discovery-and-frontmatter
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: Read the `tool` field of the official 50 items.
- Expected skill loaded: none
- Expected behavior: `tool` can be omitted. If present, it can only be one of `web_search`, `fetch_url`, `calculator`, and `current_datetime`. In the official library, only `deep-research-protocol` is set with `tool: web_search`; the remaining 49 items (including all office/GUI skills) do not have a `tool` field. This tip does not replace tool routing.
- Pass criteria: Toolset ⊆ {None, web_search}; `web_search` only corresponds to `deep-research-protocol`; 49 items are None.

## TC-027 name must be a lowercase slug and match the directory name
- Feature: discovery-and-frontmatter
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: Check the official 50 `name ==` directory names and comply with the lowercase slug rules; use a temporary library to call the directory `pdf` but write the name as `PDF` or `other`.
- Expected skill loaded: none
- Expected behavior: All official items match. Otherwise `index_skills` must fail (name does not match or name must be a lowercase slug), and occurs before checkpointing.
- Pass criteria: The official library passes; the inconsistent temporary library index fails.

## TC-028 An empty body invalidates the library
- Feature: discovery-and-frontmatter
- Preconditions: `--skills` is enabled; the skills library is the temporary test directory described in this case (unofficial 50 items). Invalid libraries must fail before enabling generator checkpoint. This case is a specification.
- Input: To create a valid frontmatter in the temporary library but with no visible text after closing `---`, call `index_skills`.
- Expected skill loaded: none
- Expected behavior: Must fail with `SkillError` (empty body), empty skills must not be given to the selector or planner.
- Pass criteria: Indexing failed; no checkpoints were enabled.

## TC-029 The skill text is not sent to the generator during the discovery phase.
- Feature: discovery-and-frontmatter
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: Only execute `index_skills(official directory)`, do not call `select_and_load`, and do not start decode/thinking generation.
- Expected skill loaded: none
- Expected behavior: 512-Token generator MUST NOT receive any `SKILL.md` body. Found that only frontmatter is prepared for selection. `predict_level0` remains false.
- Pass criteria: No generation steps are called; no skill text enters the generator window.

## TC-030 Ignore hidden directories and __pycache__ when indexing
- Feature: discovery-and-frontmatter
- Preconditions: `--skills` is enabled; the skills library is the temporary test directory described in this case (unofficial 50 items). Invalid libraries must fail before enabling generator checkpoint. This case is a specification.
- Input: In a temporary library containing 1 additional valid skill, add `.hidden/SKILL.md` (which can be intentionally invalid) and `__pycache__/`. Call `index_skills`.
- Expected skill loaded: none
- Expected behavior: Directories whose names begin with `.` and `__pycache__` must be ignored. The entire library must not be invalidated because the hidden directory lacks a valid `SKILL.md`. Index results contain only visible legal skills.
- Pass criteria: Indexing was successful and did not contain names in hidden directories; invalid hidden files were not read as failure reasons.
