# Harness RSI (Model N 0.2 preview)

This mode is optional and **off by default**. It is not a retitling of the frozen Model N 0.1 release. `MODEL_NAME` stays `Model N 0.1`. `scripts/official_chat.sh` does not pass `--rsi`, and it keeps `--temperature 0`.

`scripts/rsi_chat.sh` only adds `--rsi` in front of that wrapper. With the flag off, official chat is still prefix-head, frozen `generate`, VQ decode, and the decode-side splice. The generator, prefix head, tokenizer, VQ tables, and planner weights are not updated. A 0.2 copy of the planner stays frozen unless some other, separate path says otherwise. This preview does not train, does not call an external model API, and does not write Hugging Face or the official splice path.

## What can change

The editable surface is an outer harness file (`configs/rsi_harness_h0.json` is the starting H0):

- thinking clauses and the control they describe
- tool descriptions and call rules
- optional user-memory read and write rules
- planner-side policy text

Residual codes, packed windows, and the 512-cell alignment are outside that surface. Proposals are JSON files. The 1.1B planner is not the proposer or the critic.

## Offline propose / select

`python -m ncm_iwsp_gpt1.rsi_loop` reads one recorded proposal and either promotes a new harness or leaves H0 in place.

Each round allows a few attributable edits. The cap starts at two and decays to one. An edit without an attribution is rejected. Leak review rejects a revision that pastes an evaluation filename, a `tu-` case id, or an official short-greeting example into the harness. Unused clauses, the ones with no known consumer, are pruned.

Acceptance also has a noise band and a cost constraint. A gain inside the band does not pay for a longer harness. A drop in the structural utility outside the band is not promoted. Cost is the word count of the active clauses. Utility counts live tool names and the other clauses that name a real consumer. It is not a chat score and it is not a self-graded checklist.

```bash
python -m ncm_iwsp_gpt1.rsi_loop \
  --harness configs/rsi_harness_h0.json \
  --proposal proposal.json \
  --sim rsi_sim.json \
  --user-memory rsi_user_memory.json \
  --out harness_next.json
```

`--out` is written only when the round promotes a harness. Chat freezes that file on load and does not edit it.

## Optimizer memory

Self-improvement memory records the root cause, the rationale, the predicted result, and the measured result. It is written only after a candidate is measured. A round that is empty, over budget, unattributed, or a leak leaves that store unchanged.

The file is `rsi_sim.json` (`kind` `optimizer`). Optional user memory is `rsi_user_memory.json` (`kind` `user`). The two stores refuse to overwrite each other. User memory holds text the user asked to keep. It does not hold root-cause records. Inference does not open the optimizer store.

## Greeting gate

The hard promotion gate is the official short social reply. The frozen executor runs the same social turns the reply policy already recognizes, once, and compares them with `social_reply`. If a harness edit makes any of those replies worse, the edit is not promoted. That check does not replace splice-path chat evaluation, and it does not read `qa.md` or `thinking-qa.md`.

At inference the accepted harness is frozen and run once. `scripts/rsi_chat.sh` does not start a new propose/select round.

```bash
scripts/rsi_chat.sh --prompt "What is a short way to boil an egg?"
```

Detailed papers for this default-off harness RSI preview: [`papers/rsi/`](../papers/rsi/) (English) and [`papers/rsi-zh/`](../papers/rsi-zh/) (Traditional Chinese). They are not the Model N 0.2 OpenWebText generator overview paper. RSI is not official chat.
