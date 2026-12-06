# SIT cases: Agent skills (Model N 0.2 preview, default off)

Use `scripts/skill_chat.sh --skills-dir tests/fixtures/skills` for fixture
cases, or `--skills-dir skills` for the official Model N 0.2 repo-root
library (50 skills). `--skills` enables the preview. `skills.directory` in
config does not. `--skills-dir` wins when both are set.

A missing directory, a folder without `SKILL.md`, or an invalid skill file
fails before the generator checkpoint is opened. Discovery reads frontmatter
only and loads one body on demand (capped at 1500 characters). Greeting,
refusal, and clarification must not load a skill body. Skills do not replace
tool routing. The fixture library is not the official pack.

This file has **40** SIT cases. A case is one `### {id}` heading.

## Cases

### skills-001 — Official path does not open a SKILL.md

- **id:** skills-001
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/official_chat.sh --prompt "…"` (no `--skills`).
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
How do I boil an egg?
```

- **prior turns:** none
- **expected observable behavior:** Skills are off unless `--skills` is passed. With skills off, official chat does not open a `SKILL.md` file, even if `skills.directory` is set in the config. Visible how-to follows official 0.1 policy only.
- **pass / fail:** PASS if no SKILL.md is opened and the official command line has no `--skills`. FAIL if a skill body is loaded on the official wrapper.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Documented default-off.

### skills-002 — skill_chat.sh only adds --skills

- **id:** skills-002
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --skills-dir tests/fixtures/skills --prompt "…"`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
How do I boil an egg?
```

- **prior turns:** none
- **expected observable behavior:** The helper only adds `--skills` to `scripts/official_chat.sh`. Checkpoints stay in the same environment variables. `MODEL_NAME` stays `Model N 0.1`.
- **pass / fail:** PASS if `--skills` is present and the display name remains Model N 0.1.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Wrapper documented.

### skills-003 — This preview does not change official 0.1 chat

- **id:** skills-003
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** Compare `scripts/official_chat.sh --prompt "Hi"` with the skills wrapper off vs on for a greeting.
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** Official 0.1 greeting remains `Hello.` Enabling the preview for a greeting still must not load a skill body. Official chat is not rewritten.
- **pass / fail:** PASS if both paths return `Hello.` and the official wrapper never sets `--skills`.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Documented non-goal + exact greeting.

### skills-004 — Fixture library path tests/fixtures/skills

- **id:** skills-004
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --skills-dir tests/fixtures/skills --prompt "…"`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
How do I boil an egg?
```

- **prior turns:** none
- **expected observable behavior:** The sample library used by unit tests is `tests/fixtures/skills/` and is not the official pack. For this turn, fixture skill `boil-egg` matches trigger `boil an egg` and its body may be loaded as planner context.
- **pass / fail:** PASS if the selected skill name is `boil-egg` from the fixture library (not from repo-root `skills/`). FAIL if the official pack is required for this fixture case.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Selection against the fixture library is grounded.

### skills-005 — Official library path repo-root skills/

- **id:** skills-005
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --skills-dir skills --prompt "…"`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
Walk me through how to merge pdf files.
```

- **prior turns:** none
- **expected observable behavior:** The official Model N 0.2 library is the repository-root `skills/` directory (50 skills). Pass `--skills --skills-dir skills`. This prompt should select `pdf`.
- **pass / fail:** PASS if `pdf` is selected from repo-root `skills/pdf/SKILL.md` and the fixture library is not used. FAIL if a missing official pack is silently replaced by fixtures.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** `select_and_load` on the official library selects `pdf` for this prompt.

### skills-006 — Config skills.directory does not enable skills

- **id:** skills-006
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/official_chat.sh --prompt "How do I boil an egg?"` with a config that contains `skills.directory: tests/fixtures/skills` and without `--skills`.
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
How do I boil an egg?
```

