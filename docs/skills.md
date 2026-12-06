# Agent Skills (Model N 0.2 preview)

This mode is optional and **off by default**. It is not a retitling of the frozen Model N 0.1 release, and it does not change official 0.1 chat. `MODEL_NAME` stays `Model N 0.1`. `scripts/official_chat.sh` does not pass `--skills`, `--thinking`, or `--tools`, and it keeps `--temperature 0`.

The preview is decode-side. It uses the same splice routing as thinking and tools. It does not add a second orchestrator, and it does not train the generator. `predict_level0` stays false. A `SKILL.md` body is planner-prompt context for one turn. It is not written into residual VQ codes, frozen weights, or a 512-token SFT or LoRA of the generator.

The generator window is 512 tokens. The planner context is about 2048 tokens. Neither can hold a skill library, so discovery reads frontmatter only and the body of one `SKILL.md` is loaded when a turn matches. That body is capped (1500 characters) before it is offered to the planner.

## Run

Pass a skill directory with `--skills-dir`, or set `skills.directory` in the config you already pass. The config key does not enable skills. `--skills` does. When both are set, `--skills-dir` wins.

```bash
scripts/skill_chat.sh --skills-dir tests/fixtures/skills --prompt "How do I boil an egg?"
scripts/skill_chat.sh --skills-dir skills --prompt "Walk me through how to merge pdf files."
```

The helper only adds `--skills` to `scripts/official_chat.sh`. Checkpoints stay in the same environment variables as official chat. The same flags without the helper:

```bash
python -m ncm_iwsp_gpt1 official-chat \
  --config configs/target_phase3.yaml \
  --tokenizer "$NCM_TOKENIZER" \
  --finetune "$NCM_FINETUNE" \
  --prefix-head "$NCM_PREFIX_HEAD" \
  --planner-dir "$NCM_PLANNER_DIR" \
  --dialogue \
  --skills \
  --skills-dir tests/fixtures/skills \
  --prompt "How do I boil an egg?"
```

A config fragment, still off until `--skills` is present:

```yaml
skills:
  directory: tests/fixtures/skills
```

## Directory

```text
skills/
  pdf/
    SKILL.md
  docx/
    SKILL.md
```

Each immediate subdirectory needs a `SKILL.md`. A library with no `SKILL.md`, a skill folder that omits that file, or a file without closed frontmatter fails before the generator checkpoint is opened. Hidden directories are ignored. The official Model N 0.2 library is the repository-root `skills/` directory. Pass `--skills --skills-dir skills` to use it (`skills.directory` still applies only when `--skills` is also set). The migration record is `docs/skills-migration-manifest.md`. The sample library used by unit tests is `tests/fixtures/skills/` and is not the official pack.

Frontmatter:

```yaml
---
name: hk-clock
description: Format the current local time for the default timezone.
triggers:
  - what time is it
tool: current_datetime
---
```

`name` matches the directory and is a lowercase slug. `description` is required. `triggers` are optional phrases. `tool` is optional and must be one of `web_search`, `fetch_url`, `calculator`, or `current_datetime`. The hint does not replace tool routing.

Selection uses triggers, then a distinctive overlap with the description, then the skill name. The highest score wins. A tie keeps one skill, the alphabetically first name. No match loads no body.

## Thinking and tools

`--thinking` together with `--skills` selects and loads the skill inside the thinking path, after the concept stage expands. A greeting, a refusal, or a clarification stops before any skill body is read.

`--skills` without `--thinking` uses the existing tool splice hook. Tool calls stay off unless `--tools` is also set. `web_search`, `fetch_url`, `calculator`, and `current_datetime` keep their current routing. When a tool and a skill both apply, the visible reply stays the grounded tool reply and the skill body stays planner context. It is not copied into the visible sentence and it is not written into residual codes.

```bash
scripts/skill_chat.sh --thinking --skills-dir tests/fixtures/skills --prompt "What time is it?"
```

`scripts/thinking_chat.sh --skills --skills-dir tests/fixtures/skills` is the same pair of flags. Search and fetch stay on fixtures unless a backend is injected. No live search vendor is registered.

This preview is ready to migrate into Model N 0.2 only after the skill tests and the existing suite pass. It is not part of official 0.1 chat.

## Plans to run

These files are written plans. They are not a report that any checkpoint has been measured, and they do not change official 0.1 chat or turn `--skills` on.

- [`docs/skill-test-cases/README.md`](skill-test-cases/README.md) indexes the `test-cass-*.md` cases (`TC-…` ids).
- [`docs/as-test-plan.md`](as-test-plan.md) is a separate plan (`AS-T-0001`–`AS-T-1000`).
- [`docs/as-implementations-plan.md`](as-implementations-plan.md) is the implementation plan those cases refer to.
