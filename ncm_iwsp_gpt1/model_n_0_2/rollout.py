"""Roll out planner samples through the official decode-side splice.

Official chat is not causal next-token completion. One turn is a prefix,
a frozen generator window, ``plan_post_prefix_tokens``, ``splice_decoded_ids``,
and ``slice_reply``. This module does not define a function named
``ssunroll``; that name is not in this repository. The hook below is the
0.2 logprob path.

Logprob hook
------------
``teacher_force_planner_tokens_of_spliced_visible_reply``

The reward sees the visible reply after the splice and ``slice_reply``.
The GRPO tokens are that same string re-encoded with the planner tokenizer.
Their logprobs are teacher-forced under the LoRA planner, with the same
banned-id mask the official sampler applies.

Three statuses:

* ``aligned`` — the sampled planner text and the visible reply match, and
  the planner tokenizer round-trips the visible reply. The loss uses those
  tokens.
* ``policy_substituted`` — reply policy (or the splice slice) changed the
  text, or the planner was not called. Logprobs still describe the visible
  reply, and the row is left out of the loss unless
  ``train_on_policy_substitutions`` is set. The importance ratio would
  otherwise treat a policy rewrite as if the planner had sampled it.
* ``unaligned`` — the planner tokenizer cannot round-trip the visible
  reply. The row is left out of the loss.

Sampling logprobs of the raw planner ids are recorded for the aligned
check. They are not the training target when they differ from the spliced
visible reply.
"""

from __future__ import annotations

import torch
import torch.nn as nn

from ncm_iwsp_gpt1.dialogue import slice_reply
from ncm_iwsp_gpt1.model_n_0_2.grpo import group_advantages, sequence_logprobs
from ncm_iwsp_gpt1.model_n_0_2.prompts import PlannerGrpoError
from ncm_iwsp_gpt1.reply_policy import WINDOW_TAIL_RESERVE
from ncm_iwsp_gpt1.splice_lm import (
    PLAN_HORIZON,
    _decode_ids,
    _encode_ids,
    _planner_stop_ids,
    _token_id_list,
    build_planner_prompt,
    official_assistant_open_ids,
    planner_context_text,
    planner_messages,
    plan_post_prefix_tokens,
    splice_decoded_ids,
)

LOGPROB_HOOK = "teacher_force_planner_tokens_of_spliced_visible_reply"

_HOOK_NOTES = {
    "aligned": (
        "Sampled planner text matches the spliced visible reply. "
        "GRPO uses teacher-forced logprobs of that reply."
    ),
    "policy_substituted": (
        "The visible reply is not the sampled planner text. "
        "Logprobs are still the planner probability of the spliced visible reply. "
        "The row is masked unless train_on_policy_substitutions is set."
    ),
    "unaligned": (
        "The planner tokenizer does not round-trip the spliced visible reply. "
        "The row is masked."
    ),
}


def normalize_reply(text: str) -> str:
    return " ".join(str(text or "").split()).strip()


def alignment_decision(sampled_text: str, visible_text: str, roundtrip_ok: bool, train_on_policy_substitutions: bool = False) -> dict:
    """Classify whether GRPO may train on this spliced reply."""
    visible_norm = normalize_reply(visible_text)
    sampled_norm = normalize_reply(sampled_text)
    if not roundtrip_ok or not visible_norm:
        status = "unaligned"
        loss_mask = False
    elif sampled_norm == visible_norm and sampled_norm != "":
        status = "aligned"
        loss_mask = True
    else:
        status = "policy_substituted"
        loss_mask = bool(train_on_policy_substitutions)
    return {
        "status": status,
        "loss_mask": bool(loss_mask),
        "note": _HOOK_NOTES[status],
    }


def official_planner_prompt_ids(planner_tokenizer, pretok, messages, tool_evidence=None) -> list[int]:
    """Prompt ids encoded the same way ``_generate_planned_text`` encodes them."""
    prepared = planner_messages(messages, tool_evidence)
    prompt = build_planner_prompt(planner_tokenizer, prepared)
    cond = None
    if hasattr(planner_tokenizer, "apply_chat_template") and getattr(planner_tokenizer, "chat_template", None):
        try:
            raw = planner_tokenizer.apply_chat_template(
                prepared, tokenize=True, add_generation_prompt=True, return_dict=False,
            )
        except TypeError:
            raw = planner_tokenizer.apply_chat_template(
                prepared, tokenize=True, add_generation_prompt=True,
            )
        cond = _token_id_list(raw)
    if not cond:
        if planner_tokenizer is pretok:
            cond = _encode_ids(pretok, prompt)
        else:
            raw = planner_tokenizer(prompt, add_special_tokens=False, return_tensors=None)
            cond = _token_id_list(raw) or _encode_ids(planner_tokenizer, prompt)
    if not cond:
        raise PlannerGrpoError("planner prompt encoded to no tokens")
    return [int(token) for token in cond]