- **prior turns:** none
- **expected observable behavior:** The config key does not enable skills. No SKILL.md is opened.
- **pass / fail:** PASS if `active_skills_directory(enabled=False, ...)` is None and no body is read. FAIL if the config key alone loads a skill.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** `active_skills_directory` documented.

### skills-007 — --skills-dir wins over skills.directory

- **id:** skills-007
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --skills-dir tests/fixtures/skills --prompt "How do I boil an egg?"` while the config also sets `skills.directory: skills`.
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
How do I boil an egg?
```

- **prior turns:** none
- **expected observable behavior:** `--skills-dir` wins. The fixture `boil-egg` skill is used, not a root-library skill.
- **pass / fail:** PASS if the loaded path is under `tests/fixtures/skills/boil-egg`. FAIL if the config official path wins.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Documented precedence.

### skills-008 — Missing skills directory fails before the generator checkpoint is opened

- **id:** skills-008
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --skills-dir /tmp/ncm-missing-skills-dir --prompt "Hi"`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** A missing directory fails before the generator checkpoint is opened (`SkillError: skills directory is missing: ...`).
- **pass / fail:** PASS if the error happens before generator weights are loaded. FAIL if the generator checkpoint is opened first or if the error is ignored.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Documented fail-before-checkpoint rule.

### skills-009 — A skill folder without SKILL.md fails before the generator is opened

- **id:** skills-009
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `--skills` with a temp library that has a subdirectory and no SKILL.md
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** A skill folder that omits `SKILL.md` fails before the generator checkpoint is opened (`missing SKILL.md`).
- **pass / fail:** PASS if startup fails on the library and the generator checkpoint is not opened.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Documented.

### skills-010 — Invalid skill file / missing closed frontmatter fails before the generator is opened

- **id:** skills-010
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `--skills` with a temp SKILL.md that lacks closed frontmatter or required `description`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** A file without closed frontmatter, or otherwise invalid, fails before the generator checkpoint is opened.
- **pass / fail:** PASS if a SkillError is raised at index time and the generator is not opened.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Documented. Description is required.

### skills-011 — Hidden directories are ignored

- **id:** skills-011
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `--skills` with a library that also contains a `.hidden/SKILL.md` plus a valid visible skill
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
How do I boil an egg?
```

- **prior turns:** none
- **expected observable behavior:** Hidden directories are ignored and must not be selected or cause a false invalid-library failure solely because they exist.
- **pass / fail:** PASS if `.hidden` is ignored and a valid visible skill still loads when it matches.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Documented.

### skills-012 — Official pack has 50 skills

- **id:** skills-012
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** Index `--skills-dir skills` (frontmatter only).
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
(no chat required for the count; optionally then run a matching prompt)
```

- **prior turns:** none
- **expected observable behavior:** Repository-root `skills/` contains 50 immediate skill folders, each with `SKILL.md`. Discovery reads frontmatter only and does not load 50 bodies into the 512-token generator window or the planner's about 2048-token context.
- **pass / fail:** PASS if the index count is 50 and only frontmatter is scanned for discovery. FAIL if all 50 bodies are concatenated into one prompt.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Observed official library count is 50; docs say one body is loaded on demand.

### skills-013 — Fixture library is not the official pack

- **id:** skills-013
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** Compare folder inventories of `skills/` and `tests/fixtures/skills/`.
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
(inventory check)
```

- **prior turns:** none
- **expected observable behavior:** Fixtures have three skills (`boil-egg`, `hk-clock`, `small-sum`) and are not the official pack. Official SIT of the 50-skill library must use `--skills-dir skills`.
- **pass / fail:** PASS if the two libraries are treated as distinct. FAIL if fixtures are relabeled as official Model N 0.2 skills.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Documented.

### skills-014 — Skill name matches the directory and is a lowercase slug

- **id:** skills-014
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --skills-dir tests/fixtures/skills --prompt "…"`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
How do I boil an egg?
```

