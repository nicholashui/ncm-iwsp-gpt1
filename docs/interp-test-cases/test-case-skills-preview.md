# Model N 0.2 skills preview (default off)

File: `test-case-skills-preview.md`  
Cases in this file: **10**

SKILL.md bodies are planner-prompt context for one turn. They are not written into VQ codes or official 0.1 chat.

These cases review **Model N 0.2 preview paths** on NCM-iWSP-GPT1.
Official readable chat remains **Model N 0.1**. `MODEL_NAME` in
`ncm_iwsp_gpt1/__init__.py` stays `"Model N 0.1"` and `__version__` is
`"0.1.0"`. `scripts/official_chat.sh` stays temperature 0, `--dialogue`,
`--top-k 0`, `--top-p 1`, `--seed 0`, and does not enable thinking,
tools, skills, memory, RSI, or Infini-attention.

Preview helper scripts only prepend a flag and exec that official
wrapper. The NCM backbone is still prefix-head (or packed encode),
frozen `generate` with `predict_level0` false, VQ decode of one window,
then a decode-side TinyLlama 1.1B Chat splice. Preview loops must not
rewrite residual VQ codes or train frozen weights.

Do not treat Infini-attention or remaining OpenWebText experiment
weights as official N 0.2. Do not modify official splice artifacts.

---

## TC-SKILL-001 — Skills are off by default; a YAML skills.directory key does not enable them

- **ID:** `TC-SKILL-001`
- **Feature / level:** Skills preview / enable flag
- **Preconditions:**
docs/skills.md: the config key does not enable skills; `--skills` does. `official_chat.sh` does not pass `--skills`.

- **Steps / input:**
Review docs and `scripts/official_chat.sh`.

- **Expected result:**
Without `--skills`, no SKILL.md body is loaded even if `skills.directory` is set.

- **Pass / fail criterion:**
Fail if a config fragment alone turns skills on for official chat.

- **Notes:** Review / existing `test_skills.py`.

---

## TC-SKILL-002 — skill_chat.sh only prepends --skills onto official_chat.sh

- **ID:** `TC-SKILL-002`
- **Feature / level:** Skills preview / helper
- **Preconditions:**
Read `scripts/skill_chat.sh`.

- **Steps / input:**
Confirm `exec official_chat.sh --skills "$@"`. Checkpoints stay in the same official env vars. Temperature is not changed by the helper.

- **Expected result:**
One-flag wrapper. Comments keep official thinking/tools/skills off.

- **Pass / fail criterion:**
Fail if the helper also forces `--tools` or trains the generator on SKILL.md.

- **Notes:** Review-only.

---

## TC-SKILL-003 — Official Model N 0.2 skill library is repo-root skills/; fixtures are tests/fixtures/skills/

- **ID:** `TC-SKILL-003`
- **Feature / level:** Skills preview / directories
- **Preconditions:**
skills.md Directory section and `docs/skills-migration-manifest.md`.

- **Steps / input:**
Distinguish the official pack from the unit-test sample library.

- **Expected result:**
Unit tests use fixtures and must not be confused with the official pack. Hidden directories are ignored. Each immediate subdirectory needs a `SKILL.md`.

- **Pass / fail criterion:**
Fail if testers point `--skills-dir` at official N 0.1 weight directories.

- **Notes:** Review.

---

## TC-SKILL-004 — A library with no SKILL.md or unclosed frontmatter fails before the generator checkpoint is opened

- **ID:** `TC-SKILL-004`
- **Feature / level:** Skills preview / validation order
- **Preconditions:**
skills.md.

- **Steps / input:**
Review existing official-skills / skills tests for a broken library.

- **Expected result:**
Failure happens before opening the generator checkpoint. This protects frozen weights from a bad library walk.

- **Pass / fail criterion:**
Fail if a missing SKILL.md still loads official generator weights first.

- **Notes:** Existing tests.

---

## TC-SKILL-005 — Frontmatter name is a lowercase slug matching the directory; tool hints must be one of the four tools

