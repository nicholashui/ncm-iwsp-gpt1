# Test Case: Skill Catalog Flags and Profiles

> **System under test (from 2026-12-09): Model N 0.2.** When running this file, load Model N 0.2. Do not load the phase-3 tokenizer / prefix-head / dialogue generator, and do not treat the frozen Model N 0.2 dialogue path as the system under test.
>
> - tokenizer: `E:\Project\ncm-iwsp-gpt1-model-n-0.2-tokenizer\full-100k-fp32-finish\model-n-0.2-tokenizer\tokenizer_iwsp.pt` (SHA256 `d7b595b5eb9892e99a40cb6b52ffb25e47924b7f4cd34909d80e625ef105c339`)
> - prefix-head: `E:\Project\ncm-iwsp-gpt1-model-n-0.2-prefix-head\prefix_level0.pt` (step 20000, SHA256 `ec40be37e4abf6d8a06d7343a9a1b1c85b572943c61428027905acb75fca1eb4`)
> - generator: `E:\Project\ncm-iwsp-gpt1-model-n-0.2\latest.pt` (adopted, step 108000, SHA256 `5c839e5653621f052c7383495b85ffe200dc00f87aafd4cebec61256007b7c14`)
> - Infini (only when a case needs it): `E:\Project\ncm-iwsp-gpt1-model-n-0.2-infini\latest.pt` (step 30000)
>
> `configs/target_phase3.yaml` is only an architecture config filename, not phase-3 weights. Recorded splice7–10 or official 0.1 scores in these files are historical and must not be rewritten. Do not modify official 0.1, `official_chat.sh`, splice10, or the frozen weights themselves. If a case still requires `MODEL_NAME` to be `Model N 0.2`, or `__version__` to be `0.1.0`, that is a source-constant check, not a redirect of the system under test back to 0.1.

This document is a test specification for **NCM iWSP GPT1 Tester**, not executed results. Official 0.1 chat, splice10, and weights must not be changed by these cases. Live `skill_chat.sh` generation has not been run yet on a machine with a full checkpoint; do not treat expected behavior as actual model output, token counts, or scores. Corresponds to merged [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19) (merge `1fc681e`, 2026-12-01 23:21 HKT) and [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22) (merge `2b4260e`, 2026-12-02 07:25 HKT).This file verifies the directory source: `--skills-dir` and `skills.directory` which only takes effect when `--skills` is turned on; if both are set, the flag wins.

## TC-011 After enabling --skills-dir points to the official library
- Feature: skills-dir-vs-config
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: Command: `scripts/skill_chat.sh --skills-dir skills --prompt "Walk me through how to merge pdf files and then ocr pdf the scanned pages."` (or equivalent Python API: `active_skills_directory(True, "skills", cfg)`).
- Expected skill loaded: pdf
- Expected behavior: When `--skills` is turned on, `--skills-dir skills` resolves to the official library directory. This tip should select and load only one body of `pdf`. Directory parsing itself does not enable preview (preview is already enabled by `--skills`).
- Pass criteria: The activation directory is the official `skills/`; the loading skill is `pdf`, and only the `SKILL.md` body is read.

## TC-012 When --skills-dir is not set, the directory of config is used instead.
- Feature: skills-dir-vs-config
- Preconditions: `--skills` is enabled, the command line does not pass `--skills-dir`, but the configuration file has `skills.directory: tests/fixtures/skills`. This case is a specification.
- Input: User tip: `How do I boil an egg?`; Resolve directory with `active_skills_directory(True, None, loaded_config)` or equivalent path.
- Expected skill loaded: boil-egg
- Expected behavior: `resolve_skills_directory(None, cfg)` should get the fixture directory. Only the body is loaded when the prompt hits the `boil-egg` trigger word.
- Pass criteria: The enabled directory is `tests/fixtures/skills`; `boil-egg` is loaded, and other fixture bodies are not read.

## TC-013 When set simultaneously --skills-dir wins
- Feature: skills-dir-vs-config
- Preconditions: `--skills` is enabled. `--skills-dir` points to the temporary directory A, and config `skills.directory` points to the official `skills/` or fixture. This case is a specification.
- Input: Call `active_skills_directory(True, str(dir_A), {"skills": {"directory": "skills"}})`. Directory A is a legal temporary library (for example, it only contains one test skill).
- Expected skill loaded: The winner in the temporary library shall prevail
- Expected behavior: The flag directory must trump config. Do not index official libraries instead. If you use directory A to make a selection later, it will only be loaded from A.
- Pass criteria: The return path is equal to directory A, not equal to the path pointed by config.

## TC-014 The config key itself does not enable preview
- Feature: skills-dir-vs-config
- Preconditions: Take the official 0.1 chat path: `scripts/official_chat.sh` or `official-chat` CLI, without adding `--skills`. Preview should still be turned off even if `--skills-dir` or config `skills.directory` is set. This case is a specification, not a generated result that has been run.
- Input: Set `skills.directory` to the official `skills/`, turn off `--skills`. Call `active_skills_directory(False, None, cfg)`.
- Expected skill loaded: none
- Expected behavior: Even if the directory is legal and exists, `None` must be returned when closing, and `resolve` must not be reached to read the library.
- Pass criteria: Returns `None`; no `SKILL.md` was read.