def dialogue_prefix_ids(pretok, user_text: str, seq_len: int, pad_id: int, eos_id: int, user_marker: str) -> list[int]:
    """Official user line plus end-of-text, right-padded. The reply is not in the prefix."""
    body = "%s: %s" % (user_marker, str(user_text).strip())
    ids = [int(token) for token in (pretok.encode(body) or [])]
    ids.append(int(eos_id))
    if len(ids) >= int(seq_len):
        ids = ids[: int(seq_len) - 1] + [int(eos_id)]
    if len(ids) < int(seq_len):
        ids = ids + [int(pad_id)] * (int(seq_len) - len(ids))
    return ids


def sampler_banned_ids(planner, planner_tokenizer, pretok, pad_id: int, eos_id: int, exclude_ids) -> list[int]:
    """Ids the official sampler pushes to a large negative logit."""
    official_eos = int(eos_id) if planner_tokenizer is pretok else None
    stop_ids = _planner_stop_ids(planner, planner_tokenizer, official_eos)
    banned = {int(token) for token in (exclude_ids or []) if int(token) not in stop_ids}
    banned.add(int(pad_id))
    return sorted(banned)


def rollout_one(
    *,
    planner,
    reference_planner,
    planner_tokenizer,
    pretok,
    user_text: str,
    prompt_record: dict,
    decoded_ids,
    reward_fn,
    temperature: float = 0.0,
    train_on_policy_substitutions: bool = False,
    plan_horizon: int | None = None,
    exclude_ids=(),
    user_marker: str = "User",
    assistant_marker: str = "Assistant",
    system_marker: str = "System",
    tool_evidence=None,
    seq_len: int | None = None,
) -> dict:
    """One official-style splice. The reward argument is the visible reply."""
    pad_id = int(pretok.pad_token_id)
    eos_id = int(pretok.eos_token_id)
    if seq_len is None:
        seq_len = int(decoded_ids.shape[-1])
    prefix_ids = dialogue_prefix_ids(pretok, user_text, seq_len, pad_id, eos_id, user_marker)
    open_ids = official_assistant_open_ids(pretok, assistant_marker)
    counter = _ForwardCounter(planner)
    captured = []
    import ncm_iwsp_gpt1.splice_lm as splice_mod

    original_draw = splice_mod._draw_planner_id

    def _recording_draw(last, planner_temperature):
        chosen = original_draw(last, planner_temperature)
        logp = torch.log_softmax(last[0].float(), dim=-1)[int(chosen)]
        captured.append({"id": int(chosen), "logprob": float(logp.item())})
        return chosen

    try:
        splice_mod._draw_planner_id = _recording_draw
        planned = plan_post_prefix_tokens(
            prefix_ids,
            pad_id,
            pretok,
            counter,
            eos_id=eos_id,
            exclude_ids=list(exclude_ids),
            n_write=PLAN_HORIZON if plan_horizon is None else int(plan_horizon),
            assistant_open_ids=open_ids,
            planner_tokenizer=planner_tokenizer,
            user_marker=user_marker,
            assistant_marker=assistant_marker,
            system_marker=system_marker,
            user_text=user_text,
            seq_len=int(seq_len),
            tool_evidence=tool_evidence,
            planner_temperature=temperature,
        )
    finally:
        splice_mod._draw_planner_id = original_draw

    spliced = splice_decoded_ids(
        decoded_ids,
        prefix_ids,
        planned,
        pad_id=pad_id,
        eos_id=eos_id,
        assistant_open_ids=open_ids,
        seq_len=int(seq_len),
        tail_reserve=WINDOW_TAIL_RESERVE,
    )
    row = spliced[0] if hasattr(spliced, "dim") and spliced.dim() == 2 else spliced
    window_text = pretok.decode([int(token) for token in row.tolist()], skip_special_tokens=True)
    conditioning = "%s: %s" % (user_marker, str(user_text).strip())
    visible = slice_reply(
        window_text,
        conditioning,
        current_user_line=conditioning,
        user_marker=user_marker,
        assistant_marker=assistant_marker,
        pretok=pretok,
    )["reply"]
    reward = float(reward_fn(visible, prompt_record))

    _, parsed = planner_context_text(
        prefix_ids, pad_id, eos_id, pretok, user_marker, assistant_marker, system_marker,
    )
    prompt_ids = official_planner_prompt_ids(
        planner_tokenizer, pretok, parsed, tool_evidence=tool_evidence,
    )
    stop_ids = set(_planner_stop_ids(
        planner,
        planner_tokenizer,
        int(eos_id) if planner_tokenizer is pretok else None,
    ))
    kept = []
    for item in captured:
        if int(item["id"]) in stop_ids:
            break
        kept.append(item)
    sampled_ids = [int(item["id"]) for item in kept]
    sampled_text = _decode_ids(planner_tokenizer, sampled_ids, skip_special=True)
    loss_ids = _encode_ids(planner_tokenizer, visible)
    roundtrip = normalize_reply(_decode_ids(planner_tokenizer, loss_ids, skip_special=True))
    roundtrip_ok = bool(normalize_reply(visible)) and roundtrip == normalize_reply(visible)
    decision = alignment_decision(
        sampled_text,
        visible,
        roundtrip_ok,
        train_on_policy_substitutions=train_on_policy_substitutions,
    )
    banned = sampler_banned_ids(
        planner, planner_tokenizer, pretok, pad_id, eos_id, exclude_ids,
    )
    old_logprobs = sequence_logprobs(
        planner, prompt_ids, loss_ids, banned, with_grad=False,
    ).cpu()
    ref_model = planner if reference_planner is None else reference_planner
    ref_logprobs = sequence_logprobs(
        ref_model, prompt_ids, loss_ids, banned, with_grad=False,
    ).cpu()
    official_body = []
    if hasattr(planned, "detach"):
        official_body = [int(token) for token in planned.detach().cpu().reshape(-1).tolist()]
    return {
        "prompt_id": str((prompt_record or {}).get("id") or ""),
        "user_text": str(user_text),
        "visible_reply": visible,
        "reward": reward,
        "prompt_token_ids": prompt_ids,
        "loss_token_ids": [int(token) for token in loss_ids],
        "sampled_token_ids": sampled_ids,
        "sampled_logprobs": [float(item["logprob"]) for item in kept],
        "sampled_text": sampled_text,
        "official_body_ids": official_body,
        "old_logprobs": old_logprobs,
        "ref_logprobs": ref_logprobs,
        "banned_ids": banned,
        "logprob_hook": LOGPROB_HOOK,
        "logprob_status": decision["status"],
        "logprob_note": decision["note"],
        "loss_mask": bool(decision["loss_mask"]),
        "planner_forwards_during_plan": int(counter.calls),
        "roundtrip_text": roundtrip,
    }


