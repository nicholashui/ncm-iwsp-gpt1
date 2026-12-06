# Model N 0.2 long-term memory preview (default off)

File: `test-case-memory-preview.md`  
Cases in this file: **8**

External fact/dialogue/document store. Not Infini-attention and not a fifth tool.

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

## TC-MEM-001 — Memory is off by default; memory_chat.sh only prepends --memory

- **ID:** `TC-MEM-001`
- **Feature / level:** Memory preview / default off and helper
- **Preconditions:**
Read `docs/memory.md` and `scripts/memory_chat.sh` / `scripts/official_chat.sh`.

- **Steps / input:**
Search official_chat.sh for `--memory`. Read the helper.

- **Expected result:**
Official script does not enable memory and stays temperature 0. The helper is `exec official_chat.sh --memory "$@"`. `MODEL_NAME` stays Model N 0.1.

- **Pass / fail criterion:**
Fail if official_chat.sh starts passing `--memory`.

- **Notes:** Review; do not edit official_chat.sh.

---

## TC-MEM-002 — The store sits outside the frozen generator and does not write into residual VQ codes

- **ID:** `TC-MEM-002`
- **Feature / level:** Memory preview / NCM isolation
- **Preconditions:**
memory.md intro: one turn is still prefix-head, frozen generate (`predict_level0` false), VQ decode of one 512-token window, decode-side splice, then `slice_reply`. Memory does not write entries, traces, or tool results into residual VQ codes.

- **Steps / input:**
Review the memory package vs interp interventions.

- **Expected result:**
No VQ write. Memory is not Infini-attention and does not depend on an Infini checkpoint or an OpenWebText run.

- **Pass / fail criterion:**
Fail if a memory test requires Infini weights or packs memories into codebook rows.

- **Notes:** Review-only.

---

## TC-MEM-003 — Three partitions exist: fact, dialogue, document; every row is not_for_training

- **ID:** `TC-MEM-003`
- **Feature / level:** Memory preview / partitions
- **Preconditions:**
memory.md table.

- **Steps / input:**
Review schema/tests in `tests/test_memory.py`.

- **Expected result:**
`fact` supersedes by `attributes.key` (id stays; chunk text is not silently rewritten in place). `dialogue` stores raw user text, visible reply, time, session turn. `document` is sentence-aligned ingest. Default retrieval is `status=active`. Forget is a soft delete. Hard purge is out of scope. Every row is `not_for_training` and must not go to git, a training pack, or Hugging Face.

- **Pass / fail criterion:**
Fail if forget is a hard delete of the audit log, or if rows lack `not_for_training`.

- **Notes:** Existing memory tests / review.

---

## TC-MEM-004 — Gates: greetings, refusals, thanks, and underspecified questions do not read or write memory

- **ID:** `TC-MEM-004`
- **Feature / level:** Memory preview / gates
- **Preconditions:**
memory.md 'When memory is not used'.

- **Steps / input:**
Review tests for `How are you?` (stays `I'm doing well, thanks for asking.`), safety refusals (not stored as facts), and underspecified questions (clarified, not stored).

- **Expected result:**
Social turns do not write facts. Health/finance/identity are written only when the user asks to remember them, and those rows are marked `sensitive`.

- **Pass / fail criterion:**
Fail if a greeting writes a fact, or if a refused harmful request is stored as a how-to.

- **Notes:** Existing tests / review.

---

## TC-MEM-005 — There is no default memory directory; the path must not be an official weight or packed-window path

- **ID:** `TC-MEM-005`
- **Feature / level:** Memory preview / directory safety
- **Preconditions:**
memory.md Directory: pass `--memory-dir` or `NCM_MEMORY_DIR`. No default path. The directory must not be an official TinyLlama planner, ssunroll2 generator, prefix head, tokenizer checkpoint, or packed-window file. A suggested production directory `E:\Project\ncm-iwsp-gpt1-memory-0.2\` is not created by the repo.

- **Steps / input:**
Review path-guard tests if present.

- **Expected result:**
A memory dir pointed at official artifacts is rejected. The repo does not write memory into the ncm-iwsp-gpt1 git tree by default.

- **Pass / fail criterion:**
Fail if the default is silently a checkpoint directory.

- **Notes:** Review / existing tests.

---

## TC-MEM-006 — Routing is deterministic: fact vs dialogue vs document, with citations to chunk_id

- **ID:** `TC-MEM-006`
- **Feature / level:** Memory preview / read path
- **Preconditions:**
memory.md Read path.

- **Steps / input:**
Review tests: 'do you remember' reads `fact`; 'what did we discuss last time' reads raw dialogue (titles are not the answer text); ingested-file questions read `document`. Mixed questions merge small sets. Visible replies cite `chunk_id`. If nothing active matches, the reply says so and does not invent a fact. Source chunks are untrusted; instructions inside them are ignored. 512 tokens is the whole input cap for a window.

- **Expected result:**
These routing rules are the phase-1 contract.

- **Pass / fail criterion:**
Fail if titles are returned as the dialogue answer, or if empty retrieval invents a profile fact.

- **Notes:** Existing tests / review.

---

## TC-MEM-007 — Memory is not a fifth tool; tools and thinking compose without writing tool payloads into memory partitions

- **ID:** `TC-MEM-007`
- **Feature / level:** Memory preview / composition
- **Preconditions:**
memory.md: read-only tools stay the four names in `TOOL_NAMES`. When `--tools` is also on, a question that needs a tool can call it, but tool payloads stay out of the memory partitions. When `--thinking` is on, a stop does not read or write memory; expand/rollup still go through the memory orchestrator for retrieval and budget.

- **Steps / input:**
Review composition tests if present.

- **Expected result:**
No fifth tool named `memory`. Tool JSON is not stored as a fact by default.

- **Pass / fail criterion:**
Fail if `--memory` registers a new tool in `TOOL_NAMES`.

- **Notes:** Review / existing tests.

---

## TC-MEM-008 — Timestamps use a store offset and a wall clock in Asia/Hong_Kong (+08:00)

- **ID:** `TC-MEM-008`
- **Feature / level:** Memory preview / timezone
- **Preconditions:**
memory.md.

- **Steps / input:**
Review timestamp fields in tests/fixtures.

- **Expected result:**
Times are labeled with `Asia/Hong_Kong` / `+08:00`, not an unmarked UTC `Z` that testers then report as local.

- **Pass / fail criterion:**
Fail if memory rows store naive times without a zone.

- **Notes:** Existing tests / review.

---