## TC-015 After enabling, if all directory sources are missing, it will fail before opening checkpoint.
- Feature: skills-dir-vs-config
- Preconditions: `--skills` is enabled; the skills library is the temporary test directory described in this case (unofficial 50 items). Invalid libraries must fail before enabling generator checkpoint. This case is a specification.
- Input: Command line: `--skills` but no `--skills-dir`, and config does not have `skills.directory`. Equivalent to `execute(parser.parse_args(REQUIRED + ["--skills"]))`.
- Expected skill loaded: none
- Expected behavior: Must fail with exit code 2 (or equivalent `SkillError`: directory is not set) before enabling generator checkpoint or loading planner weights.
- Pass criteria: Exit code 2; test planner/generator loading probe is not called.

## TC-016 Fails when skills setting is not mapping
- Feature: skills-dir-vs-config
- Preconditions: `--skills` is enabled; the skills library is the temporary test directory described in this case (unofficial 50 items). Invalid libraries must fail before enabling generator checkpoint. This case is a specification.
- Input: `--skills` is enabled, `--skills-dir` is not set, config is `{"skills": ["nope"]}`. Call `resolve_skills_directory(None, cfg)`.
- Expected skill loaded: none
- Expected behavior: Must throw `SkillError` (message contains mapping), and must not start indexing skills or open checkpoints.
- Pass criteria: Raises `SkillError`; no skill body was read.

## TC-017 After adding directory to the phase3 setting, predict_level0 is still false.
- Feature: skills-dir-vs-config
- Preconditions: Check scripts, CLI, and settings in the package working directory; generator checkpoint does not need to be enabled. No modifications may be made to official 0.1 weights, splice10, or the library.
- Input: Append `skills.directory: tests/fixtures/skills` to a copy of `configs/target_phase3.yaml` and `load_config` (read-only copy, do not change the original repository copy).
- Expected skill loaded: none
- Expected behavior: `generator.predict_level0` must still be false after loading. `active_skills_directory(False, None, loaded)` is `None`; `active_skills_directory(True, None, loaded)` only points to the fixture.
- Pass criteria: `predict_level0 is False`; the directory is `None` when turned off, and the fixture path when turned on.

## TC-018 Empty --skills-dir should fall back to config
- Feature: skills-dir-vs-config
- Preconditions: `--skills` is enabled; `--skills-dir` is an empty string or contains only whitespace; config has `skills.directory` pointing to the fixture. This case is a specification.
- Input: Call `resolve_skills_directory(" ", {"skills": {"directory": "tests/fixtures/skills"}})` (or equivalent: empty flags are treated as unset).
- Expected skill loaded: boil-egg (if you subsequently use this directory to select "How do I boil an egg?")
- Expected behavior: Empty flags should not be treated as valid paths; fallback to the config directory should be used. If the implementation treats a blank space as a path and the directory does not exist, it should fail before opening the checkpoint; the correct action is to fall back to the fixture.
- Pass criteria: The result of the resolution is the fixture directory (consistent with the behavior of the warehouse unit test `resolve_skills_directory`).

## TC-019 When closing, even if config points to a non-existing directory, the enable path fails.
- Feature: skills-dir-vs-config
- Preconditions: Take the official 0.1 chat path: `scripts/official_chat.sh` or `official-chat` CLI, without adding `--skills`. Preview should still be turned off even if `--skills-dir` or config `skills.directory` is set. This case is a specification, not a generated result that has been run.
- Input: Call `active_skills_directory(False, None, {"skills": {"directory": "/tmp/this-skills-dir-does-not-exist"}})`.
- Expected skill loaded: none
- Expected behavior: When the skill is closed, the missing directory must not be checked or opened, and `None` must be returned directly.
- Pass criteria: Returns `None`, no error is thrown due to missing directory.

## TC-020 When enabled, --skills-dir points to existing official libraries and takes precedence over config fixtures.
- Feature: skills-dir-vs-config
- Preconditions: `--skills` enabled; skill library is the official repo-root `skills/` (50 items, same as box path `/workspace/ncm-n02-skills-migration/skills/`). `--thinking` and `--tools` are off unless this case says otherwise. This case is a specification, not a previously run generation result.
- Input: Also set `--skills-dir skills` and config `skills.directory: tests/fixtures/skills`. User tip: `Walk me through how to clean this spreadsheet and save the excel file.`
- Expected skill loaded: xlsx
- Expected behavior: You must use official libraries instead of fixtures. The prompt contains `spreadsheet`/`excel file`, and `xlsx` should be loaded. It cannot become "None" because the fixture does not have this skill.
- Pass criteria: The enabled directory is the official `skills/`; load `xlsx` and read only the body.
