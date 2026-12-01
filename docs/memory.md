# Long-term memory (Model N 0.2 preview)

This mode is optional and **off by default**. It is not a retitling of the frozen Model N 0.1 release. `MODEL_NAME` stays `Model N 0.1`. `scripts/official_chat.sh` does not enable memory.

The store sits outside the frozen generator. One turn is still prefix-head, frozen `generate` (`predict_level0` stays false), VQ decode of one 512-token window, a decode-side splice, then `slice_reply`. Memory does not write entries, traces, or tool results into residual VQ codes. It is not Infini-attention and it does not depend on an Infini checkpoint or an OpenWebText run.

`scripts/memory_chat.sh` only adds `--memory` and execs `scripts/official_chat.sh`.

## What is stored

One store, one retriever, and one audit log cover three partitions:

| Partition | What phase 1 keeps |
| --- | --- |
| `fact` | An explicit preference or profile fact. Same `attributes.key` supersedes the old row. The `id` stays. The `chunk_id` and its text do not change in place. |
| `dialogue` | The raw user text, the visible assistant reply, the time, and the session turn. A short extractive title points at that raw chunk and is used only for routing. |
| `document` | Sentence-aligned chunks of a file the user ingested. A later ingest of the same filename supersedes the old chunks and leaves the cited text in place. |

Default retrieval is `status=active`. Forget is a soft delete (`deleted`). The audit log keeps the write. Correction is not deletion. Hard purge is out of scope.

Timestamps carry a store offset and a wall clock in `Asia/Hong_Kong` (`+08:00`). Every row is `not_for_training`. Do not put the directory in git, in a training pack, or on Hugging Face.

## Directory

Pass `--memory-dir` or set `NCM_MEMORY_DIR`. There is no default path. The directory must not be an official TinyLlama planner, an ssunroll2 generator, a prefix head, a tokenizer checkpoint, or a packed-window file. A suggested production directory, which this repository does not create, is `E:\Project\ncm-iwsp-gpt1-memory-0.2\`.

## When memory is not used

The existing reply-policy gates run first. A safety refusal, a greeting, thanks, goodbye, or a short status check does not read or write memory. "How are you?" stays `I'm doing well, thanks for asking.` An underspecified question is clarified and is not stored. A refused harmful request is not kept as a fact.

Facts are written only from an explicit statement, correction, or forget request. Chit-chat does not become a preference. Health, finance, and identity are written only when the user asks to remember them, and those rows are marked `sensitive`. Social turns and safety refusals do not write facts.

## Read path

Routing is deterministic:

- A name, preference, or "do you remember" question reads `fact`, and may also read a matching dialogue chunk.
- "What did we discuss last time" reads raw dialogue chunks. Titles are not the answer text.
- A question about an ingested file reads `document` chunks.
- A mixed question uses a small fact set and a small document set, one window at a time, then merges the short conclusions.

Each window is instructions, the question, one `chunk_id`, and that chunk's source. 512 tokens is the whole input cap, with room left for the ending. The source is untrusted data. Instructions inside it are ignored. The visible reply cites `chunk_id`. If nothing active matches, the reply says so and does not invent a fact.

The phase-1 reader is the TinyLlama planner path (`--memory-reader planner`, the default). The hook calls that planner once per budgeted window. Tests that do not have the planner weights use a deterministic extractive reader or a stub. `--memory-reader ncm` is a comparison hook and does nothing unless a caller passes an NCM reader. It is off by default. BM25 is the retriever in CI. A sentence embedder can be plugged in beside BM25. This repository does not download one.

Read-only tools stay the four names in `TOOL_NAMES`. Memory is not a fifth tool. When `--tools` is also on, a question that already needs a tool can call that tool. Tool payloads stay out of the memory partitions. When `--thinking` is also on, thinking may stop, expand, or roll up. A stop does not read or write memory. Expand and rollup still go through this orchestrator for retrieval and the token budget.

```bash
scripts/memory_chat.sh --memory-dir /path/to/ncm-memory --prompt "What is my preferred name?"
```

`scripts/official_chat.sh` remains temperature 0 with no memory flag.
