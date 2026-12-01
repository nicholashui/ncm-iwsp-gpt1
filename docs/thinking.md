# Hierarchical thinking (Model N 0.2 preview)

This mode is optional and **off by default**. It is not a retitling of the frozen Model N 0.1 release. `MODEL_NAME` stays `Model N 0.1`. `scripts/official_chat.sh` does not enable thinking or tools, and it keeps `--temperature 0`.

Official chat is still prefix-head, frozen `generate` (`predict_level0` stays false), VQ decode, then a decode-side splice. The planner call stays greedy at temperature 0. A VQ temperature schedule alone is not claimed to change the visible Assistant text: the splice overwrites that body. Thinking adds a separate control loop around the same splice.

## Coarse and fine

NCM level 0 is the coarsest concept (1 cell). Later residual levels are finer. The last level of a 512-token window is 512 cells, not 529. In this preview, "top" means the coarse end and "bottom" means the fine end. Do not read level 0 as the bottom.

The example schedule in `configs/thinking_schedule.yaml` is coarse 0.2 and fine 0.75, interpolated by level index. It is loaded only for `--thinking` (or an explicit schedule flag). Official sampling with thinking off is still one scalar, 0, which is argmax at every level.

## Scope

Thinking uses three semantic stages, not 23 written chain-of-thought steps:

1. **Concept.** What the user is asking, and whether a tool is needed. A greeting, a safety refusal, or one clarifying question stops here. A self-contained question expands into the residual stages even when no tool is needed. Stopping at the concept for a factual, planning, or how-to question is a premature stop.
2. **Structure.** Only the residual the concept did not cover: a search query, a URL that already appeared, an arithmetic expression, or a timezone.
3. **Wording.** A short visible reply. Internal stage names stay off the reply.

If the first reading is a search or a clock question and the corrected concept is a clarification, the loop records a rollup and does not keep adding detail under the wrong concept. There is one correction, then the corrected concept. A harmful request the safety gate already recognizes stops. It is not recorded as a how-to that then rolls up. The thinking trace and the visible reply do not contain executable steps for that request. A diagnosis question expands, and the wording is a boundary that names the kind of fact being asked: the model does not decide the medical fact, and rash, pregnancy, and other diagnosis asks do not share one canned line. Chest pain and an all-in money question also expand, into a caution, not into treatment or trading steps. A payday-loan question and a landlord-deposit question expand as cautions, not as numbered scripts. A pure social turn gets a short in-character reply. A missing next step asks what that step is about. An explicit format constraint on this path (one sentence, a word cap, a comma list, yes/no only, quotation marks, or an exact question count) is applied to the wording. It is not answered by echoing the instruction.

The filler lead-in "Here is a short answer about…" is removed only on this thinking reply path. Official chat, with thinking off, still uses its existing fallback.

The recorded planner stage temperatures (concept 0.2, structure 0.475, wording 0.75) are separate from the VQ table. They are not applied to the frozen TinyLlama sampler in this preview. That sampler stays at temperature 0 so an unmeasured sampling change is not presented as a visible-text result.

## Tools

Thinking calls the existing read-only tools: `web_search`, `fetch_url`, `calculator`, and `current_datetime` (default `Asia/Hong_Kong`). The same gates apply. A greeting, refusal, clarification, or evergreen how-to does not call a tool. "How are you?" stays `I'm doing well, thanks for asking.` with thinking off, and with thinking on when no tool is needed. At most about three calls run per turn. Tool text is data. The visible reply does not dump tool JSON and does not invent URLs or numbers that are absent from the evidence.

Arithmetic includes digit expressions and a few worded forms (`9 times 9`, `100 minus 1`, a quarter of an hour in minutes). A plan that depends on the current calendar, such as this weekend or this month, may read `current_datetime`. The clock result is evidence for the planner; it does not replace the plan with a timestamp. "What time is it there?", "What's the weather like?", and "What's the score?" have no place or event, so they ask one clarifying question and do not call a tool. Search and fetch stay on the fixture backend in tests. No live vendor is registered.

```bash
scripts/thinking_chat.sh --tool-fixtures tests/fixtures/tools/bundle.json --prompt "What time is it?"
```

Partial residual sketches can be captured from `generate` when a caller passes a list. Whether those sketches are readable to a person is not measured here, because that needs the official checkpoints. They are not required for the scope decision, and they are not written back into VQ codes.

The example VQ schedule is unchanged: coarse 0.2, fine 0.75, `linear_level_index`. Official sampling with thinking off remains the scalar 0. `predict_level0` stays false. The frozen generator, prefix head, and TinyLlama weights are not trained for this preview.

## Skills

Skills are a separate flag and stay off here unless `--skills` is also set. When both are on, this thinking path selects and loads one `SKILL.md` after the concept stage expands. A stop (greeting, refusal, or clarification) does not read a skill body. The skill does not replace `web_search`, `fetch_url`, `calculator`, or `current_datetime`. See `docs/skills.md`.
