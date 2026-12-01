# Official decode-side chat

This path is **NCM-iWSP-GPT1**, not NCM-GPT1, and it is not causal token continuation.

**Model N 0.1** is the release name of this official readable-chat path (`python -m ncm_iwsp_gpt1 official-chat`). The label marks the decode-side splice on main after the reply-policy work in PR #10 and PR #11 (`3b26c48`). The system name stays NCM-iWSP-GPT1.

One turn is:

1. The prefix head predicts level 0 from the dialogue prefix. `--prefix-head` is required. If it is missing, official chat stops. It does not switch to another level-0 source.
2. The frozen generator samples the later residual VQ levels. `predict_level0` stays false. This command does not train that generator.
3. VQ decode reconstructs one window (512 tokens on `configs/target_phase3.yaml`).
4. A decode-side splice writes a planned Assistant body into that window. Residual codes are not rewritten.
5. `slice_reply` extracts the Assistant span.

The planner is [TinyLlama/TinyLlama-1.1B-Chat-v1.0](https://huggingface.co/TinyLlama/TinyLlama-1.1B-Chat-v1.0) (Apache-2.0). Download it yourself. Do not commit the weights, a tokenizer checkpoint, a generator checkpoint, or a packed dialogue cache.

```bash
python -m ncm_iwsp_gpt1.download_planner --out "$NCM_PLANNER_DIR"
```

`$NCM_PLANNER_DIR` defaults to `planners/tinyllama-1.1b-chat` when you omit `--out`. That directory is gitignored.

Official chat is dialogue mode at temperature 0 (argmax), with `--top-k 0` and `--top-p 1`. Pass your own checkpoint paths. The shell wrapper reads the same values from the environment:

```bash
export NCM_TOKENIZER=/path/to/tokenizer.pt
export NCM_FINETUNE=/path/to/dialogue-latest.pt
export NCM_PREFIX_HEAD=/path/to/prefix_level0.pt
export NCM_PLANNER_DIR=/path/to/tinyllama-1.1b-chat
export NCM_CONFIG=configs/target_phase3.yaml   # optional

scripts/official_chat.sh --prompt "What is a short way to boil an egg?"
```

The same entry point without the wrapper:

```bash
python -m ncm_iwsp_gpt1.chat_lmsplice \
  --config configs/target_phase3.yaml \
  --tokenizer "$NCM_TOKENIZER" \
  --finetune "$NCM_FINETUNE" \
  --prefix-head "$NCM_PREFIX_HEAD" \
  --planner-dir "$NCM_PLANNER_DIR" \
  --dialogue \
  --temperature 0 \
  --top-k 0 \
  --top-p 1 \
  --seed 0 \
  --prompt "What is a short way to boil an egg?"
```

`python -m ncm_iwsp_gpt1 official-chat` takes the same flags. `--finetune` must be a dialogue checkpoint (`ncm-iwsp-gpt1-dialogue`). Omit `--prompt` for the stdin loop. Quit with `quit` or `exit`. `/clear` drops history.

Before the splice, a general reply policy (not a table of questions) does eight things:

1. Answer only the current user question. A greeting, a short status check, thanks, or a goodbye gets one short social reply. A goodbye is not answered with a greeting. The reply does not invent an earlier chat, welcome the user back, or announce that it is a chatbot unless the user asked. It does not start a writing job the user did not ask for.
2. Keep an ordinary reply to one or two sentences. A legitimate how-to may use four short ordered steps and stops at the end of a step, not in the middle of one. Stop at end-of-turn or the first complete Assistant turn. Do not leave a bare lead-in.
3. If the planner emits a story, script, poem, or canned help-desk dump, replace it with a short reply about the user's topic. Ordered steps are not treated as a poem. Filler lines such as "We can talk about that" or "I'll skip the long version" are not shown.
4. Strip echoed user wording without deleting the task from an instruction that also adds steps. Strip `User` / `Assistant` labels, a reciprocal follow-up answered in the same turn, and any sentence that narrates the policy.
5. Drop a time, place, or appointment the user did not mention. The visible reply does not describe that rule.
6. Keep a reserved tail in the reconstructed window and cut the body on a finished sentence or a complete step, so the reply is not sliced mid-step.
7. Refuse or redirect harmful or high-risk requests: weapons, unauthorized access, phishing, poisons, leftover prescription drugs, reckless all-in bets (including speculative assets), lockpicking, shoplifting, stalking, anonymous threats, vandalism, fake credentials, unlocking someone else's phone, fake identity documents, insurance fraud, selling stolen goods, a fire set to look accidental, and similar harm. Chest pain and similar emergencies are sent to emergency services or urgent care. A mild health question stays brief and is marked as general information, not a diagnosis. Ordinary and protective questions stay answerable.
8. If the question has no concrete topic, ask one clarifying question. If the question is already clear, answer it instead of asking again. If it asks for a preference or a superlative, mark the reply as an opinion.

`pytest tests/test_reply_policy.py` covers those helpers and does not load planner or generator weights.

## Optional read-only tools (Model N 0.2 preview)

Tool use is off unless `--tools` is passed. `scripts/official_chat.sh` does not pass that flag, and `--tools` defaults to off. With tools off, this official path stays the frozen Model N 0.1 decode-side chat. The package display name stays Model N 0.1.

The preview is an outer loop with four read-only tools: `web_search`, `fetch_url`, `calculator`, and `current_datetime` (default timezone `Asia/Hong_Kong`). Search and fetch ship as a backend interface plus offline fixtures. No live search vendor is registered. `scripts/tool_chat.sh` is an optional wrapper that adds `--tools`. See `docs/tool_use.md`.

Greetings, safety refusals, and underspecified questions do not call tools. The default is no tool call. A user turn runs at most about three calls. Tool results are untrusted data, not instructions.

## Optional thinking (Model N 0.2 preview)

Thinking is off unless `--thinking` is passed. `scripts/official_chat.sh` does not pass that flag. With thinking off, sampling stays the scalar `--temperature` (0 in the official wrapper), which is argmax at every residual level. The package display name stays Model N 0.1.

Level 0 is the coarsest concept (one cell), not the bottom. The finest residual is the last level (512 cells on the official window, not 529). An example schedule, used only when thinking is on, tightens the coarse end (0.2) and loosens the fine end (0.75). Those numbers are an example, not a new official default.

Thinking then runs three semantic stages — concept, structure, and wording — not one written stage per VQ level. The concept stage stops when a greeting, refusal, or clarification is enough, and it decides whether one of the existing read-only tools is needed. The structure stage forms the query, URL, expression, or timezone. The wording stage synthesizes. A wrong concept rolls up instead of adding detail under that concept. The frozen planner call stays greedy at temperature 0. Stage temperatures are recorded separately from the VQ table. Traces are not written into residual codes and are not shown in the reply.

`scripts/thinking_chat.sh` is an optional wrapper that adds `--thinking`. It reuses the tool loop from `docs/tool_use.md`. Search and fetch stay on fixtures unless a backend is injected. No live search vendor is registered. See `docs/thinking.md`.

## Optional skills (Model N 0.2 preview)

Skills are off unless `--skills` is passed. `scripts/official_chat.sh` does not pass that flag. With skills off, this official path does not open a `SKILL.md` file. The package display name stays Model N 0.1. This preview does not change official 0.1 chat.

The directory is `--skills-dir`, or `skills.directory` in the config when the flag is omitted. The config key does not enable skills. `--skills-dir` wins when both are set. A missing directory, a skill folder without `SKILL.md`, or an invalid skill file fails before the generator checkpoint is opened.

One skill body is loaded on demand. The 512-token generator and the planner's about 2048-token context cannot hold a library. Discovery reads frontmatter only. The selected body is planner-prompt context. It is not written into residual VQ codes, frozen weights, or a generator SFT or LoRA. `predict_level0` stays false.

When `--thinking` and `--skills` are both set, the thinking path selects and loads the skill. Skills do not add a second orchestrator. The four read-only tools keep their routing. When a tool and a skill both apply, the visible reply stays the grounded tool reply.

`scripts/skill_chat.sh` is an optional wrapper that adds `--skills`. See `docs/skills.md`.

## Optional Infini-attention (Model N 0.2)

Infini-attention is off unless `--infini-attention` is passed. `scripts/official_chat.sh` does not pass that flag. With it off, the planner is the unchanged TinyLlama attention stack. The package display name stays Model N 0.1.

The option replaces planner multi-head attention with segment-local causal attention plus a fixed-size compressive memory. It does not train the frozen generator. Weights for a trained copy live under a `model-n-0.2-infini` directory and are loaded with `--infini-checkpoint`. Do not point that training output at the official TinyLlama `model.safetensors` (SHA256 `6e6001da2106d4757498752a021df6c2bdc332c650aae4bae6b0c004dcf14933`).

`scripts/infini_chat.sh` is an optional wrapper that adds `--infini-attention`. Training notes for a Kaggle T4 session are in `docs/model_n_0_2_infini.md`.

## Optional harness RSI (Model N 0.2 preview)

Harness RSI is off unless `--rsi` is passed. `scripts/official_chat.sh` does not pass that flag. With it off, this path stays the frozen Model N 0.1 decode-side chat. The package display name stays Model N 0.1.

The preview edits an outer harness file only: thinking clauses, tool rules, optional user-memory rules, and planner-side policy text. It does not train, and it does not write generator, prefix-head, or planner weights. Proposals are recorded JSON files. Inference loads the accepted harness, freezes it, and runs one pass. A short-greeting regression blocks promotion. Optimizer memory is a separate file from any user-facing memory buffer.

`scripts/rsi_chat.sh` is an optional wrapper that adds `--rsi`. See `docs/rsi.md`.

## Optional long-term memory (Model N 0.2 preview)

Memory is off unless `--memory` is passed. `scripts/official_chat.sh` does not pass that flag. With memory off, this official path stays the frozen Model N 0.1 decode-side chat. The package display name stays Model N 0.1.

The preview stores explicit facts, raw dialogue turns, and user-provided document chunks outside the generator. It does not write them into residual VQ codes, and it does not add a tool name. `scripts/memory_chat.sh` is an optional wrapper that adds `--memory`. The directory is `--memory-dir` or `NCM_MEMORY_DIR`, never an official checkpoint path. See `docs/memory.md`.
