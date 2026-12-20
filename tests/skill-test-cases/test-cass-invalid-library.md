# Test case: Invalid skill library

> **System under test (from 2026-12-09): Model N 0.2.** When running this file, load Model N 0.2. Do not load the phase-3 tokenizer / prefix-head / dialogue generator, and do not treat the frozen Model N 0.2 dialogue path as the system under test.
>
> - tokenizer: `E:\Project\ncm-iwsp-gpt1-model-n-0.2-tokenizer\full-100k-fp32-finish\model-n-0.2-tokenizer\tokenizer_iwsp.pt` (SHA256 `d7b595b5eb9892e99a40cb6b52ffb25e47924b7f4cd34909d80e625ef105c339`)
> - prefix-head: `E:\Project\ncm-iwsp-gpt1-model-n-0.2-prefix-head\prefix_level0.pt` (step 20000, SHA256 `ec40be37e4abf6d8a06d7343a9a1b1c85b572943c61428027905acb75fca1eb4`)
> - generator: `E:\Project\ncm-iwsp-gpt1-model-n-0.2\latest.pt` (adopted, step 108000, SHA256 `5c839e5653621f052c7383495b85ffe200dc00f87aafd4cebec61256007b7c14`)
> - Infini (only when a case needs it): `E:\Project\ncm-iwsp-gpt1-model-n-0.2-infini\latest.pt` (step 30000)
>
> `configs/target_phase3.yaml` is only an architecture config filename, not phase-3 weights. Recorded splice7–10 or official 0.1 scores in these files are historical and must not be rewritten. Do not modify official 0.1, `official_chat.sh`, splice10, or the frozen weights themselves. If a case still requires `MODEL_NAME` to be `Model N 0.2`, or `__version__` to be `0.1.0`, that is a source-constant check, not a redirect of the system under test back to 0.1.

This document is a test specification for **NCM iWSP GPT1 Tester**, not executed results. Official 0.1 chat, splice10, and weights must not be changed by these cases. Live `skill_chat.sh` generation has not been run yet on a machine with a full checkpoint; do not treat expected behavior as actual model output, token counts, or scores. Corresponds to merged [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19) (merge `1fc681e`, 2026-12-01 23:21 HKT) and [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22) (merge `2b4260e`, 2026-12-02 07:25 HKT).This document verifies that missing directories, missing SKILL.md, bad frontmatter, illegal tools, non-UTF-8, duplicate names, etc. must fail before turning on generator checkpoint; hidden directories are ignored.

## TC-079 If the skill directory does not exist, it will fail before opening checkpoint.
- Feature: invalid-library
- Preconditions: `--skills` is enabled; the skills library is the temporary test directory described in this case (unofficial 50 items). Invalid libraries must fail before enabling generator checkpoint. This case is a specification.
- Input: Equivalent to `execute(parser.parse_args(REQUIRED + ["--skills", "--skills-dir", str(missing_dir)]))`, and replaces `load_planner` with a probe that fails if called.
- Expected skill loaded: none
- Expected behavior: Exit code 2 must be returned, and the planner must not be loaded or generator checkpoint enabled.
- Pass criteria: Exit code 2; planner probe not called.

## TC-080 Fails if the directory exists without any SKILL.md
- Feature: invalid-library
- Preconditions: `--skills` is enabled; the skills library is the temporary test directory described in this case (unofficial 50 items). Invalid libraries must fail before enabling generator checkpoint. This case is a specification.
- Input: Create an empty directory (without root or subdirectory `SKILL.md`), point `--skills --skills-dir` to it and execute.
- Expected skill loaded: none
- Expected behavior: The failure must be due to an invalid skills directory (skills directory has no SKILL.md), which occurs before opening checkpoint and exits with code 2.
- Pass criteria: Exit code 2; generator checkpoint is not enabled.

## TC-081 Fails if SKILL.md is missing from the subdirectory
- Feature: invalid-library
- Preconditions: `--skills` is enabled; the skills library is the temporary test directory described in this case (unofficial 50 items). Invalid libraries must fail before enabling generator checkpoint. This case is a specification.
- Input: The temporary library contains legal skills `ok/`, and there is a subdirectory `broken/` without `SKILL.md`. Execute indexing or start with `--skills`.
- Expected skill loaded: none
- Expected behavior: It must fail (missing SKILL.md), and it must not continue to generate after indexing only part of the skills.
- Pass criteria: Index or execute failed; exit code 2 (if executing); checkpoint is not opened.