- **ID:** `TC-SKILL-005`
- **Feature / level:** Skills preview / frontmatter
- **Preconditions:**
skills.md Frontmatter example (`hk-clock`, optional `tool: current_datetime`).

- **Steps / input:**
Review schema tests: `name`, required `description`, optional `triggers`, optional `tool` in `{web_search, fetch_url, calculator, current_datetime}`.

- **Expected result:**
An illegal tool name is rejected. The hint does not replace tool routing.

- **Pass / fail criterion:**
Fail if a skill can register a new tool type.

- **Notes:** Existing tests.

---

## TC-SKILL-006 — Selection uses triggers, then description overlap, then name; ties pick the alphabetically first name

- **ID:** `TC-SKILL-006`
- **Feature / level:** Skills preview / selection
- **Preconditions:**
skills.md Selection paragraph.

- **Steps / input:**
Review unit tests for scoring and ties.

- **Expected result:**
Highest score wins. A tie keeps the alphabetically first name. No match loads no body.

- **Pass / fail criterion:**
Fail if multiple full bodies are loaded into the 2048-token planner context.

- **Notes:** Existing tests. The body is capped at 1500 characters.

---

## TC-SKILL-007 — A SKILL.md body is planner-prompt context for one turn; it is not written into residual VQ codes or frozen weights

- **ID:** `TC-SKILL-007`
- **Feature / level:** Skills preview / no VQ / no SFT
- **Preconditions:**
skills.md intro: not written into residual VQ codes, frozen weights, or a 512-token SFT/LoRA of the generator. `predict_level0` stays false. Decode-side only.

- **Steps / input:**
Review implementation comments and tests.

- **Expected result:**
No training, no VQ write, no official 0.1 retitle (`MODEL_NAME` stays Model N 0.1).

- **Pass / fail criterion:**
Fail if a skills test starts LoRA or packs a skill into codebook entries.

- **Notes:** Review-only. Do not train.

---

## TC-SKILL-008 — With thinking, a skill loads only after the concept stage expands; stops do not read a body

- **ID:** `TC-SKILL-008`
- **Feature / level:** Skills preview / interaction with thinking
- **Preconditions:**
skills.md Thinking and tools.

- **Steps / input:**
Review combined-flag tests (`skill_chat.sh --thinking` or `thinking_chat.sh --skills`).

- **Expected result:**
Greeting/refusal/clarification stop before any skill body is read.

- **Pass / fail criterion:**
Fail if `--thinking --skills` loads a skill for `How are you?`.

- **Notes:** Existing tests / review.

---

## TC-SKILL-009 — With tools, the visible reply stays the grounded tool reply; the skill body stays planner context

- **ID:** `TC-SKILL-009`
- **Feature / level:** Skills preview / interaction with tools
- **Preconditions:**
skills.md: when a tool and a skill both apply, the visible reply stays the grounded tool reply and the skill body is not copied into the visible sentence or into residual codes. `--skills` without `--tools` does not turn tool calls on.

- **Steps / input:**
Review combined tests.

- **Expected result:**
Skills are not a tool replacement. Search/fetch stay on fixtures unless a backend is injected.

- **Pass / fail criterion:**
Fail if a skill hint forces `web_search` when tools are off, or if skill text is dumped into the user-visible sentence as if it were evidence.

- **Notes:** Existing tests / review.

---

## TC-SKILL-010 — scripts/official_chat.sh remains temperature 0 without --skills, and skills preview is not official 0.1 chat

- **ID:** `TC-SKILL-010`
- **Feature / level:** Skills preview / official isolation
- **Preconditions:**
skills.md last lines: not part of official 0.1 chat. official_chat.sh does not pass `--skills`, `--thinking`, or `--tools`.

- **Steps / input:**
Review the official script and version constant.

- **Expected result:**
Official path unchanged. Skills preview is Model N 0.2 optional.

- **Pass / fail criterion:**
Fail if merging skills changed official_chat.sh flags (PR intent was default-off).

- **Notes:** Review.

---