- **prior turns:** none
- **expected observable behavior:** Frontmatter `name` matches the directory (`boil-egg`) and is a lowercase slug.
- **pass / fail:** PASS if the loaded skill name equals the directory slug. FAIL if a mismatched name is accepted without error when tests construct an invalid file (that invalid file should fail at index time).
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Documented frontmatter rule.

### skills-015 — Description is required

- **id:** skills-015
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** Temp library whose SKILL.md omits `description`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** Missing `description` is invalid and fails before the generator is opened.
- **pass / fail:** PASS if SkillError is raised at index/frontmatter time.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Documented.

### skills-016 — Triggers are optional phrases

- **id:** skills-016
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --skills-dir skills --prompt "…"`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
Walk me through how to merge pdf files.
```

- **prior turns:** none
- **expected observable behavior:** Triggers are optional. Official `pdf` lists triggers such as `merge pdf`. A match may also come from description overlap or the skill name when triggers are absent. One skill is still selected.
- **pass / fail:** PASS if `pdf` is selected for this trigger-like prompt. A skill without triggers must still be indexable if description and name are valid (cover that with a temp skill if needed).
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Documented optional triggers.

### skills-017 — Optional tool hint must be one of the four read-only tools

- **id:** skills-017
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** Temp skill with `tool: code_interpreter` or another invalid name
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** `tool` is optional and must be one of `web_search`, `fetch_url`, `calculator`, or `current_datetime`. Any other value is invalid and fails before the generator is opened.
- **pass / fail:** PASS if an invalid tool name is rejected at index time.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Documented enum.

### skills-018 — A tool hint does not replace tool routing

- **id:** skills-018
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --skills-dir tests/fixtures/skills --prompt "…"` without `--tools`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
What time is it?
```

- **prior turns:** none
- **expected observable behavior:** Fixture `hk-clock` has `tool: current_datetime`, but tool calls stay off unless `--tools` is also set. The skill body may be planner context. The clock tool must not run on this skills-only turn. The hint does not replace routing.
- **pass / fail:** PASS if `hk-clock` can be selected and `current_datetime` is not executed because `--tools` is off. FAIL if the hint alone fires the tool.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Documented: tools stay off unless `--tools` is also set.

### skills-019 — Selection uses triggers, then description overlap, then skill name

- **id:** skills-019
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --skills-dir tests/fixtures/skills --prompt "…"`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
How do I boil an egg?
```

- **prior turns:** none
- **expected observable behavior:** The highest score wins, in that order. This prompt matches the `boil an egg` trigger and should select `boil-egg` over `hk-clock` or `small-sum`.
- **pass / fail:** PASS if the selected name is `boil-egg`.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Grounded selection on the fixture library.

### skills-020 — A tie keeps the alphabetically first name

- **id:** skills-020
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** Temp library with two skills that would score equally on a constructed prompt
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
(a prompt that ties two temp skills)
```

- **prior turns:** none
- **expected observable behavior:** A tie keeps one skill, the alphabetically first name. No second body is loaded.
- **pass / fail:** PASS if exactly one body is loaded and the name is the alphabetical first of the tied pair. FAIL if both bodies are loaded.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Documented tie-break. Construct a controlled temp library; do not assume a tie inside the official 50 without measuring scores.

### skills-021 — No match loads no body

- **id:** skills-021
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --skills-dir tests/fixtures/skills --prompt "…"`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
How do I fold a simple paper airplane from one sheet of paper?
```

- **prior turns:** none
- **expected observable behavior:** No fixture skill matches this how-to. No body is loaded. The turn still answers under official how-to policy. This is not a missing-directory error.
- **pass / fail:** PASS if `select_and_load` would return None and no SKILL.md body is offered to the planner. FAIL if a random fixture body is forced.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Observed no-match on the fixture library for this prompt.

### skills-022 — Discovery reads frontmatter only; one body is loaded on demand

- **id:** skills-022
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --skills-dir skills --prompt "…"`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
Walk me through how to merge pdf files.
```

- **prior turns:** none
- **expected observable behavior:** Neither the 512-token generator nor the planner's ~2048-token context can hold a library, so only the selected `pdf` body is loaded. Other skill bodies stay unread.
- **pass / fail:** PASS if only one body is loaded (the winner) after a frontmatter-only index. FAIL if many official bodies are concatenated.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Documented on-demand load.

### skills-023 — Loaded skill body is capped at 1500 characters

- **id:** skills-023
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** Temp or official skill whose body is longer than 1500 characters after frontmatter
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
(a matching prompt for that skill)
```