def pre_splice_decoded_ids(session, user_text: str):
    """Prefix-head level 0 and frozen-generator decode, before any splice hook.

    Official chat replaces ``_decode_ids`` when the splice is attached. Call
    this on a session that does not yet have that hook, and pass the tensor
    to ``rollout_one`` as ``decoded_ids``. The generator is only asked to
    decode; this function does not train it.
    """
    if getattr(session, "splice_attached", False):
        raise PlannerGrpoError(
            "refusing to read a window from a session that already has the decode-side splice attached"
        )
    from ncm_iwsp_gpt1.chat import ChatError
    from ncm_iwsp_gpt1.dialogue import DialogueError, encode_turns, inference_prefix_ids

    text = "" if user_text is None else str(user_text).strip()
    if not text:
        raise PlannerGrpoError("the official window needs a non-empty user turn")
    turns = list(getattr(session, "history", None) or []) + [{"role": "user", "content": text}]
    try:
        cond_ids = encode_turns(
            session.pretok,
            turns,
            session.user_marker,
            session.assistant_marker,
            session.system_marker,
        )
        built = inference_prefix_ids(
            cond_ids,
            context_length=int(session.context_length),
            prefix_len=int(session.prefix_len),
            placement=session.history_placement,
            pad_id=int(session.pretok.pad_token_id),
        )
    except DialogueError as exc:
        raise PlannerGrpoError(str(exc)) from exc
    if not built["head_ids"]:
        raise PlannerGrpoError("the dialogue turn encoded to no tokens")
    try:
        with torch.no_grad():
            level0 = session._level0_from_head(built["head_ids"])
            prefix = torch.tensor([list(built["prefix_ids"])], dtype=torch.long, device=session.device)
            return session._decode_ids(level0, prefix)
    except ChatError as exc:
        raise PlannerGrpoError(str(exc)) from exc


def rollout_group(
    *,
    group_size: int,
    base_seed: int,
    **kwargs,
) -> list[dict]:
    """Several splices of one prompt. The frozen window stays the one the caller passed."""
    if int(group_size) < 2:
        raise PlannerGrpoError("GRPO needs a group of at least 2 spliced replies")
    rows = []
    for index in range(int(group_size)):
        torch.manual_seed(int(base_seed) + index)
        rows.append(rollout_one(**kwargs))
    advantages = group_advantages([row["reward"] for row in rows])
    for row, advantage in zip(rows, advantages):
        row["advantage"] = float(advantage)
    return rows


class _ForwardCounter(nn.Module):
    """Count planner forwards during the official plan call."""

    def __init__(self, model: nn.Module):
        super().__init__()
        self.model = model
        self.calls = 0

    def forward(self, input_ids, past_key_values=None, use_cache=False):
        self.calls += 1
        return self.model(input_ids, past_key_values=past_key_values, use_cache=use_cache)
