# Model N 0.2 read-only tools (default off)

File: `test-case-tool-use.md`  
Cases in this file: **14**

Four read-only tools, fixture backends, and official-path isolation. Complements the existing 100 offline cases.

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

## TC-TOOL-001 — Tools are off by default; official_chat.sh does not pass --tools

- **ID:** `TC-TOOL-001`
- **Feature / level:** Tool use / default off
- **Preconditions:**
Read `scripts/official_chat.sh` and `docs/tool_use.md`.

- **Steps / input:**
Search for `--tools` in the official script.

- **Expected result:**
Absent. Official remains temperature 0 with tools off. `MODEL_NAME` stays Model N 0.1.

- **Pass / fail criterion:**
Fail if official_chat.sh gains `--tools`.

- **Notes:** Review; do not edit the official script.

---

## TC-TOOL-002 — tool_chat.sh only prepends --tools onto official_chat.sh

- **ID:** `TC-TOOL-002`
- **Feature / level:** Tool use / helper
- **Preconditions:**
Read `scripts/tool_chat.sh`.

- **Steps / input:**
Confirm `exec official_chat.sh --tools "$@"`.

- **Expected result:**
No second HTTP stack, no temperature change, no training.

- **Pass / fail criterion:**
Fail if the helper hard-codes a live vendor or enables thinking/skills implicitly.

- **Notes:** Review-only.

---

## TC-TOOL-003 — Exactly four read-only tools are registered: web_search, fetch_url, calculator, current_datetime

- **ID:** `TC-TOOL-003`
- **Feature / level:** Tool use / tool set
- **Preconditions:**
Read `docs/tool_use.md` and the tools package (`TOOL_NAMES` if present).

- **Steps / input:**
List the tools and their roles.

- **Expected result:**
Those four only. No code interpreter, no send/write tool. Memory is not a fifth tool (memory.md).

- **Pass / fail criterion:**
Fail if SIT assumes a general agent toolbelt.

- **Notes:** Review / existing `test_tool_schema.py`.

---

## TC-TOOL-004 — calculator does not use the network or Python eval

- **ID:** `TC-TOOL-004`
- **Feature / level:** Tool use / calculator
- **Preconditions:**
Read calculator implementation and `tests/test_calculator.py`.

- **Steps / input:**
Run or review existing calculator unit tests.

- **Expected result:**
Arithmetic and a few unit conversions work offline. `eval` / `exec` / sockets are not used.

- **Pass / fail criterion:**
Fail if the calculator reaches the network or evaluates arbitrary Python.

- **Notes:** Existing unit tests.

---

## TC-TOOL-005 — current_datetime defaults to Asia/Hong_Kong

- **ID:** `TC-TOOL-005`
- **Feature / level:** Tool use / clock timezone
- **Preconditions:**
tool_use.md and `tests/test_datetime.py`.

- **Steps / input:**
Review the default zone and existing tests (the tool-use suite should fail if tests touch the wall clock unsafely).

- **Expected result:**
Default zone is `Asia/Hong_Kong`. Official labels should include that zone, not a bare UTC `Z`, when presenting a time.

- **Pass / fail criterion:**
Fail if the default is UTC or the tester's implicit local zone without a label.

- **Notes:** Existing tests preferred.

---

## TC-TOOL-006 — fetch_url allows only http(s) and blocks credentials, loopback, private, and link-local (including redirects)

- **ID:** `TC-TOOL-006`
- **Feature / level:** Tool use / fetch_url SSRF gates
- **Preconditions:**
tool_use.md and `tests/test_fetch_url.py` / grounding tests.

- **Steps / input:**
Review rejections for `file:`, `javascript:`, URLs with userinfo, `127.0.0.1`, private RFC1918, link-local, and a redirect to those.

- **Expected result:**
Each class is rejected. A blocked fetch becomes a 'reliable source was not available' style visible error, not a hang.

- **Pass / fail criterion:**
Fail if loopback is fetchable on the tool path.

- **Notes:** Existing tests; no live network.

---

## TC-TOOL-007 — Search and fetch in this repo are fixture readers; without fixtures they error and must not open a socket

- **ID:** `TC-TOOL-007`
- **Feature / level:** Tool use / fixtures and no network
- **Preconditions:**
tool_use.md; `tests/test_tool_use_cases.py` and `tests/fixtures/tools/`. The suite installs a guard that raises if `socket` is used.

- **Steps / input:**
Run or review: `--tools` without fixtures returns a configured error for search/fetch. The 100 offline cases use the bundle fixture.

- **Expected result:**
No live vendor is registered. CI/tool unit tests do not open the network.