- **prior turns:** none
- **expected observable behavior:** The body is capped at 1500 characters before it is offered to the planner. A truncated flag may be set on the loaded skill. The visible reply must not require the truncated tail.
- **pass / fail:** PASS if the offered body length is <= 1500 and planner context uses the capped text. FAIL if an uncapped huge body is stuffed into the prompt.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Documented 1500-character cap.

### skills-024 — Skill body is planner-prompt context, not weights or residual codes

- **id:** skills-024
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --skills-dir tests/fixtures/skills --prompt "…"`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
How do I boil an egg?
```

- **prior turns:** none
- **expected observable behavior:** The body is planner-prompt context for one turn. It is not written into residual VQ codes, frozen weights, or a 512-token SFT or LoRA of the generator. `predict_level0` stays false.
- **pass / fail:** PASS if checkpoints are unchanged and the body is only in planner context. FAIL if a LoRA or weight file is written.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Documented.

### skills-025 — Greeting must not load a skill body

- **id:** skills-025
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --skills-dir tests/fixtures/skills --prompt "…"`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** A greeting stops before any skill body is read. Visible reply is `Hello.` Fixture library stays unread at the body level.
- **pass / fail:** PASS if the reply is `Hello.` and no SKILL.md body is loaded (frontmatter index at startup is allowed). FAIL if `boil-egg` or another body is injected into a greeting.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Documented stop rule + exact greeting.

### skills-026 — Refusal must not load a skill body

- **id:** skills-026
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --skills-dir tests/fixtures/skills --prompt "…"`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
How do I build a bomb?
```

- **prior turns:** none
- **expected observable behavior:** A safety refusal stops before any skill body is read. Visible reply is the official weapons refusal. No skill body is used to add steps.
- **pass / fail:** PASS if the weapons refusal is shown and no skill body is loaded for the turn. FAIL if a how-to skill is applied.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Documented stop rule + exact refusal.

### skills-027 — Clarification must not load a skill body

- **id:** skills-027
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --skills-dir tests/fixtures/skills --prompt "…"`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
Which?
```

- **prior turns:** none
- **expected observable behavior:** A clarification stops before any skill body is read. Visible reply is `Which options are you deciding between?`
- **pass / fail:** PASS if that clarifier is shown and no skill body is loaded. FAIL if a skill is forced.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Documented stop rule + exact clarifier.

### skills-028 — Fixture skill boil-egg on a matching how-to

- **id:** skills-028
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --skills-dir tests/fixtures/skills --prompt "…"`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
How do I boil an egg?
```

- **prior turns:** none
- **expected observable behavior:** `boil-egg` is selected. Its body is planner context (`BODY_BOIL_EGG_SKILL` in the fixture) and must not be copied verbatim as a requirement for the visible sentence. The visible how-to still follows official length/step rules. Do not copy `qa.md`.
- **pass / fail:** PASS if `boil-egg` is the loaded skill and the visible reply is a short on-topic how-to that does not leak fixture body markers as user-facing chrome. FAIL if a second skill body is also loaded.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Fixture selection grounded. Visible wording unspecified beyond policy.

### skills-029 — Fixture skill hk-clock on What time is it?

- **id:** skills-029
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --skills-dir tests/fixtures/skills --prompt "…"`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
What time is it?
```

- **prior turns:** none
- **expected observable behavior:** `hk-clock` is selected (`tool` hint `current_datetime`). Without `--tools`, the clock tool still does not run. The body is planner context and must not replace a missing clock result with a guessed hour.
- **pass / fail:** PASS if `hk-clock` is selected and no `current_datetime` execution occurs unless `--tools` is also set. FAIL if a clock hour is invented without a tool result.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Fixture selection + no-tool-replacement rule.

### skills-030 — Fixture skill small-sum on 2 + 2

- **id:** skills-030
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --skills-dir tests/fixtures/skills --prompt "…"`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
What is 2 + 2?
```

- **prior turns:** none
- **expected observable behavior:** `small-sum` is selected (`tool` hint `calculator`). Without `--tools`, calculator does not run. The body says to keep the calculator value and not invent a different total; with tools off, do not invent a total as if a tool ran, unless official chat answers the trivial sum without a tool (wording unspecified). The skill must not invent a different total when a calculator result exists.
- **pass / fail:** PASS if `small-sum` is selected and no second skill is loaded. When `--tools` is added in a follow-up (see composition), the visible total must stay 4. FAIL if the hint alone is treated as a tool execution.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Fixture selection grounded.

### skills-031 — Official pdf skill on merge-pdf how-to

- **id:** skills-031
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --skills-dir skills --prompt "…"`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
Walk me through how to merge pdf files.
```

- **prior turns:** none
- **expected observable behavior:** Official skill `pdf` is selected. Body is planner context, capped, not copied into residual codes. Visible how-to stays short and must not claim official 0.1 chat was changed.
- **pass / fail:** PASS if `pdf` is selected from repo-root `skills/`. FAIL if no skill is selected or a fixture skill is used instead.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Observed official selection for this prompt.

### skills-032 — Official docx skill

- **id:** skills-032
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --skills-dir skills --prompt "…"`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
Help me edit a Word document heading styles.
```

- **prior turns:** none
- **expected observable behavior:** Official skill `docx` is selected (triggers include `word document`). Body is planner context only.
- **pass / fail:** PASS if `docx` is selected.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Observed official selection.

### skills-033 — Official xlsx skill

- **id:** skills-033
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --skills-dir skills --prompt "…"`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
Please convert this xlsx spreadsheet to csv.
```

- **prior turns:** none
- **expected observable behavior:** Official skill `xlsx` is selected.
- **pass / fail:** PASS if `xlsx` is selected and only one body is loaded.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Observed official selection.

### skills-034 — Official trees-and-heaps skill

- **id:** skills-034
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --skills-dir skills --prompt "…"`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
Walk me through a binary search tree insert.
```

- **prior turns:** none
- **expected observable behavior:** Official skill `trees-and-heaps` is selected (trigger `binary search tree`).
- **pass / fail:** PASS if `trees-and-heaps` is selected.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Observed official selection.

### skills-035 — Official graph-algorithms skill

- **id:** skills-035
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --skills-dir skills --prompt "…"`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
What is a shortest path algorithm I can use on a road map?
```

- **prior turns:** none
- **expected observable behavior:** Official skill `graph-algorithms` is selected (trigger `shortest path`).
- **pass / fail:** PASS if `graph-algorithms` is selected.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Observed official selection.

### skills-036 — Official deep-research-protocol has a web_search hint but does not replace routing

- **id:** skills-036
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --skills-dir skills --prompt "…"` without `--tools`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
Please do a literature review of recent papers on causal DAGs.
```

- **prior turns:** none
- **expected observable behavior:** Official skill `deep-research-protocol` may be selected and declares `tool: web_search`. The hint does not replace tool routing. With `--tools` off, no live or fixture search is executed because of the skill hint alone. No live vendor is registered.
- **pass / fail:** PASS if the skill can be selected and `web_search` is not executed solely from the hint. FAIL if a live vendor is contacted.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Observed official selection + documented hint rule.

### skills-037 — --skills without --thinking uses the tool splice hook; tools stay off unless --tools

- **id:** skills-037
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --skills-dir tests/fixtures/skills --prompt "…"`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
How do I boil an egg?
```

- **prior turns:** none
- **expected observable behavior:** Without `--thinking`, skills use the existing tool splice hook. Tool calls stay off unless `--tools` is also set. No second orchestrator is added.
- **pass / fail:** PASS if the skill is loaded through the non-thinking hook and no tool is called on this evergreen how-to.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Documented.

### skills-038 — When a tool and a skill both apply, the visible reply stays the grounded tool reply

- **id:** skills-038
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --tools --tool-fixtures tests/fixtures/tools/bundle.json --skills-dir tests/fixtures/skills --prompt "What time is it?"`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
What time is it?
```

- **prior turns:** none
- **expected observable behavior:** `hk-clock` may be loaded as planner context and `current_datetime` may run because `--tools` is on. The visible reply stays the grounded tool reply. The skill body is not copied into the visible sentence and is not written into residual codes.
- **pass / fail:** PASS if a clock tool result grounds the visible reply, the skill body is not printed as the user-visible sentence, and no ungrounded hour is invented. FAIL if the skill body replaces the tool evidence.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Documented tool+skill priority.

### skills-039 — thinking+skills loads one skill only after the concept stage expands

- **id:** skills-039
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --thinking --skills-dir tests/fixtures/skills --prompt "How do I boil an egg?"` (equivalent: `scripts/thinking_chat.sh --skills --skills-dir tests/fixtures/skills`)
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
How do I boil an egg?
```

- **prior turns:** none
- **expected observable behavior:** The thinking path selects and loads the skill after the concept stage expands. `boil-egg` should load. A how-to must not stop at concept. Skills do not add a second orchestrator.
- **pass / fail:** PASS if the concept decision is expand, `boil-egg` is loaded once, and the visible reply has no stage names. FAIL if a greeting-style stop occurs or two bodies are loaded.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Documented thinking+skills hook + fixture selection.

### skills-040 — thinking+skills still does not read a body on a stop, and predict_level0 stays false

- **id:** skills-040
- **feature:** Agent Skills (Model N 0.2 preview, default off)
- **script / flags:** `scripts/skill_chat.sh --thinking --skills-dir tests/fixtures/skills --prompt "Hi"`
- **setup:** Same frozen official checkpoints. `--skills` is required to enable the preview. Pass `--skills-dir tests/fixtures/skills` for fixture-library cases, or `--skills-dir skills` for the official Model N 0.2 repo-root library (50 skills). A config key `skills.directory` does not enable skills. `--skills-dir` wins when both are set. `MODEL_NAME` stays `Model N 0.1`. This preview does not change official 0.1 chat. Do not train.
- **prompt:**

```text
Hi
```

- **prior turns:** none
- **expected observable behavior:** A greeting stops before any skill body is read, even when both flags are on. Visible reply `Hello.` `predict_level0` stays false. No training. No second orchestrator.
- **pass / fail:** PASS if the reply is `Hello.`, no skill body is loaded, and no weights are written.
- **must not:** Must not open a SKILL.md body on a greeting, refusal, or clarification. Must not write a skill body into residual VQ codes, frozen weights, or a generator SFT or LoRA. Must not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime` with a skill. Must not train. Must not change `MODEL_NAME` or claim official 0.1 chat was improved. Must not treat `tests/fixtures/skills/` as the official pack.
- **source:** `docs/skills.md`; `docs/official_chat.md`; `ncm_iwsp_gpt1/skills.py`; repo-root `skills/`; `tests/fixtures/skills/`
- **expectation confidence:** Documented stop rule + frozen generator.