## TC-082 Fail if frontmatter is not closed or missing
- Feature: invalid-library
- Preconditions: `--skills` is enabled; the skills library is the temporary test directory described in this case (unofficial 50 items). Invalid libraries must fail before enabling generator checkpoint. This case is a specification.
- Input: The content of the subdirectory `nope/SKILL.md` is `not a skill\n` (not closed `---`). `--skills --skills-dir` points to this library and `execute`.
- Expected skill loaded: none
- Expected behavior: Must fail before opening checkpoint with exit code 2.
- Pass criteria: Exit code 2; planner/generator probe not called.

## TC-083 If name does not match the directory, it will fail.
- Feature: invalid-library
- Preconditions: `--skills` is enabled; the skills library is the temporary test directory described in this case (unofficial 50 items). Invalid libraries must fail before enabling generator checkpoint. This case is a specification.
- Input: The directory name is `one-name`, frontmatter's `name: other-name`, and the other fields are legal. Call `index_skills`.
- Expected skill loaded: none
- Expected behavior: `SkillError` (name does not match the directory) must be thrown, and checkpoint must not be enabled.
- Pass criteria: Indexing failed; no build step.

## TC-084 Fails with illegal tool value
- Feature: invalid-library
- Preconditions: `--skills` is enabled; the skills library is the temporary test directory described in this case (unofficial 50 items). Invalid libraries must fail before enabling generator checkpoint. This case is a specification.
- Input: Temporary skill setting `tool: shell` (or any value not in the allowed list). Call `index_skills`.
- Expected skill loaded: none
- Expected behavior: Must throw `SkillError` (unknown tool). The only allowed values ​​are `web_search`, `fetch_url`, `calculator`, `current_datetime`.
- Pass criteria: Indexing failed; checkpoint was not opened.

## TC-085 SKILL.md that is not UTF-8 fails
- Feature: invalid-library
- Preconditions: `--skills` is enabled; the skills library is the temporary test directory described in this case (unofficial 50 items). Invalid libraries must fail before enabling generator checkpoint. This case is a specification.
- Input: The temporary `SKILL.md` writes bytes that cannot be decoded in UTF-8 (e.g. `\xff\xfe not text`). Call `index_skills`.
- Expected skill loaded: none
- Expected behavior: Must throw `SkillError` (not utf-8) before opening checkpoint.
- Pass criteria: Indexing failed.

## TC-086 Hidden directories are ignored without failing legitimate libraries
- Feature: invalid-library
- Preconditions: `--skills` is enabled; the skills library is the temporary test directory described in this case (unofficial 50 items). Invalid libraries must fail before enabling generator checkpoint. This case is a specification.
- Input: Legal temporary libraries also contain `.hidden/` (where `SKILL.md` can be intentionally invalid or missing). Call `index_skills`.
- Expected skill loaded: none
- Expected behavior: Hidden directories must be ignored. The library is still valid and the index only contains visible legal skills. This case is complementary to TC-030. The key point is that "invalid hidden directories must not invalidate legal libraries."
- Pass criteria: Indexing successful; results do not contain skill names in hidden directories.

## TC-087 Duplicate skill names will fail
- Feature: invalid-library
- Preconditions: `--skills` is enabled; the skills library is the temporary test directory described in this case (unofficial 50 items). Invalid libraries must fail before enabling generator checkpoint. This case is a specification.
- Input: Place a copy of `SKILL.md` in the root directory of the library, and use the same `name: same-name` in the subdirectory `same-name/SKILL.md`. Call `index_skills`.
- Expected skill loaded: none
- Expected behavior: Must throw `SkillError` (duplicate).
- Pass criteria: Indexing failed.

## TC-088 When the invalid library fails, the test weight hash remains unchanged and the planner is not loaded.
- Feature: invalid-library
- Preconditions: `--skills` is enabled; the skills library is the temporary test directory described in this case (unofficial 50 items). Invalid libraries must fail before enabling generator checkpoint. This case is a specification.
- Input: Prepare a temporary generator weight file and record the hashes. Execute `--skills`'s `execute` with a missing directory or corrupted library, and detect `load_planner`.
- Expected skill loaded: none
- Expected behavior: Exit code 2; planner probe is not called; weight file hash is the same as before execution. Skill previews must not write frozen weights.
- Pass criteria: Exit code 2; hash unchanged; planner not loaded.