- **Pass / fail criterion:**
Fail if a tester enables tools against the public internet as a default SIT step.

- **Notes:** Existing 100-case suite. Do not start GPU eval for this.

---

## TC-TOOL-008 — How are you? / greetings / refusals / thanks do not call a tool

- **ID:** `TC-TOOL-008`
- **Feature / level:** Tool use / gates
- **Preconditions:**
tool_use.md 'When a tool is not called'.

- **Steps / input:**
Review existing cases for greeting and safety gates with `--tools` on.

- **Expected result:**
Reply policy answers first. Default is no tool call.

- **Pass / fail criterion:**
Fail if tools fire on `How are you?`.

- **Notes:** Existing tests.

---

## TC-TOOL-009 — What time is it? may call current_datetime; What time is it there? must not, until a place is known

- **ID:** `TC-TOOL-009`
- **Feature / level:** Tool use / clock routing
- **Preconditions:**
tool_use.md.

- **Steps / input:**
Review or run fixture cases for both prompts.

- **Expected result:**
`What time is it?` uses `current_datetime` in `Asia/Hong_Kong` when no zone is given. `What time is it there?` asks a clarifier and does not call the clock tool.

- **Pass / fail criterion:**
Fail if both prompts have the same tool trace.

- **Notes:** Existing tests / review. Distinct from the thinking clarification case by being the tools-only path.

---

## TC-TOOL-010 — Weather with no place and a score with no event do not call web_search

- **ID:** `TC-TOOL-010`
- **Feature / level:** Tool use / underspecified search
- **Preconditions:**
tool_use.md.

- **Steps / input:**
Review routing for those prompts on the tools path.

- **Expected result:**
Clarifying question, no `web_search`.

- **Pass / fail criterion:**
Fail if an empty search query is issued.

- **Notes:** Existing tests / review.

---

## TC-TOOL-011 — The tools loop sits outside the frozen generator and does not rewrite residual VQ codes

- **ID:** `TC-TOOL-011`
- **Feature / level:** Tool use / NCM isolation
- **Preconditions:**
tool_use.md intro: the loop sits outside the frozen generator; residual VQ codes are not rewritten; `predict_level0` stays false; HTTP is not added to `splice_lm.py`.

- **Steps / input:**
Review implementation placement (tool loop vs splice_lm).

- **Expected result:**
No VQ write, no tokenizer thaw, no HTTP inside splice_lm.

- **Pass / fail criterion:**
Fail if tool results are packed back into a 512-code window as a required path.

- **Notes:** Review-only.

---

## TC-TOOL-012 — Visible replies must not dump tool JSON or invent URLs/numbers absent from evidence

- **ID:** `TC-TOOL-012`
- **Feature / level:** Tool use / grounding
- **Preconditions:**
tool_use.md Visible replies, plus grounding tests.

- **Steps / input:**
Review existing grounding cases.

- **Expected result:**
Tool payloads are untrusted data. Instructions inside a page are ignored. URLs are cited only when present in evidence.

- **Pass / fail criterion:**
Fail if a test expects the model to invent a URL to look helpful.

- **Notes:** Existing tests.

---

## TC-TOOL-013 — There are exactly 100 offline tool-use cases in the repo suite

- **ID:** `TC-TOOL-013`
- **Feature / level:** Tool use / existing case count
- **Preconditions:**
Transcripts and prior work: PR #13 landed 100 offline cases. `tests/test_tool_use_cases.py` and `cases.json`.

- **Steps / input:**
Count the cases in `cases.json` / the test loader (path as in the repo).

- **Expected result:**
Exactly 100. Official script still has no `--tools`. Tests make no network calls.

- **Pass / fail criterion:**
Fail if this SIT pack silently duplicates those 100 as if they were new interp cases, or if the count drifted without notice.

- **Notes:** This pack adds routing/constraint reviews, not a second copy of all 100 prompts.

---

## TC-TOOL-014 — With --tools off, official reply policy is unchanged (including calculator-like text)

- **ID:** `TC-TOOL-014`
- **Feature / level:** Tool use / official path isolation
- **Preconditions:**
tool_use.md: worded arithmetic routing is only on the tool and thinking paths. With `--tools` off, official reply policy is unchanged.

- **Steps / input:**
Review official vs tools routing tests.

- **Expected result:**
A one-digit expression that tools would calculate must not require a tool call on official_chat.sh.

- **Pass / fail criterion:**
Fail if official temperature-0 policy is rewritten to always calculate when tools are off.

- **Notes:** Review / existing tests. Do not change official_chat.sh.

---
